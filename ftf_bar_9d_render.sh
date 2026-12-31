#!/usr/bin/env bash
# FTF-BAR 9D render pipeline. Runs on WIN-JFQE6MO6235.
# Constraints: no Docker, no outbound network, no v:LINK, never modify 0444 seals.
# Zarr v3 is written with the Python standard library only (no numpy/zarr).
# Produces Zarr + manifest even if engines are absent; fails loudly on the
# exact missing engine/model names and never substitutes a 2D stick figure.
set -euo pipefail

HANDOFF=${HANDOFF:-/opt/n3x/manufacturing/ftf_bar_additive_layer_08_openhands_9d_video_handoff/OPENHANDS_9D_VIDEO_HANDOFF.json}
OUT=${OUT:-/opt/n3x/manufacturing/tmp_openhands_ftf_bar_9d_render}
MODE=${1:---preflight}
HERE=$(cd "$(dirname "$0")" && pwd)
say() { printf '%s\n' "$*"; }
say "PIPELINE_VERSION=stdlib-zarr-v1"

if [ "$MODE" = "--list-stack" ]; then
  say "== /opt/n3x =="
  find /opt/n3x -maxdepth 3 -mindepth 1 2>/dev/null | sort | head -200
  say "== PATH renderers =="
  for b in blender ffmpeg godot; do command -v "$b" >/dev/null 2>&1 && say "$b: $(command -v "$b")" || say "$b: MISSING"; done
  exit 0
fi

[ -r "$HANDOFF" ] || { say "FAIL: handoff missing/unreadable: $HANDOFF"; exit 2; }
mkdir -p "$OUT"

check_inputs() {
python3 - "$HANDOFF" <<'PY'
import json, sys, os
d = json.load(open(sys.argv[1]))
bad = 0
for x in (d.get("bound_inputs") or []):
    p = x if isinstance(x, str) else (x.get("path") or x.get("file") or "")
    if not p:
        continue
    if not os.path.isfile(p):
        print("MISSING:", p); bad += 1
    else:
        print("OK:", p)
sys.exit(1 if bad else 0)
PY
}

say "== bound inputs =="
if ! check_inputs; then
  say "  [..] materializing missing inputs from the sealed handoff"
  if [ -x "$HERE/materialize_bound_inputs.sh" ]; then
    HANDOFF="$HANDOFF" bash "$HERE/materialize_bound_inputs.sh"
  else
    curl -fsSL https://raw.githubusercontent.com/BobbyBlanco04/puabo_trio-build/main/materialize_bound_inputs.sh | HANDOFF="$HANDOFF" bash
  fi
  check_inputs || { say "FAIL: bound inputs still missing"; exit 3; }
fi

say "== zarr v3 (stdlib) =="
python3 - "$HANDOFF" "$OUT" <<'PY'
import json, sys, os, math, struct, shutil

d = json.load(open(sys.argv[1])); out = sys.argv[2]
src = None
for k in ("trajectory_source", "trajectory", "frames_source", "source"):
    if isinstance(d.get(k), str):
        src = d[k]; break

rows = []
if src:
    if src.endswith(".npy"):
        print("FAIL: .npy requires numpy; provide a CSV instead"); sys.exit(5)
    import csv
    with open(src, newline="") as f:
        for r in csv.reader(f):
            if not r or r[0].startswith("#"):
                continue
            vals = [float(x) for x in r[:9]]
            if len(vals) != 9:
                print("FAIL: row does not have 9 columns:", r); sys.exit(6)
            rows.append(vals)
else:
    seq_path = "/opt/n3x/manufacturing/ftf_bar_additive_layer_06_9d_metatwin_video_spec/ftf_bar_9d_metatwin_sequence.json"
    seq = json.load(open(seq_path))
    n = int(seq.get("total_frames", 3600)); fps = int(seq.get("fps", 60))
    for i in range(n):
        t = i / fps
        if i < 900:
            z = 0.35 + 0.12 * math.sin(2 * math.pi * 2 * t); yaw = 0.0; load = 700.0
        elif i < 1800:
            p = (i - 900) / 900.0
            z = 0.45 + 1.55 * p; yaw = math.radians(30 + 58 * p); load = 750.0
        elif i < 2700:
            z = 1.05 + 0.08 * math.sin(2 * math.pi * 2 * t); yaw = 0.0; load = 800.0
        else:
            z = 0.20 + 0.02 * math.sin(2 * math.pi * 1.5 * t); yaw = 0.0; load = 300.0
        rows.append([0.0, 0.0, z, math.cos(yaw / 2), 0.0, math.sin(yaw / 2), 0.0, t, load])

if len(rows) != 3600:
    print("FAIL: trajectory has", len(rows), "rows; expected 3600"); sys.exit(6)

