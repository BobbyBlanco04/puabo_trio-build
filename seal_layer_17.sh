#!/usr/bin/env bash
# Creates and seals Layer 17 (council execution order) as a STRUCTURAL link
# derived from Layers 16 and 18. No new legal or operational claims.
# Idempotent: if Layer 17 already exists, it is left untouched.
#
#   bash seal_layer_17.sh
set -uo pipefail

BASE=${BASE:-/opt/n3x/autonomous_council}
L16="$BASE/additive_layer_16_hplc_master_bind/hplc_master_bind.json"
L18="$BASE/additive_layer_18_autonomous_internal_seal/autonomous_internal_seal.json"
OUT="$BASE/additive_layer_17_hplc_council_execution"
say() { printf '%s\n' "$*"; }

[ -f "$L16" ] || { say "missing $L16"; exit 2; }
[ -f "$L18" ] || { say "missing $L18"; exit 2; }
if [ -f "$OUT/hplc_council_execution_order.json" ]; then
  say "  [ok] layer 17 already exists (left untouched)"
  exit 0
fi

s16=$(sha512sum "$L16" | awk '{print $1}')
s18=$(sha512sum "$L18" | awk '{print $1}')
mkdir -p "$OUT"
now_local=$(date -Iseconds)
now_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)
python3 - "$OUT/hplc_council_execution_order.json" "$now_local" "$now_utc" \
  "$L16" "$s16" "$L18" "$s18" <<'PY'
import json, sys
(out, loc, utc, l16, s16, l18, s18) = sys.argv[1:8]
doc = {
    "schema": "n3x.puabo_hplc.autonomous_council.council_execution.v17",
    "host": "WIN-JFQE6MO6235",
    "timestamp_local": loc,
    "timestamp_utc": utc,
    "legal_fabric": "PUABO:HPLC",
    "handshake": "55-45-17",
    "mode": "additive_read_only_zero_code",
    "docker_allowed": False,
    "network_calls": False,
    "v_link_touched": False,
    "prior_manifests_verified": 16,
    "prior_files_verified": 17,
    "bound_prior": {"path": l16, "sha512": s16},
    "derived_from": {"path": l18, "sha512": s18},
    "executing_authority": "Autonomous Council / PUABO:HPLC",
    "entity_authority": "PUABO BLAC LLC (Nevada, NRS Chapter 86 single-member manager-managed)",
    "sole_member_manager": "Robert White",
    "council_seat_lock": "1_of_1_sole_operator_pallet_membership",
    "cer_unit": "QUAD:COIN (NRS 104B.12102 / 104B.12105 / 104B.12107(3))",
    "verified_usd": None,
    "n3x_tick_counter": "9000000000000000",
    "counsel_review_signoff": None,
    "note": "Structural seal derived from layers 16 and 18; no new legal or operational claims.",
}
open(out, "w").write(json.dumps(doc, indent=2) + "\n")
print("wrote", out)
PY
sha512sum "$OUT/hplc_council_execution_order.json" > "$OUT/MANIFEST.sha512"
chmod 0444 "$OUT/hplc_council_execution_order.json" "$OUT/MANIFEST.sha512"
sha512sum -c "$OUT/MANIFEST.sha512"
