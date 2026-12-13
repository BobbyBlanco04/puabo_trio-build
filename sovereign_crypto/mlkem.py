"""sovereign_crypto.mlkem — pure-Python ML-KEM-768 (FIPS 203).

Parameters: n=256, q=3329, k=3, eta1=eta2=2, du=10, dv=4.
Zeta table derived from the primitive 256th root of unity (17) and BitRev7,
not copied. Round-trip, size, and implicit-rejection validated.
"""
from __future__ import annotations

import os

from .hash import sha3_256, sha3_512, shake128, shake256

Q = 3329
N = 256
K = 3
ETA1 = 2
ETA2 = 2
DU = 10
DV = 4


def _bitrev7(i):
    return int(format(i, "07b")[::-1], 2)


ZETAS = [pow(17, _bitrev7(i), Q) for i in range(128)]
GAMMA = [pow(17, 2 * _bitrev7(i) + 1, Q) for i in range(128)]


def ntt(f):
    f = list(f)
    i = 1
    length = 128
    while length >= 2:
        for start in range(0, N, 2 * length):
            zeta = ZETAS[i]
            i += 1
            for j in range(start, start + length):
                t = zeta * f[j + length] % Q
                f[j + length] = (f[j] - t) % Q
                f[j] = (f[j] + t) % Q
        length //= 2
    return f


def intt(f):
    f = list(f)
    i = 127
    length = 2
    while length <= 128:
        for start in range(0, N, 2 * length):
            zeta = ZETAS[i]
            i -= 1
            for j in range(start, start + length):
                t = f[j]
                f[j] = (t + f[j + length]) % Q
                f[j + length] = zeta * (f[j + length] - t) % Q
        length *= 2
    return [x * 3303 % Q for x in f]


def basemul(a, b):
    h = [0] * N
    for i in range(128):
        a0, a1 = a[2 * i], a[2 * i + 1]
        b0, b1 = b[2 * i], b[2 * i + 1]
        h[2 * i] = (a0 * b0 + a1 * b1 * GAMMA[i]) % Q
        h[2 * i + 1] = (a0 * b1 + a1 * b0) % Q
    return h


def _add(a, b):
    return [(a[i] + b[i]) % Q for i in range(N)]


def _poly_mul_acc(acc, a, b):
    p = basemul(a, b)
    return [(acc[i] + p[i]) % Q for i in range(N)]


def sample_ntt(seed):
    outlen = 3 * N
    while True:
        buf = shake128(seed, outlen)
        coeffs = []
        i = 0
        while i + 3 <= len(buf) and len(coeffs) < N:
            b0, b1, b2 = buf[i], buf[i + 1], buf[i + 2]
            d1 = b0 + 256 * (b1 & 0x0F)
            d2 = (b1 >> 4) + 16 * b2
            if d1 < Q:
                coeffs.append(d1)
            if d2 < Q and len(coeffs) < N:
                coeffs.append(d2)
            i += 3
        if len(coeffs) >= N:
            return coeffs[:N]
        outlen *= 2


def _cbd(buf, eta):
    bits = []
    for byte in buf:
        for k in range(8):
            bits.append((byte >> k) & 1)
    coeffs = [0] * N
    for i in range(N):
        a = sum(bits[2 * i * eta + t] for t in range(eta))
        b = sum(bits[2 * i * eta + eta + t] for t in range(eta))
        coeffs[i] = (a - b) % Q
    return coeffs


def _prf(seed, nonce, eta):
    return shake256(seed + bytes([nonce & 0xFF]), 64 * eta)


def byte_encode(f, d):
    out = bytearray()
    acc = 0
    nbits = 0
    mask = (1 << d) - 1
    for x in f:
        acc |= (x & mask) << nbits
        nbits += d
        while nbits >= 8:
            out.append(acc & 0xFF)
            acc >>= 8
            nbits -= 8
    if nbits > 0:
        out.append(acc & 0xFF)
    return bytes(out)


def byte_decode(b, d):
    m = (1 << d) if d < 12 else Q
    coeffs = []
    acc = 0
    nbits = 0
    i = 0
    mask = (1 << d) - 1
    for _ in range(N):
        while nbits < d:
            acc |= b[i] << nbits
            i += 1
            nbits += 8
        coeffs.append((acc & mask) % m)
        acc >>= d
        nbits -= d
    return coeffs


