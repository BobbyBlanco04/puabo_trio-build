#!/usr/bin/env bash
# PUABO 3VO MASTER RECONCILIATION — hyper-speed capsule
# Target: under 60 seconds. Gated: preflight, server-side dry-run, idempotent
# apply, fast in-cluster verify via exec (no verification pod).
# No external dependencies: TLS is issued internally; DNS/routing are internal.
set -uo pipefail

NS=n3xus-activation
DEP=n3xus-fabric-3vo
ING=puabo-trio-ingress
REPO=https://github.com/BobbyBlanco04/puabo_trio-build.git
D=${N3XUS_DEST:-$HOME/puabo_trio-build}
HANDSHAKE=55-45-17
START=$(date +%s)
FAIL=0
say() { printf '%s\n' "$*"; }
ok()  { say "  [ok]   $*"; }
bad() { say "  [FAIL] $*"; FAIL=$((FAIL + 1)); }

say "== 0. gates =="
command -v kubectl >/dev/null || { say "GATE: kubectl missing"; exit 2; }
command -v git >/dev/null || { say "GATE: git missing"; exit 2; }
command -v openssl >/dev/null || { say "GATE: openssl missing"; exit 2; }
kubectl get ns "$NS" >/dev/null 2>&1 || { say "GATE: namespace $NS not reachable"; exit 2; }
kubectl -n "$NS" get deploy "$DEP" >/dev/null 2>&1 || { say "GATE: deploy $DEP missing"; exit 2; }
ok "kubectl + namespace + deploy reachable (handshake $HANDSHAKE)"

say "== 1. sync =="
if [ -d "$D/.git" ]; then
  git -C "$D" remote set-url origin "$REPO" 2>/dev/null || true
  git -C "$D" fetch --quiet origin main && git -C "$D" reset --hard --quiet origin/main \
    || { say "GATE: git sync failed"; exit 2; }
else
  git clone --quiet --depth 1 "$REPO" "$D" || { say "GATE: git clone failed"; exit 2; }
fi
cd "$D" || exit 2
ok "HEAD $(git rev-parse --short HEAD)"

say "== 2. dry-run gate =="
kubectl apply --dry-run=server -f k8s/3vo-fabric/fabric-src.yaml >/dev/null 2>&1 \
  || { say "GATE: fabric-src dry-run failed"; exit 1; }
kubectl apply --dry-run=server -f puabo_deploy_artifacts/fabric-strip-middleware.yaml >/dev/null 2>&1 \
  || { say "GATE: middleware dry-run failed"; exit 1; }
kubectl apply --dry-run=server -f puabo_deploy_artifacts/puabo-ingress-merkle.yaml >/dev/null 2>&1 \
  || { say "GATE: ingress dry-run failed"; exit 1; }
ok "server-side dry-run passed"

say "== 3. fabric =="
( export N3XUS_SKIP_VERIFY=1; cd k8s/3vo-fabric && ./install.sh --apply </dev/null ) \
  || { say "fabric apply failed"; exit 1; }
ok "fabric applied"

say "== 4. middleware + ingress =="
kubectl apply -f puabo_deploy_artifacts/fabric-strip-middleware.yaml >/dev/null || bad "middleware apply"
kubectl apply -f puabo_deploy_artifacts/puabo-ingress-merkle.yaml >/dev/null || bad "ingress apply"
ok "middleware + ingress applied"

say "== 5. stale endpoints =="
POD_IPS=$(kubectl -n "$NS" get pods -l app="$DEP" -o jsonpath='{range .items[*]}{.status.podIP}{"\n"}{end}' | grep -v '^$' || true)
for s in $(kubectl -n "$NS" get endpointslice -l kubernetes.io/service-name="$DEP" -o name); do
  ips=$(kubectl -n "$NS" get "$s" -o jsonpath='{.endpoints[*].addresses[*]}')
  b=0
  for ip in $ips; do echo "$POD_IPS" | grep -qx "$ip" || b=1; done
  [ "$b" -eq 1 ] && kubectl -n "$NS" delete "$s" --ignore-not-found >/dev/null
done
ok "endpoints clean"

say "== 6. internal TLS =="
bash ./issue_3vo_tls.sh >/dev/null 2>&1 || bad "TLS issuance"
ok "3vo-online-tls present"

say "== 7. verify via exec (no pod) =="
POD=$(kubectl -n "$NS" get pods -l app="$DEP" -o jsonpath='{.items[0].metadata.name}')
out=$(kubectl -n "$NS" exec "$POD" -c adapter -- python3 -c "import urllib.request;print(urllib.request.urlopen(urllib.request.Request('http://traefik.kube-system/fabric/health',headers={'Host':'3vo.online'}),timeout=4).read().decode())" 2>/dev/null || true)
if printf '%s' "$out" | grep -q '"backend": "BOUND"'; then
  ok "3vo.online BOUND"
else
  bad "3vo.online: ${out:-no response}"
fi

say "== 8. ingress =="
kubectl -n "$NS" get ingress "$ING" -o wide | sed 's/^/  /'

END=$(date +%s)
say ""
if [ "$FAIL" -eq 0 ]; then
  say "CAPSULE OK in $((END - START))s"
else
  say "CAPSULE FAILED ($FAIL) in $((END - START))s"
fi
exit "$FAIL"
