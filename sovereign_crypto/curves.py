"""sovereign_crypto.curves — pure-Python X25519 (RFC 7748) and Ed25519 (RFC 8032)."""
from __future__ import annotations

from .hash import sha512

P = 2 ** 255 - 19
Q = 2 ** 252 + 27742317777372353535851937790883648493  # Ed25519 group order
D = (-121665 * pow(121666, P - 2, P)) % P


def _sqrt(a):
    x = pow(a, (P + 3) // 8, P)
    if (x * x - a) % P != 0:
        x = x * pow(2, (P - 1) // 4, P) % P
    if (x * x - a) % P != 0:
        return None
    return x


# ----------------------------- X25519 -------------------------------------
def x25519(k: bytes, u: bytes) -> bytes:
    kb = bytearray(k)
    kb[0] &= 248
    kb[31] &= 127
    kb[31] |= 64
    kk = int.from_bytes(kb, "little")
    x1 = int.from_bytes(u, "little") & ((1 << 255) - 1)
    x2, z2, x3, z3, swap = 1, 0, x1, 1, 0
    for t in range(254, -1, -1):
        kt = (kk >> t) & 1
        swap ^= kt
        if swap:
            x2, x3 = x3, x2
            z2, z3 = z3, z2
        swap = kt
        A = (x2 + z2) % P; AA = A * A % P
        B = (x2 - z2) % P; BB = B * B % P
        E = (AA - BB) % P
        C = (x3 + z3) % P; Dd = (x3 - z3) % P
        DA = Dd * A % P; CB = C * B % P
        x3 = (DA + CB) ** 2 % P
        z3 = x1 * (DA - CB) ** 2 % P
        x2 = AA * BB % P
        z2 = E * (AA + 121665 * E) % P
    if swap:
        x2, x3 = x3, x2
        z2, z3 = z3, z2
    return (x2 * pow(z2, P - 2, P) % P).to_bytes(32, "little")


X25519_BASE = (9).to_bytes(32, "little")


def x25519_public(secret: bytes) -> bytes:
    return x25519(secret, X25519_BASE)


# ----------------------------- Ed25519 ------------------------------------
IDENT = (0, 1, 1, 0)


def _pt_add(Pt, Qt):
    X1, Y1, Z1, T1 = Pt
    X2, Y2, Z2, T2 = Qt
    A = (Y1 - X1) * (Y2 - X2) % P
    B = (Y1 + X1) * (Y2 + X2) % P
    C = T1 * 2 * D * T2 % P
    Dd = Z1 * 2 * Z2 % P
    E = B - A; F = Dd - C; G = Dd + C; H = B + A
    return (E * F % P, G * H % P, F * G % P, E * H % P)


def _pt_mul(k, Pt):
    R = IDENT
    while k > 0:
        if k & 1:
            R = _pt_add(R, Pt)
        Pt = _pt_add(Pt, Pt)
        k >>= 1
    return R


def _pt_encode(Pt):
    X, Y, Z, _ = Pt
    zi = pow(Z, P - 2, P)
    x = X * zi % P; y = Y * zi % P
    b = bytearray(y.to_bytes(32, "little"))
    b[31] |= (x & 1) << 7
    return bytes(b)


def _pt_decode(b):
    if len(b) != 32:
        return None
    y = int.from_bytes(b, "little") & ((1 << 255) - 1)
    sign = b[31] >> 7
    if y >= P:
        return None
    x2 = (y * y - 1) * pow(D * y * y + 1, P - 2, P) % P
    x = _sqrt(x2)
    if x is None:
        return None
    if (x & 1) != sign:
        x = P - x
    if x == 0 and sign:
        return None
    return (x, y, 1, x * y % P)


def _base():
    By = 4 * pow(5, P - 2, P) % P
    Bx = _sqrt((By * By - 1) * pow(D * By * By + 1, P - 2, P) % P)
    if Bx % 2 != 0:
        Bx = P - Bx
    return (Bx, By, 1, Bx * By % P)


B = _base()


def ed25519_public(seed: bytes) -> bytes:
    h = sha512(seed)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= (1 << 254)
    return _pt_encode(_pt_mul(a, B))


def ed25519_sign(seed: bytes, msg: bytes) -> bytes:
    h = sha512(seed)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= (1 << 254)
    prefix = h[32:]
    A = _pt_encode(_pt_mul(a, B))
    r = int.from_bytes(sha512(prefix + msg), "little") % Q
    R = _pt_encode(_pt_mul(r, B))
    k = int.from_bytes(sha512(R + A + msg), "little") % Q
    S = (r + k * a) % Q
    return R + S.to_bytes(32, "little")


def ed25519_verify(public: bytes, msg: bytes, sig: bytes) -> bool:
    if len(sig) != 64:
        return False
    R = sig[:32]
    S = int.from_bytes(sig[32:], "little")
    if S >= Q:
        return False
    A = _pt_decode(public)
    Rp = _pt_decode(R)
    if A is None or Rp is None:
        return False
    k = int.from_bytes(sha512(R + public + msg), "little") % Q
    left = _pt_mul(S, B)
    right = _pt_add(Rp, _pt_mul(k, A))
    return _pt_encode(left) == _pt_encode(right)
