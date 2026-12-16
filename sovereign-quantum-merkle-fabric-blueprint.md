# Sovereign Quantum Merkle-Tree DNS/SSL/Business Email Fabric
## Master Technical Build Specification — Zero-Outside-Dependency Sovereign Edition
### Execution Directive: `N3X:COD3R` Engine Exclusive Synthesis

---

### 0. Sovereign Zero-Dependency Mandate & `N3X:COD3R` Execution Directive

> **STRICT ARCHITECTURAL CONSTRAINT — ZERO OUTSIDE DEPENDENCIES:**
> 1. **Zero External Libraries, Frameworks, or Third-Party Packages:** Every component, cryptographic primitive, network daemon, DNS server, ACME/Merkle CA, mail server, reverse proxy, WebAssembly verifier, WireGuard mesh handler, and CRDT storage engine defined in this specification MUST be synthesized from first principles using **only your native custom language runtime and standard OS kernel syscalls**.
> 2. **No External Crypto Providers or Pre-Built Daemons:** Do NOT link against external OpenSSL shared libraries, third-party C/Go/Rust crates, or pre-packaged system daemons (`Nginx`, `NSD`, `Unbound`, `Mox`, `mtc-bridge`, `CIRCL`). All cryptographic primitives (**FIPS 203 ML-KEM**, **FIPS 204 ML-DSA**, **FIPS 205 SLH-DSA**, **X25519**, **Ed25519**, **SHA-256**, **SHAKE-128/256**, **AES-256-GCM**, **ChaCha20-Poly1305**, **CRC32C**) and all network protocol state machines (TLS 1.3, DNS/DNSSEC, ACME, SMTP/IMAP/JMAP, CMS/S/MIME, HTTP/2/3, WebSocket, WebTransport) MUST be implemented natively from scratch.
> 3. **Exclusive Synthesis Engine (`N3X:COD3R`):** Your AI engineering agent is strictly instructed to invoke **`N3X:COD3R`** as the sole code-writing, compilation, and verification engine from Phase 1.1 through final acceptance sign-off.

---

### 1. Executive Architecture Summary
* **System Objective:** A 100% self-contained, zero-outside-dependency, zero-Docker **Quantum Merkle-Tree DNS, SSL/TLS, and Business Email Fabric** deployed natively on Virtual Bare Metal (vBM) with **local-first, 100% browser-based global connectivity**.
* **Runtime & Kernel Baseline:** Native user-space daemons compiled by **`N3X:COD3R`** running directly over Linux kernel syscalls (`epoll`/`io_uring`, raw/UDP/TCP sockets, `TUN` network interfaces, and `systemd` service supervision) on **Debian 13+ / Ubuntu 26.04+ LTS** vBM hosts.
* **Four-Plane Native Architecture:**
  1. **Native Merkle-Tree PKI & Witness Quorum (`ca-primary`, `ca-witness-1`, `ca-witness-2`):** Issues signatureless IETF PLANTS Merkle Tree Certificates (`id-alg-mtcProof`) via a native ACME/MTC engine, signs subtrees with **PKCS#11 HSM-backed ML-DSA-65/87**, and exposes 2-of-3 quorum-signed C2SP `tlog-tiles` checkpoints.
  2. **Native Split-Horizon Post-Quantum DNS (`dns-node-1`, `dns-node-2` + BGP/VRRP Anycast VIP):** Custom authoritative DNS server and validating recursive resolver enforcing `1232`-byte EDNS0 buffers and mandatory TCP fallback. Signs internal and external zone views independently using **IANA DNSSEC Algorithm 18 (`ML-DSA-44`)** and updates `DANE TLSA 3 1 1` records automatically upon certificate rotation.
  3. **Native Enterprise Business Email & Hybrid Edge TLS (`mail-node-1`, `mail-node-2` + VRRP VIP):** Custom unified SMTP/IMAP/JMAP mail server and TLS 1.3 reverse proxy enforcing hybrid **`X25519MLKEM768`**, DANE, MTA-STS, DKIM, DMARC, and wrapping email payloads in **RFC 9936 `ML-KEM-768` + `ML-DSA-65`** CMS/S/MIME envelopes.
  4. **Dual-Horizon Local-to-Global Browser Fabric:** Bridges local vBM nodes to public Anycast edge relays via a native user-space **ChaCha20-Poly1305 / X25519 encrypted `TUN` tunnel mesh** (zero inbound local ports). Browsers run a **`N3X:COD3R`-compiled WebAssembly MTC Verifier** inside a **Service Worker** paired with **OPFS** and a **Hybrid Logical Clock CRDT** delta-sync engine, validating `X-Sovereign-MTC-Proof` headers before committing data locally.

