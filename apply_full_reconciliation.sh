#!/usr/bin/env bash
# Applies the full reconciliation the read-only run could not:
#   1. sync repo
#   2. back up + remove the nested clone
#   3. create + seal Layer 17 (structural)
#   4. seal Layer 19
#   5. verify the chain
#   6. record the Skycoin mapping
#   7. list shell syntax failures
# Writes a consolidated status to ~/PUABO_3VO_APPLY_STATUS.md
set -uo pipefail

BASE=${BASE:-/opt/n3x/autonomous_council}
D=${N3XUS_DEST:-$HOME/puabo_trio-build}
REPO=https://github.com/BobbyBlanco04/puabo_trio-build.git
STATUS="$HOME/PUABO_3VO_APPLY_STATUS.md"
FAIL=0
say() { printf '%s\n' "$*"; }
ok()  { say "  [ok]   $*"; }
bad() { say "  [FAIL] $*"; FAIL=$((FAIL + 1)); }

say "== 1. sync repo =="
if [ -d "$D/.git" ]; then
  git -C "$D" remote set-url origin "$REPO" 2>/dev/null || true
  git -C "$D" fetch --quiet origin main && git -C "$D" reset --hard --quiet origin/main \
    || { say "git sync failed"; exit 2; }
else
  git clone --quiet "$REPO" "$D" || { say "git clone failed"; exit 2; }
fi
ok "HEAD $(git -C "$D" rev-parse --short HEAD)"

say "== 2. nested clone =="
if [ -d "$D/puabo_trio-build/.git" ]; then
  bak="$HOME/nested-clone-backup-$(date +%s).tgz"
  if tar czf "$bak" -C "$D" puabo_trio-build 2>/dev/null; then
    rm -rf "$D/puabo_trio-build" && ok "removed nested clone (backup: $bak)"
  else
    bad "could not back up nested clone; left in place"
  fi
else
  ok "no nested clone"
fi

say "== 3. layer 17 =="
bash "$D/seal_layer_17.sh" || bad "layer 17 seal"

say "== 4. layer 19 =="
bash "$D/n3x/autonomous_council/seal_layer_19.sh" || bad "layer 19 seal"

say "== 5. verify chain =="
if BASE="$BASE" bash "$D/n3x/autonomous_council/verify_council_chain.sh"; then
  ok "chain verifies"
else
  bad "chain verify"
fi

say "== 6. skycoin mapping =="
map=$(find /mnt/f/N3XUS -type f -name 'QUAD_COIN_SKYCOIN_SERVICE_MAP.md' 2>/dev/null | head -1)
if [ -n "$map" ]; then
  ok "mapping: $map"
  sha256sum "$map" | sed 's/^/  /'
  sed -n '1,40p' "$map" | sed 's/^/  /'
else
  say "  [warn] QUAD_COIN_SKYCOIN_SERVICE_MAP.md not found"
fi

say "== 7. shell syntax audit =="
SYNTAX_FAIL=0
while IFS= read -r f; do
  bash -n "$f" 2>/dev/null || { say "  [FAIL] $f"; SYNTAX_FAIL=$((SYNTAX_FAIL + 1)); }
done < <(find "$D" "$BASE" /mnt/f/N3XUS/PUABO_3VO_EXECUTION_RUNS -type f -name '*.sh' 2>/dev/null | head -300)
say "  syntax failures: $SYNTAX_FAIL"

{
  echo "# PUABO 3VO — Apply Status"
  echo
  echo "- UTC: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "- Host: WIN-JFQE6MO6235"
  echo "- Repo head: $(git -C "$D" rev-parse --short HEAD)"
  echo "- Chain failures: $FAIL"
  echo "- Syntax failures: $SYNTAX_FAIL"
  echo "- Skycoin mapping: ${map:-not found}"
} > "$STATUS"
say ""
say "status written: $STATUS"
if [ "$FAIL" -eq 0 ]; then say "APPLY OK"; else say "APPLY FAILED ($FAIL)"; fi
exit "$FAIL"
