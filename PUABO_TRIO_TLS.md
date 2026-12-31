# PUABO:TRIO TLS — Merkle Engine Integration

PUABO TRIO manages DNS and TLS internally via the platform's Merkle-tree engine. There are no external ACME/Let's Encrypt dependencies.

Recommended operator workflow

- The Merkle engine should create a Kubernetes TLS secret in the `n3xus-activation` namespace when a certificate for `puabo.trio` / `puabo.trio.3vo` is ready. The secret must live in the same namespace as the Ingress (`n3xus-activation`); a referenced TLS secret cannot cross namespaces.
- Recommended secret name: `puabo-trio-tls` (operators may use a different name; if so, supply it to the watcher or patch command below).
- If the Merkle engine can only issue in `default`, copy the secret into `n3xus-activation`:
  `kubectl get secret puabo-trio-tls -n default -o yaml | sed 's/namespace: default/namespace: n3xus-activation/' | kubectl apply -f -`

To manually bind an existing TLS secret to the Ingress:

kubectl patch ingress puabo-trio-ingress -n n3xus-activation --type='merge' -p='{"spec":{"tls":[{"hosts":["puabo.trio","puabo.trio.3vo"],"secretName":"<SECRET_NAME>"}]}}'

To automatically wait for the secret and patch the Ingress, run the provided watcher script:

chmod +x puabo_deploy_artifacts/wait_and_patch_merkle.sh
./puabo_deploy_artifacts/wait_and_patch_merkle.sh

Environment variables for the watcher (optional):
- NAMESPACE: namespace holding the Ingress and secret (default: n3xus-activation)
- TIMEOUT_SECONDS: seconds to wait (default 600)
- INTERVAL: polling interval in seconds (default 5)
- PREFERRED_SECRET: preferred secret name (default: puabo-trio-tls)

Production host: `puabo.trio.3vo`. The Ingress manifest routes both `puabo.trio`
(local) and `puabo.trio.3vo` (production). For the production URL, run the
watcher with `TARGET_HOST=puabo.trio.3vo` so the TLS patch covers that host.
