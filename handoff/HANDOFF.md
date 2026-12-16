# HANDOFF — Sovereign Quantum Merkle Fabric (for the reviewing agent)

This bundle is the ingest package for the ChatGPT agent to review and continue the
build. It is self-contained and verifiable offline.

## What this is
A first-principles, zero-third-party-dependency cryptographic core plus the Phase 0
specification decisions for the Sovereign Quantum Merkle-Tree DNS/SSL/Email Fabric.
All shipped code is pure Python with no third-party imports. OpenSSL and hashlib are
used **only** as test oracles in `sovereign_crypto/kat.py`.

## Verify in 3 commands
```bash
cd <unpacked root>
python3 -m sovereign_crypto.kat          # expect: RESULT: PASS=69 FAIL=0
python3 - <<'PY'
import json,hashlib,os
d=json.load(open("SOVEREIGN_CRYPTO_KERNEL_LOCK.json"))
for rel,h in d["files"].items():
    got=hashlib.sha512(open(os.path.join("sovereign_crypto",rel),"rb").read()).hexdigest()
    assert got==h, rel
print("crypto seal OK", d["merkle_root"][:16], d["file_count"], "files")
PY
```
Requires Python 3.10+ and OpenSSL 3.5+ (for the interop checks; the shipped code does
not need OpenSSL).

## Verified status
- Shipped: CRC32C, SHA-256/384/512, SHAKE-128/256, SHA3-256/512, HMAC-SHA256/512,
  ChaCha20-Poly1305, AES-256-GCM, X25519, Ed25519, ML-KEM-768, ML-DSA-44/65/87.
- ML-KEM-768: OpenSSL interop (encap by OpenSSL → decap by us).
- ML-DSA-65: keygen byte-identical to OpenSSL; 44/65/87 verify both directions.
- Test suite: 69/69 pass.
- Seals: `SOVEREIGN_CRYPTO_KERNEL_LOCK.json` (7 files, merkle `0a4b6a6d…`),
  `N3XUS_ULTRA_KERNEL_LOCK.json` (17 files, merkle `540bab60…`).

## Not done (do not claim otherwise)
- **SLH-DSA (FIPS 205)** — the last crypto primitive. Build it next with the same gate:
  KAT + OpenSSL interop both directions. Do not mark complete on self-test alone.
- Phases 1.2–6 (Merkle verifier, MTC\x01/CRDT\x01 serializers, `mtcd`, PKCS#11 CA,
  DNS, TLS/mail, TUN/CRDT/WASM, telemetry, QUIC/BGP/VRRP).

## Binding constraints (from `GAP_CLOSURE_ADDENDUM.md`)
1. Zero third-party code dependencies; only libc/kernel + PKCS#11 C-ABI.
2. N3X:COD3R pipeline: synthesize → KAT/oracle gate → constant-time review → symbol audit.
3. No fabricated completion. Acceptance requires external-oracle interop, not just
   self-consistency.
4. Two-layer browser trust (WebPKI transport + MTC payload).
5. Compact `MTC\x01` proof transport; custom Merkle leaf format.

## Suggested next actions for the agent
1. Ingest `handoff/MANIFEST.json`; verify the two merkle roots and file hashes.
2. Run `python3 -m sovereign_crypto.kat`.
3. Implement SLH-DSA-SHAKE-128s (or SHA2-128s) and gate on OpenSSL interop.
4. Proceed to Phase 1.2 (RFC 9162-rules Merkle verifier + C2SP checkpoints).
5. Keep every wire schema, state machine, compliance table, DR runbook, and SLO intact.

## Repository state
- Git: no commits yet; all files untracked. A branch and PR body are prepared
  (`handoff/PR_BODY.md`). Pushing requires a live GitHub token; the previous `ghu_`
  token is expired (401).
