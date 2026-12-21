# PUABO:TRIO TLS — Merkle Engine Integration

PUABO TRIO manages DNS and TLS internally via the platform's Merkle-tree engine. There are no external ACME/Let's Encrypt dependencies.

Recommended operator workflow

- The Merkle engine should create a Kubernetes TLS secret in the `default` namespace when a certificate for `puabo.trio` is ready.
- Recommended secret name: `puabo-trio-tls` (operators may use a different name; if so, supply it to the watcher or patch command below).

To manually bind an existing TLS secret to the Ingress:

kubectl patch ingress puabo-trio-ingress -n default --type='merge' -p='{"spec":{"tls":[{"hosts":["puabo.trio"],"secretName":"<SECRET_NAME>"}]}}'

To automatically wait for the secret and patch the Ingress, run the provided watcher script:

chmod +x puabo_deploy_artifacts/wait_and_patch_merkle.sh
./puabo_deploy_artifacts/wait_and_patch_merkle.sh

Environment variables for the watcher (optional):
- TIMEOUT_SECONDS: seconds to wait (default 600)
- INTERVAL: polling interval in seconds (default 5)
- PREFERRED_SECRET: preferred secret name (default: puabo-trio-tls)

Production host: `puabo.trio.3vo`. The Ingress manifest routes both `puabo.trio`
(local) and `puabo.trio.3vo` (production). For the production URL, run the
watcher with `TARGET_HOST=puabo.trio.3vo` so the TLS patch covers that host.
