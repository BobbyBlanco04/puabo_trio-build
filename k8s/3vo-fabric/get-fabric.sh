#!/usr/bin/env bash
# Fetches the n3xus-fabric-3vo manifests onto the owner host and validates them.
# Read-only until the final step. Fails closed: nothing is applied by default.
#
#   bash get-fabric.sh --check    fetch + validate, apply nothing
#   bash get-fabric.sh --apply    fetch + validate + install
#
# No sudo, no docker, no /workspace path, no prior state.
set -uo pipefail

BASE="${N3XUS_BASE:-}"
DEST="${N3XUS_FABRIC_DEST:-$HOME/n3xus-fabric-3vo}"
MODE="${1:---check}"

FILES="fabric-src.yaml fabric-deploy.yaml fabric_edge.py gen-configmap.sh install.sh README.md"

say() { printf '%s\n' "$*"; }
ok()  { printf '  [ok]   %s\n' "$*"; }
bad() { printf '  [FAIL] %s\n' "$*"; FAILED=$((FAILED+1)); }
FAILED=0

# Fail closed: there is no meaningful default host. The manifests are served by
# whatever runtime hosts this checkout, so the caller must name it.
if [ -z "$BASE" ]; then
  say "N3XUS_BASE is not set."
  say "Point it at the URL that serves the fabric manifests, for example:"
  say "  N3XUS_BASE=https://<host>/3vo-fabric bash get-fabric.sh --check"
  exit 2
fi
BASE="${BASE%/}"

say "=== fetching to $DEST ==="
mkdir -p "$DEST" || { say "cannot create $DEST"; exit 2; }
for f in $FILES; do
  if curl -fsSL --max-time 60 "$BASE/$f" -o "$DEST/$f"; then
    ok "$f ($(stat -c %s "$DEST/$f") bytes)"
  else
    bad "$f download failed"
  fi
done
[ "$FAILED" -eq 0 ] || { say "REFUSED: download incomplete"; exit 2; }

say ""
say "=== validating ==="
# kubectl is required only to apply. Checking a download must not need a cluster.
if [ "$MODE" = "--apply" ]; then
  command -v kubectl >/dev/null && ok "kubectl present" || bad "kubectl not found"
else
  command -v kubectl >/dev/null && ok "kubectl present" || say "  [note] kubectl absent (not needed for --check)"
fi

# A truncated YAML fetch parses as valid YAML but deploys nothing useful.
python3 - "$DEST" <<'PY' || FAILED=$((FAILED+1))
import sys, os
d = sys.argv[1]
try:
    import yaml
except ImportError:
    print("  [skip] pyyaml absent; falling back to size checks")
    for f in ("fabric-src.yaml", "fabric-deploy.yaml"):
        n = os.path.getsize(os.path.join(d, f))
        print(f"  [{'ok' if n > 1000 else 'FAIL'}]   {f} {n} bytes")
        if n <= 1000: sys.exit(1)
    sys.exit(0)

for f in ("fabric-src.yaml", "fabric-deploy.yaml"):
    docs = [x for x in yaml.safe_load_all(open(os.path.join(d, f))) if x]
    print(f"  [ok]   {f}: {[x['kind'] for x in docs]}")

cm = [x for x in yaml.safe_load_all(open(os.path.join(d, "fabric-src.yaml"))) if x][0]
need = {"adapter_server.py", "backend_driver.py", "engine_fabric.py", "fabric_edge.py"}
have = set(cm["data"])
missing = need - have
print(f"  [{'ok' if not missing else 'FAIL'}]   configmap files: {sorted(have)}")
if missing:
    print(f"         missing: {sorted(missing)}"); sys.exit(1)

dep = [x for x in yaml.safe_load_all(open(os.path.join(d, "fabric-deploy.yaml"))) if x]
dep = [x for x in dep if x["kind"] == "Deployment"][0]
names = [c["name"] for c in dep["spec"]["template"]["spec"]["containers"]]
print(f"  [ok]   containers: {names}")
if len(names) != 3: sys.exit(1)
PY
[ "$FAILED" -eq 0 ] || { say "REFUSED: validation failed"; exit 2; }

say ""
say "=== sha256 of fetched files ==="
( cd "$DEST" && sha256sum fabric-src.yaml fabric-deploy.yaml fabric_edge.py )

chmod +x "$DEST/install.sh" "$DEST/gen-configmap.sh" 2>/dev/null

if [ "$MODE" = "--check" ]; then
  say ""
  say "CHECK OK. Nothing applied."
  say "To install:  cd $DEST && ./install.sh --dry-run && ./install.sh --apply"
  exit 0
fi

say ""
say "=== applying ==="
cd "$DEST" || exit 2
bash ./install.sh --apply
