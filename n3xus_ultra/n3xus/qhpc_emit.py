"""Emit N3XUS ULTRA as QHPC contracts (qhpc/v1)."""
from __future__ import annotations
import json, os, re
from .modules import build_registry

REPO = "https://github.com/QSCSoftwareEcosystem/QHPC-Ecosystem"
REVISION = "c1cb958d17d1997b1f2781f3425a4b533a7edfce"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "qhpc")


def yscalar(v):
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return str(v)
    return json.dumps(str(v))


def ykey(k):
    k = str(k)
    return k if re.fullmatch(r"[A-Za-z0-9_-]+", k) else json.dumps(k)


def ydump(obj, indent=0):
    pad = "  " * indent
    if isinstance(obj, dict):
        lines = []
        for k, v in obj.items():
            key = ykey(k)
            if isinstance(v, (dict, list)) and v:
                lines.append("%s%s:" % (pad, key)); lines.append(ydump(v, indent + 1))
            elif isinstance(v, list) and not v:
                lines.append("%s%s: []" % (pad, key))
            elif isinstance(v, dict) and not v:
                lines.append("%s%s: {}" % (pad, key))
            else:
                lines.append("%s%s: %s" % (pad, key, yscalar(v)))
        return "\n".join(lines)
    if isinstance(obj, list):
        lines = []
        for it in obj:
            if isinstance(it, (dict, list)) and it:
                lines.append("%s-" % pad); lines.append(ydump(it, indent + 1))
            else:
                lines.append("%s- %s" % (pad, yscalar(it)))
        return "\n".join(lines)
    return pad + yscalar(obj)


def op_id(m): return m.lower().replace(":", "-").replace(".", "-")


def build_docs():
    reg = build_registry(); ops = []; iface = []
    for m in reg["modules"]:
        oid = op_id(m["id"])
        ops.append({"id": oid, "title": m["id"], "inputs": {},
                    "outputs": {"results": {"artifact_type": "qhpc.n3xus-output@1"}},
                    "runtime": {"type": "process", "reference": "n3xus.qhpc_adapter"},
                    "invocation": {"entrypoint": ["python3", "-m", "n3xus.qhpc_adapter", "run", m["id"], "--sample"], "arguments": []},
                    "resources": {"cpu": 1, "memory_mb": 256, "walltime_seconds": 60},
                    "execution_targets": ["local-development", "jetson-orin-nano-super", "gpu-cudaq"]})
        iface.append({"id": oid, "title": m["id"], "description": "capability=" + m["capability"],
                      "behavior": "deterministic", "inputs": {},
                      "outputs": {"results": {"artifact_type": "qhpc.n3xus-output@1", "description": "outputs + 512-bit receipt"}},
                      "parameters": {}})
    capability = {"api_version": "qhpc/v1", "kind": "Capability",
                  "metadata": {"id": "n3xus-ultra", "name": "N3XUS ULTRA 22-Module Fabric", "version": "22.0.0",
                               "project": "puabo-trio-3vo", "owners": ["n3xus"],
                               "integration": {"authority": "ecosystem", "maintainers": ["n3xus"],
                                               "project_reviewed": False, "runtime_status": "declared",
                                               "validation_status": "contract-valid",
                                               "evidence": ["n3xus_ultra/n3xus/selftest.py"]},
                               "repository": {"url": REPO, "revision": REVISION},
                               "visibility": "internal", "maturity": "prototype"},
                  "spec": {"component": {"name": "N3XUS ULTRA", "description": "22-module PUABO:TRIO fabric with 55-45-17 handshake and Merkle seal.", "license": "MIT"},
                           "guidance": {"use_when": ["Expose PUABO:TRIO modules to QHPC workflows."],
                                        "quick_start": ["python3 -m n3xus.selftest"], "example_workflows": [],
                                        "limitations": ["Hardware modules SIMULATED; GPU tier needs CUDA-Q + driver."]},
                           "operations": ops, "documentation": {"qappswiki": "n3xus_ultra/SPEC.md"}}}
    interface = {"api_version": "qhpc/v1", "kind": "OperationInterface",
                 "metadata": {"id": "n3xus-ultra", "name": "N3XUS ULTRA Interface", "version": "22.0.0",
                              "component": "n3xus-ultra", "project": "puabo-trio-3vo", "owners": ["n3xus"],
                              "source": {"url": REPO, "revision": REVISION}, "status": "contract-valid",
                              "evidence": ["n3xus_ultra/n3xus/qhpc_adapter.py"]},
                 "spec": {"operations": iface}}
    runtime = {"api_version": "qhpc/v1", "kind": "ExecutionTarget",
               "metadata": {"id": "n3xus-ultra-targets", "name": "N3XUS ULTRA Execution Targets", "version": "22.0.0",
                            "component": "n3xus-ultra", "project": "puabo-trio-3vo", "owners": ["n3xus"]},
               "spec": {"targets": [
                   {"id": "local-development", "tier": "cpu", "arch": "x86_64", "note": "CPU fallback; real for logic modules."},
                   {"id": "gpu-cudaq", "tier": "gpu", "requires": ["CUDA-Q", "NVIDIA driver"], "detect": "deploy/cuda/detect.py",
                    "note": "GPU tier only when driver present."},
                   {"id": "jetson-orin-nano-super", "tier": "gpu", "arch": "aarch64", "install": "deploy/jetson_orin_nano_super/install.sh",
                    "note": "Target; run on device."}]}}
    return capability, interface, runtime


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    cap, iface, rt = build_docs()
    for name, doc in (("qhpc-capability.yaml", cap), ("interface.yaml", iface), ("runtime.yaml", rt)):
        open(os.path.join(OUT, name), "w").write(ydump(doc) + "\n")
    json.dump({"capability": cap, "interface": iface, "runtime": rt}, open(os.path.join(OUT, "n3xus_ultra_capabilities.json"), "w"), indent=2)
    print("wrote %d operations -> %s" % (len(cap["spec"]["operations"]), OUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
