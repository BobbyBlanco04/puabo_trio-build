# PUABO:TRIO Platform Stack

## 13 Ultra Services

beats-ultra | frame-ultra | canvas-ultra | voice-ultra | mind-ultra | build | flow-ultra | live-ultra | wealth-engine | social-ultra | chain-ultra | guardian-ultra | dao-ultra

## Architecture
K3s sovereign cluster | WasmEdge runtime | No Docker | No Let's Encrypt (TLS/DNS managed by PUABO Merkle-tree engine) | N3X native token | 15 smart contracts

## TLS / DNS (important)
- TLS/DNS: PUABO Merkle-tree engine (internal). No external ACME / Let's Encrypt.
- Recommended Kubernetes TLS secret name for platform ingress: `puabo-trio-tls`.
- Ingress manifest in repo includes a placeholder TLS block; operators should patch the Ingress to reference the Merkle-created secret when it appears (see `PUABO_TRIO_TLS.md`).
