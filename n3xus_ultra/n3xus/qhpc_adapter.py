"""QHPC adapter: expose the 22 modules as QHPC operations."""
from __future__ import annotations
import argparse, json, os, shutil, sys
from .core import ChronoLog, VaultIPLD
from .modules import build_registry, run
from .selftest import SAMPLES


def execution_target() -> str:
    if os.path.exists("/dev/dxg") or os.path.exists("/dev/nvidia0") or shutil.which("nvidia-smi"):
        return "gpu-cudaq"
    return "cpu_fallback"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="n3xus.qhpc_adapter")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list"); sub.add_parser("target")
    r = sub.add_parser("run"); r.add_argument("module"); r.add_argument("--inputs"); r.add_argument("--sample", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        print(json.dumps(build_registry(), indent=2)); return 0
    if a.cmd == "target":
        print(json.dumps({"execution_target": execution_target()})); return 0
    if a.module not in SAMPLES:
        print(json.dumps({"error": "unknown module " + a.module})); return 2
    inputs = json.load(open(a.inputs)) if a.inputs else SAMPLES[a.module]
    ctx = {"vault": VaultIPLD(), "chrono": ChronoLog(), "clock": 0}
    out = run(a.module, inputs, ctx)
    print(json.dumps({"module": a.module, "execution_target": execution_target(), "outputs": out}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
