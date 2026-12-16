"""sovereign_crypto.ml_dsa — pure-Python ML-DSA (FIPS 204).

Generic across ML-DSA-44/65/87. q=8380417, n=256, zeta=1753.
Zeta table derived from 1753^BitRev8(i) mod q. Validated by OpenSSL interop.
"""
from __future__ import annotations

import os

from .hash import shake128, shake256

Q = 8380417
N = 256
D = 13
INV256 = pow(256, Q - 2, Q)

PARAMS = {
    "ML-DSA-44": dict(k=4, l=4, eta=2, tau=39, beta=78, gamma1=1 << 17,
                      gamma2=(Q - 1) // 88, omega=80, lam=128),
    "ML-DSA-65": dict(k=6, l=5, eta=4, tau=49, beta=196, gamma1=1 << 19,
                      gamma2=(Q - 1) // 32, omega=55, lam=192),
    "ML-DSA-87": dict(k=8, l=7, eta=2, tau=60, beta=120, gamma1=1 << 19,
                      gamma2=(Q - 1) // 32, omega=75, lam=256),
}


def _bitrev8(i):
    return int(format(i, "08b")[::-1], 2)


ZETAS = [pow(1753, _bitrev8(i), Q) for i in range(256)]


def ntt(a):
    a = list(a); k = 0; length = 128
    while length > 0:
        start = 0
        while start < N:
            k += 1
            zeta = ZETAS[k]
            for j in range(start, start + length):
                t = zeta * a[j + length] % Q
                a[j + length] = (a[j] - t) % Q
                a[j] = (a[j] + t) % Q
            start += 2 * length
        length //= 2
    return a


def intt(a):
    a = list(a); k = 256; length = 1
    while length < N:
        start = 0
        while start < N:
            k -= 1
            zeta = (-ZETAS[k]) % Q
            for j in range(start, start + length):
                t = a[j]
                a[j] = (t + a[j + length]) % Q
                a[j + length] = (t - a[j + length]) * zeta % Q
            start += 2 * length
        length *= 2
    return [x * INV256 % Q for x in a]


def pointwise(a, b):
    return [a[i] * b[i] % Q for i in range(N)]


def _add(a, b):
    return [(a[i] + b[i]) % Q for i in range(N)]


def _sub(a, b):
    return [(a[i] - b[i]) % Q for i in range(N)]


def _neg(a):
    return [(-x) % Q for x in a]


def pack(coeffs, bits):
    out = bytearray(); acc = 0; nb = 0; mask = (1 << bits) - 1
    for x in coeffs:
        acc |= (x & mask) << nb; nb += bits
        while nb >= 8:
            out.append(acc & 0xFF); acc >>= 8; nb -= 8
    if nb:
        out.append(acc & 0xFF)
    return bytes(out)


def unpack(b, bits):
    out = []; acc = 0; nb = 0; i = 0; mask = (1 << bits) - 1
    for _ in range(N):
        while nb < bits:
            acc |= b[i] << nb; i += 1; nb += 8
        out.append(acc & mask); acc >>= bits; nb -= bits
    return out


def _bits_for(maxv):
    return maxv.bit_length()


def expand_a(rho, k, l):
    A = [[None] * l for _ in range(k)]
    for i in range(k):
        for j in range(l):
            A[i][j] = _rej_ntt(rho + bytes([j, i]))
    return A


def _rej_ntt(seed):
    outlen = 3 * N
    while True:
        buf = shake128(seed, outlen)
        coeffs = []; i = 0
        while i + 3 <= len(buf) and len(coeffs) < N:
            t = (buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16)) & 0x7FFFFF
            if t < Q:
                coeffs.append(t)
            i += 3
        if len(coeffs) >= N:
            return coeffs[:N]
        outlen *= 2


def expand_s(seed, nonce, eta):
    outlen = 136
    while True:
        buf = shake256(seed + nonce.to_bytes(2, "little"), outlen)
        coeffs = []
        for byte in buf:
            for t in (byte & 0x0F, byte >> 4):
                if eta == 2:
                    if t < 15:
                        coeffs.append(2 - (t % 5))
                else:
                    if t < 9:
                        coeffs.append(4 - t)
                if len(coeffs) >= N:
                    break
            if len(coeffs) >= N:
                break
        if len(coeffs) >= N:
            return coeffs[:N]
        outlen *= 2


def expand_mask(seed, kappa, l, gamma1):
    zbits = (2 * gamma1 - 1).bit_length()
    ys = []
    for i in range(l):
        nonce = (kappa + i) & 0xFFFF
        buf = shake256(seed + nonce.to_bytes(2, "little"), 32 * zbits)
        t = unpack(buf, zbits)
        ys.append([gamma1 - x for x in t])
    return ys


def sample_in_ball(seed, tau):
    stream = shake256(seed, 8 + 512)
    signs = int.from_bytes(stream[:8], "little")
    pos = 8
    c = [0] * N
    for i in range(N - tau, N):
        while True:
            b = stream[pos]; pos += 1
            if b <= i:
                break
        c[i] = c[b]
        c[b] = 1 - 2 * (signs & 1)
        signs >>= 1
    return [x % Q for x in c]


def power2round(a):
    a = a % Q
    a1 = (a + (1 << (D - 1)) - 1) >> D
    a0 = a - (a1 << D)
    return a1, a0


def decompose(a, gamma2):
    a = a % Q
    a1 = (a + 127) >> 7
    if gamma2 == (Q - 1) // 32:
        a1 = (a1 * 1025 + (1 << 21)) >> 22
        a1 &= 15
    else:
        a1 = (a1 * 11275 + (1 << 23)) >> 24
        a1 ^= ((43 - a1) >> 31) & a1
    a0 = a - a1 * 2 * gamma2
    if a0 > (Q - 1) // 2:
        a0 -= Q
    return a1, a0


def highbits(a, gamma2):
    return decompose(a, gamma2)[0]


def lowbits(a, gamma2):
    return decompose(a, gamma2)[1]


def make_hint(z, r, gamma2):
    return [1 if highbits(r[i], gamma2) != highbits((r[i] + z[i]) % Q, gamma2) else 0
            for i in range(N)]


def use_hint(h, r, gamma2):
    m = (Q - 1) // (2 * gamma2)
    a1, a0 = decompose(r, gamma2)
    if h == 1:
        if a0 > 0:
            return (a1 + 1) % m
        return (a1 - 1) % m
    return a1


def _maxnorm(poly):
    m = 0
    for x in poly:
        x %= Q
        if x > Q // 2:
            x -= Q
        m = max(m, abs(x))
    return m


def _enc_eta(poly, eta):
    bits = _bits_for(2 * eta)
    return pack([(eta - x) % (2 * eta + 1) for x in poly], bits)


def _dec_eta(b, eta):
    bits = _bits_for(2 * eta)
    return [eta - x for x in unpack(b, bits)]


def _dec_signed(b, bits):
    half = 1 << (bits - 1)
    return [v - (1 << bits) if v >= half else v for v in unpack(b, bits)]


def keygen(name="ML-DSA-65", seed=None):
    p = PARAMS[name]
    k, l, eta = p["k"], p["l"], p["eta"]
    xi = seed or os.urandom(32)
    expanded = shake256(xi + bytes([k, l]), 128)
    rho, rhop, K = expanded[:32], expanded[32:96], expanded[96:128]
    A = expand_a(rho, k, l)
    s1 = [expand_s(rhop, i, eta) for i in range(l)]
    s2 = [expand_s(rhop, l + i, eta) for i in range(k)]
    s1h = [ntt(x) for x in s1]
    s2h = [ntt(x) for x in s2]
    th = []
    for i in range(k):
        acc = [0] * N
        for j in range(l):
            acc = _add(acc, pointwise(A[i][j], s1h[j]))
        th.append(_add(acc, s2h[i]))
    t = [intt(x) for x in th]
    t1 = []; t0 = []
    for i in range(k):
        a1, a0 = [], []
        for c in t[i]:
            x1, x0 = power2round(c)
            a1.append(x1); a0.append(x0)
        t1.append(a1); t0.append(a0)
    pk = rho + b"".join(pack(t1[i], 10) for i in range(k))
    tr = shake256(pk, 64)
    sk = (rho + K + tr +
          b"".join(_enc_eta(s1[i], eta) for i in range(l)) +
          b"".join(_enc_eta(s2[i], eta) for i in range(k)) +
          b"".join(pack([(1 << (D - 1)) - x for x in t0[i]], 13) for i in range(k)))
    return pk, sk


def _parse_sk(sk, p):
    k, l, eta = p["k"], p["l"], p["eta"]
    eb = _bits_for(2 * eta) * N // 8
    rho = sk[0:32]; K = sk[32:64]; tr = sk[64:128]
    off = 128
    s1 = [_dec_eta(sk[off + i * eb:off + (i + 1) * eb], eta) for i in range(l)]; off += l * eb
    s2 = [_dec_eta(sk[off + i * eb:off + (i + 1) * eb], eta) for i in range(k)]; off += k * eb
    t0 = [[(1 << (D - 1)) - v for v in unpack(sk[off + i * 416:off + (i + 1) * 416], 13)] for i in range(k)]; off += k * 416
    return s1, s2, t0, rho, K, tr


def sign(sk, msg, name="ML-DSA-65", rnd=None):
    p = PARAMS[name]
    k, l = p["k"], p["l"]
    gamma1, gamma2, beta, omega, tau = p["gamma1"], p["gamma2"], p["beta"], p["omega"], p["tau"]
    s1, s2, t0, rho, K, tr = _parse_sk(sk, p)
    s1h = [ntt(x) for x in s1]; s2h = [ntt(x) for x in s2]; t0h = [ntt(x) for x in t0]
    A = expand_a(rho, k, l)
    mprime = b"\x00\x00" + msg
    mu = shake256(tr + mprime, 64)
    rnd = rnd or os.urandom(32)
    rho2 = shake256(K + rnd + mu, 64)
    w1bits = 4 if gamma2 == (Q - 1) // 32 else 6
    zbits = (2 * gamma1 - 1).bit_length()
    kappa = 0
    while True:
        y = expand_mask(rho2, kappa, l, gamma1)
        yh = [ntt(x) for x in y]
        w = []
        for i in range(k):
            acc = [0] * N
            for j in range(l):
                acc = _add(acc, pointwise(A[i][j], yh[j]))
            w.append(intt(acc))
        w1 = [[highbits(c, gamma2) for c in w[i]] for i in range(k)]
        w0low = [[lowbits(c, gamma2) for c in w[i]] for i in range(k)]
        c_tilde = shake256(mu + b"".join(pack(w1[i], w1bits) for i in range(k)), p["lam"] // 4)
        c = sample_in_ball(c_tilde, tau)
        ch = ntt(c)
        z = []
        for i in range(l):
            cs1 = intt(pointwise(ch, s1h[i]))
            z.append(_add(y[i], cs1))
        zc = [[(x if x <= Q // 2 else x - Q) for x in z[i]] for i in range(l)]
        if max(_maxnorm(zz) for zz in zc) >= gamma1 - beta:
            kappa += l; continue
        w0 = []
        for i in range(k):
            cs2 = intt(pointwise(ch, s2h[i]))
            csc = [(x if x <= Q // 2 else x - Q) for x in cs2]
            w0.append([w0low[i][j] - csc[j] for j in range(N)])
        if max(abs(x) for row in w0 for x in row) >= gamma2 - beta:
            kappa += l; continue
        for i in range(k):
            ct0 = intt(pointwise(ch, t0h[i]))
            ctc = [(x if x <= Q // 2 else x - Q) for x in ct0]
            w0[i] = [w0[i][j] + ctc[j] for j in range(N)]
        h = [[1 if (w0[i][j] > gamma2 or w0[i][j] < -gamma2 or
                    (w0[i][j] == -gamma2 and w1[i][j] != 0)) else 0
              for j in range(N)] for i in range(k)]
        if sum(sum(row) for row in h) > omega:
            kappa += l; continue
        return (c_tilde + b"".join(pack([(gamma1 - x) % (2 * gamma1) for x in zc[i]], zbits)
                                  for i in range(l)) + _encode_hint(h, omega, k))


def _encode_hint(h, omega, k):
    y = [0] * (omega + k); idx = 0
    for i in range(k):
        for j in range(N):
            if h[i][j]:
                y[idx] = j; idx += 1
        y[omega + i] = idx
    return bytes(y)


def _decode_hint(b, omega, k):
    h = [[0] * N for _ in range(k)]; idx = 0
    for i in range(k):
        end = b[omega + i]
        if end < idx or end > omega:
            return None
        first = idx
        for j in range(first, end):
            if j > first and b[j] <= b[j - 1]:
                return None
            h[i][b[j]] = 1
        idx = end
    for j in range(idx, omega):
        if b[j] != 0:
            return None
    return h


def verify(pk, msg, sig, name="ML-DSA-65"):
    p = PARAMS[name]
    k, l = p["k"], p["l"]
    gamma1, gamma2, beta, omega, tau = p["gamma1"], p["gamma2"], p["beta"], p["omega"], p["tau"]
    lam4 = p["lam"] // 4
    zbits = (2 * gamma1 - 1).bit_length()
    zbytes = 32 * zbits
    if len(sig) != lam4 + l * zbytes + omega + k:
        return False
    rho = pk[:32]
    t1 = [unpack(pk[32 + i * 320:32 + (i + 1) * 320], 10) for i in range(k)]
    tr = shake256(pk, 64)
    mu = shake256(tr + b"\x00\x00" + msg, 64)
    c_tilde = sig[:lam4]
    z = [[(gamma1 - x) % Q for x in unpack(sig[lam4 + i * zbytes:lam4 + (i + 1) * zbytes], zbits)]
         for i in range(l)]
    h = _decode_hint(sig[lam4 + l * zbytes:], omega, k)
    if h is None:
        return False
    if max(_maxnorm(zz) for zz in z) >= gamma1 - beta:
        return False
    A = expand_a(rho, k, l)
    c = sample_in_ball(c_tilde, tau)
    ch = ntt(c)
    w1bits = 4 if gamma2 == (Q - 1) // 32 else 6
    w1p = []
    for i in range(k):
        acc = [0] * N
        for j in range(l):
            acc = _add(acc, pointwise(A[i][j], ntt(z[j])))
        t1shift = [(t1[i][x] << D) % Q for x in range(N)]
        acc = _sub(acc, pointwise(ch, ntt(t1shift)))
        wp = intt(acc)
        w1p.append([use_hint(h[i][x], wp[x], gamma2) for x in range(N)])
    c2 = shake256(mu + b"".join(pack(w1p[i], w1bits) for i in range(k)), lam4)
    return c2 == c_tilde
