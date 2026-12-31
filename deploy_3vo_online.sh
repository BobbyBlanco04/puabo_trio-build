#!/usr/bin/env bash
# One-shot: deploy the 3VO fabric and expose it at https://3vo.online/fabric
# Idempotent. Safe to re-run.
#
#   bash deploy_3vo_online.sh
set -u

REPO="https://github.com/BobbyBlanco04/puabo_trio-build.git"
DEST="${N3XUS_DEST:-$HOME/puabo_trio-build}"
NS="n3xus-activation"
DEP="n3xus-fabric-3vo"
ING="puabo-trio-ingress"
HOSTS="3vo.online www.3vo.online puabo.trio puabo.trio.3vo"
say() { printf '%s\n' "$*"; }

command -v kubectl >/dev/null || { say "kubectl not found"; exit 2; }

say "== 1. sync repo =="
if [ -d "$DEST/.git" ]; then
  git -C "$DEST" remote set-url origin "$REPO" 2>/dev/null || true
  git -C "$DEST" fetch origin main || { say "git fetch failed"; exit 2; }
  git -C "$DEST" stash push -u -m "deploy-$(date +%s)" >/dev/null 2>&1 || true
  git -C "$DEST" reset --hard origin/main || { say "git reset failed"; exit 2; }
else
  git clone "$REPO" "$DEST" || { say "git clone failed"; exit 2; }
fi
cd "$DEST" || exit 2
say "  HEAD: $(git log --oneline -1)"

say "== 2. namespace =="
kubectl get ns "$NS" >/dev/null 2>&1 || kubectl create namespace "$NS"

say "== 3. fabric (COD3R_20D) =="
( cd k8s/3vo-fabric && chmod +x ./*.sh 2>/dev/null; ./install.sh --apply ) || { say "install failed"; exit 1; }

say "== 4. middleware + ingress (3vo.online) =="
kubectl apply -f puabo_deploy_artifacts/fabric-strip-middleware.yaml || exit 1
kubectl apply -f puabo_deploy_artifacts/puabo-ingress-merkle.yaml || exit 1

say "== 5. removing stale endpoints (prevents 502) =="
POD_IPS="$(kubectl -n "$NS" get pods -l app="$DEP" -o jsonpath='{range .items[*]}{.status.podIP}{"\n"}{end}' | grep -v '^$' || true)"
is_live() { printf '%s\n' "$POD_IPS" | grep -qx "$1"; }
for slice in $(kubectl -n "$NS" get endpointslice -l kubernetes.io/service-name="$DEP" -o name); do
  ips="$(kubectl -n "$NS" get "$slice" -o jsonpath='{.endpoints[*].addresses[*]}' 2>/dev/null || true)"
  bad=0
  for ip in $ips; do is_live "$ip" || bad=1; done
  if [ -n "$ips" ] && [ "$bad" -eq 1 ]; then
    say "  [fix] deleting $slice (addresses: $ips)"
    kubectl -n "$NS" delete "$slice" --ignore-not-found
  fi
done

say "== 6. TLS secret in $NS =="
if kubectl -n "$NS" get secret puabo-trio-tls >/dev/null 2>&1; then
  say "  [ok] puabo-trio-tls present"
elif kubectl -n default get secret puabo-trio-tls >/dev/null 2>&1; then
  kubectl -n default get secret puabo-trio-tls -o json \
    | python3 -c "import sys,json; d=json.load(sys.stdin); m=d['metadata']; [m.pop(k,None) for k in ('namespace','uid','resourceVersion','creationTimestamp','selfLink','managedFields','generation','ownerReferences')]; m['namespace']='$NS'; print(json.dumps(d))" \
    | kubectl apply -f - && say "  [ok] copied puabo-trio-tls to $NS"
else
  say "  [warn] puabo-trio-tls not found; HTTPS will not terminate until the Merkle engine issues it"
fi

say "== 7. bind TLS for all hosts =="
if kubectl -n "$NS" get secret puabo-trio-tls >/dev/null 2>&1; then
  kubectl -n "$NS" patch ingress "$ING" --type=merge \
    -p '{"spec":{"tls":[{"hosts":["3vo.online","www.3vo.online","puabo.trio","puabo.trio.3vo"],"secretName":"puabo-trio-tls"}]}}' \
    && say "  [ok] TLS bound"
fi

say "== 8. in-cluster verify (Host: 3vo.online) =="
kubectl -n "$NS" delete pod deploy-verify --ignore-not-found >/dev/null 2>&1 || true
kubectl -n "$NS" run deploy-verify --rm -i --restart=Never --image=python:3.12-alpine --quiet -- python3 -c "
import urllib.request
for host in ('3vo.online','puabo.trio.3vo'):
    req=urllib.request.Request('http://traefik.kube-system/fabric/health', headers={'Host':host})
    try:
        print(host, urllib.request.urlopen(req, timeout=5).read().decode())
    except Exception as e:
        print(host, 'ERROR', e)
" < /dev/null

say "== 9. TLS certificate SANs =="
if kubectl -n "$NS" get secret puabo-trio-tls >/dev/null 2>&1; then
  kubectl -n "$NS" get secret puabo-trio-tls -o jsonpath='{.data.tls\.crt}' \
    | base64 -d | openssl x509 -noout -text 2>/dev/null \
    | grep -A1 "Subject Alternative Name" || say "  [warn] could not read cert SANs"
  say "  (3vo.online must appear above for a warning-free HTTPS)"
fi

say ""
say "== status =="
kubectl -n "$NS" get ingress "$ING" -o wide 2>&1 | sed 's/^/  /'
kubectl -n "$NS" get svc "$DEP" 2>&1 | sed 's/^/  /'

say ""
say "DNS: point 3vo.online (and www.3vo.online) at the ingress address above."
say "Then: curl -s https://3vo.online/fabric/health"
