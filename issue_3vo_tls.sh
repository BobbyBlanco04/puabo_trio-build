#!/usr/bin/env bash
# Issues an internal TLS certificate for 3vo.online (and www) inside the
# cluster and binds it to the Ingress. No external CA, no manual step.
# Idempotent and non-destructive: if the secret already exists (e.g. issued by
# an internal CA), it is left untouched.
#
#   bash issue_3vo_tls.sh
set -u

NS="${NS:-n3xus-activation}"
ING="${ING:-puabo-trio-ingress}"
SECRET="${SECRET:-3vo-online-tls}"
SAN="${SAN:-DNS:3vo.online,DNS:www.3vo.online,DNS:puabo.trio,DNS:puabo.trio.3vo,DNS:localhost,IP:127.0.0.1,IP:172.30.111.31}"
say() { printf '%s\n' "$*"; }

if kubectl -n "$NS" get secret "$SECRET" >/dev/null 2>&1; then
  say "  [ok] $SECRET already exists (left untouched)"
else
  command -v openssl >/dev/null || { say "openssl not found"; exit 2; }
  tmp="$(mktemp -d)"
  if ! openssl req -x509 -newkey rsa:2048 -nodes -days 825 \
      -keyout "$tmp/tls.key" -out "$tmp/tls.crt" \
      -subj "/CN=3vo.online" -addext "subjectAltName=$SAN" >/dev/null 2>&1; then
    say "  [FAIL] openssl could not create the certificate"
    rm -rf "$tmp"
    exit 1
  fi
  kubectl -n "$NS" create secret tls "$SECRET" \
    --cert="$tmp/tls.crt" --key="$tmp/tls.key" \
    --dry-run=client -o yaml | kubectl apply -f -
  rm -rf "$tmp"
  say "  [ok] created $SECRET with SANs: $SAN"
fi

kubectl -n "$NS" patch ingress "$ING" --type=merge \
  -p "{\"spec\":{\"tls\":[{\"hosts\":[\"3vo.online\",\"www.3vo.online\"],\"secretName\":\"$SECRET\"},{\"hosts\":[\"puabo.trio\",\"puabo.trio.3vo\"],\"secretName\":\"puabo-trio-tls\"}]}}" \
  && say "  [ok] ingress TLS bound (3vo.online -> $SECRET, puabo hosts -> puabo-trio-tls)"
