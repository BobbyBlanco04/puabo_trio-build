"""Authoritative backend binding for the N3XUS OpenHands adapter.

This module is the seam between adapter_server.py (the OpenHands-compatible
HTTP surface) and a real engine. It does not implement an engine. It binds to
one, or it reports that nothing is bound.

STATUS: reconstruction. The owner's staged package ships an authoritative
backend_driver.py which this file must not be confused with. This version
implements the same documented contract so the adapter can start and be
tested; describe()["origin"] marks it as a reconstruction so no reader
mistakes it for the sealed original.

Contract consumed by adapter_server.py
--------------------------------------
  PUABOAIBackend()            constructed at import time, must not block
  .describe() -> dict         requires "status"; called at startup and /health
  .invoke(request) -> dict    OpenAI-style response, validated by the adapter
  BackendNotBound(RuntimeError)   raised when no engine is configured

Design rules, in priority order
-------------------------------
1. Fail closed. With no engine configured the adapter returns 503. A missing
   engine must never become a generated answer.
2. Loopback only by default. A remote engine must be named explicitly
   (N3XUS_ENGINE_ALLOW_REMOTE=1), so prompts cannot leave the host silently.
3. Identity is mapped, not disguised. An engine reports its own model name.
   The adapter requires its configured public id. The mapping is recorded in
   the response's n3xus_provenance block so a reviewer can see what answered.
4. No local generation. If the engine returns nothing usable, raise
   BackendError. Never synthesise content.

Configuration
-------------
  N3XUS_ENGINE_ENDPOINT      http(s)://host:port  (loopback unless ALLOW_REMOTE)
  N3XUS_ENGINE_MODEL         model name the engine expects (upstream id)
  N3XUS_ENGINE_API_KEY       optional bearer token for the engine
  N3XUS_ENGINE_TIMEOUT       seconds, default 120
  N3XUS_ENGINE_PATH          default /v1/chat/completions
  N3XUS_ENGINE_ALLOW_REMOTE  "1" to permit a non-loopback endpoint

  Unset N3XUS_ENGINE_ENDPOINT => UNBOUND => adapter answers 503.
"""
from __future__ import annotations

import json
import os
import socket
import urllib.error
import urllib.parse
import urllib.request

__all__ = [
    "BackendNotBound",
    "BackendError",
    "PUABOAIBackend",
    "ENDPOINT_ENV",
    "MODEL_ENV",
]

ENDPOINT_ENV = "N3XUS_ENGINE_ENDPOINT"
MODEL_ENV = "N3XUS_ENGINE_MODEL"
KEY_ENV = "N3XUS_ENGINE_API_KEY"
TIMEOUT_ENV = "N3XUS_ENGINE_TIMEOUT"
PATH_ENV = "N3XUS_ENGINE_PATH"
REMOTE_ENV = "N3XUS_ENGINE_ALLOW_REMOTE"

DEFAULT_PATH = "/v1/chat/completions"

# The virtual fabric exposes a deterministic engine dispatcher rather than a
# chat API. It is bound through the same driver so the adapter contract is
# exercised identically, but the reply is explicitly marked as non-inference.
FABRIC_PATH = "/dispatch"
FABRIC_MODEL_PREFIX = "n3xus-virtual-fabric"
# In fabric mode the model id names the *service*; this names the *engine*
# to dispatch to. Conflating them was a bug: the fabric rejected
# "n3xus-virtual-fabric" as an unknown engine.
ENGINE_NAME_ENV = "N3XUS_FABRIC_ENGINE"
DEFAULT_FABRIC_ENGINE = "n3x.text.stats"
# When set, the request body may carry a "pipeline": [...] list and the driver
# posts to /pipeline instead of /dispatch. This is how the 3VO layer joins the
# existing chain without the adapter knowing anything about it.
PIPELINE_ENV = "N3XUS_FABRIC_PIPELINE"
PIPELINE_PATH = "/pipeline"
LOOPBACK = {"127.0.0.1", "::1", "localhost", "0.0.0.0"}


class BackendNotBound(RuntimeError):
    """No engine is configured. The adapter turns this into HTTP 503."""


class BackendError(RuntimeError):
    """The engine was reached but did not return a usable completion."""


def _derive_spec(text):
    """Turn `key: value` lines into a spec object. Deterministic, no invention.

    The adapter validates chat requests strictly and drops unknown fields, so a
    caller cannot send a structured spec through it. Rather than weaken the
    adapter, the driver derives the spec from the message text it already has.
    Lines that are not `key: value` are ignored; list fields split on commas.
    """
    if not isinstance(text, str):
        return None
    spec = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip().lower().replace(" ", "_")
        value = value.strip()
        if not key or not value or not key.isidentifier():
            continue
        if key in ("functions", "fields"):
            spec[key] = [v.strip() for v in value.split(",") if v.strip()]
        else:
            spec[key] = value
    return spec or None