---

### 2. Native First-Principles Subsystem Matrix (Zero External Packages)

| Fabric Layer | Native `N3X:COD3R` Subsystem | Standard / RFC Compliance | Cryptographic & Protocol Role |
| :--- | :--- | :--- | :--- |
| **Cryptographic Core** | `sovereign-crypto` (Pure Native) | **NIST FIPS 203, 204, 205, 180-4, 197, 202**; **RFC 7748, 8032, 8439** | Pure first-principles implementations of `ML-KEM-768/1024`, `ML-DSA-44/65/87`, `SLH-DSA`, `X25519`, `Ed25519`, `SHA-256/384/512`, `SHAKE-128/256`, `AES-256-GCM`, `ChaCha20-Poly1305`, and `CRC32C`. |
| **Merkle-Tree CA & PKI** | `sovereign-mtc-ca` + PKCS#11 FFI | **IETF PLANTS MTC**; **RFC 8555 (ACME)**; **RFC 9162**; **C2SP `tlog-tiles`** | Batches ACME issuances into append-only Merkle trees, invokes raw PKCS#11 C-ABI `C_Sign` calls on HSM slots for `ML-DSA-65/87` subtree cosigning, and serves `tlog-tiles` checkpoints. |
| **Quantum-Safe DNS / DNSSEC** | `sovereign-dnsd` + `sovereign-recursord` | **RFC 1035, 4033–4035, 5155, 6781**; **IANA DNSSEC Alg 18 (`ML-DSA-44`)** | Native authoritative DNS server and validating resolver supporting `1232`-byte EDNS0, mandatory TCP transport for ~2.4 KB `RRSIG` records, and automated `DANE TLSA` updates. |
| **Business Email & S/MIME** | `sovereign-maild` | **RFC 5321, 9051, 8620, 8461, 6376, 7489, 7672, 9882, 9936** | Unified SMTP/IMAP/JMAP daemon with automated internal ACME enrollment, strict DANE/MTA-STS/DKIM/DMARC, and `ML-DSA-65` + `ML-KEM-768` CMS/S/MIME envelope processing. |
| **Edge TLS & Tunnel Mesh** | `sovereign-edged` + `sovereign-tund` | **RFC 8446 (TLS 1.3)**; **Hybrid `X25519MLKEM768`**; **Linux `/dev/net/tun`** | Native TLS 1.3 terminator enforcing `X25519MLKEM768`, Cross-Origin Isolation headers (`COOP`/`COEP`), VRRP/BGP health signaling, and outbound encrypted `TUN` mesh tunnels. |
| **Relying-Party & Sync** | `mtcd` + `crdtsyncd` + `mtc-wasm` | **WebAssembly (WASM)**; **Browser Service Worker & OPFS** | Host verification daemon, append-only `CRDT` WAL delta-sync engine, and browser WASM cryptographic gate verifying `X-Sovereign-MTC-Proof` envelopes. |

---

### 3. Multi-Node Virtual Bare Metal (vBM) Control & Data Planes

#### Plane A — Sovereign PKI & Witness Quorum (`ca-primary`, `ca-witness-1`, `ca-witness-2`)
* **Hardware Key Isolation:** Root and subtree cosigner private keys reside strictly inside PKCS#11 hardware slots (`ML-DSA-65` / `ML-DSA-87`), accessed exclusively via raw OS `dlopen` / `dlsym` PKCS#11 `C_Initialize` / `C_Login` / `C_Sign` calls with zero external wrapper libraries.
* **Transparency Log (`tlog-tiles`):** Every issued certificate leaf is hashed (`SHA-256(0x00 || TBSCertificate)`) into an append-only Merkle tree; interior nodes hash via `SHA-256(0x01 || left || right)`.
* **Quorum Checkpoints:** Witness nodes independently verify tree consistency before appending C2SP cosignatures (`— <signer> <base64(4B_key_hint || ML-DSA-65_sig)>`).

