# Phase 1.1 Status — Sovereign Crypto Core

Build order: **(A) Gap-Closure Addendum → (B) Phase 1.1 → Phase 1.1b (ML-DSA).**
N3X:COD3R pipeline: synthesize → KAT/OpenSSL-oracle gate → constant-time review → symbol audit.

## Shipped and verified (pure Python, zero third-party imports)

| Primitive | Standard | Validation |
|---|---|---|
| CRC32C | Castagnoli | vector `123456789 → E3069283` |
| SHA-256 / 384 / 512 | FIPS 180-4 | vs hashlib |
| SHAKE-128 / 256 | FIPS 202 | vs hashlib |
| SHA3-256 / 512 | FIPS 202 | vs hashlib |
| HMAC-SHA256 / 512 | RFC 2104 | vs hmac |
| ChaCha20-Poly1305 | RFC 8439 | §2.8.2 vector |
| AES-256-GCM | FIPS 197 / SP 800-38D | FIPS-197 + NIST GCM vectors |
| X25519 | RFC 7748 | Alice/Bob/shared vectors |
| Ed25519 | RFC 8032 | vectors 1 and 2 |
| ML-KEM-768 | FIPS 203 | sizes, roundtrip, implicit rejection, **OpenSSL interop** |
| ML-DSA-44 / 65 / 87 | FIPS 204 | sizes, sign/verify, tamper-reject, **OpenSSL interop both directions** |

ML-DSA-65 keygen is **byte-identical** to OpenSSL for the same seed; all three sets
verify OpenSSL signatures and are verified by OpenSSL.

## Test result
`python3 -m sovereign_crypto.kat` → **PASS=96 FAIL=0** (multiple randomized
iterations per ML-DSA set; OpenSSL interop included).
Includes ML-KEM and ML-DSA OpenSSL interop checks.

## Seal
`SOVEREIGN_CRYPTO_KERNEL_LOCK.json` — 7 files, merkle `0a4b6a6d6f15ffc7…`.

## Bugs fixed during interop (recorded, not hidden)
- η-sampler re-processed SHAKE buffer without reset (duplicated coefficients).
- `t0` encoded as biased `2¹³ − t0` (two's-complement mis-decoded `+4096` as
  `−4096`, an exact 8192 error; caught by multi-iteration randomized testing).
- ExpandA used SHAKE256 instead of SHAKE128.
- RejNTTPoly missing the 23-bit mask (`& 0x7FFFFF`) before `< q`.
- pk/sk layout aligned to reference (`ρ‖t1`, `ρ‖K‖tr‖s1‖s2‖t0`).

## Pending — Phase 1.1c (last primitive)
- SLH-DSA (FIPS 205). Will be built with the same gate: OpenSSL interop both
  directions + KAT. Not marked complete until OpenSSL verifies our signatures and
  we verify OpenSSL's.

## Remaining phases (queued)
1.2 Merkle verifier · 1.3 MTC\x01 / CRDT\x01 serializers · 1.4 `mtcd` ·
Phase 2 PKCS#11 CA + DNS · Phase 3 TLS/mail · Phase 4 TUN/CRDT/WASM ·
Phase 5 telemetry/rollover · Phase 6 QUIC/BGP/VRRP.
