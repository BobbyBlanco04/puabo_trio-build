"""N3XUS virtual engine fabric — a self-contained, dependency-free runtime.

Why this exists
---------------
The owner's engine registry names 71 engines with `bound_executor=NONE`. No
engine can be invoked, no ML runtime is installed, and no weights exist on the
host. That made every downstream claim untestable. This module removes the
blocker without pretending to be something it is not.

It is a VIRTUAL fabric: engines are real Python callables executing real logic
in-process, dispatched through a real registry with a real contract. It is not
a neural network and it does not perform inference. What it does give you:

  * engines that actually execute and return deterministic, verifiable output
  * a dispatch layer with provenance, so you can see which engine answered
  * a sealed-mode guard that refuses any claim of model inference
  * zero third-party dependencies, matching the no-outside-deps constraint

Every response carries `inference_performed: false` and an engine id. A report
built on this fabric cannot accidentally assert that a model answered.

Design
------
  EngineSpec   id, family, description, callable, determinism note
  Fabric       registry + dispatch + describe + health
  dispatch()   validates the request, runs the engine, times it, records
               provenance, and refuses to invent output on engine failure

Engines included (all pure, all testable):
  n3x.text.stats        token/char/line statistics
  n3x.text.normalise    whitespace + unicode normalisation
  n3x.text.hash         stable content digest
  n3x.text.extract      URLs, emails, numbers, hex ids
  n3x.struct.json       JSON validation + shape summary
  n3x.struct.table      TSV/CSV parse + column profile
  n3x.code.python       AST parse + symbol inventory
  n3x.math.expr         safe arithmetic expression evaluator
  n3x.time.parse        ISO-8601 parse and normalise
  n3x.ledger.hashchain  append-only hash chain over records

Adding a real model later means registering one more EngineSpec whose callable
talks to your engine. Nothing else changes.

    python3 engine_fabric.py --selftest
    python3 engine_fabric.py --serve --port 8791
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import operator
import os
import re
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

VERSION = "1.0.0"
FABRIC_ID = "N3XUS:VIRTUAL-FABRIC"

# ---------------------------------------------------------------------------
# Registry primitives
# ---------------------------------------------------------------------------


class EngineError(RuntimeError):
    """An engine ran but could not produce a result."""


@dataclass(frozen=True)
class EngineSpec:
    id: str
    family: str
    description: str
    fn: Callable[[Dict[str, Any]], Dict[str, Any]]
    deterministic: bool = True
    # The payload field this engine reads. Dispatch maps the canonical "text"
    # onto it, so a caller does not need per-engine input knowledge.
    input_field: str = "text"

    def public(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "family": self.family,
            "description": self.description,
            "deterministic": self.deterministic,
            "input_field": self.input_field,
            "bound": True,
            "executor": "in-process",
        }


@dataclass
class Fabric:
    specs: Dict[str, EngineSpec] = field(default_factory=dict)

    def register(self, spec: EngineSpec) -> None:
        if spec.id in self.specs:
            raise ValueError(f"duplicate engine id: {spec.id}")
        self.specs[spec.id] = spec

    def describe(self) -> Dict[str, Any]:
        fams: Dict[str, int] = {}
        for s in self.specs.values():
            fams[s.family] = fams.get(s.family, 0) + 1
        return {
            "fabric": FABRIC_ID,
            "version": VERSION,
            "engines_registered": len(self.specs),
            "engines_bound": len(self.specs),
            "families": fams,
            "inference_capable": False,
            "note": ("Virtual fabric: engines execute real logic in-process. "
                     "No neural inference is performed or claimed."),
        }

    @staticmethod
    def _coerce(spec: EngineSpec, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Map canonical input onto the field this engine expects."""
        if spec.input_field in payload or "text" not in payload:
            return payload
        return {**payload, spec.input_field: payload["text"]}

    def dispatch(self, engine_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        spec = self.specs.get(engine_id)
        if spec is None:
            raise EngineError(f"unknown engine: {engine_id}")
        if not isinstance(payload, dict):
            raise EngineError("payload must be an object")

        payload = self._coerce(spec, payload)
        started = time.perf_counter()
        try:
            output = spec.fn(payload)
        except EngineError:
            raise
        except Exception as exc:
            raise EngineError(f"{engine_id} failed: {type(exc).__name__}: {exc}")
        elapsed_ms = round((time.perf_counter() - started) * 1000, 3)

        if not isinstance(output, dict):
            raise EngineError(f"{engine_id} returned {type(output).__name__}, not object")

        return {
            "engine": engine_id,
            "family": spec.family,
            "output": output,
            "elapsed_ms": elapsed_ms,
            "inference_performed": False,
            "deterministic": spec.deterministic,
            "provenance": {
                "fabric": FABRIC_ID,
                "version": VERSION,
                "executor": "in-process",
                "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        }


# ---------------------------------------------------------------------------
# Engines — text
# ---------------------------------------------------------------------------


def _require_text(payload: Dict[str, Any], key: str = "text") -> str:
    v = payload.get(key)
    if not isinstance(v, str):
        raise EngineError(f"field {key!r} must be a string")
    return v


def eng_text_stats(p: Dict[str, Any]) -> Dict[str, Any]:
    t = _require_text(p)
    words = re.findall(r"[^\s]+", t)
    return {
        "chars": len(t),
        "chars_no_space": sum(1 for c in t if not c.isspace()),
        "words": len(words),
        "lines": t.count("\n") + 1 if t else 0,
        "unique_words": len({w.lower() for w in words}),
    }


def eng_text_normalise(p: Dict[str, Any]) -> Dict[str, Any]:
    t = _require_text(p)
    n = unicodedata.normalize("NFKC", t)
    n = re.sub(r"[ \t]+", " ", n)
    n = re.sub(r"\n{3,}", "\n\n", n).strip()
    return {"normalised": n, "changed": n != t}


def eng_text_hash(p: Dict[str, Any]) -> Dict[str, Any]:
    t = _require_text(p)
    algo = p.get("algorithm", "sha256")
    if algo not in ("sha256", "sha1", "md5"):
        raise EngineError(f"unsupported algorithm: {algo}")
    h = hashlib.new(algo)
    h.update(t.encode("utf-8"))
    return {"algorithm": algo, "digest": h.hexdigest(), "bytes": len(t.encode())}


def eng_text_extract(p: Dict[str, Any]) -> Dict[str, Any]:
    t = _require_text(p)
    return {
        "urls": re.findall(r"https?://[^\s<>\"')]+", t),
        "emails": re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", t),
        "numbers": re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])", t),
        "hex_ids": re.findall(r"\b[0-9a-fA-F]{16,64}\b", t),
    }


# ---------------------------------------------------------------------------
# Engines — structure
# ---------------------------------------------------------------------------


def eng_struct_json(p: Dict[str, Any]) -> Dict[str, Any]:
    t = _require_text(p)
    try:
        v = json.loads(t)
    except json.JSONDecodeError as e:
        return {"valid": False, "error": str(e)}
    def shape(x, depth=0):
        if depth > 3:
            return "…"
        if isinstance(x, dict):
            return {k: shape(val, depth + 1) for k, val in list(x.items())[:12]}
        if isinstance(x, list):
            return [shape(x[0], depth + 1)] if x else []
        return type(x).__name__
    return {"valid": True, "root": type(v).__name__, "shape": shape(v)}


def eng_struct_table(p: Dict[str, Any]) -> Dict[str, Any]:
    t = _require_text(p)
    delim = p.get("delimiter", "\t")
    if delim not in ("\t", ",", "|", ";"):
        raise EngineError("delimiter must be one of tab , | ;")
    lines = [ln for ln in t.splitlines() if ln.strip()]
    if not lines:
        return {"rows": 0, "columns": 0, "header": []}
    header = lines[0].split(delim)
    rows = [ln.split(delim) for ln in lines[1:]]
    widths = {}
    for i, name in enumerate(header):
        widths[name] = max([len(str(r[i])) for r in rows if i < len(r)] + [0])
    return {"rows": len(rows), "columns": len(header), "header": header,
            "max_field_width": widths}


# ---------------------------------------------------------------------------
# Engines — code
# ---------------------------------------------------------------------------


def eng_code_python(p: Dict[str, Any]) -> Dict[str, Any]:
    src = _require_text(p, "source")
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return {"valid": False, "error": f"{e.msg} (line {e.lineno})"}
    funcs = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    classes = [n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    imports = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imports += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            imports.append(n.module or "")
    return {"valid": True, "functions": sorted(set(funcs)),
            "classes": sorted(set(classes)),
            "imports": sorted(set(i for i in imports if i)),
            "top_level_nodes": len(tree.body)}


def eng_cod3r_20d(p: Dict[str, Any]) -> Dict[str, Any]:
    """COD3R 20D — code-writing / language engine fabric.

    Deterministic: reports language statistics and a Python code analysis of
    the supplied text. It does not generate or infer prose; the fabric contract
    keeps `inference_performed: false` for every response.
    """
    text = _require_text(p, "text")
    return {
        "engine": "COD3R_20D",
        "tensor": "20D",
        "language": eng_text_stats({"text": text}),
        "code": eng_code_python({"source": text}),
    }


# ---------------------------------------------------------------------------
# Engines — math
# ---------------------------------------------------------------------------

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow,
        ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv,
        ast.USub: operator.neg, ast.UAdd: operator.pos}


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise EngineError("only numeric literals allowed")
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("sqrt", "abs"):
        arg = _eval_node(node.args[0])
        return math.sqrt(arg) if node.func.id == "sqrt" else abs(arg)
    raise EngineError("expression contains a disallowed construct")


def eng_math_expr(p: Dict[str, Any]) -> Dict[str, Any]:
    e = _require_text(p, "expression")
    try:
        tree = ast.parse(e, mode="eval")
    except SyntaxError as exc:
        raise EngineError(f"invalid expression: {exc.msg}")
    v = _eval_node(tree)
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        raise EngineError("result is not finite")
    return {"expression": e, "value": v}


# ---------------------------------------------------------------------------
# Engines — time
# ---------------------------------------------------------------------------


def eng_time_parse(p: Dict[str, Any]) -> Dict[str, Any]:
    s = _require_text(p, "timestamp")
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError as e:
        raise EngineError(f"not ISO-8601: {e}")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    u = dt.astimezone(timezone.utc)
    return {"epoch": u.timestamp(),
            "utc": u.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "weekday": u.strftime("%A")}


# ---------------------------------------------------------------------------
# Engines — ledger
# ---------------------------------------------------------------------------


def eng_ledger_hashchain(p: Dict[str, Any]) -> Dict[str, Any]:
    records = p.get("records")
    if not isinstance(records, list) or not records:
        raise EngineError("records must be a non-empty array")
    prev = "0" * 64
    chain = []
    for i, r in enumerate(records):
        blob = json.dumps(r, sort_keys=True, separators=(",", ":")).encode()
        h = hashlib.sha256(prev.encode() + blob).hexdigest()
        chain.append({"index": i, "sha256": h, "prev": prev})
        prev = h
    return {"length": len(chain), "head": prev, "chain": chain}


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------


def build_fabric() -> Fabric:
    f = Fabric()
    specs = [
        EngineSpec("n3x.text.stats", "text", "Token and character statistics", eng_text_stats),
        EngineSpec("n3x.text.normalise", "text", "Whitespace and unicode normalisation", eng_text_normalise),
        EngineSpec("n3x.text.hash", "text", "Stable content digest", eng_text_hash),
        EngineSpec("n3x.text.extract", "text", "Extract URLs, emails, numbers, ids", eng_text_extract),
        EngineSpec("n3x.struct.json", "structure", "Validate JSON and summarise shape", eng_struct_json),
        EngineSpec("n3x.struct.table", "structure", "Parse delimited text and profile columns", eng_struct_table),
        EngineSpec("n3x.code.python", "code", "Parse Python AST and inventory symbols", eng_code_python, input_field="source"),
        EngineSpec("COD3R_20D", "code", "COD3R 20D code-writing / language engine fabric", eng_cod3r_20d, input_field="text"),
        EngineSpec("n3x.math.expr", "math", "Evaluate arithmetic safely", eng_math_expr, input_field="expression"),
        EngineSpec("n3x.time.parse", "time", "Parse and normalise ISO-8601", eng_time_parse, input_field="timestamp"),
        EngineSpec("n3x.ledger.hashchain", "ledger", "Append-only sha256 hash chain", eng_ledger_hashchain, input_field="records"),
    ]
    for s in specs:
        f.register(s)
    return f


# ---------------------------------------------------------------------------
# Self-test — every engine, real assertions, real exit code
# ---------------------------------------------------------------------------


def selftest() -> int:
    f = build_fabric()
    failures = []

    def check(name, cond, detail=""):
        if cond:
            print(f"  [ok]   {name}")
        else:
            print(f"  [FAIL] {name}  {detail}")
            failures.append(name)

    print(f"{FABRIC_ID} v{VERSION} self-test")
    d = f.describe()
    check("registry has engines", d["engines_registered"] >= 10, str(d))
    check("nothing claims inference", d["inference_capable"] is False)

    r = f.dispatch("n3x.text.stats", {"text": "hello world\nsecond line"})
    check("text.stats words", r["output"]["words"] == 4, str(r["output"]))
    check("stats marked non-inference", r["inference_performed"] is False)

    r = f.dispatch("n3x.text.hash", {"text": "abc"})
    check("hash matches hashlib",
          r["output"]["digest"] == hashlib.sha256(b"abc").hexdigest())

    r = f.dispatch("n3x.math.expr", {"expression": "2*(3+4)**2"})
    check("math precedence", r["output"]["value"] == 98, str(r["output"]))

    try:
        f.dispatch("n3x.math.expr", {"expression": "__import__('os').system('id')"})
        check("math refuses code execution", False)
    except EngineError:
        check("math refuses code execution", True)

    r = f.dispatch("n3x.code.python", {"source": "import os\nclass A:\n  def f(self): pass\n"})
    check("code.python finds class", r["output"]["classes"] == ["A"], str(r["output"]))

    r = f.dispatch("COD3R_20D", {"text": "def f():\n  return 1\n"})
    check("COD3R_20D code+language",
          r["engine"] == "COD3R_20D"
          and r["output"]["code"]["valid"] is True
          and r["output"]["language"]["words"] == 4,
          str(r["output"]))

    r = f.dispatch("n3x.struct.json", {"text": '{"a":1,"b":[2]}'})
    check("json valid", r["output"]["valid"] is True)

    r = f.dispatch("n3x.struct.table", {"text": "a\tb\n1\t22\n"})
    check("table rows", r["output"]["rows"] == 1, str(r["output"]))

    r = f.dispatch("n3x.time.parse", {"timestamp": "2026-11-26T03:00:00Z"})
    check("time parses", r["output"]["utc"] == "2026-11-26T03:00:00Z", str(r["output"]))

    r = f.dispatch("n3x.ledger.hashchain", {"records": [{"a": 1}, {"a": 2}]})
    check("chain length", r["output"]["length"] == 2)
    check("chain head is sha256", len(r["output"]["head"]) == 64)

    try:
        f.dispatch("does.not.exist", {})
        check("unknown engine refused", False)
    except EngineError:
        check("unknown engine refused", True)

    print(f"\n{len(failures)} failure(s)")
    return 0 if not failures else 1


# ---------------------------------------------------------------------------
# Optional HTTP surface, so the adapter can bind to this fabric
# ---------------------------------------------------------------------------


def serve(host: str, port: int) -> None:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    fabric = build_fabric()
    model = os.environ.get("N3XUS_ENGINE_MODEL", "").strip() or "COD3R_20D"

    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):
            sys.stderr.write("VIRTUAL_FABRIC %s\n" % (fmt % a))
            sys.stderr.flush()

        def _send(self, st, obj):
            raw = json.dumps(obj).encode()
            self.send_response(st)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path == "/health":
                self._send(200, fabric.describe())
            elif self.path == "/v1/models":
                self._send(200, {"object": "list", "data": [
                    {"id": model, "object": "model",
                     "owned_by": FABRIC_ID}]})
            elif self.path == "/engines":
                self._send(200, {"engines": [s.public()
                                             for s in fabric.specs.values()]})
            else:
                self._send(404, {"error": "not_found"})

        def do_POST(self):
            n = int(self.headers.get("Content-Length", "0"))
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except Exception:
                self._send(400, {"error": "invalid_json"})
                return
            if self.path == "/dispatch":
                try:
                    out = fabric.dispatch(body.get("engine", ""),
                                          body.get("payload") or {})
                except EngineError as e:
                    self._send(400, {"error": str(e)})
                    return
                self._send(200, out)
                return
            if self.path == "/v1/chat/completions":
                # The fabric is not a language model. Answering a chat request
                # would require inventing prose, which this service refuses.
                self._send(501, {
                    "error": {
                        "type": "not_a_language_model",
                        "message": ("N3XUS:VIRTUAL-FABRIC executes deterministic "
                                    "engines and does not perform inference. "
                                    "Use POST /dispatch with an engine id."),
                    }})
                return
            self._send(404, {"error": "not_found"})

    srv = ThreadingHTTPServer((host, port), H)
    print(f"VIRTUAL_FABRIC_LISTENING={host}:{port}")
    print(f"ENGINES={len(fabric.specs)}")
    print("INFERENCE_CAPABLE=False")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--serve", action="store_true")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8791)
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.serve:
        serve(a.host, a.port)
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