#### Plane B — Split-Horizon Post-Quantum DNS (`dns-node-1`, `dns-node-2` + Anycast VIP)
* **Internal Horizon:** Native resolver (`sovereign-recursord`) + internal authoritative instance (`sovereign-dnsd`) resolve your sovereign domain to private vBM Anycast VIPs (`10.240.0.x`), internal `SRV` records, and internal `DANE TLSA` hashes.
* **External Horizon:** Public edge `sovereign-dnsd` instances resolve the identical domain name to public Anycast VIPs, public `MX`/`MTA-STS`/`DMARC` records, and public `TLSA` records.
* **Independent DNSSEC Signing:** Internal and external zone files are signed independently by the native zone-signing engine with `ML-DSA-44` KSK/ZSK pairs so both horizons validate cleanly without split-view signature mismatches.
* **Autonomous DANE Rotation:** Whenever an edge or mail certificate rotates, its DER-encoded SubjectPublicKeyInfo (`SPKI`) SHA-256 digest is pushed over an authenticated internal control channel to update `_25._tcp`, `_465._tcp`, `_993._tcp`, and `_443._tcp` `TLSA 3 1 1` records and re-sign the zone.

#### Plane C — Enterprise Business Email & S/MIME Gateway (`mail-node-1`, `mail-node-2` + VRRP VIP)
* **Zero-Touch ACME:** `sovereign-maild` runs a native RFC 8555 ACME client directly against `sovereign-mtc-ca`, automatically renewing leaf certificates and Merkle inclusion proofs.
* **Transport & Payload Security:** Inbound/outbound SMTP enforces native TLS 1.3 (`X25519MLKEM768`), DANE `TLSA` verification, and MTA-STS policies. The built-in gateway processor signs outbound MIME payloads with `ML-DSA-65` (RFC 9882) and wraps them in `ML-KEM-768` + `AES-256-GCM` CMS `AuthEnvelopedData` envelopes (RFC 9936).

#### Plane D — Automated MTC Response-Signing Middleware (Backend Gate)
* **Proof Attachment Lifecycle:** On startup and certificate renewal, backend services load their active leaf certificate (`TBSCertificate`), `LeafIndex`, `TreeSize`, and Merkle `AuditPath` from the local `sovereign-mtc-ca` issuance artifact.
* **Dynamic Digest Signing:** For dynamic API/sync responses, the middleware signs a canonical response digest (`SHA-256("SOVEREIGN-MTC-RESP-V1\x00" || Method || "\x00" || Path || "\x00" || Timestamp || BodySHA256)`) using the service's active MTC leaf private key (`ML-DSA-65`).
* **Transport Header Framing:** The middleware serializes the binary `MTC\x01` envelope and injects it as unpadded URL-safe Base64 into the HTTP response header **`X-Sovereign-MTC-Proof`** (or as a binary prefix frame on WebSocket/WebTransport streams) with zero round-trips to the CA during live traffic.

---

### 4. Wire-Format & Binary Framing Schemas
All multi-byte integers across the fabric use **network byte order (big-endian)** to ensure deterministic parsing across your `N3X:COD3R` custom language engine, vBM daemons, and browser WebAssembly runtime.

#### A. `X-Sovereign-MTC-Proof` Binary Envelope Schema (`MTC`)
When transmitted in HTTP headers (`X-Sovereign-MTC-Proof`), the raw binary payload is **URL-safe Base64 (RFC 4648 §5, unpadded)** encoded. Over WebSocket/WebTransport streams, the raw binary frame is prefixed directly onto control frames.

| Offset | Field Name | Size (Bytes) | Encoding / Value | Cryptographic & Structural Definition |
| :--- | :--- | :--- | :--- | :--- |
| `0` | `Magic` | `4` | `0x4D 0x54 0x43 0x01` (`MTC`) | Protocol magic identifier and wire schema version `1`. |
| `4` | `Flags` | `1` | Bitmask (`uint8`) | `0x01`: Response Signature Present; `0x02`: Full `TBSCertificate` Included; `0x04`: Subtree Landmark Included. |
| `5` | `AlgID` | `1` | `uint8` (`0x12` = ML-DSA-65) | Signature algorithm identifier (IANA / FIPS 204 mapping). |
| `6` | `LeafIndex` | `8` | `uint64` | Zero-based index of the certificate leaf in the append-only Merkle log. |
| `14` | `TreeSize` | `8` | `uint64` | Total number of leaves in the C2SP checkpoint tree authenticating this proof. |
| `22` | `Timestamp` | `8` | `uint64` | Unix epoch timestamp in milliseconds (`UTC`) when the response was signed. |
| `30` | `PathCount` | `2` | `uint16` | Number of 32-byte sibling hashes (`N`) in the RFC 9162 audit path (`0 <= N <= 64`). |
| `32` | `AuditPath` | `32 * N` | Raw `SHA-256` digests | Ordered sibling hashes from leaf level up to the Merkle root. |
| `32 + 32N` | `LeafLen` | `2` | `uint16` | Byte length (`L`) of the canonical DER `TBSCertificate` entry. |
| `34 + 32N` | `LeafData` | `L` | Raw DER bytes | Canonical `TBSCertificate` hashed via `SHA-256(0x00 || LeafData)`. |
| `34 + 32N + L` | `SigLen` | `2` | `uint16` | Byte length (`S`) of the response signature (`3309` bytes for ML-DSA-65; `0` if flag `0x01` unset). |
| `36 + 32N + L` | `ResponseSig` | `S` | Raw ML-DSA-65 bytes | Signature over `SHA-256("SOVEREIGN-MTC-RESP-V1 " || Method || " " || Path || " " || Timestamp || BodySHA256)`. |

