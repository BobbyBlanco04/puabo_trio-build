#!/usr/bin/env bash
# Read-only final closeout: fabric, casino dashboard, 12 accounts, 9D tensor.
# Writes a GREEN/RED report. Does not mint and does not modify sealed files.
set -uo pipefail
NS=n3xus-activation
VIP=172.30.111.31
OUT=$HOME/PUABO_FINAL_CLOSEOUT_$(date +%Y%m%dT%H%M%SZ)
mkdir -p "$OUT"
PASS=0; FAIL=0
ok()  { echo "  [GREEN] $*"; PASS=$((PASS+1)); }
bad() { echo "  [RED]   $*"; FAIL=$((FAIL+1)); }

echo "== pods =="
RUN=$(kubectl get pods -A --field-selector=status.phase=Running --no-headers 2>/dev/null | wc -l | tr -d ' ')
[ "${RUN:-0}" -ge 23 ] && ok "running pods: $RUN" || bad "running pods: ${RUN:-0} (expected >=23)"

echo "== deployments =="
for d in n3xus-activation-dashboard n3xus-fabric n3xus-fabric-3vo n3xus-static; do
  r=$(kubectl -n "$NS" get deploy "$d" -o jsonpath='{.status.readyReplicas}' 2>/dev/null)
  [ "$r" = "1" ] && ok "deploy $d ready" || bad "deploy $d ready=${r:-0}"
done

echo "== council chain =="
if BASE=/opt/n3x/autonomous_council bash "$HOME/puabo_trio-build/n3x/autonomous_council/verify_council_chain.sh" > "$OUT/chain.txt" 2>&1; then
  ok "council chain 16-19"
else
  bad "council chain 16-19 (see $OUT/chain.txt)"
fi

echo "== canonical ingress =="
h=$(kubectl -n "$NS" get ingress puabo-trio-ingress -o jsonpath='{.spec.rules[*].host}' 2>/dev/null)
for want in puabo.trio puabo.trio.3vo 3vo.online www.3vo.online; do
  echo "$h" | tr ' ' '\n' | grep -qx "$want" && ok "ingress host $want" || bad "ingress host $want"
done

echo "== casino dashboard =="
for pair in "dashboard.puabo.trio /" "activate.system.puabo.trio /" "3vo.online /fabric/health" "puabo.trio.3vo /fabric/health"; do
  set -- $pair; host=$1; path=$2
  code=$(curl -sk -o "$OUT/http_${host}_$(echo "$path" | tr '/' '_').txt" -w '%{http_code}' --max-time 6 -H "Host: $host" "http://$VIP$path" 2>/dev/null)
  case "$code" in 200|301|302) ok "http $host$path -> $code" ;; *) bad "http $host$path -> ${code:-000}" ;; esac
done

echo "== 12 accounts (account service :8088) =="
ACC=http://127.0.0.1:8088
for p in / /health /accounts /api/accounts /v1/accounts /api/v1/accounts; do
  code=$(curl -s -o "$OUT/acc$(echo "$p" | tr '/' '_').json" -w '%{http_code}' --max-time 3 "$ACC$p" 2>/dev/null)
  echo "  $p -> ${code:-000}"
done
python3 - "$OUT" <<'PY'
import json, glob, sys
best = None
for f in sorted(glob.glob(sys.argv[1] + "/acc*.json")):
    try:
        d = json.load(open(f))
    except Exception:
        continue
    if isinstance(d, list):
        best = (f, len(d))
    elif isinstance(d, dict):
        for k in ("accounts", "data", "items", "result"):
            if isinstance(d.get(k), list):
                best = (f, len(d[k]))
if best:
    print("ACCOUNT_COUNT", best[1], "FROM", best[0])
else:
    print("ACCOUNT_COUNT UNKNOWN")
PY
COUNT=$(python3 - "$OUT" <<'PY'
import json, glob, sys
for f in sorted(glob.glob(sys.argv[1] + "/acc*.json")):
    try: d = json.load(open(f))
    except Exception: continue
    if isinstance(d, list): print(len(d)); raise SystemExit
    if isinstance(d, dict):
        for k in ("accounts","data","items","result"):
            if isinstance(d.get(k), list): print(len(d[k])); raise SystemExit
print("")
PY
)
[ "$COUNT" = "12" ] && ok "12 accounts present" || bad "accounts=${COUNT:-unknown} (expected 12)"
echo "  routes in /opt/n3xcoin/platform/account_service.py:"
grep -nE "@app\.(get|post)|add_url_rule|route\(" /opt/n3xcoin/platform/account_service.py 2>/dev/null | head -30 | sed 's/^/    /'

echo "== 9D tensor =="
Z=/opt/n3x/manufacturing/tmp_openhands_ftf_bar_9d_render/trajectory_9d.zarr
if [ -f "$Z/zarr.json" ]; then
  ok "zarr v3 present"
  python3 - "$Z" <<'PY'
import json, sys, os
z = sys.argv[1]
m = json.load(open(os.path.join(z, "zarr.json")))
print("  shape:", m.get("shape"), "chunks:", m.get("chunk_grid",{}).get("configuration",{}).get("chunk_shape"))
PY
else
  bad "zarr v3 missing at $Z"
fi
if command -v ffmpeg >/dev/null 2>&1; then ok "ffmpeg $(ffmpeg -version 2>/dev/null | head -1 | cut -d' ' -f3)"; else bad "ffmpeg missing"; fi
if find /opt/n3x/manufacturing -maxdepth 6 \( -iname '*.glb' -o -iname '*.gltf' -o -iname '*.fbx' -o -iname '*.vrm' \) 2>/dev/null | head -1 | grep -q .; then
  ok "skinned model present"
else
  echo "  [WARN] skinned model missing (.glb/.gltf/.fbx/.vrm) — 9D video only, does not block casino/mint"
fi

echo "== report =="
{
  echo "# PUABO FINAL CLOSEOUT"
  echo
  echo "- UTC: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "- GREEN: $PASS"
  echo "- RED: $FAIL"
  echo "- Evidence dir: $OUT"
  echo
  echo "## Result"
  if [ "$FAIL" -eq 0 ]; then echo "ALL GREEN"; else echo "RED ITEMS: $FAIL"; fi
} > "$OUT/FINAL_CLOSEOUT.md"
cat "$OUT/FINAL_CLOSEOUT.md"
[ "$FAIL" -eq 0 ] && exit 0 || exit 1