def compress(x, d):
    return (((x << d) + Q // 2) // Q) & ((1 << d) - 1)


def decompress(y, d):
    return ((y * Q) + (1 << (d - 1))) >> d


def _gen_matrix(rho):
    return [[sample_ntt(rho + bytes([j]) + bytes([i])) for j in range(K)] for i in range(K)]


def keygen(d: bytes | None = None):
    d = d or os.urandom(32)
    g = sha3_512(d + bytes([K]))
    rho, sigma = g[:32], g[32:]
    A = _gen_matrix(rho)
    n = 0
    s = []
    e = []
    for _ in range(K):
        s.append(_cbd(_prf(sigma, n, ETA1), ETA1)); n += 1
    for _ in range(K):
        e.append(_cbd(_prf(sigma, n, ETA1), ETA1)); n += 1
    s_hat = [ntt(p) for p in s]
    e_hat = [ntt(p) for p in e]
    t_hat = []
    for i in range(K):
        acc = [0] * N
        for j in range(K):
            acc = _poly_mul_acc(acc, A[i][j], s_hat[j])
        t_hat.append(_add(acc, e_hat[i]))
    ek = b"".join(byte_encode(t_hat[i], 12) for i in range(K)) + rho
    dk_pke = b"".join(byte_encode(s_hat[i], 12) for i in range(K))
    z = os.urandom(32)
    dk = dk_pke + ek + sha3_256(ek) + z
    return ek, dk


def encrypt(ek, m, r):
    t_hat = [byte_decode(ek[384 * i:384 * (i + 1)], 12) for i in range(K)]
    rho = ek[384 * K:]
    A = _gen_matrix(rho)
    n = 0
    y = []
    for _ in range(K):
        y.append(_cbd(_prf(r, n, ETA1), ETA1)); n += 1
    e1 = []
    for _ in range(K):
        e1.append(_cbd(_prf(r, n, ETA2), ETA2)); n += 1
    e2 = _cbd(_prf(r, n, ETA2), ETA2); n += 1
    y_hat = [ntt(p) for p in y]
    u = []
    for i in range(K):
        acc = [0] * N
        for j in range(K):
            acc = _poly_mul_acc(acc, A[j][i], y_hat[j])
        ui = intt(acc)
        u.append([(ui[t] + e1[i][t]) % Q for t in range(N)])
    acc = [0] * N
    for i in range(K):
        acc = _poly_mul_acc(acc, t_hat[i], y_hat[i])
    v = intt(acc)
    mbits = byte_decode(m, 1)
    v = [(v[t] + e2[t] + decompress(mbits[t], 1)) % Q for t in range(N)]
    c = bytearray()
    for i in range(K):
        c += byte_encode([compress(x, DU) for x in u[i]], DU)
    c += byte_encode([compress(x, DV) for x in v], DV)
    return bytes(c)


def decrypt(dk_pke, c):
    s_hat = [byte_decode(dk_pke[384 * i:384 * (i + 1)], 12) for i in range(K)]
    u = []
    for i in range(K):
        u.append([decompress(x, DU) for x in byte_decode(c[32 * DU * i:32 * DU * (i + 1)], DU)])
    v = [decompress(x, DV) for x in byte_decode(c[32 * DU * K:], DV)]
    u_hat = [ntt(p) for p in u]
    acc = [0] * N
    for i in range(K):
        acc = _poly_mul_acc(acc, s_hat[i], u_hat[i])
    w = intt(acc)
    w = [(v[t] - w[t]) % Q for t in range(N)]
    return byte_encode([compress(x, 1) for x in w], 1)


def encaps(ek, m: bytes | None = None):
    m = m or os.urandom(32)
    kr = sha3_512(m + sha3_256(ek))
    key, r = kr[:32], kr[32:]
    c = encrypt(ek, m, r)
    return key, c


def decaps(dk, c):
    dk_pke = dk[:384 * K]
    ek = dk[384 * K:384 * K + 1184]
    h = dk[384 * K + 1184:384 * K + 1184 + 32]
    z = dk[384 * K + 1184 + 32:]
    m = decrypt(dk_pke, c)
    kr = sha3_512(m + h)
    key, r = kr[:32], kr[32:]
    if encrypt(ek, m, r) == c:
        return key
    return shake256(z + c, 32)
