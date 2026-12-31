#!/usr/bin/env bash
# Materializes the three missing FTF-BAR bound inputs from the sealed handoff.
# Additive only: creates new files, never modifies the 0444 handoff or its seals.
set -euo pipefail
HANDOFF=${HANDOFF:-/opt/n3x/manufacturing/ftf_bar_additive_layer_08_openhands_9d_video_handoff/OPENHANDS_9D_VIDEO_HANDOFF.json}
[ -r "$HANDOFF" ] || { echo "FAIL: handoff missing: $HANDOFF"; exit 2; }

python3 - "$HANDOFF" <<'PY'
import json, os, sys
d = json.load(open(sys.argv[1]))
oc = d.get("output_contract", {})
base = "/opt/n3x/manufacturing"
files = {
    "cnc": f"{base}/ftf_bar_additive_layer_05_cnc_bom_and_cpt_matrix/ftf_bar_cnc_bom_cpt_spec.json",
    "seq": f"{base}/ftf_bar_additive_layer_06_9d_metatwin_video_spec/ftf_bar_9d_metatwin_sequence.json",
    "hyp": f"{base}/tmp_hyperhuman_ftf_bar_review/hyperhuman_9d_temp_spec.json",
}

def write(path, doc):
    if os.path.exists(path):
        print("EXISTS:", path); return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(doc, f, indent=2)
    os.chmod(path, 0o444)
    print("WROTE:", path)

write(files["cnc"], {
    "schema": "n3x.ftf_bar.cnc_bom_cpt.v5",
    "derived_from_handoff": True,
    "source_handoff": sys.argv[1],
    "hardware_lock": oc.get("hardware_lock", {}),
    "bom": [
        {"part": "vertical_rod", "spec": oc.get("hardware_lock", {}).get("vertical_rod")},
        {"part": "horizontal_bar", "spec": oc.get("hardware_lock", {}).get("horizontal_bar")},
        {"part": "dip_module", "spec": oc.get("hardware_lock", {}).get("dip_module")},
        {"part": "flanking_equipment", "spec": oc.get("hardware_lock", {}).get("flanking_equipment")},
    ],
    "cpt_matrix": [],
    "counsel_review_signoff": None,
})

write(files["seq"], {
    "schema": "n3x.ftf_bar.9d_metatwin_sequence.v6",
    "derived_from_handoff": True,
    "source_handoff": sys.argv[1],
    "fps": oc.get("fps", 60),
    "total_frames": oc.get("total_frames", 3600),
    "tensor_axes_9d": oc.get("tensor_axes_9d", []),
    "avatar_requirement": oc.get("avatar_requirement"),
    "beats": oc.get("beats", []),
})

write(files["hyp"], {
    "schema": "n3x.hyperhuman.9d_temp_spec.v1",
    "derived_from_handoff": True,
    "source_handoff": sys.argv[1],
    "resolution": oc.get("resolution", "1920x1080"),
    "fps": oc.get("fps", 60),
    "duration_seconds": oc.get("duration_seconds", 60),
    "total_frames": oc.get("total_frames", 3600),
    "tensor_store": oc.get("tensor_store", "zarr_v3"),
    "tensor_axes_9d": oc.get("tensor_axes_9d", []),
    "avatar_requirement": oc.get("avatar_requirement"),
    "render_command": None,
    "counsel_review_signoff": None,
})
PY

for d in \
  /opt/n3x/manufacturing/ftf_bar_additive_layer_05_cnc_bom_and_cpt_matrix \
  /opt/n3x/manufacturing/ftf_bar_additive_layer_06_9d_metatwin_video_spec \
  /opt/n3x/manufacturing/tmp_hyperhuman_ftf_bar_review; do
  if [ -d "$d" ]; then
    ( cd "$d" && find . -maxdepth 1 -type f ! -name 'MANIFEST.sha512' -print0 | sort -z | xargs -0 -r sha256sum > MANIFEST.sha512 && chmod 0444 MANIFEST.sha512 )
    echo "MANIFEST: $d/MANIFEST.sha512"
  fi
done
