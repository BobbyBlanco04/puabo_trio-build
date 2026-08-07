# The Launch Command - Hand This To Your Team

Note: TLS and DNS are managed by PUABO's Merkle-tree engine. Ensure the Ingress is patched to use the TLS secret created by the Merkle engine (recommended secret name: `puabo-trio-tls`).

```bash
puabo trio --launch FULL_STACK \
  --env PRODUCTION \
  --chain PUABO_CHAIN \
  --token N3X \
  --balance 9000000000000000 \
  --founder 'Robert White' \
  --mode SOVEREIGN \
  --edition ULTRA \
  --verse-continents 9 \
  --founding-creatives OPEN \
  --mind-suite FULL \
  --live-scale MAX \
  --guardian ON \
  --dao ACTIVE \
  --royalties PERPETUAL \
  --timestamp NOW
```
