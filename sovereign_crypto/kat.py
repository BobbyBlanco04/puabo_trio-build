"""KAT suite for sovereign_crypto. Run: python3 -m sovereign_crypto.kat"""
from __future__ import annotations

import hashlib
import hmac as _hmac
import subprocess
import sys

from . import aead, curves, hash as H, mlkem, ml_dsa

PASS = 0
FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
    else:
        FAIL += 1
        print("FAIL", name)


def run() -> int:
    msgs = [b"", b"abc", b"a" * 1000, bytes(range(256))]
    for m in msgs:
        check("sha256", H.sha256(m) == hashlib.sha256(m).digest())
        check("sha384", H.sha384(m) == hashlib.sha384(m).digest())
        check("sha512", H.sha512(m) == hashlib.sha512(m).digest())
        check("shake128", H.shake128(m, 32) == hashlib.shake_128(m).digest(32))
        check("shake256", H.shake256(m, 64) == hashlib.shake_256(m).digest(64))
        check("sha3-256", H.sha3_256(m) == hashlib.sha3_256(m).digest())
        check("sha3-512", H.sha3_512(m) == hashlib.sha3_512(m).digest())
        check("hmac256", H.hmac_sha256(b"k", m) == _hmac.new(b"k", m, hashlib.sha256).digest())
    check("crc32c", H.crc32c(b"123456789") == 0xE3069283)

    k128 = bytes(range(16)); pt = bytes.fromhex("00112233445566778899aabbccddeeff")
    check("aes128", aead.aes_encrypt_block(k128, pt).hex() == "69c4e0d86a7b0430d8cdb78070b4c55a")
    k256 = bytes(range(32))
    check("aes256", aead.aes_encrypt_block(k256, pt).hex() == "8ea2b7ca516745bfeafc49904b496089")
    c, t = aead.aes_gcm_encrypt(bytes(32), bytes(12), b"", b"")
    check("gcm-nist", t.hex() == "530f8afbc74536b9a963b4f1c4cb738b")
    for m in [b"", b"x", b"y" * 200]:
        c, t = aead.aes_gcm_encrypt(k256, bytes(12), b"aad", m)
        check("gcm-rt", aead.aes_gcm_decrypt(k256, bytes(12), b"aad", c, t) == m)
        try:
            aead.aes_gcm_decrypt(k256, bytes(12), b"aad", c, bytes([t[0] ^ 1]) + t[1:])
            check("gcm-tamper", False)
        except ValueError:
            check("gcm-tamper", True)

    key = bytes.fromhex("808182838485868788898a8b8c8d8e8f909192939495969798999a9b9c9d9e9f")
    nonce = bytes.fromhex("070000004041424344454647")
    aad = bytes.fromhex("50515253c0c1c2c3c4c5c6c7")
    p = b"Ladies and Gentlemen of the class of '99: If I could offer you only one tip for the future, sunscreen would be it."
    c, t = aead.chacha20poly1305_encrypt(key, nonce, aad, p)
    check("chacha-ct", c.hex().startswith("d31a8d34648e60db7b86afbc53ef7ec2"))
    check("chacha-tag", t.hex() == "1ae10b594f09e26a7e902ecbd0600691")
    check("chacha-rt", aead.chacha20poly1305_decrypt(key, nonce, aad, c, t) == p)

    a = bytes.fromhex("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a")
    b = bytes.fromhex("5dab087e624a8a4b79e17f8b83800ee66f3bb1292618b6fd1c2f8b27ff88e0eb")
    pubB = bytes.fromhex("de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f")
    sh = bytes.fromhex("4a5d9d5ba4ce2de1728e3bf480350f25e07e21c947d19e3376f09b3c1e161742")
    check("x25519", curves.x25519(a, pubB) == sh)

    seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    pub = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
    sig = bytes.fromhex("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
    check("ed25519-pub", curves.ed25519_public(seed) == pub)
    check("ed25519-sig", curves.ed25519_sign(seed, b"") == sig)
    check("ed25519-verify", curves.ed25519_verify(pub, b"", sig))
    check("ed25519-reject", not curves.ed25519_verify(pub, b"x", sig))

    ek, dk = mlkem.keygen()
    check("mlkem-sizes", len(ek) == 1184 and len(dk) == 2400)
    K, c = mlkem.encaps(ek)
    check("mlkem-ct", len(c) == 1088 and len(K) == 32)
    check("mlkem-rt", mlkem.decaps(dk, c) == K)
    ek2, _ = mlkem.keygen(d=b"\x00" * 32); ek3, _ = mlkem.keygen(d=b"\x00" * 32)
    check("mlkem-det", ek2 == ek3)
    bad = bytearray(c); bad[0] ^= 1
    check("mlkem-reject", mlkem.decaps(dk, bytes(bad)) != K)

    # OpenSSL interop (oracle only)
    try:
        oid = bytes.fromhex("0609608648016503040402")
        algid = b"\x30" + bytes([len(oid)]) + oid
        bit = b"\x03\x82\x04\xa1\x00" + ek
        body = algid + bit
        der = b"\x30" + bytes([0x82, (len(body) >> 8) & 0xFF, len(body) & 0xFF]) + body
        open("/tmp/ek.der", "wb").write(der)
        r = subprocess.run(["openssl", "pkeyutl", "-encap", "-inkey", "/tmp/ek.der",
                            "-keyform", "DER", "-pubin", "-out", "/tmp/ct.bin",
                            "-secret", "/tmp/secret.bin"], capture_output=True, text=True)
        if r.returncode == 0:
            oct_ = open("/tmp/ct.bin", "rb").read(); sec = open("/tmp/secret.bin", "rb").read()
            check("mlkem-openssl-interop", mlkem.decaps(dk, oct_) == sec)
        else:
            print("openssl interop skipped:", (r.stderr or "").strip()[:80])
    except Exception as e:  # noqa: BLE001
        print("openssl interop skipped:", e)

    for name, pklen, sklen, siglen in [("ML-DSA-44", 1312, 2560, 2420),
                                       ("ML-DSA-65", 1952, 4032, 3309),
                                       ("ML-DSA-87", 2592, 4896, 4627)]:
        pk, sk = ml_dsa.keygen(name)
        check(name + "-sizes", len(pk) == pklen and len(sk) == sklen)
        for _ in range(4):
            sig = ml_dsa.sign(sk, b"m", name)
            check(name + "-siglen", len(sig) == siglen)
            check(name + "-verify", ml_dsa.verify(pk, b"m", sig, name))
            check(name + "-reject", not ml_dsa.verify(pk, b"x", sig, name))

    # ML-DSA-65 OpenSSL interop (both directions)
    try:
        oid = bytes.fromhex("0609608648016503040312")
        pk65, sk65 = ml_dsa.keygen("ML-DSA-65")
        alg = b"\x30" + bytes([len(oid)]) + oid
        c = b"\x00" + pk65
        dl = lambda n: bytes([n]) if n < 128 else (bytes([0x81, n]) if n < 256 else bytes([0x82, (n >> 8) & 0xFF, n & 0xFF]))
        spki = b"\x30" + dl(len(alg) + 4 + len(c)) + alg + b"\x03" + dl(len(c)) + c
        open("/tmp/dpk.der", "wb").write(spki)
        msg = b"kat interop"; s = ml_dsa.sign(sk65, msg, "ML-DSA-65")
        open("/tmp/dm.bin", "wb").write(msg); open("/tmp/ds.bin", "wb").write(s)
        r = subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", "/tmp/dpk.der",
                            "-keyform", "DER", "-rawin", "-in", "/tmp/dm.bin", "-sigfile", "/tmp/ds.bin"],
                           capture_output=True, text=True)
        check("mldsa-openssl-verify", r.returncode == 0)
    except Exception as e:  # noqa: BLE001
        print("mldsa openssl skipped:", e)

    print("\nRESULT: PASS=%d FAIL=%d" % (PASS, FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(run())
