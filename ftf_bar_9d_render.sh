#!/usr/bin/env bash
# FTF-BAR 9D render pipeline. Runs on WIN-JFQE6MO6235.
# Constraints: no Docker, no outbound network, no v:LINK, never modify 0444 seals.
# Fails loudly with exact missing binary/module names; never substitutes a 2D figure.
#
#   bash ftf_bar_9d_render.sh              # preflight + Zarr + manifest
#   bash ftf_bar_9d_render.sh --render     # also run handoff render_command
set -euo pipefail

HANDOFF=${HANDOFF:-/opt/n3x/manufacturing/ftf_bar_additive_layer_08_openhands_9d_video_handoff/OPENHANDS_9D_VIDEO_HANDOFF.json}
OUT=${OUT:-/opt/n3x/manufacturing/tmp_openhands_ftf_bar_9d_render}
MODE=${1:---preflight}
say() { printf '%s\n' "$*"; }

[ -r "$HANDOFF" ] || { say "FAIL: handoff missing/unreadable: $HANDOFF"; exit 2; }
mkdir -p "$OUT"

say "== handoff =="
python3 - "$HANDOFF" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
print("keys:", ", ".join(sorted(d.keys())))
print("required_stack:", json.dumps(d.get("required_stack"), indent=2)[:2000])
print("bound_inputs:", json.dumps(d.get("bound_inputs"), indent=2)[:4000])
PY

say "== bound inputs =="
python3 - "$HANDOFF" <<'PY'
import json, sys, os, hashlib
d = json.load(open(sys.argv[1]))
bad = 0
for x in (d.get("bound_inputs") or []):
    p = x if isinstance(x, str) else (x.get("path") or x.get("file") or "")
    if not p:
        continue
    if not os.path.isfile(p):
        print("MISSING:", p); bad += 1; continue
    print("OK:", p, hashlib.sha256(open(p, "rb").read()).hexdigest())
sys.exit(1 if bad else 0)
PY
rc=$?; [ "$rc" -eq 0 ] || { say "FAIL: bound_inputs missing"; exit 3; }

say "== required stack =="
python3 - "$HANDOFF" <<'PY'
import json, sys, shutil, importlib.util
d = json.load(open(sys.argv[1]))
missing = []
for x in (d.get("required_stack") or []):
    name = x if isinstance(x, str) else (x.get("binary") or x.get("name") or x.get("module") or "")
    if not name:
        continue
    if shutil.which(name) or importlib.util.find_spec(name):
        continue
    missing.append(name)
if missing:
    print("MISSING:", ", ".join(missing)); sys.exit(4)
print("ALL PRESENT")
PY
rc=$?; [ "$rc" -eq 0 ] || { say "FAIL: missing engines (exact names above)"; exit 4; }

say "== zarr v3 =="
python3 - "$HANDOFF" "$OUT" <<'PY'
import json, sys, os
d = json.load(open(sys.argv[1])); out = sys.argv[2]
try:
    import zarr, numpy as np
except Exception as e:
    print("FAIL: missing python module:", type(e).__name__, e); sys.exit(5)
src = None
for k in ("trajectory_source", "trajectory", "frames_source", "source"):
    if isinstance(d.get(k), str):
        src = d[k]; break
if not src:
    print("FAIL: no trajectory_source/trajectory path in handoff"); sys.exit(5)
if not os.path.isfile(src):
    print("FAIL: trajectory source missing:", src); sys.exit(5)
arr = np.load(src) if src.endswith(".npy") else np.loadtxt(src, delimiter=",")
if arr.shape != (3600, 9):
    print("FAIL: trajectory shape", arr.shape, "expected (3600,9)"); sys.exit(6)
path = os.path.join(out, "trajectory_9d.zarr")
try:
    z = zarr.create_array(path, shape=(3600, 9), chunks=(600, 9), dtype="f8", overwrite=True)
except AttributeError:
    z = zarr.open(path, mode="w", shape=(3600, 9), chunks=(600, 9), dtype="f8")
z[:] = arr
z.attrs["columns"] = ["x_m", "y_m", "z_m", "qw", "qx", "qy", "qz", "t_sec", "load_N"]
z.attrs["fps"] = 60
print("wrote", path)
PY

if [ "$MODE" = "--render" ]; then
  say "== render =="
  python3 - "$HANDOFF" "$OUT" <<'PY'
import json, sys, subprocess, os
d = json.load(open(sys.argv[1])); out = sys.argv[2]
cmd = d.get("render_command")
if not cmd:
    print("FAIL: no render_command in handoff; refusing to substitute a 2D stick figure"); sys.exit(7)
if isinstance(cmd, str):
    cmd = [cmd]
env = dict(os.environ)
env["ZARR_PATH"] = os.path.join(out, "trajectory_9d.zarr")
env["OUTPUT_PATH"] = os.path.join(out, "ftf_bar_9d_1920x1080_60fps.mp4")
sys.exit(subprocess.run(cmd, env=env).returncode)
PY
fi

say "== manifest =="
( cd "$OUT" && find . -type f ! -name 'MANIFEST.sha512' -print0 | sort -z | xargs -0 sha256sum > MANIFEST.sha512 )
find "$OUT" -type f -exec chmod 0444 {} +
say "manifest: $OUT/MANIFEST.sha512"
say "done"