def _parse_pipeline(raw):
    """Parse N3XUS_FABRIC_PIPELINE: comma-separated capabilities."""
    if not raw:
        return None
    steps = [s.strip() for s in str(raw).split(",") if s.strip()]
    return steps or None


def _is_loopback(host: str) -> bool:
    if host in LOOPBACK:
        return True
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return False
    return all(i[4][0] in ("127.0.0.1", "::1") for i in infos)


class PUABOAIBackend:
    """Binds to a configured engine, or stays UNBOUND and refuses to answer."""

    def __init__(self, environ=None):
        env = os.environ if environ is None else environ
        self._endpoint = (env.get(ENDPOINT_ENV) or "").strip()
        self._model = (env.get(MODEL_ENV) or "").strip()
        self._key = (env.get(KEY_ENV) or "").strip()
        self._path = (env.get(PATH_ENV) or DEFAULT_PATH).strip()
        try:
            self._timeout = float(env.get(TIMEOUT_ENV) or 120)
        except ValueError:
            self._timeout = 120.0
        self._allow_remote = (env.get(REMOTE_ENV) or "").strip() == "1"
        self._fabric_engine = (env.get(ENGINE_NAME_ENV)
                               or DEFAULT_FABRIC_ENGINE).strip()
        self._pipeline = _parse_pipeline(env.get(PIPELINE_ENV))
        self._last_error = None
        self._config_error = self._validate()

    # ------------------------------------------------------------------ setup --
    def _validate(self):
        """Return a human-readable reason the config is unusable, or None."""
        if not self._endpoint:
            return None  # UNBOUND is a valid state, not a config error
        parsed = urllib.parse.urlparse(self._endpoint)
        if parsed.scheme not in ("http", "https"):
            return f"{ENDPOINT_ENV} must be http or https"
        if not parsed.hostname:
            return f"{ENDPOINT_ENV} has no host"
        if not self._allow_remote and not _is_loopback(parsed.hostname):
            return (f"{ENDPOINT_ENV} host {parsed.hostname!r} is not loopback; "
                    f"set {REMOTE_ENV}=1 to permit a remote engine")
        if not self._model:
            return f"{MODEL_ENV} is required when {ENDPOINT_ENV} is set"
        if not self._path.startswith("/"):
            return f"{PATH_ENV} must start with '/'"
        return None

    @property
    def bound(self) -> bool:
        return bool(self._endpoint) and self._config_error is None

    @property
    def is_fabric(self) -> bool:
        return (self._path == FABRIC_PATH
                or self._model.startswith(FABRIC_MODEL_PREFIX))

    # ------------------------------------------------------------- reporting --
    def describe(self) -> dict:
        """State for /health. Contains no credentials and no prompt content."""
        if not self._endpoint:
            status = "UNBOUND"
        elif self._config_error:
            status = "CONFIG_ERROR"
        else:
            status = "BOUND"
        out = {
            "status": status,
            "driver": "backend_driver.PUABOAIBackend",
            "origin": "reconstruction",
            "endpoint": self._endpoint or None,
            "upstream_model": self._model or None,
            "timeout_s": self._timeout,
            "remote_allowed": self._allow_remote,
            "last_error": self._last_error,
        }
        if self._config_error:
            out["config_error"] = self._config_error
        return out

    # ------------------------------------------------------------ invocation --
    def invoke(self, request: dict) -> dict:
        """Send the request to the bound engine and return its completion."""
        if not self._endpoint:
            raise BackendNotBound(
                f"No authoritative engine invocation is bound; set {ENDPOINT_ENV} "
                f"and {MODEL_ENV} to bind one"
            )
        if self._config_error:
            raise BackendNotBound(self._config_error)

        public_model = request.get("model")
        payload = {"model": self._model, "messages": request.get("messages") or []}
        for field in ("temperature", "top_p", "max_tokens"):
            if request.get(field) is not None:
                payload[field] = request[field]
        if request.get("stream"):
            raise BackendError("streaming is not supported by this driver")

        if self.is_fabric:
            return self._invoke_fabric(request, public_model)

        url = self._endpoint.rstrip("/") + self._path
        body = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json",
                   "Accept": "application/json"}
        if self._key:
            headers["Authorization"] = "Bearer " + self._key

        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:200]
            except Exception:
                pass
            self._last_error = f"engine returned HTTP {exc.code}"
            raise BackendError(f"engine returned HTTP {exc.code} {detail}".strip())
        except (urllib.error.URLError, socket.timeout, OSError) as exc:
            self._last_error = f"engine unreachable: {type(exc).__name__}"
            raise BackendError(f"engine unreachable: {exc}")

        try:
            result = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._last_error = "engine returned non-JSON"
            raise BackendError("engine returned a non-JSON body")

        return self._translate(result, public_model)

    def _invoke_fabric(self, request: dict, public_model):
        """Run a deterministic engine on the virtual fabric.

        The fabric does not generate prose. To keep the adapter's contract we
        return the engine's own JSON output as the assistant content, and mark
        the response inference_performed=false so no reader can mistake it for
        model output.
        """
        engine = self._fabric_engine
        text = self._last_user_text(request)
        inner = {"text": text, "source": text,
                 "records": request.get("messages") or []}
        spec = _derive_spec(text)
        if spec:
            inner["spec"] = spec
        # A pipeline request routes to /pipeline on the 3VO layer. The steps
        # come from the request when present, else from configuration, so a
        # caller can name a process without the adapter knowing about it.
        steps = request.get("pipeline") or self._pipeline
        if steps:
            payload = {"steps": steps, "payload": inner}
            path = PIPELINE_PATH
        else:
            payload = {"engine": engine, "payload": inner}
            path = FABRIC_PATH
        url = self._endpoint.rstrip("/") + path
        body = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self._key:
            headers["Authorization"] = "Bearer " + self._key
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:200]
            except Exception:
                pass
            self._last_error = f"fabric returned HTTP {exc.code}"
            raise BackendError(f"fabric returned HTTP {exc.code} {detail}".strip())
        except (urllib.error.URLError, socket.timeout, OSError) as exc:
            self._last_error = f"fabric unreachable: {type(exc).__name__}"
            raise BackendError(f"fabric unreachable: {exc}")

        try:
            result = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._last_error = "fabric returned non-JSON"
            raise BackendError("fabric returned a non-JSON body")

        if not isinstance(result.get("inference_performed"), bool):
            raise BackendError("fabric response carried no inference flag")
        inference = result["inference_performed"]
        output = result.get("output")
        if output is None:
            raise BackendError("fabric returned no engine output")
        if inference and not (result.get("provenance") or {}).get("layer"):
            # An inference claim from a bare engine is not something this
            # driver can attribute, so it refuses rather than passes it on.
            raise BackendError(
                "fabric claimed inference without layer provenance")

        content = json.dumps(output, sort_keys=True)
        if not content.strip():
            raise BackendError("fabric returned empty engine output")

        return {
            "id": "chatcmpl-fabric",
            "object": "chat.completion",
            "created": None,
            "model": public_model,
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }],
            "inference_performed": inference,
            "n3xus_provenance": {
                "driver": "backend_driver",
                "engine_endpoint": self._endpoint,
                "engine": result.get("engine"),
                "fabric_engine": engine,
                "engines_used": result.get("engines_used"),
                "layer": (result.get("provenance") or {}).get("layer"),
                "executor": (result.get("provenance") or {}).get("executor"),
                "upstream_model": self._model,
                "public_model": public_model,
                "inference_performed": False,
            },
        }

    @staticmethod
    def _last_user_text(request: dict) -> str:
        for m in reversed(request.get("messages") or []):
            if isinstance(m, dict) and m.get("role") == "user":
                c = m.get("content")
                if isinstance(c, str):
                    return c
                if isinstance(c, list):
                    return "".join(p.get("text", "") for p in c
                                   if isinstance(p, dict))
        return ""

    def _translate(self, result: dict, public_model) -> dict:
        """Re-shape the engine reply into the adapter's contract.

        The adapter requires result["model"] == its configured public id and an
        assistant message with non-empty text. Anything short of that is an
        error, not an opportunity to fill the gap ourselves.
        """
        if not isinstance(result, dict):
            raise BackendError("engine returned a non-object response")

        choices = result.get("choices")
        if not isinstance(choices, list) or not choices:
            raise BackendError("engine response contained no choices")

        first = choices[0] if isinstance(choices[0], dict) else {}
        message = first.get("message")
        if not isinstance(message, dict):
            raise BackendError("engine response contained no message object")
        content = message.get("content")
        if isinstance(content, list):
            text_parts = [p.get("text", "") for p in content if isinstance(p, dict)]
            content = "".join(text_parts)
        if not isinstance(content, str) or not content.strip():
            raise BackendError("engine returned empty assistant content")

        upstream = result.get("model") or self._model
        return {
            "id": result.get("id") or "chatcmpl-n3xus",
            "object": "chat.completion",
            "created": result.get("created"),
            "model": public_model,
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": first.get("finish_reason") or "stop",
            }],
            # Provenance: which engine actually produced this text. The adapter
            # rewrites the model id, so without this a reader could not tell a
            # local engine from a remote one.
            "n3xus_provenance": {
                "driver": "backend_driver",
                "engine_endpoint": self._endpoint,
                "upstream_model": upstream,
                "public_model": public_model,
            },
        }
