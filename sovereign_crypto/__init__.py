"""sovereign_crypto — first-principles crypto core (Phase 1.1).

Shipped: CRC32C, SHA-256/384/512, SHAKE-128/256, SHA3-256/512, HMAC-SHA256/512,
ChaCha20-Poly1305, AES-256-GCM, X25519, Ed25519, ML-KEM-768.
Pending (Phase 1.1b): ML-DSA-44/65/87, SLH-DSA.

No third-party imports in shipped code. OpenSSL/hashlib are used only in kat.py
as independent test oracles.
"""
from .hash import (sha256, sha384, sha512, sha3_256, sha3_512, shake128,
                   shake256, crc32c, hmac_sha256, hmac_sha512)
from .aead import (aes_encrypt_block, aes_gcm_encrypt, aes_gcm_decrypt,
                   chacha20poly1305_encrypt, chacha20poly1305_decrypt)
from .curves import x25519, x25519_public, ed25519_public, ed25519_sign, ed25519_verify
from . import mlkem, ml_dsa

__all__ = ["sha256", "sha384", "sha512", "sha3_256", "sha3_512", "shake128",
           "shake256", "crc32c", "hmac_sha256", "hmac_sha512",
           "aes_encrypt_block", "aes_gcm_encrypt", "aes_gcm_decrypt",
           "chacha20poly1305_encrypt", "chacha20poly1305_decrypt",
           "x25519", "x25519_public", "ed25519_public", "ed25519_sign",
           "ed25519_verify", "mlkem", "ml_dsa"]
