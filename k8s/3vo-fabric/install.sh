#!/usr/bin/env bash
# Installs the 3VO virtual fabric into k3s. Validates before applying and
# refuses rather than half-installing, per FAIL_CLOSED.
#
#   ./install.sh --dry-run   validate and show what would change, apply nothing
#   ./install.sh --apply     generate the token, apply, wait for readiness
#   ./install.sh --status    report what is running
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NS=n3xus-activation
DEP=n3xus-fabric-3vo
MODE="${1:---dry-run}"

say() { printf '%s\n' "$*"; }
ok()  { printf '  [ok]   %s\n' "$*"; }
bad() { printf '  [FAIL] %s\n' "$*"; FAILED=$((FAILED+1)); }
FAILED=0

# ---- preflight -------------------------------------------------------------
command -v kubectl >/dev/null || { say "kubectl not found"; exit 2; }

if [ "$MODE" = "--status" ]; then
  say "FABRIC $DEP in $NS"
  kubectl -n "$NS" get deploy "$DEP" 2>&1 | sed 's/^/  /'
  kubectl -n "$NS" get pods -l app="$DEP" -o wide 2>&1 | sed 's/^/  /'
  kubectl -n "$NS" get svc "$DEP" 2>&1 | sed 's/^/  /'
  ep="$(kubectl -n "$NS" get endpoints "$DEP" -o jsonpath='{.subsets[*].addresses[*].ip}' 2>/dev/null)"
  if [ -z "$ep" ]; then bad "service has no endpoints (no pods behind it)"; else ok "endpoints: $ep"; fi
  exit 0
fi

say "=== preflight ==="
kubectl get ns "$NS" >/dev/null 2>&1 && ok "namespace $NS exists" || bad "namespace $NS missing"
for f in fabric-src.yaml fabric-deploy.yaml; do
  [ -f "$HERE/$f" ] && ok "present $f" || bad "missing $f"
done
[ "$FAILED" -eq 0 ] || { say "REFUSED: $FAILED preflight failure(s)"; exit 2; }

say ""
say "=== validating manifests (server-side dry run) ==="
kubectl apply --dry-run=server -f "$HERE/fabric-src.yaml" 2>&1 | sed 's/^/  /' || bad "fabric-src.yaml rejected"
kubectl apply --dry-run=server -f "$HERE/fabric-deploy.yaml" 2>&1 | sed 's/^/  /' || bad "fabric-deploy.yaml rejected"
[ "$FAILED" -eq 0 ] || { say "REFUSED: manifests rejected"; exit 2; }

if [ "$MODE" = "--dry-run" ]; then
  say ""
  say "DRY RUN OK. Nothing applied. Re-run with --apply to install."
  exit 0
fi

[ "$MODE" = "--apply" ] || { say "unknown mode: $MODE"; exit 2; }

# ---- apply -----------------------------------------------------------------
say ""
say "=== applying ==="
kubectl apply -f "$HERE/fabric-src.yaml" || exit 2

# Token is generated once and never overwritten, so a re-apply does not rotate
# a credential a caller may already hold.
existing="$(kubectl -n "$NS" get secret fabric-token -o jsonpath='{.data.N3XUS_OPENHANDS_API_TOKEN}' 2>/dev/null)"
# The manifest placeholder can land in the secret if it was ever applied whole.
# Treat it as absent so a real token replaces it.
if [ -n "$existing" ] && [ "$(printf '%s' "$existing" | base64 -d 2>/dev/null)" = "REPLACE_ME" ]; then
  existing=""
fi
if [ -z "$existing" ]; then
  tok="$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')"
  kubectl -n "$NS" create secret generic fabric-token \
    --from-literal=N3XUS_OPENHANDS_API_TOKEN="$tok" --dry-run=client -o yaml \
    | kubectl apply -f - || exit 2
  ok "generated fabric-token"
else
  ok "fabric-token already present, left unchanged"
fi

# The Secret in fabric-deploy.yaml is a REPLACE_ME placeholder. Applying the
# whole file would overwrite the token generated above, so drop the Secret
# document and apply only the Deployment and Service.
strip_secret() {
  awk '
    function flush() { if (buf != "" && buf !~ /kind: Secret/) printf "%s", buf; buf = "" }
    /^---[[:space:]]*$/ { flush(); buf = "---\n"; next }
    { buf = buf $0 "\n" }
    END { flush() }
  ' "$1"
}
strip_secret "$HERE/fabric-deploy.yaml" | kubectl apply -f - || exit 2

say ""
say "=== waiting for rollout (120s) ==="
if kubectl -n "$NS" rollout status deploy/"$DEP" --timeout=120s; then
  ok "rollout complete"
else
  bad "rollout did not complete"
  kubectl -n "$NS" get pods -l app="$DEP"
  kubectl -n "$NS" describe pod -l app="$DEP" | tail -30
  exit 1
fi

say ""
say "=== endpoints ==="
ep="$(kubectl -n "$NS" get endpoints "$DEP" -o jsonpath='{.subsets[*].addresses[*].ip}')"
[ -n "$ep" ] && ok "service endpoints: $ep" || bad "no endpoints behind service"

say ""
if [ "${N3XUS_SKIP_VERIFY:-0}" != "1" ]; then
say "=== in-cluster verification ==="
kubectl -n "$NS" run fabric-verify --rm -i --restart=Never \
  --image=python:3.12-alpine --quiet -- \
  python3 -c "
import urllib.request, json
for path in ('http://n3xus-fabric-3vo/health',):
    try:
        r = urllib.request.urlopen(path, timeout=5)
        print(path, r.status, r.read().decode()[:200])
    except Exception as e:
        print(path, 'ERROR', e)
" < /dev/null 2>&1 | sed 's/^/  /'
fi

say ""
[ "$FAILED" -eq 0 ] && say "DONE. $DEP is live." || say "COMPLETED WITH $FAILED FAILURE(S)"
exit "$FAILED"
