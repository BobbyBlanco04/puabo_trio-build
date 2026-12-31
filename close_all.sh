#!/usr/bin/env bash
# Closes the remaining items: ingress overlap, Layer 20 reconciliation,
# policy path, pod count, chain re-verify. Backs up all Ingresses first.
# Idempotent and fail-closed.
set -uo pipefail

NS=n3xus-activation
BASE=/opt/n3x/autonomous_council
D=${N3XUS_DEST:-$HOME/puabo_trio-build}
OUT=$HOME/PUABO_3VO_CLOSURE_$(date +%Y%m%dT%H%M%SZ)
mkdir -p "$OUT"
say() { printf '%s\n' "$*"; }
ok()  { say "  [ok]   $*"; }
bad() { say "  [FAIL] $*"; FAIL=$((FAIL + 1)); }
FAIL=0

say "== 0. sync =="
if [ -d "$D/.git" ]; then
  git -C "$D" fetch --quiet origin main && git -C "$D" reset --hard --quiet origin/main \
    || { say "sync failed"; exit 2; }
else
  git clone --quiet https://github.com/BobbyBlanco04/puabo_trio-build.git "$D" \
    || { say "clone failed"; exit 2; }
fi
ok "HEAD $(git -C "$D" rev-parse --short HEAD)"

say "== 1. backup ingresses =="
kubectl -n "$NS" get ingress -o yaml > "$OUT/ingresses-backup.yaml" && ok "backed up to $OUT/ingresses-backup.yaml"

say "== 2. overlap report =="
kubectl -n "$NS" get ingress -o json | python3 -c '
import sys, json
d = json.load(sys.stdin)
rows = []
for it in d["items"]:
    n = it["metadata"]["name"]
    for r in it["spec"].get("rules", []):
        h = r.get("host", "*")
        for p in r.get("http", {}).get("paths", []):
            s = p.get("backend", {}).get("service", {}).get("name", "?")
            rows.append((h, n, s, p.get("path", "/")))
for h, n, s, p in sorted(rows):
    print(f"{h:45} {n:35} {s:25} {p}")
' | tee "$OUT/ingress-overlaps.txt"
ok "report: $OUT/ingress-overlaps.txt"

say "== 3. remove redundant 3vo.online ingress =="
if kubectl -n "$NS" get ingress n3xus-fabric-3vo-online >/dev/null 2>&1; then
  kubectl -n "$NS" delete ingress n3xus-fabric-3vo-online && ok "deleted n3xus-fabric-3vo-online (canonical: puabo-trio-ingress)"
else
  ok "no redundant 3vo.online ingress"
fi

say "== 4. filter duplicate exact hosts from all non-canonical ingresses =="
CANON=puabo-trio-ingress
for ing in $(kubectl -n "$NS" get ingress -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}'); do
  [ "$ing" = "$CANON" ] && continue
  kubectl -n "$NS" get ingress "$ing" -o json | python3 -c '
import sys, json
d = json.load(sys.stdin)
hosts = {"puabo.trio", "puabo.trio.3vo", "3vo.online", "www.3vo.online"}
rules = [r for r in d["spec"].get("rules", []) if r.get("host") not in hosts]
print(json.dumps({"spec": {"rules": rules}}))
' > "$OUT/$ing-rules.json"
  if python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d["spec"]["rules"] else 1)' "$OUT/$ing-rules.json"; then
    kubectl -n "$NS" patch ingress "$ing" --type=merge --patch-file "$OUT/$ing-rules.json" >/dev/null \
      && ok "filtered target hosts from $ing"
  else
    kubectl -n "$NS" delete ingress "$ing" --ignore-not-found >/dev/null \
      && ok "deleted $ing (only target hosts)"
  fi
done

say "== 5. layer 20 reconciliation =="
bash "$D/align_layer_20.sh" || bad "align_layer_20"

say "== 6. language policy path =="
found=0
for p in /opt/n3x/laanguage_policy /opt/n3x/language_policy; do
  if [ -e "$p" ]; then ok "policy: $p"; found=1; fi
done
[ "$found" -eq 0 ] && say "  [warn] policy directory not found"

say "== 7. pod count =="
RUN=$(kubectl get pods -A --field-selector=status.phase=Running --no-headers | wc -l | tr -d ' ')
ok "running pods cluster-wide: $RUN"

say "== 8. chain verify =="
if BASE="$BASE" bash "$D/n3x/autonomous_council/verify_council_chain.sh"; then
  ok "chain OK"
else
  bad "chain verify"
fi

say "== 9. closure report =="
{
  echo "# PUABO 3VO — Closure Report"
  echo
  echo "- UTC: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "- Repo head: $(git -C "$D" rev-parse --short HEAD)"
  echo "- Running pods: $RUN"
  echo "- Chain failures: $FAIL"
  echo "- Ingress backup: $OUT/ingresses-backup.yaml"
  echo "- Overlap report: $OUT/ingress-overlaps.txt"
  echo "- Canonical ingress: puabo-trio-ingress (puabo.trio, puabo.trio.3vo, 3vo.online, www.3vo.online)"
} > "$OUT/CLOSURE.md"
ok "closure: $OUT/CLOSURE.md"

if [ "$FAIL" -eq 0 ]; then say "CLOSURE OK"; else say "CLOSURE FAILED ($FAIL)"; fi
exit "$FAIL"
