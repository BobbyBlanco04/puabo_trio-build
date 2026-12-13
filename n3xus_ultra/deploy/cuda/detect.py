#!/usr/bin/env python3
"""CUDA / GPU capability detection. Reports what is actually present."""
import json, os, shutil, subprocess


def _smi():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {"present": False, "reason": "nvidia-smi not found"}
    try:
        out = subprocess.run([exe, "--query-gpu=name,memory.total", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=10)
        gpus = [l.strip() for l in out.stdout.splitlines() if l.strip()]
        return {"present": bool(gpus), "gpus": gpus}
    except Exception as e:
        return {"present": False, "reason": str(e)}


def detect():
    dev = sorted(f for f in os.listdir("/dev") if f.startswith("nvidia")) if os.path.isdir("/dev") else []
    info = {"nvidia": _smi(), "nvidia_dev": dev,
            "cuda_home": os.environ.get("CUDA_HOME") or ("/usr/local/cuda" if os.path.isdir("/usr/local/cuda") else None),
            "arch": os.uname().machine}
    g = info["nvidia"].get("present", False)
    info["backend"] = "cuda" if g else "cpu_fallback"
    info["gpu_count"] = len(info["nvidia"].get("gpus", [])) if g else 0
    return info


if __name__ == "__main__":
    print(json.dumps(detect(), indent=2))
