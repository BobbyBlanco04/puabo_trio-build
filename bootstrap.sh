#!/usr/bin/env bash
# One-shot bootstrap for the 3VO fabric (WSL / Linux).
#
# Fixes "could not create work tree dir ... Permission denied" by cloning into
# a writable directory ($HOME), never /mnt/c/Windows. Then it makes sure kubectl
# exists, the cluster is reachable, and the namespace exists, and finally runs
# the installer's read-only dry run.
#
#   bash bootstrap.sh
#   N3XUS_DEST=$HOME/src/puabo bash bootstrap.sh   # custom location
set -u

REPO="https://github.com/BobbyBlanco04/puabo_trio-build.git"
DEST="${N3XUS_DEST:-$HOME/puabo_trio-build}"
NS="n3xus-activation"
say() { printf '%s\n' "$*"; }

say "== destination: $DEST =="
if [ -e "$DEST" ] && [ ! -d "$DEST/.git" ]; then
  say "$DEST exists but is not a git checkout. Remove it or set N3XUS_DEST to another path."
  exit 2
fi
mkdir -p "$(dirname "$DEST")" || { say "cannot create parent of $DEST"; exit 2; }
if [ -d "$DEST/.git" ]; then
  say "== updating existing checkout =="
  git -C "$DEST" pull --ff-only || { say "git pull failed"; exit 2; }
else
  say "== cloning =="
  git clone "$REPO" "$DEST" || { say "git clone failed"; exit 2; }
fi

FAB="$DEST/k8s/3vo-fabric"
[ -d "$FAB" ] || { say "missing $FAB"; exit 2; }
cd "$FAB" || exit 2
chmod +x ./*.sh 2>/dev/null

if ! command -v kubectl >/dev/null 2>&1; then
  say "== kubectl not found; installing to ~/.local/bin =="
  mkdir -p "$HOME/.local/bin"
  arch="$(uname -m)"
  case "$arch" in
    x86_64|amd64) ka=amd64 ;;
    aarch64|arm64) ka=arm64 ;;
    *) ka=amd64 ;;
  esac
  ver="$(curl -fsSL https://dl.k8s.io/release/stable.txt 2>/dev/null)"
  if [ -n "$ver" ] && curl -fsSL -o "$HOME/.local/bin/kubectl" \
       "https://dl.k8s.io/release/${ver}/bin/linux/${ka}/kubectl"; then
    chmod +x "$HOME/.local/bin/kubectl"
    export PATH="$HOME/.local/bin:$PATH"
    say "  installed kubectl ${ver} (${ka})"
  else
    say "  automatic install failed. Install kubectl manually, then re-run:"
    say "  https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/"
    exit 2
  fi
fi

if ! kubectl version --request-timeout=5s >/dev/null 2>&1; then
  say ""
  say "kubectl is installed but cannot reach a cluster."
  say "If minikube/k3s runs on Windows, point WSL at its kubeconfig:"
  say '  export KUBECONFIG="/mnt/c/Users/<YOUR_WINDOWS_USER>/.kube/config"'
  say "or copy it once:  mkdir -p ~/.kube && cp <that file> ~/.kube/config"
  say "Then re-run this script."
  exit 3
fi

if ! kubectl get ns "$NS" >/dev/null 2>&1; then
  say "== creating namespace $NS =="
  kubectl create namespace "$NS" || { say "could not create namespace $NS"; exit 2; }
fi

say ""
say "== installer dry run =="
./install.sh --dry-run
rc=$?
say ""
if [ "$rc" -eq 0 ]; then
  say "DRY RUN PASSED. Apply with:"
  say "  cd $FAB && ./install.sh --apply"
else
  say "DRY RUN FAILED (rc=$rc). See the messages above."
fi
exit "$rc"
