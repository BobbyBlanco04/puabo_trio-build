#!/usr/bin/env bash
# Additive Layer 19 — binds the autonomous council seals (16 and 18, plus 17 if
# present) to the launched puabo_trio-build. Does not modify any prior layer.
#
#   bash seal_layer_19.sh
#   BASE=/opt/n3x/autonomous_council REPO=$HOME/puabo_trio-build bash seal_layer_19.sh
set -u

BASE="${BASE:-/opt/n3x/autonomous_council}"
REPO="${REPO:-$HOME/puabo_trio-build}"
L16="$BASE/additive_layer_16_hplc_master_bind/hplc_master_bind.json"
L17="$BASE/additive_layer_17_hplc_council_execution/hplc_council_execution_order.json"
L18="$BASE/additive_layer_18_autonomous_internal_seal/autonomous_internal_seal.json"
OUT="$BASE/additive_layer_19_build_alignment"
say() { printf '%s\n' "$*"; }

command -v python3 >/dev/null || { say "python3 not found"; exit 2; }
[ -f "$L16" ] || { say "missing $L16"; exit 2; }
[ -f "$L18" ] || { say "missing $L18"; exit 2; }

l16_sha="$(sha512sum "$L16" | awk '{print $1}')"
l18_sha="$(sha512sum "$L18" | awk '{print $1}')"
if [ -f "$L17" ]; then
  l17_ok=true
  l17_sha="$(sha512sum "$L17" | awk '{print $1}')"
else
  l17_ok=false
  l17_sha=""
  say "  [warn] layer 17 not found at $L17; layer 19 will record chain_complete=false"
fi

commit="unknown"
if [ -d "$REPO/.git" ]; then
  commit="$(git -C "$REPO" rev-parse --short HEAD)"
fi
now_local="$(date -Iseconds)"
now_utc="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

mkdir -p "$OUT"
python3 - "$OUT/hplc_build_alignment.json" "$now_local" "$now_utc" \
  "$L16" "$l16_sha" "$L17" "$l17_sha" "$l17_ok" "$L18" "$l18_sha" "$commit" <<'PY'
import json, sys
(out, loc, utc, l16, s16, l17, s17, l17ok, l18, s18, commit) = sys.argv[1:12]
doc = {
    "schema": "n3x.puabo_hplc.autonomous_council.build_alignment.v19",
    "host": "WIN-JFQE6MO6235",
    "timestamp_local": loc,
    "timestamp_utc": utc,
    "legal_fabric": "PUABO:HPLC",
    "handshake": "55-45-17",
    "mode": "additive_read_only_zero_code",
    "docker_allowed": False,
    "network_calls": False,
    "v_link_touched": False,
    "launched_build": {
        "repo": "BobbyBlanco04/puabo_trio-build",
        "commit": commit,
        "stack_identity": "PUABO:TRIO:3VO",
        "subsystem": "20D TECHNOLOGY",
        "protocol": "N3XUS-MACHINE-WEB-V22.0",
        "handshake_law": "55-45-17",
        "engine": "COD3R_20D",
        "namespace": "n3xus-activation",
        "service": "n3xus-fabric-3vo",
        "ingress_hosts": ["puabo.trio", "puabo.trio.3vo"],
        "tls_manager": "PUABO Merkle-tree engine",
        "tls_secret": "puabo-trio-tls",
        "economic_split": {"creator": 0.8, "protocol": 0.2},
    },
    "bound_priors": {
        "layer_16": {"path": l16, "sha512": s16},
        "layer_17": ({"path": l17, "sha512": s17} if l17ok == "true" else None),
        "layer_18": {"path": l18, "sha512": s18},
    },
    "chain_complete": (l17ok == "true"),
    "entity_authority": "PUABO BLAC LLC (Nevada, NRS Chapter 86 single-member manager-managed)",
    "sole_member_manager": "Robert White",
    "council_seat_lock": "1_of_1_sole_operator_pallet_membership",
    "cer_unit": "QUAD:COIN (NRS 104B.12102 / 104B.12105 / 104B.12107(3))",
    "counsel_review_signoff": None,
    "verified_usd": None,
    "n3x_tick_counter": "9000000000000000",
}
with open(out, "w") as fh:
    fh.write(json.dumps(doc, indent=2) + "\n")
print("wrote", out)
PY

sha512sum "$OUT/hplc_build_alignment.json" > "$OUT/MANIFEST.sha512"
chmod 0444 "$OUT/hplc_build_alignment.json" "$OUT/MANIFEST.sha512"
sha512sum -c "$OUT/MANIFEST.sha512"