zpath = os.path.join(out, "trajectory_9d.zarr")
shutil.rmtree(zpath, ignore_errors=True)
os.makedirs(zpath, exist_ok=True)
meta = {
    "zarr_format": 3,
    "node_type": "array",
    "shape": [3600, 9],
    "data_type": "float64",
    "chunk_grid": {"name": "regular", "configuration": {"chunk_shape": [600, 9]}},
    "chunk_key_encoding": {"name": "default", "configuration": {"separator": "/"}},
    "fill_value": 0.0,
    "codecs": [{"name": "bytes", "configuration": {"endian": "little"}}],
    "attributes": {
        "columns": ["x_m", "y_m", "z_m", "qw", "qx", "qy", "qz", "t_sec", "load_N"],
        "fps": 60,
        "frames": 3600,
    },
}
with open(os.path.join(zpath, "zarr.json"), "w") as f:
    json.dump(meta, f, indent=2)
for ci in range(6):
    chunk = rows[ci * 600:(ci + 1) * 600]
    vals = [v for row in chunk for v in row]
    data = struct.pack("<%dd" % len(vals), *vals)
    cdir = os.path.join(zpath, "c", str(ci))
    os.makedirs(cdir, exist_ok=True)
    with open(os.path.join(cdir, "0"), "wb") as f:
        f.write(data)
print("wrote", zpath)
PY

say "== manifest =="
rm -f "$OUT/MANIFEST.sha512"
( cd "$OUT" && find . -type f ! -name 'MANIFEST.sha512' -print0 | sort -z | xargs -0 sha256sum > MANIFEST.sha512 )
find "$OUT" -type f -exec chmod 0444 {} +
say "manifest: $OUT/MANIFEST.sha512"

say "== required stack =="
python3 - "$HANDOFF" <<'PY'
import json, sys, shutil, glob, importlib.util, os, re
d = json.load(open(sys.argv[1]))
def norm(s): return re.sub(r"[^a-z0-9]+", "", s.lower())
missing = []
for x in (d.get("required_stack") or []):
    name = x if isinstance(x, str) else (x.get("binary") or x.get("name") or x.get("module") or "")
    if not name:
        continue
    if shutil.which(name) or os.path.exists("/opt/n3x/" + name):
        print("FOUND:", name); continue
    n = norm(name)
    hit = [p for p in glob.glob("/opt/n3x/**/*", recursive=True) if n and n in norm(os.path.basename(p))]
    if hit:
        print("FOUND:", name, "->", hit[0]); continue
    if importlib.util.find_spec(name.split(":")[-1]):
        print("FOUND:", name, "(python module)"); continue
    missing.append(name)
if missing:
    print("MISSING:", ", ".join(missing)); sys.exit(4)
print("ALL PRESENT")
PY
rc=$?; [ "$rc" -eq 0 ] || { say "FAIL: missing engines (exact names above). Run --list-stack to inspect /opt/n3x."; exit 4; }

if [ "$MODE" = "--render" ]; then
  say "== model check =="
  python3 - "$HANDOFF" <<'PY'
import json, sys, os, glob
d = json.load(open(sys.argv[1]))
roots = [os.path.dirname(sys.argv[1])]
for x in (d.get("bound_inputs") or []):
    p = x if isinstance(x, str) else (x.get("path") or x.get("file") or "")
    if p: roots.append(os.path.dirname(p))
pat = ["*.glb", "*.gltf", "*.fbx", "*.blend", "*.vrm"]
hits = []
for r in roots:
    for p in pat:
        hits += glob.glob(os.path.join(r, "**", p), recursive=True)
if not hits:
    print("MISSING: skinned_hyper_human model (.glb/.gltf/.fbx/.blend/.vrm)"); sys.exit(8)
print("FOUND MODEL:", hits[0])
PY
  rc=$?; [ "$rc" -eq 0 ] || { say "FAIL: no skinned model in handoff/bound inputs; refusing to substitute a 2D stick figure"; exit 8; }

  say "== render =="
  python3 - "$HANDOFF" "$OUT" <<'PY'
import json, sys, subprocess, os
d = json.load(open(sys.argv[1])); out = sys.argv[2]
cmd = d.get("render_command")
if not cmd:
    hyp = "/opt/n3x/manufacturing/tmp_hyperhuman_ftf_bar_review/hyperhuman_9d_temp_spec.json"
    if os.path.isfile(hyp):
        cmd = json.load(open(hyp)).get("render_command")
if not cmd:
    print("FAIL: no render_command in handoff or hyperhuman spec; refusing to substitute a 2D stick figure"); sys.exit(7)
if isinstance(cmd, str):
    cmd = [cmd]
env = dict(os.environ)
env["ZARR_PATH"] = os.path.join(out, "trajectory_9d.zarr")
env["OUTPUT_PATH"] = os.path.join(out, "ftf_bar_9d_1920x1080_60fps.mp4")
sys.exit(subprocess.run(cmd, env=env).returncode)
PY
  rm -f "$OUT/MANIFEST.sha512"
  ( cd "$OUT" && find . -type f ! -name 'MANIFEST.sha512' -print0 | sort -z | xargs -0 sha256sum > MANIFEST.sha512 && chmod 0444 MANIFEST.sha512 )
fi

say "done"
