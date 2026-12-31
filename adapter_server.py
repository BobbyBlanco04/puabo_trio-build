"""OpenHands-compatible, fail-closed API surface for the N3XUS backend.

This server is an adapter shell, not an inference engine. It returns a real
OpenAI-style completion only when backend_driver.PUABOAIBackend.invoke()
returns a validated response from the sealed engine.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from backend_driver import PUABOAIBackend, BackendNotBound

MAX_BODY_BYTES = int(os.environ.get("N3XUS_OPENHANDS_MAX_BODY_BYTES", "1048576"))
HANDSHAKE = "55-45-17"
MODEL_ENV = "N3XUS_OPENHANDS_MODEL_ID"
TOKEN_ENV = "N3XUS_OPENHANDS_API_TOKEN"


class ContractError(ValueError):
    pass


def configured_model_id() -> str:
    value = os.environ.get(MODEL_ENV, "").strip()
    if not value:
        raise ContractError(f"{MODEL_ENV} is not configured")
    if len(value) > 200 or any(ch.isspace() for ch in value):
        raise ContractError("Configured model identifier is invalid")
    return value


def validate_chat_request(payload: Any, expected_model: str) -> dict:
    if not isinstance(payload, dict):
        raise ContractError("Request body must be a JSON object")
    model = payload.get("model")
    if model != expected_model:
        raise ContractError("Requested model does not match configured N3GUS:SΛM model")
    messages = payload.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ContractError("messages must be a non-empty array")
    normalized = []
    for i, item in enumerate(messages):
        if not isinstance(item, dict):
            raise ContractError(f"messages[{i}] must be an object")
        role = item.get("role")
        if role not in ("system", "developer", "user", "assistant", "tool"):
            raise ContractError(f"messages[{i}].role is invalid")
        content = item.get("content")
        if not isinstance(content, (str, list)):
            raise ContractError(f"messages[{i}].content must be text or content parts")
        normalized.append({"role": role, "content": content})
    return {
        "model": expected_model,
        "messages": normalized,
        "temperature": payload.get("temperature"),
        "top_p": payload.get("top_p"),
        "max_tokens": payload.get("max_tokens"),
        "stream": bool(payload.get("stream", False)),
    }


def validate_backend_response(result: Any, expected_model: str) -> dict:
    """Require actual driver output; never synthesize assistant content."""
    if not isinstance(result, dict):
        raise ContractError("Backend returned a non-object response")
    choices = result.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ContractError("Backend response has no choices")
    first = choices[0]
    if not isinstance(first, dict):
        raise ContractError("Backend choice is invalid")
    message = first.get("message")
    if not isinstance(message, dict) or message.get("role") != "assistant":
        raise ContractError("Backend response lacks an assistant message")
    if not isinstance(message.get("content"), (str, list)):
        raise ContractError("Backend assistant content is invalid")
    model = result.get("model")
    if model != expected_model:
        raise ContractError("Backend response model identity mismatch")
    return result


class Handler(BaseHTTPRequestHandler):
    backend = PUABOAIBackend()

    def log_message(self, fmt, *args):
        # Do not log request bodies, headers, credentials, or prompt content.
        print("OPENHANDS_ADAPTER", self.address_string(), fmt % args)

    def _send(self, status: int, payload: dict):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _authorized(self) -> bool:
        if self.headers.get("X-N3XUS-Handshake") != HANDSHAKE:
            self._send(451, {"error": {"type": "n3xus_policy_violation",
                                       "message": "Missing or invalid N3XUS handshake"}})
            return False
        expected = os.environ.get(TOKEN_ENV)
        if expected:
            supplied = self.headers.get("Authorization", "")
            if supplied != "Bearer " + expected:
                self._send(401, {"error": {"type": "authentication_error",
                                           "message": "Adapter authentication failed"}})
                return False
        return True

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok", "adapter": "n3xus-openhands",
                             "backend": self.backend.describe().get("status", "unknown")})
            return
        if not self._authorized():
            return
        if self.path == "/v1/models":
            try:
                model = configured_model_id()
            except ContractError as exc:
                self._send(503, {"error": {"type": "configuration_error", "message": str(exc)}})
                return
            self._send(200, {"object": "list", "data": [{"id": model, "object": "model",
                                                         "owned_by": "PUABOAI_API_HF"}]})
            return
        self._send(404, {"error": {"type": "not_found", "message": "Route not found"}})

    def do_POST(self):
        if not self._authorized():
            return
        if self.path != "/v1/chat/completions":
            self._send(404, {"error": {"type": "not_found", "message": "Route not found"}})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BODY_BYTES:
                raise ContractError("Request body size is invalid")
            payload = json.loads(self.rfile.read(length))
            model = configured_model_id()
            request = validate_chat_request(payload, model)
            if request["stream"]:
                self._send(501, {"error": {"type": "unsupported_feature",
                                           "message": "Streaming is not enabled until the backend driver explicitly supports it"}})
                return
            result = self.backend.invoke(request)
            result = validate_backend_response(result, model)
            self._send(200, result)
        except BackendNotBound as exc:
            self._send(503, {"error": {"type": "backend_not_bound", "message": str(exc)}})
        except (ContractError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            self._send(400, {"error": {"type": "invalid_request", "message": str(exc)}})
        except Exception:
            # Avoid leaking backend internals or secrets.
            self._send(502, {"error": {"type": "backend_error",
                                       "message": "Backend invocation failed; details withheld from response"}})


def main():
    host = os.environ.get("N3XUS_OPENHANDS_BIND_HOST", "127.0.0.1")
    port = int(os.environ.get("N3XUS_OPENHANDS_BIND_PORT", "8766"))
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise SystemExit("Refusing non-loopback bind; configure an approved local-only deployment")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"ADAPTER_LISTENING={host}:{port}")
    print("BACKEND_STATUS=" + str(Handler.backend.describe().get("status")))
    print("ENGINE_MODIFIED=NO")
    print("OPENHANDS_CONFIG_MODIFIED=NO")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
