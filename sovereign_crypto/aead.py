"""sovereign_crypto.aead — pure-Python ChaCha20-Poly1305 (RFC 8439) and AES-256-GCM.

AES S-box is derived from GF(2^8) multiplicative inversion + affine transform
(no copied 256-byte table). Validated against RFC 8439 §2.8.2 and NIST GCM vectors.
"""
from __future__ import annotations

M32 = 0xFFFFFFFF


# ============================ ChaCha20 ====================================
def _rotl32(x, n):
    return ((x << n) | (x >> (32 - n))) & M32


def _qr(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & M32; s[d] ^= s[a]; s[d] = _rotl32(s[d], 16)
    s[c] = (s[c] + s[d]) & M32; s[b] ^= s[c]; s[b] = _rotl32(s[b], 12)
    s[a] = (s[a] + s[b]) & M32; s[d] ^= s[a]; s[d] = _rotl32(s[d], 8)
    s[c] = (s[c] + s[d]) & M32; s[b] ^= s[c]; s[b] = _rotl32(s[b], 7)


def _chacha_block(key: bytes, counter: int, nonce: bytes) -> bytes:
    const = b"expand 32-byte k"
    st = [int.from_bytes(const[i:i + 4], "little") for i in range(0, 16, 4)]
    st += [int.from_bytes(key[i:i + 4], "little") for i in range(0, 32, 4)]
    st += [counter & M32]
    st += [int.from_bytes(nonce[i:i + 4], "little") for i in range(0, 12, 4)]
    x = list(st)
    for _ in range(10):
        _qr(x, 0, 4, 8, 12); _qr(x, 1, 5, 9, 13); _qr(x, 2, 6, 10, 14); _qr(x, 3, 7, 11, 15)
        _qr(x, 0, 5, 10, 15); _qr(x, 1, 6, 11, 12); _qr(x, 2, 7, 8, 13); _qr(x, 3, 4, 9, 14)
    return b"".join(((x[i] + st[i]) & M32).to_bytes(4, "little") for i in range(16))


def chacha20_xor(key: bytes, nonce: bytes, data: bytes, counter: int = 1) -> bytes:
    out = bytearray()
    for i in range(0, len(data), 64):
        ks = _chacha_block(key, counter + i // 64, nonce)
        block = data[i:i + 64]
        out += bytes(a ^ b for a, b in zip(block, ks))
    return bytes(out)


# ============================ Poly1305 ====================================
def poly1305(key: bytes, msg: bytes) -> bytes:
    r = int.from_bytes(key[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(key[16:32], "little")
    p = (1 << 130) - 5
    acc = 0
    for i in range(0, len(msg), 16):
        chunk = msg[i:i + 16]
        n = int.from_bytes(chunk + b"\x01", "little")
        acc = ((acc + n) * r) % p
    return ((acc + s) % (1 << 128)).to_bytes(16, "little")


def _pad16(b: bytes) -> bytes:
    return b + b"\x00" * ((16 - len(b) % 16) % 16)


def chacha20poly1305_encrypt(key, nonce, aad, pt):
    otk = _chacha_block(key, 0, nonce)[:32]
    ct = chacha20_xor(key, nonce, pt, 1)
    mac = _pad16(aad) + _pad16(ct) + len(aad).to_bytes(8, "little") + len(ct).to_bytes(8, "little")
    return ct, poly1305(otk, mac)


def chacha20poly1305_decrypt(key, nonce, aad, ct, tag):
    otk = _chacha_block(key, 0, nonce)[:32]
    mac = _pad16(aad) + _pad16(ct) + len(aad).to_bytes(8, "little") + len(ct).to_bytes(8, "little")
    if poly1305(otk, mac) != tag:
        raise ValueError("poly1305 tag mismatch")
    return chacha20_xor(key, nonce, ct, 1)


# ============================ AES =========================================
def _gmul(a, b):
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1B
        b >>= 1
    return p


def _gpow(a, n):
    r = 1
    while n:
        if n & 1:
            r = _gmul(r, a)
        a = _gmul(a, a)
        n >>= 1
    return r


def _rotl8(x, n):
    return ((x << n) | (x >> (8 - n))) & 0xFF


SBOX = []
for _i in range(256):
    _inv = _gpow(_i, 254) if _i else 0
    SBOX.append(_inv ^ _rotl8(_inv, 1) ^ _rotl8(_inv, 2) ^ _rotl8(_inv, 3) ^ _rotl8(_inv, 4) ^ 0x63)
SBOX = bytes(SBOX)


def _xtime(a):
    return ((a << 1) ^ 0x1B) & 0xFF if a & 0x80 else (a << 1) & 0xFF


def _expand(key: bytes):
    nk = len(key) // 4
    nr = {4: 10, 6: 12, 8: 14}[nk]
    w = [int.from_bytes(key[4 * i:4 * i + 4], "big") for i in range(nk)]
    rcon = 1
    for i in range(nk, 4 * (nr + 1)):
        t = w[i - 1]
        if i % nk == 0:
            t = ((SBOX[(t >> 16) & 0xFF] << 24) | (SBOX[(t >> 8) & 0xFF] << 16) |
                 (SBOX[t & 0xFF] << 8) | SBOX[(t >> 24) & 0xFF]) ^ (rcon << 24)
            rcon = _xtime(rcon)
        elif nk > 6 and i % nk == 4:
            t = ((SBOX[(t >> 24) & 0xFF] << 24) | (SBOX[(t >> 16) & 0xFF] << 16) |
                 (SBOX[(t >> 8) & 0xFF] << 8) | SBOX[t & 0xFF])
        w.append(w[i - nk] ^ t)
    return w, nr


def _addrk(s, w, rnd):
    for c in range(4):
        word = w[rnd * 4 + c]
        for r in range(4):
            s[r + 4 * c] ^= (word >> (24 - 8 * r)) & 0xFF


def _shiftrows(s):
    t = list(s)
    # column-major: index r + 4c
    t[1], t[5], t[9], t[13] = s[5], s[9], s[13], s[1]
    t[2], t[6], t[10], t[14] = s[10], s[14], s[2], s[6]
    t[3], t[7], t[11], t[15] = s[15], s[3], s[7], s[11]
    return t


def _mixcols(s):
    out = list(s)
    for c in range(4):
        a0, a1, a2, a3 = s[4 * c], s[4 * c + 1], s[4 * c + 2], s[4 * c + 3]
        out[4 * c] = _xtime(a0) ^ (_xtime(a1) ^ a1) ^ a2 ^ a3
        out[4 * c + 1] = a0 ^ _xtime(a1) ^ (_xtime(a2) ^ a2) ^ a3
        out[4 * c + 2] = a0 ^ a1 ^ _xtime(a2) ^ (_xtime(a3) ^ a3)
        out[4 * c + 3] = (_xtime(a0) ^ a0) ^ a1 ^ a2 ^ _xtime(a3)
    return out


def aes_encrypt_block(key: bytes, block: bytes) -> bytes:
    w, nr = _expand(key)
    s = list(block)
    _addrk(s, w, 0)
    for rnd in range(1, nr):
        s = [SBOX[x] for x in s]
        s = _shiftrows(s)
        s = _mixcols(s)
        _addrk(s, w, rnd)
    s = [SBOX[x] for x in s]
    s = _shiftrows(s)
    _addrk(s, w, nr)
    return bytes(s)


def _gmul128(x, y):
    z = 0
    v = y
    for i in range(128):
        if (x >> (127 - i)) & 1:
            z ^= v
        if v & 1:
            v = (v >> 1) ^ (0xE1 << 120)
        else:
            v >>= 1
    return z


def _ghash(h, data):
    y = 0
    for i in range(0, len(data), 16):
        y ^= int.from_bytes(data[i:i + 16], "big")
        y = _gmul128(y, h)
    return y


def aes_gcm_encrypt(key: bytes, nonce: bytes, aad: bytes, pt: bytes):
    w, nr = _expand(key)
    h = int.from_bytes(aes_encrypt_block(key, b"\x00" * 16), "big")
    if len(nonce) == 12:
        j0 = nonce + b"\x00\x00\x00\x01"
    else:
        raise ValueError("only 96-bit nonce supported")
    ct = bytearray()
    ctr = 2
    for i in range(0, len(pt), 16):
        ks = aes_encrypt_block(key, nonce + ctr.to_bytes(4, "big"))
        ctr += 1
        ct += bytes(a ^ b for a, b in zip(pt[i:i + 16], ks))
    lens = (len(aad) * 8).to_bytes(8, "big") + (len(ct) * 8).to_bytes(8, "big")
    g = _ghash(h, _pad16(aad) + _pad16(bytes(ct)) + lens)
    tag = int.from_bytes(aes_encrypt_block(key, j0), "big") ^ g
    return bytes(ct), tag.to_bytes(16, "big")


def aes_gcm_decrypt(key, nonce, aad, ct, tag):
    w, nr = _expand(key)
    h = int.from_bytes(aes_encrypt_block(key, b"\x00" * 16), "big")
    j0 = nonce + b"\x00\x00\x00\x01"
    lens = (len(aad) * 8).to_bytes(8, "big") + (len(ct) * 8).to_bytes(8, "big")
    g = _ghash(h, _pad16(aad) + _pad16(bytes(ct)) + lens)
    want = (int.from_bytes(aes_encrypt_block(key, j0), "big") ^ g).to_bytes(16, "big")
    if want != tag:
        raise ValueError("gcm tag mismatch")
    out = bytearray()
    ctr = 2
    for i in range(0, len(ct), 16):
        ks = aes_encrypt_block(key, nonce + ctr.to_bytes(4, "big"))
        ctr += 1
        out += bytes(a ^ b for a, b in zip(ct[i:i + 16], ks))
    return bytes(out)
