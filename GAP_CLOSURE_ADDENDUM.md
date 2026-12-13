# Gap-Closure Addendum — Sovereign Quantum Merkle Fabric (Phase 0)

Status: **DECIDED** (not flagged). These are binding resolutions for the blueprint.
Owner may override any line; otherwise Phase 1.1 proceeds under these decisions.

## A1. N3X:COD3R execution contract (was undefined)
N3X:COD3R is defined operationally as the **deterministic build-and-verify pipeline**:
1. synthesize source (pure, no third-party imports),
2. compile/load with only libc + kernel syscalls (+ PKCS#11 C-ABI for HSM),
3. gate every primitive on published KAT/ACVP vectors and cross-oracle checks,
4. constant-time review for secret-dependent paths,
5. binary symbol-table audit (`ldd`/`nm`) proving zero third-party shared libs.
A milestone is "N3X:COD3R-complete" only when steps 1–5 pass. The language/runtime
is the agent's own synthesis target; there is no external compiler dependency.

## A2. Browser trust model (was contradictory)
Two layers, explicitly:
- **Transport:** the public edge terminates TLS with a **WebPKI-trusted certificate**
  (the one sanctioned external trust anchor). This is unavoidable for global browsers.
- **Payload:** `X-Sovereign-MTC-Proof` is verified by the WASM Service Worker against
  pinned 2-of-3 witness keys. MTC is the *payload* trust, not the TLS root.
Private-CA-only browsing is out of scope (would require client trust-store install).

## A3. Proof transport (header too large)
`MTC\x01` is **not** placed whole in one header. Decision:
- Default: `X-Sovereign-MTC-Proof` carries a **compact descriptor** (LeafIndex, TreeSize,
  Timestamp, AlgID, PathCount) ≤ 256 bytes; the full audit path + TBSCertificate are
  fetched from `/tiles/` or sent as a **binary HTTP trailer**/sidecar on demand.
- Hard caps: `PathCount ≤ 40`, `LeafLen ≤ 4096`; reject beyond.
- WebSocket/WebTransport use the binary prefix frame (unchanged).

## A4. Merkle leaf format (RFC 9162 deviation)
Decision: the log is a **custom C2SP-aligned Merkle log**, leaf hash =
`SHA-256(0x00 || TBSCertificate)`, node = `SHA-256(0x01 || L || R)`. The RFC 9162
*interop* claim is dropped; we keep RFC 9162 **hashing rules** and C2SP `tlog-tiles`
*transport*, not CT `MerkleTreeLeaf` compatibility. Documented as a deliberate deviation.

## A5. Protocol scope (missing milestones)
Phase 1.1–5 cover the crypto core, Merkle, PKCS#11 CA, DNS/DNSSEC, TLS 1.3, SMTP/IMAP/JMAP,
CMS/S/MIME, TUN mesh, CRDT, WASM. **Deferred to Phase 6 (explicitly out of 1–5):**
HTTP/2, HTTP/3 (QUIC), WebSocket, WebTransport, BGP/BFD, VRRP. They are declared as
Phase 6 deliverables, not silently dropped.

## A6. Signing throughput
Leaf response signing uses **software keys in a locked process** (mlock + zeroize),
not per-request HSM `C_Sign`. HSM holds only root/subtree cosigner keys (low frequency).
Bulk audit uses **Merkle-batched signing** (one ML-DSA signature per checkpoint).

## A7. Replay & downgrade (closed)
- Response proof binds `Nonce` (16B) + `Timestamp`; verifier enforces ±120 s window and a
  replay cache keyed by `(LeafIndex, Nonce)`.
- TLS: if `X25519MLKEM768` is not negotiated, the connection is **rejected** (no classical
  fallback); `tls_handshake_pqc_kem_total{classical}` must stay 0.

## A8. Verification gates (added to acceptance)
A primitive is accepted only with: NIST ACVP/KAT vectors, a second independent oracle
(hashlib/OpenSSL CLI where applicable), Wycheproof-style negative vectors, and
constant-time review. Symbol-table audit is necessary, not sufficient.

## A9. Citations to confirm before wire freeze
DNSSEC Alg 18 = ML-DSA-44; RFC 9882 (ML-DSA in CMS); RFC 9936 (ML-KEM in CMS);
`id-alg-mtcProof` OID; `AlgID 0x12` = ML-DSA-65; `X25519MLKEM768` codepoint (0x11EC).
Until confirmed, enums live in one `constants.py` and are treated as provisional.

## A10. Canonical signature bytes (was ambiguous)
Signed message = `len-prefixed` fields:
`SHA-256( "SOVEREIGN-MTC-RESP-V1" || u32le(len(Method))||Method || u32le(len(Path))||Path
|| u64be(Timestamp) || u64be(Nonce_hi)||u64be(Nonce_lo) || BodySHA256 )`.
No NUL delimiters; lengths are explicit. This replaces both §3D and §4A renderings.
