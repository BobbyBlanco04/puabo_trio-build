#!/usr/bin/env bash
# Repairs a 3VO fabric install that was applied from a stale checkout and/or a
# wrong-namespace Ingress. Idempotent. Run from anywhere.
#
#   bash repair.sh
#
# It will:
#   1. force origin to the canonical repo and hard-sync to origin/main
#   2. verify the COD3R_20D deploy manifest and the strip middleware are present
#   3. delete the wrong-namespace Ingress in `default`
#   4. copy the TLS secret into `n3xus-activation` (if it only exists in default)
#   5. re-apply the fabric (so the adapter env is COD3R_20D)
#   6. apply the StripPrefix Middleware and the Ingress in `n3xus-activation`
#   7. bind TLS for both hosts (only if the secret is present)
#   8. print status and the live adapter env
set -u

REPO="https://github.com/BobbyBlanco04/puabo_trio-build.git"
DEST="${N3XUS_DEST:-$HOME/puabo_trio-build}"
NS="n3xus-activation"
DEP="n3xus-fabric-3vo"
ING="puabo-trio-ingress"
say() { printf '%s\n' "$*"; }

[ -d "$DEST/.git" ] || { say "no git checkout at $DEST; run bootstrap.sh first"; exit 2; }
cd "$DEST" || exit 2

say "== 1. syncing checkout to origin/main =="
git remote set-url origin "$REPO" 2>/dev/null || git remote add origin "$REPO"
git fetch origin main || { say "git fetch failed"; exit 2; }
git stash push -u -m "repair-$(date +%s)" >/dev/null 2>&1 || true
git reset --hard origin/main || git reset --hard FETCH_HEAD || { say "git reset failed"; exit 2; }
say "  HEAD: $(git log --oneline -1)"

say "== 2. confirming files =="
grep -q "COD3R_20D" k8s/3vo-fabric/fabric-deploy.yaml \
  && say "  [ok] fabric-deploy.yaml has COD3R_20D" \
  || { say "  [FAIL] fabric-deploy.yaml still lacks COD3R_20D"; exit 2; }
[ -f puabo_deploy_artifacts/fabric-strip-middleware.yaml ] \
  && say "  [ok] strip middleware present" \
  || { say "  [FAIL] strip middleware missing"; exit 2; }

say "== 3. removing wrong-namespace ingress (default) =="
kubectl -n default delete ingress "$ING" --ignore-not-found || true

say "== 4. ensuring TLS secret in $NS =="
if kubectl -n "$NS" get secret puabo-trio-tls >/dev/null 2>&1; then
  say "  [ok] puabo-trio-tls already in $NS"
elif kubectl -n default get secret puabo-trio-tls >/dev/null 2>&1; then
  kubectl -n default get secret puabo-trio-tls -o json \
    | python3 -c "import sys,json; d=json.load(sys.stdin); m=d['metadata']; [m.pop(k,None) for k in ('namespace','uid','resourceVersion','creationTimestamp','selfLink','managedFields','generation','ownerReferences')]; m['namespace']='$NS'; print(json.dumps(d))" \
    | kubectl apply -f - && say "  [ok] copied puabo-trio-tls to $NS"
else
  say "  [warn] puabo-trio-tls not found in default or $NS; TLS will be skipped"
fi

say "== 5. re-applying fabric (COD3R_20D) =="
( cd k8s/3vo-fabric && ./install.sh --apply ) || { say "install --apply failed"; exit 1; }

say "== 6. applying middleware then ingress in $NS =="
kubectl apply -f puabo_deploy_artifacts/fabric-strip-middleware.yaml || exit 1
kubectl apply -f puabo_deploy_artifacts/puabo-ingress-merkle.yaml || exit 1

say "== 7. binding TLS =="
if kubectl -n "$NS" get secret puabo-trio-tls >/dev/null 2>&1; then
  kubectl -n "$NS" patch ingress "$ING" --type=merge \
    -p '{"spec":{"tls":[{"hosts":["puabo.trio","puabo.trio.3vo"],"secretName":"puabo-trio-tls"}]}}' \
    && say "  [ok] TLS bound for puabo.trio and puabo.trio.3vo"
else
  say "  [skip] no TLS secret in $NS yet; run wait_and_patch_merkle.sh after issuance"
fi

say ""
say "== status =="
kubectl -n "$NS" get deploy "$DEP" 2>&1 | sed 's/^/  /'
kubectl -n "$NS" get svc "$DEP" 2>&1 | sed 's/^/  /'
kubectl -n "$NS" get ingress "$ING" 2>&1 | sed 's/^/  /'
kubectl -n "$NS" get secret puabo-trio-tls 2>&1 | sed 's/^/  /'

say ""
say "== adapter env (must all be COD3R_20D) =="
kubectl -n "$NS" get deploy "$DEP" \
  -o jsonpath='{range .spec.template.spec.containers[?(@.name=="adapter")]}{range .env[*]}{.name}={.value}{"\n"}{end}{end}' 2>/dev/null \
  | grep -E 'MODEL|ENGINE' | sed 's/^/  /'

say ""
say "Done. Test: curl -sk https://puabo.trio.3vo/fabric/health"
