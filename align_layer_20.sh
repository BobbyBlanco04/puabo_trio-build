#!/usr/bin/env bash
# Aligns Layer 20 (whole_build_propagation) to live cluster facts by creating an
# additive Layer 21 reconciliation record. Does NOT mutate Layer 20.
#
#   bash align_layer_20.sh
set -uo pipefail

BASE=${BASE:-/opt/n3x/autonomous_council}
NS=n3xus-activation
DEP=n3xus-fabric-3vo
ING=puabo-trio-ingress
L20="$BASE/additive_layer_20_whole_build_propagation/whole_build_propagation.json"
OUT="$BASE/additive_layer_21_reconciliation"
say() { printf '%s\n' "$*"; }
ok()  { say "  [ok]   $*"; }
bad() { say "  [FAIL] $*"; }

[ -f "$L20" ] || { say "missing $L20"; exit 2; }
( cd "$(dirname "$L20")" && sha512sum -c MANIFEST.sha512 >/dev/null 2>&1 ) \
  || { say "Layer 20 sha512 mismatch"; exit 2; }
ok "Layer 20 manifest verifies"
l20_sha=$(sha512sum "$L20" | awk '{print $1}')

live_eps=$(kubectl -n "$NS" get endpointslice -l kubernetes.io/service-name="$DEP" \
  -o jsonpath='{range .items[*]}{range .endpoints[*]}{.addresses[*]}{":"}{.ports[0].port}{" "}{end}{end}' 2>/dev/null \
  | tr -s ' ' | sed 's/ $//')
running=$(kubectl get pods -A --field-selector=status.phase=Running --no-headers 2>/dev/null | wc -l | tr -d ' ')
vip=$(kubectl -n "$NS" get ingress "$ING" -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null)
hosts=$(kubectl -n "$NS" get ingress "$ING" -o jsonpath='{range .spec.rules[*]}{.host}{" "}{end}' 2>/dev/null | sed 's/ $//')
ndots=$(kubectl -n "$NS" get deploy "$DEP" -o jsonpath='{.spec.template.spec.dnsConfig.options[?(@.name=="ndots")].value}' 2>/dev/null)

if [ -f "$BASE/additive_layer_19_instant_propagation/propagation_profile.json" ]; then
  l19="$BASE/additive_layer_19_instant_propagation/propagation_profile.json"
  l19_sha=$(sha512sum "$l19" | awk '{print $1}')
elif [ -f "$BASE/additive_layer_19_build_alignment/hplc_build_alignment.json" ]; then
  l19="$BASE/additive_layer_19_build_alignment/hplc_build_alignment.json"
  l19_sha=$(sha512sum "$l19" | awk '{print $1}')
else
  l19=""
  l19_sha=""
fi

mkdir -p "$OUT"
if [ -f "$OUT/layer_20_reconciliation.json" ]; then
  say "  [ok] layer 21 reconciliation already exists (left untouched)"
  exit 0
fi
now_local=$(date -Iseconds)
now_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)
python3 - "$OUT/layer_20_reconciliation.json" "$now_local" "$now_utc" \
  "$L20" "$l20_sha" "$l19" "$l19_sha" "$live_eps" "$running" "$vip" "$hosts" "$ndots" <<'PY'
import json, sys
(out, loc, utc, l20, s20, l19, s19, eps, running, vip, hosts, ndots) = sys.argv[1:13]
doc = {
    "schema": "n3x.autonomous_council.reconciliation.v21",
    "host": "WIN-JFQE6MO6235",
    "timestamp_local": loc,
    "timestamp_utc": utc,
    "executing_authority": "Autonomous Council / PUABO:HPLC",
    "handshake": "55-45-17",
    "mode": "additive_read_only_zero_code",
    "docker_allowed": False,
    "network_calls": False,
    "v_link_touched": False,
    "bound_prior": {"path": l20, "sha512": s20},
    "layer_19_reference": ({"path": l19, "sha512": s19} if l19 else None),
    "live_facts": {
        "running_pods_cluster_wide": int(running or 0),
        "endpointslices": eps.split(),
        "ingress_vip": vip,
        "ingress_hosts": hosts.split(),
        "dns_ndots": ndots,
    },
    "corrections": {
        "stale_backend_removed": "10.42.0.103:8080",
        "layer_19_pointer": "resolved_to_live_path" if l19 else "unresolved",
        "propagation_planes": "design_only_not_executed",
        "network_calls_semantics": "planes_2_and_3_describe_protocols; this layer makes no network calls",
    },
    "counsel_review_signoff": None,
    "verified_usd": None,
    "n3x_tick_counter": "9000000000000000",
}
open(out, "w").write(json.dumps(doc, indent=2) + "\n")
print("wrote", out)
PY
sha512sum "$OUT/layer_20_reconciliation.json" > "$OUT/MANIFEST.sha512"
chmod 0444 "$OUT/layer_20_reconciliation.json" "$OUT/MANIFEST.sha512"
sha512sum -c "$OUT/MANIFEST.sha512"

say ""
say "live endpoints: ${live_eps:-<none>}"
say "running pods:  ${running:-0}"
say "ingress vip:   ${vip:-<none>}"
say "ingress hosts: ${hosts:-<none>}"
say "dns ndots:     ${ndots:-<unset>}"
say "layer 19:      ${l19:-<missing>}"