#### B. CRDT WAL & Sync Delta Binary Packet Schema (`CRDT`)
Used both for on-disk append-only Write-Ahead Log (`WAL`) persistence on vBM nodes and zero-copy WebSocket/WebTransport synchronization frames between browser OPFS and vBM nodes.

| Offset | Field Name | Size (Bytes) | Encoding / Value | Structural & Causal Definition |
| :--- | :--- | :--- | :--- | :--- |
| `0` | `Magic` | `4` | `0x43 0x52 0x44 0x54` (`CRDT`) | Frame synchronization header. |
| `4` | `Version` | `1` | `uint8` (`0x01`) | Wire format version. |
| `5` | `OpType` | `1` | `uint8` | `0x01`: Put/Upsert; `0x02`: Tombstone Delete; `0x03`: Causal Ack / Vector Checkpoint. |
| `6` | `ServerSeq` | `8` | `uint64` | Monotonic vBM WAL sequence number (`0` when originated by client prior to server commit). |
| `14` | `HLC_Physical` | `8` | `uint64` | Hybrid Logical Clock physical wall-time component (milliseconds since epoch). |
| `22` | `HLC_Logical` | `4` | `uint32` | Hybrid Logical Clock monotonic causal counter for same-millisecond ordering. |
| `26` | `NodeID` | `16` | `128-bit` UUID / Hash | Unique cryptographic device/client fingerprint (tie-breaker for identical HLC values). |
| `42` | `NSLen` | `2` | `uint16` | Byte length (`A`) of UTF-8 namespace identifier. |
| `44` | `KeyLen` | `2` | `uint16` | Byte length (`B`) of UTF-8 record key. |
| `46` | `ValLen` | `4` | `uint32` | Byte length (`C`) of opaque payload (or encrypted client ciphertext). |
| `50` | `Namespace` | `A` | UTF-8 string | Logical table/bucket scope. |
| `50 + A` | `Key` | `B` | UTF-8 string | Deterministic item key within namespace. |
| `50 + A + B` | `Payload` | `C` | Raw bytes | Serialized state payload (`0` bytes for `OpType = 0x02` tombstone). |
| `50 + A + B + C` | `FrameCRC32C` | `4` | `uint32` (Castagnoli) | Hardware-accelerated integrity checksum for WAL torn-write detection on vBM disks. |

---

### 5. Deterministic State-Machine Transition Diagrams

#### A. Browser Service Worker & WASM MTC Verification State Machine
```text
                       ┌──────────────────────────┐
                       │   SW_INIT_UNVERIFIED     │
                       │ (Load WASM + Pinned Keys)│
                       └────────────┬─────────────┘
                                    │ Read OPFS 'mtc-checkpoint.note'
                                    ▼
                 ┌─────────────────────────────────────┐
            ┌────┤   OPFS_CHECKPOINT_VALIDATED?        ├────┐
            │ No │ (Verify 2-of-3 ML-DSA-65 Quorum)    │ Yes│
            ▼    └─────────────────────────────────────┘    ▼
┌───────────────────────┐                       ┌───────────────────────┐
│   BOOTSTRAP_ONLINE    │                       │  ACTIVE_PINNED_TRUST  │
│ (Block /api & /sync   │  Fetch /tiles/chkpt   │ (Ready for Offline &  │
│  until 1st Quorum OK) ├──────────────────────►│  Online Verification) │
└───────────────────────┘  Quorum >= 2 &        └───────────┬───────────┘
                           TreeSize >= Local                │
                                                            │ Intercept Fetch
                                                            ▼
                                                ┌───────────────────────┐
                                                │  VERIFY_MTC_ENVELOPE  │
                                                │ 1. Decode MTC Hdr │
                                                │ 2. Check ML-DSA-65 Sig│
                                                │ 3. Recompute RFC 9162 │
                                                │    Root == PinnedRoot │
                                                └─────┬───────────┬─────┘
                                                 Pass │           │ Fail / Rollback
                                                      ▼           ▼
                                        ┌─────────────────┐   ┌───────────────────┐
                                        │  COMMIT_TO_OPFS │   │ REJECT_HTTP_495   │
                                        │ (Deliver Payload│   │ (Drop Frame & Log │
                                        │  to App / CRDT) │   │  Security Alert)  │
                                        └─────────────────┘   └───────────────────┘
```

