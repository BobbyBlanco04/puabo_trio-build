#!/usr/bin/env bash
# Fixes 502 Bad Gateway from Traefik when a Service has stale/orphan endpoints
# (dead pod IPs left behind by a manual Endpoints/EndpointSlice). Deletes any
# endpoint whose address is not a running pod, lets the endpoint controller
# rebuild, then re-tests the Ingress path through Traefik.
#
#   bash fix_endpoints.sh
set -u

NS="${NS:-n3xus-activation}"
DEP="${DEP:-n3xus-fabric-3vo}"
ING="${ING:-puabo-trio-ingress}"
say() { printf '%s\n' "$*"; }

command -v kubectl >/dev/null || { say "kubectl not found"; exit 2; }

say "== running pods for $DEP =="
kubectl -n "$NS" get pods -l app="$DEP" -o wide | sed 's/^/  /'
POD_IPS="$(kubectl -n "$NS" get pods -l app="$DEP" -o jsonpath='{range .items[*]}{.status.podIP}{"\n"}{end}' | grep -v '^$' || true)"
say "  live pod IPs: ${POD_IPS:-<none>}"
if [ "$(printf '%s\n' "$POD_IPS" | grep -c .)" -gt 1 ]; then
  say "  [warn] more than one pod is running; the Deployment should be 1 replica."
  say "         If a stray pod is not owned by the ReplicaSet, delete it and re-run."
fi

is_live() { printf '%s\n' "$POD_IPS" | grep -qx "$1"; }

say "== Endpoints object (deprecated v1) =="
EP_IPS="$(kubectl -n "$NS" get endpoints "$DEP" -o jsonpath='{.subsets[*].addresses[*].ip}' 2>/dev/null || true)"
say "  endpoints: ${EP_IPS:-<none>}"
bad=0
for ip in $EP_IPS; do is_live "$ip" || bad=1; done
if [ "$bad" -eq 1 ]; then
  say "  [fix] Endpoints object has a non-running IP; deleting so the controller rebuilds it"
  kubectl -n "$NS" delete endpoints "$DEP" --ignore-not-found
fi

say "== EndpointSlices =="
kubectl -n "$NS" get endpointslice -l kubernetes.io/service-name="$DEP" -o wide | sed 's/^/  /'
for slice in $(kubectl -n "$NS" get endpointslice -l kubernetes.io/service-name="$DEP" -o name); do
  ips="$(kubectl -n "$NS" get "$slice" -o jsonpath='{.endpoints[*].addresses[*]}' 2>/dev/null || true)"
  bad=0
  for ip in $ips; do is_live "$ip" || bad=1; done
  if [ -n "$ips" ] && [ "$bad" -eq 1 ]; then
    say "  [fix] deleting $slice (has non-running address among: $ips)"
    kubectl -n "$NS" delete "$slice" --ignore-not-found
  fi
done

say "== settling (controller rebuilds endpoints) =="
sleep 6
kubectl -n "$NS" get endpointslice -l kubernetes.io/service-name="$DEP" -o wide | sed 's/^/  /'
kubectl -n "$NS" get endpoints "$DEP" -o wide 2>/dev/null | sed 's/^/  /' || true

say "== ingress backends =="
kubectl -n "$NS" describe ingress "$ING" | sed -n '/Rules:/,/Annotations:/p' | sed 's/^/  /'

say "== in-cluster test via Traefik cluster DNS =="
kubectl -n "$NS" delete pod ing-verify3 --ignore-not-found >/dev/null 2>&1 || true
kubectl -n "$NS" run ing-verify3 --rm -i --restart=Never --image=python:3.12-alpine --quiet -- python3 -c "
import urllib.request
req=urllib.request.Request('http://traefik.kube-system/fabric/health', headers={'Host':'puabo.trio.3vo'})
try:
    print(urllib.request.urlopen(req, timeout=5).read().decode())
except Exception as e:
    print('ERROR', e)
" < /dev/null
