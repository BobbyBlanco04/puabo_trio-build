#!/usr/bin/env bash
# Read-only probe of the local render stack. No writes, no network.
set -uo pipefail
PY=${PY:-/usr/bin/python3}
[ -x "$PY" ] || PY=python3
"$PY" - <<'PY'
import importlib.util, glob, subprocess, urllib.request
spec = importlib.util.find_spec("virtual_print_20d")
print("SPEC", spec)
pkg = list(spec.submodule_search_locations)[0] if spec and spec.submodule_search_locations else None
if not pkg:
    r = subprocess.run(
        ["find", "/usr/lib/python3", "/usr/local/lib", "/opt/n3x", "/home/puabo_trio",
         "-maxdepth", "7", "-type", "d", "-name", "virtual_print_20d"],
        capture_output=True, text=True)
    print(r.stdout)
    lines = r.stdout.strip().splitlines()
    pkg = lines[0] if lines else None
print("PKG", pkg)
if pkg:
    for f in glob.glob(pkg + "/**/*.py", recursive=True):
        for i, line in enumerate(open(f, errors="ignore"), 1):
            low = line.lower()
            if "def " in low and any(k in low for k in ("render", "video", "frame", "mesh", "avatar", "twin", "export")):
                print(f, i, line.strip())
for port in (8081, 8082, 8083, 8088, 8090, 8091, 8095, 8096, 8097, 8098, 8765, 8770, 12001, 12100):
    for path in ("/openapi.json", "/health", "/"):
        url = f"http://127.0.0.1:{port}{path}"
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                body = r.read(300).decode("utf-8", "replace")
                print("==", url, r.status, "==")
                print(body)
        except Exception:
            pass
PY