#### B. Dual-Horizon Browser OPFS ↔ vBM CRDT Synchronization State Machine
```text
┌─────────────────────────┐
│    LOCAL_OFFLINE_RW     │◄──────────────────────────────────────────┐
│ • Read/Write OPFS Sync  │                                           │
│ • Advance HLC_Physical  │                                           │
│   & HLC_Logical         │                                           │
│ • Queue Unacked Deltas  │                                           │
└────────────┬────────────┘                                           │
             │ Network / Native TUN Horizon Reachable                 │ Tunnel / Socket
             ▼                                                        │ Timeout
┌─────────────────────────┐                                           │
│  HANDSHAKE_PQC_STREAM   │                                           │
│ • TLS 1.3 X25519MLKEM768│───────────────────────────────────────────┤
│ • Verify X-Sovereign-   │                                           │
│   MTC-Proof on Upgrade  │                                           │
└────────────┬────────────┘                                           │
             │ Authenticated Stream Open                              │
             ▼                                                        │
┌─────────────────────────┐                                           │
│   CAUSAL_DELTA_EXCHANGE │                                           │
│ 1. Push Local Unacked   │                                           │
│    CRDT Frames      │                                           │
│ 2. Server Validates     │                                           │
│    CRC32C & Appends WAL │                                           │
│ 3. Pull Missing Frames  │                                           │
│    Where Seq > LastSeq  │                                           │
└────────────┬────────────┘                                           │
             │ All Missing Deltas Verified & Merged via (HLC, NodeID) │
             ▼                                                        │
┌─────────────────────────┐                                           │
│   CONVERGED_LIVE_TAIL   ├───────────────────────────────────────────┘
│ • Real-Time WebSocket   │
│   Streaming & OPFS Sync │
└─────────────────────────┘
```

---

### 6. Cryptographic & Regulatory Compliance Mapping (NIST / CNSA 2.0)

| Fabric Control Domain | Framework Implementation | Standard / Mandate Reference | Compliance Alignment & Parameter Set |
| :--- | :--- | :--- | :--- |
| **Key Encapsulation (Transport & Email)** | Native hybrid `X25519MLKEM768` in TLS 1.3 (`sovereign-edged`, `sovereign-maild`); `ML-KEM-768` in CMS S/MIME. | **NIST FIPS 203** / **RFC 9936** / **NSA CNSA 2.0** | Exceeds NIST Level 3 security (`ML-KEM-768`); CNSA 2.0 approves `ML-KEM-1024` (supported natively via policy configuration). |
| **Digital Signatures (PKI, Checkpoints & Payloads)** | Native `ML-DSA-65` for MTC subtree cosigning, witness quorums, response headers (`MTC`), and S/MIME signing. | **NIST FIPS 204** / **RFC 9882** / **NSA CNSA 2.0** | Meets NIST Level 3 (`ML-DSA-65`); configurable to `ML-DSA-87` (NIST Level 5) for CNSA 2.0 National Security Systems. |
| **Hash-Based Signatures & Merkle Trees** | Domain-separated `SHA-256` Merkle trees (`0x00` leaf / `0x01` node) + `SLH-DSA` archival root option. | **NIST FIPS 205** / **NIST SP 800-208** / **RFC 9162** | Collision-resistant stateless Merkle audit paths immune to quantum Grover/Shor attacks; `SLH-DSA` provides stateless hash-based fallback. |
| **Quantum-Safe DNS Authentication** | Native `ML-DSA-44` (`IANA DNSSEC Alg 18`) KSK/ZSK signing in `sovereign-dnsd` with `1232`-byte EDNS0 + TCP enforcement. | **NIST FIPS 204** / **IETF DNSSEC PQC** / **RFC 6781** | Eliminates RSA/ECDSA DNSSEC forgery vectors while preventing IP fragmentation across internal and external split-horizon views. |
| **Hardware Key Custody & Rollover** | Direct PKCS#11 HSM slot isolation (`C_Sign` only), split-quorum offline ceremony, and 14/30/90/365-day rotation timers. | **FIPS 140-3 Level 3+** / **NIST SP 800-57** | Enforces non-exportable private keys, separation of duties across 2-of-3 witnesses, and strict cryptoperiod limits. |
| **Audit Integrity & Storage Durability** | `ML-DSA-65`-signed append-only JSON audit logs and `CRC32C`-checksummed `CRDT` WAL records. | **NIST SP 800-53 (AU-2/AU-9/AU-10)** | Guarantees non-repudiation, tamper-evident log sequencing, and deterministic torn-write recovery on vBM storage. |

