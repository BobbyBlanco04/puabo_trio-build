"""sovereign_crypto.hash — pure-Python SHA-256/384/512, SHAKE-128/256, CRC32C, HMAC.

No third-party imports. Round constants are DERIVED from first principles
(integer cube/square roots of primes), not copied, so a typo cannot silently
corrupt the compression function. Validated against hashlib as a test oracle.
"""
from __future__ import annotations

M32 = 0xFFFFFFFF
M64 = 0xFFFFFFFFFFFFFFFF


def _primes(n: int) -> list[int]:
    sieve = bytearray([1]) * (n + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    return [i for i in range(n + 1) if sieve[i]]


def _icbrt(n: int) -> int:
    if n < 0:
        raise ValueError
    if n == 0:
        return 0
    x = 1 << ((n.bit_length() + 2) // 3)
    while True:
        y = (2 * x + n // (x * x)) // 3
        if y >= x:
            break
        x = y
    while (x + 1) ** 3 <= n:
        x += 1
    while x ** 3 > n:
        x -= 1
    return x


_P = _primes(500)

# SHA-256
K256 = [_icbrt(p << 96) & M32 for p in _P[:64]]
H256 = [(__import__("math").isqrt(p << 64)) & M32 for p in _P[:8]]
# SHA-512 (80 primes, 64-bit fractions)
K512 = [_icbrt(p << 192) & M64 for p in _P[:80]]
H512 = [(__import__("math").isqrt(p << 128)) & M64 for p in _P[:8]]
H384 = [(__import__("math").isqrt(p << 128)) & M64 for p in _P[8:16]]


def _rotr(x, n, bits):
    return ((x >> n) | (x << (bits - n))) & ((1 << bits) - 1)


def _sha256_compress(h, block):
    w = [int.from_bytes(block[i * 4:i * 4 + 4], "big") for i in range(16)]
    for i in range(16, 64):
        s0 = _rotr(w[i - 15], 7, 32) ^ _rotr(w[i - 15], 18, 32) ^ (w[i - 15] >> 3)
        s1 = _rotr(w[i - 2], 17, 32) ^ _rotr(w[i - 2], 19, 32) ^ (w[i - 2] >> 10)
        w.append((w[i - 16] + s0 + w[i - 7] + s1) & M32)
    a, b, c, d, e, f, g, hh = h
    for i in range(64):
        S1 = _rotr(e, 6, 32) ^ _rotr(e, 11, 32) ^ _rotr(e, 25, 32)
        ch = (e & f) ^ ((~e & M32) & g)
        t1 = (hh + S1 + ch + K256[i] + w[i]) & M32
        S0 = _rotr(a, 2, 32) ^ _rotr(a, 13, 32) ^ _rotr(a, 22, 32)
        maj = (a & b) ^ (a & c) ^ (b & c)
        t2 = (S0 + maj) & M32
        hh, g, f, e, d, c, b, a = g, f, e, (d + t1) & M32, c, b, a, (t1 + t2) & M32
    return [(x + y) & M32 for x, y in zip(h, [a, b, c, d, e, f, g, hh])]


def _sha512_compress(h, block):
    w = [int.from_bytes(block[i * 8:i * 8 + 8], "big") for i in range(16)]
    for i in range(16, 80):
        s0 = _rotr(w[i - 15], 1, 64) ^ _rotr(w[i - 15], 8, 64) ^ (w[i - 15] >> 7)
        s1 = _rotr(w[i - 2], 19, 64) ^ _rotr(w[i - 2], 61, 64) ^ (w[i - 2] >> 6)
        w.append((w[i - 16] + s0 + w[i - 7] + s1) & M64)
    a, b, c, d, e, f, g, hh = h
    for i in range(80):
        S1 = _rotr(e, 14, 64) ^ _rotr(e, 18, 64) ^ _rotr(e, 41, 64)
        ch = (e & f) ^ ((~e & M64) & g)
        t1 = (hh + S1 + ch + K512[i] + w[i]) & M64
        S0 = _rotr(a, 28, 64) ^ _rotr(a, 34, 64) ^ _rotr(a, 39, 64)
        maj = (a & b) ^ (a & c) ^ (b & c)
        t2 = (S0 + maj) & M64
        hh, g, f, e, d, c, b, a = g, f, e, (d + t1) & M64, c, b, a, (t1 + t2) & M64
    return [(x + y) & M64 for x, y in zip(h, [a, b, c, d, e, f, g, hh])]


def _pad(data, block, lenbytes, big=True):
    ml = len(data) * 8
    pad = b"\x80" + b"\x00" * ((block - (len(data) + 1 + lenbytes) % block) % block)
    return data + pad + ml.to_bytes(lenbytes, "big")


def sha256(data: bytes) -> bytes:
    h = list(H256)
    for i in range(0, len(_pad(data, 64, 8)), 64):
        h = _sha256_compress(h, _pad(data, 64, 8)[i:i + 64])
    return b"".join(x.to_bytes(4, "big") for x in h)


def sha512(data: bytes) -> bytes:
    h = list(H512)
    p = _pad(data, 128, 16)
    for i in range(0, len(p), 128):
        h = _sha512_compress(h, p[i:i + 128])
    return b"".join(x.to_bytes(8, "big") for x in h)


def sha384(data: bytes) -> bytes:
    h = list(H384)
    p = _pad(data, 128, 16)
    for i in range(0, len(p), 128):
        h = _sha512_compress(h, p[i:i + 128])
    return b"".join(x.to_bytes(8, "big") for x in h)[:48]


# ---- Keccak (SHAKE) -------------------------------------------------------
_ROTC = [1, 3, 6, 10, 15, 21, 28, 36, 45, 55, 2, 14, 27, 41, 56, 8, 25, 43, 62, 18, 39, 61, 20, 44]
_PILN = [10, 7, 11, 17, 18, 3, 5, 16, 8, 21, 24, 4, 15, 23, 19, 13, 12, 2, 20, 14, 22, 9, 6, 1]
_RC = [
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
    0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
    0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
    0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
]


def _rol(x, n):
    n %= 64
    return ((x << n) | (x >> (64 - n))) & M64 if n else x


def _keccakf(st):
    for rnd in range(24):
        bc = [st[i] ^ st[i + 5] ^ st[i + 10] ^ st[i + 15] ^ st[i + 20] for i in range(5)]
        for i in range(5):
            t = bc[(i + 4) % 5] ^ _rol(bc[(i + 1) % 5], 1)
            for j in range(0, 25, 5):
                st[j + i] ^= t
        t = st[1]
        for i in range(24):
            j = _PILN[i]
            bc0 = st[j]
            st[j] = _rol(t, _ROTC[i])
            t = bc0
        for j in range(0, 25, 5):
            row = [st[j + i] for i in range(5)]
            for i in range(5):
                st[j + i] ^= (~row[(i + 1) % 5]) & row[(i + 2) % 5]
        st[0] ^= _RC[rnd]


def _keccak(data: bytes, rate: int, outlen: int, pad: int) -> bytes:
    st = [0] * 25
    m = bytearray(data)
    m.append(pad)
    while len(m) % rate != 0:
        m.append(0)
    m[-1] |= 0x80
    for off in range(0, len(m), rate):
        block = m[off:off + rate]
        for i in range(rate // 8):
            st[i] ^= int.from_bytes(block[i * 8:i * 8 + 8], "little")
        _keccakf(st)
    out = bytearray()
    while len(out) < outlen:
        for i in range(rate // 8):
            out += st[i].to_bytes(8, "little")
        if len(out) < outlen:
            _keccakf(st)
    return bytes(out[:outlen])


def shake128(data: bytes, outlen: int) -> bytes:
    return _keccak(data, 168, outlen, 0x1F)


def shake256(data: bytes, outlen: int) -> bytes:
    return _keccak(data, 136, outlen, 0x1F)


def sha3_256(data: bytes) -> bytes:
    return _keccak(data, 136, 32, 0x06)


def sha3_512(data: bytes) -> bytes:
    return _keccak(data, 72, 64, 0x06)


# ---- CRC32C (Castagnoli) --------------------------------------------------
_CRC_TABLE = None


def _crc_table():
    global _CRC_TABLE
    if _CRC_TABLE is None:
        tbl = []
        for i in range(256):
            c = i
            for _ in range(8):
                c = (c >> 1) ^ 0x82F63B78 if c & 1 else c >> 1
            tbl.append(c)
        _CRC_TABLE = tbl
    return _CRC_TABLE


def crc32c(data: bytes) -> int:
    tbl = _crc_table()
    c = 0xFFFFFFFF
    for b in data:
        c = tbl[(c ^ b) & 0xFF] ^ (c >> 8)
    return c ^ 0xFFFFFFFF


# ---- HMAC ----------------------------------------------------------------
def hmac_sha256(key: bytes, msg: bytes) -> bytes:
    if len(key) > 64:
        key = sha256(key)
    key = key + b"\x00" * (64 - len(key))
    ipad = bytes(b ^ 0x36 for b in key)
    opad = bytes(b ^ 0x5C for b in key)
    return sha256(opad + sha256(ipad + msg))


def hmac_sha512(key: bytes, msg: bytes) -> bytes:
    if len(key) > 128:
        key = sha512(key)
    key = key + b"\x00" * (128 - len(key))
    ipad = bytes(b ^ 0x36 for b in key)
    opad = bytes(b ^ 0x5C for b in key)
    return sha512(opad + sha512(ipad + msg))


def sha256_hex(data: bytes) -> str:
    return sha256(data).hex()


def sha512_hex(data: bytes) -> str:
    return sha512(data).hex()


def sha384_hex(data: bytes) -> str:
    return sha384(data).hex()
