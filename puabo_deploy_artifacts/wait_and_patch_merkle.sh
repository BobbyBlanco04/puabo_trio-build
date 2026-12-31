#!/usr/bin/env bash
# wait_and_patch_merkle.sh
# Watch for a Kubernetes TLS secret for puabo.trio and patch the Ingress when found.
# Usage:
#   chmod +x wait_and_patch_merkle.sh
#   ./wait_and_patch_merkle.sh      # runs for up to 600s by default

set -euo pipefail
SECONDS=0
TIMEOUT_SECONDS=${TIMEOUT_SECONDS:-600}
INTERVAL=${INTERVAL:-5}
NAMESPACE=${NAMESPACE:-n3xus-activation}
INGRESS_NAME=${INGRESS_NAME:-puabo-trio-ingress}
PREFERRED_SECRET=${PREFERRED_SECRET:-puabo-trio-tls}
TARGET_HOST=${TARGET_HOST:-puabo.trio}
HOST_RE=${TARGET_HOST//./\\.}

end=$((SECONDS + TIMEOUT_SECONDS))

echo "Waiting up to ${TIMEOUT_SECONDS}s for a TLS secret for ${TARGET_HOST} in namespace ${NAMESPACE}..."
while [ $SECONDS -lt $end ]; do
  # Prefer the well-known secret name first
  if kubectl get secret "${PREFERRED_SECRET}" -n "${NAMESPACE}" >/dev/null 2>&1; then
    SECRET_NAME="${PREFERRED_SECRET}"
  else
    SECRET_NAME=""
    if ! command -v openssl >/dev/null 2>&1; then
      echo "openssl not found; cannot inspect secret certificates" >&2
    else
      for s in $(kubectl get secrets -n "${NAMESPACE}" --field-selector type=kubernetes.io/tls -o jsonpath='{range .items[*]}{.metadata.name} {"\n"}{end}' 2>/dev/null || true); do
        if kubectl get secret "$s" -n "${NAMESPACE}" -o jsonpath='{.data.tls\.crt}' 2>/dev/null | base64 -d 2>/dev/null | openssl x509 -noout -text 2>/dev/null | grep -qE "DNS:${HOST_RE}(,|$)"; then
          SECRET_NAME="$s"
          break
        fi
      done
    fi
  fi

  if [ -n "$SECRET_NAME" ]; then
    echo "Found TLS secret: $SECRET_NAME — patching Ingress ${INGRESS_NAME}..."
    kubectl patch ingress "${INGRESS_NAME}" -n "${NAMESPACE}" --type='merge' -p "{\"spec\":{\"tls\":[{\"hosts\":[\"${TARGET_HOST}\"],\"secretName\":\"${SECRET_NAME}\"}]}}"
    echo "Ingress patched to use secret: $SECRET_NAME"
    exit 0
  fi

  sleep ${INTERVAL}
done

echo "Timeout (${TIMEOUT_SECONDS}s) waiting for TLS secret for ${TARGET_HOST}." >&2
exit 2