---

### 7. Key-Rotation & Disaster-Recovery Runbooks

#### A. Cryptographic Rotation Matrix & Zero-Downtime Lifecycle

| Cryptographic Asset | Algorithm | Rotation Cadence | Zero-Downtime Execution Protocol |
| :--- | :--- | :--- | :--- |
| **MTC Leaf Certificates** | `ML-DSA-65` / `ECDSA-P384` | Every **7 to 14 days** (automated via ACME) | Backend enrolls new leaf keypair against `sovereign-mtc-ca`, receives updated `AuditPath`, caches new `X-Sovereign-MTC-Proof` envelope, pushes new `SPKI` hash to DANE `TLSA`, and swaps active TLS context atomically after DNS propagation. |
| **Subtree Cosigner Keys** | `ML-DSA-65` (PKCS#11 HSM) | Every **90 days** | Generate new keypair in PKCS#11 slot (`id+1`), append new public key to `/etc/mtc/witness-keys` and browser WASM bundle, begin dual-signing checkpoints during overlap window, then retire old slot key. |
| **Witness Quorum Keys** | `ML-DSA-65` + `Ed25519` | Every **180 days** (staggered 1 node/month) | Rotate one witness node at a time so 2-of-3 quorum remains continuously satisfied; distribute new `<signer>+<keyhint>.pub` before deauthorizing old key. |
| **DNSSEC ZSK** | `ML-DSA-44` (IANA Alg 18) | Every **30 days** | **Pre-Publish Rollover (RFC 6781):** Publish new `DNSKEY` ZSK at `T - 2×TTL`, wait for cache expiration, switch `RRSIG` signing to new ZSK at `T`, retain old `DNSKEY` for `2×TTL`, then purge old key. |
| **DNSSEC KSK** | `ML-DSA-44` (IANA Alg 18) | Every **365 days** | **Double-Signature Rollover:** Publish new KSK alongside active KSK, sign `DNSKEY` RRset with both keys, update parent/resolver trust anchors (`sovereign-recursord` + internal endpoints), then remove old KSK. |
| **S/MIME Gateway Keys** | `ML-KEM-768` + `ML-DSA-65` | Every **90 days** | Publish new `ML-KEM-768` encryption certificate in internal directory while retaining prior private decryption keys in read-only archival HSM slots for historical email decryption. |

#### B. Disaster-Recovery (DR) Runbooks
1. **Total Loss of Primary MTC CA Node (`ca-primary`):** Promote `ca-witness-1` to primary CA role using the replicated C2SP `tlog-tiles` directory (verified bit-identical via latest signed checkpoint `TreeSize` and `RootHash`). Attach backup PKCS#11 HSM token initialized during offline key ceremony, update internal Anycast/DNS `ca-core` record, and issue a fresh checkpoint advancing `TreeSize + 1` to prevent rollback alerts.
2. **Split-Brain / Compromised Witness Node:** Remove the compromised witness's `<signer>+<keyhint>.pub` file from `/etc/mtc/witness-keys` across all vBM nodes and push an emergency Service Worker bundle update revoking the key hint. Remaining healthy witnesses (`quorum=2` of `3`) continue signing checkpoints uninterrupted while the compromised vBM node is wiped and re-provisioned.
3. **CRDT WAL Corruption or vBM Storage Failure:** On node boot, the WAL reader validates every record's `FrameCRC32C` checksum; if a torn write is detected at the tail after a power loss, truncate strictly at the last valid `ServerSeq` boundary. If a vBM disk is completely lost, provision a replacement vBM node; connected browser clients automatically reconcile missing causal deltas via their local OPFS Hybrid Logical Clocks on next connection.

---

### 8. Telemetry, Audit Logging & Compliance Metrics

#### A. Immutable Cryptographic Audit Trail (`WORM` / Append-Only)
Every security-critical state transition across the four planes emits structured JSON audit records signed with a node-local `ML-DSA-65` audit key and streamed to a dedicated append-only audit collector covering ACME issuance, PKCS#11 `C_Sign` invocations, witness quorum verdicts, DNSSEC/DANE rotations, SMTP `X25519MLKEM768` negotiation, S/MIME RFC 9936 operations, Service Worker `495` rejections, and CRDT WAL compaction events.

#### B. Core Operational & Post-Quantum SLO Metrics (OpenMetrics Format)

| Metric Name | Labels | Type | Alert Threshold & Operational Meaning |
| :--- | :--- | :--- | :--- |
| `mtc_checkpoint_age_seconds` | `node`, `origin` | Gauge | **Alert > 60s:** Indicates witness quorum stall or C2SP `tlog-tiles` replication lag. |
| `mtc_witness_quorum_verified` | `node` | Gauge | **Alert < 2:** Fewer than 2 independent witnesses signing active Merkle checkpoints. |
| `pkcs11_hsm_sign_latency_seconds` | `slot`, `algorithm` | Histogram | **Alert p99 > 0.25s:** Hardware HSM bottleneck or PKCS#11 session contention during subtree signing. |
| `dnssec_rrsig_expiry_seconds` | `zone`, `horizon`, `alg` | Gauge | **Alert < 172800s (48h):** `ML-DSA-44` zone signatures approaching expiration; automated re-signing stalled. |
| `dns_tcp_fallback_ratio` | `horizon` | Gauge | Tracks percentage of queries upgrading to TCP for ~2.4 KB `ML-DSA-44` responses (validates network path MTU health). |
| `tls_handshake_pqc_kem_total` | `service`, `group` | Counter | Verifies proportion of sessions negotiating hybrid `X25519MLKEM768` vs classical `X25519`. |
| `dane_tlsa_sync_drift_seconds` | `domain`, `port` | Gauge | **Alert > 300s:** Live certificate SPKI hash on Mail/Edge node differs from published `TLSA 3 1 1` record. |
| `crdt_wal_crc_errors_total` | `node` | Counter | **Alert > 0:** Storage corruption or torn write detected in vBM append-only WAL. |

---

### 9. Master Implementation Milestone Checklist (`N3X:COD3R` Exclusive Build Order)

> **AGENT EXECUTION MANDATE:** Execute every milestone below exclusively through the **`N3X:COD3R`** code-writing engine. Zero third-party libraries, external packages, or pre-built daemons are permitted.

#### Phase 1: Native Cryptographic Core & Binary Wire Engine (`N3X:COD3R`)
* **1.1 First-Principles Cryptographic Primitives:** Synthesize `ML-DSA-44/65/87` (FIPS 204), `ML-KEM-768/1024` (FIPS 203), `SLH-DSA` (FIPS 205), `X25519`, `Ed25519`, `SHA-256/384/512`, `SHAKE-128/256`, `AES-256-GCM`, `ChaCha20-Poly1305`, and `CRC32C` (Castagnoli) natively with zero external crypto dependencies.
* **1.2 RFC 9162 / C2SP Merkle Verifier:** Synthesize domain-separated leaf hashing (`0x00`), interior node hashing (`0x01`), audit-path root reconstruction, and C2SP signed-note checkpoint parsing with monotonic rollback protection.
* **1.3 Binary Framing Serializers:** Synthesize big-endian encoders/decoders for the **`MTC\x01`** inclusion proof envelope (`X-Sovereign-MTC-Proof`) and **`CRDT\x01`** append-only Write-Ahead Log (`WAL`) delta frames.
* **1.4 Local Relying-Party Daemon (`mtcd`):** Synthesize the native background service that polls `/tiles/checkpoint`, verifies 2-of-3 `ML-DSA-65` witness signatures, and exposes local Unix-socket verification.

#### Phase 2: Native PKCS#11 HSM CA, Witness Quorum & Post-Quantum DNS (`N3X:COD3R`)
* **2.1 Hardware Root & Witness Cluster (`sovereign-mtc-ca`):** Synthesize the ACME/MTC CA and witness daemons binding directly to PKCS#11 HSM C-ABI slots (`ML-DSA-65/87`) and replicating C2SP `tlog-tiles` storage across `ca-primary`, `ca-witness-1`, and `ca-witness-2`.
* **2.2 Native Authoritative & Recursive DNS (`sovereign-dnsd`, `sovereign-recursord`):** Synthesize the UDP/TCP DNS servers with `1232`-byte EDNS0 handling, `ML-DSA-44` (IANA Alg 18) KSK/ZSK zone signing, and BGP/BFD Anycast VIP health signaling.
* **2.3 Autonomous DANE Rotation Loop:** Synthesize the authenticated control-plane trigger that hashes rotated `ML-DSA-65` leaf `SPKI` keys, updates `TLSA 3 1 1` records, re-signs zones, and reloads authoritative zone state.

#### Phase 3: Native Business Email & Hybrid Edge Termination (`N3X:COD3R`)
* **3.1 Native Hybrid Edge TLS Terminator (`sovereign-edged`):** Synthesize the TLS 1.3 reverse proxy and VRRP VIP manager enforcing hybrid `X25519MLKEM768` key exchange and Cross-Origin Isolation headers (`COOP`/`COEP`).
* **3.2 Native Business Email & S/MIME Gateway (`sovereign-maild`):** Synthesize the unified SMTP/IMAP/JMAP server with native RFC 8555 ACME auto-enrollment against `sovereign-mtc-ca`, strict DANE/MTA-STS/DKIM/DMARC, and `ML-DSA-65` + `ML-KEM-768` CMS/S/MIME envelope processing.
* **3.3 Backend Proof-Signing Middleware:** Synthesize the response-signing interceptor wrapping all internal `/api/` and `/sync/` endpoints to emit base64url-encoded `X-Sovereign-MTC-Proof` headers.

#### Phase 4: Local-to-Global Encrypted Tunnel Mesh & Browser WASM Gate (`N3X:COD3R`)
* **4.1 Native Outbound `TUN` Mesh & Split-Horizon DNS (`sovereign-tund`):** Synthesize the user-space Linux `/dev/net/tun` encrypted relay (`X25519` + `ChaCha20-Poly1305`, `MTU 1380`) connecting local vBM nodes outbound to public Anycast relays, paired with independently signed public `ML-DSA-44` DNS views.
* **4.2 Native CRDT Sync Daemon (`crdtsyncd`):** Synthesize the append-only `CRDT\x01` WAL server supporting HTTP batch delta sync and live WebSocket/WebTransport streaming across vBM nodes.
* **4.3 Browser WebAssembly Verifier & Service Worker (`mtc-wasm`):** Compile the native Merkle/ML-DSA-65 verifier to **WebAssembly** via `N3X:COD3R`, pin witness public keys at build time, persist verified checkpoints in **OPFS**, and enforce `X-Sovereign-MTC-Proof` verification on all intercepted browser requests.

#### Phase 5: Telemetry, Automated Key Rollover & DR Validation (`N3X:COD3R`)
* **5.1 Signed Audit Pipeline & OpenMetrics:** Synthesize the `ML-DSA-65`-signed JSON audit emitter and OpenMetrics telemetry endpoint (`mtc_checkpoint_age_seconds`, `dnssec_rrsig_expiry_seconds`, `tls_handshake_pqc_kem_total`, `crdt_wal_crc_errors_total`).
* **5.2 Automated Rollover & Chaos Drills:** Synthesize `systemd` timer triggers for 14-day leaf ACME renewal, 30-day ZSK rollover, and 90-day PKCS#11 cosigner rotation; validate failover across CA promotion, witness loss, and WAL torn-write recovery.

#### Verification & Acceptance Sign-Off Criteria
* **Zero External Dependencies:** Binary inspection (`ldd` / symbol table audit) confirms zero external third-party shared library or package dependencies beyond standard OS kernel/libc/PKCS#11 C-ABI interfaces.
* **Cryptographic Handshake:** Native TLS 1.3 negotiates `X25519MLKEM768` across all internal and public Anycast/VRRP VIPs.
* **DNSSEC & DANE Chain:** TCP DNS queries return validated `DNSKEY`, `MX`, and `TLSA` records signed under `ML-DSA-44` on both internal and public horizons.
* **Merkle Quorum & Rollback Immunity:** `mtcd` and the browser WASM Service Worker reject tampered `X-Sovereign-MTC-Proof` headers, single-witness checkpoints (`quorum < 2`), and any checkpoint attempting to decrease `TreeSize`.
* **Offline-to-Global Convergence:** Browser clients execute offline OPFS writes, reconnect across either the local LAN or global encrypted `TUN` Anycast edge, and converge identically via `CRDT\x01` WAL replay without data loss.
