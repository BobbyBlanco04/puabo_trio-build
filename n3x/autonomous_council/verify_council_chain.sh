#!/usr/bin/env bash
# Read-only verification of the autonomous council chain (Layers 16-19):
# files present, SHA-512 manifests verify, JSON parses, handshake is 55-45-17,
# and Layer 19 carries the launched-build binding.
#
#   bash verify_council_chain.sh
set -u

BASE="${BASE:-/opt/n3x/autonomous_council}"
fail=0
say() { printf '%s\n' "$*"; }
ok()  { say "  [ok]   $*"; }
bad() { say "  [FAIL] $*"; fail=$((fail + 1)); }

check_layer() {
  local dir="$1" json="$2"
  local f="$BASE/$dir/$json" m="$BASE/$dir/MANIFEST.sha512"
  say "-- $dir"
  if [ ! -f "$f" ]; then bad "missing $json"; return; fi
  ok "present $json"
  if [ ! -f "$m" ]; then bad "missing MANIFEST.sha512"; return; fi
  ok "present MANIFEST.sha512"
  if ( cd "$BASE/$dir" && sha512sum -c MANIFEST.sha512 >/dev/null 2>&1 ); then
    ok "sha512 verifies"
  else
    bad "sha512 mismatch"
  fi
  if python3 -c "import json;json.load(open('$f'))" 2>/dev/null; then
    ok "json valid"
  else
    bad "json invalid"
  fi
  if grep -q '"handshake": *"55-45-17"' "$f"; then
    ok "handshake 55-45-17"
  else
    bad "handshake mismatch"
  fi
}

check_layer additive_layer_16_hplc_master_bind hplc_master_bind.json
check_layer additive_layer_17_hplc_council_execution hplc_council_execution_order.json
check_layer additive_layer_18_autonomous_internal_seal autonomous_internal_seal.json
check_layer additive_layer_19_build_alignment hplc_build_alignment.json

say "-- build alignment (layer 19)"
L19="$BASE/additive_layer_19_build_alignment/hplc_build_alignment.json"
if [ -f "$L19" ]; then
  check_kv() {
    local key="$1" val="$2"
    if grep -qE "\"$key\": *\"$val\"" "$L19"; then
      ok "$key=$val"
    else
      bad "missing $key=$val"
    fi
  }
  check_kv engine COD3R_20D
  check_kv namespace n3xus-activation
  check_kv service n3xus-fabric-3vo
  check_kv handshake_law 55-45-17
  if grep -q '"chain_complete": true' "$L19"; then
    ok "chain_complete=true (layer 17 present)"
  else
    bad "chain_complete=false (layer 17 missing)"
  fi
else
  bad "layer 19 not sealed; run seal_layer_19.sh"
fi

say ""
if [ "$fail" -eq 0 ]; then
  say "CHAIN OK. 0 failure(s)."
else
  say "CHAIN FAILED. $fail failure(s)."
fi
exit "$fail"
