"""N3XUS ULTRA core: handshake, provenance, content store, chrono log, seal."""
from __future__ import annotations
import base64, hashlib, hmac, json, os, time
from pathlib import Path

DEFAULT_KEY = os.environ.get("N3X_HANDSHAKE_KEY", "n3xus-55-45-17-local")


def issue_token(key: str = DEFAULT_KEY, nonce: str | None = None, ttl: int = 300) -> str:
    claims = {"creator_share": 55, "protocol_share": 45, "gate": 17,
              "nonce": nonce or os.urandom(8).hex(), "exp": int(time.time()) + ttl}
    body = base64.urlsafe_b64encode(
        json.dumps(claims, sort_keys=True, separators=(",", ":")).encode()
    ).decode().rstrip("=")
    sig = hmac.new(key.encode(), body.encode(), hashlib.sha512).hexdigest()
    return f"{body}.{sig}"


def verify_token(token: str, key: str = DEFAULT_KEY):
    try:
        body, sig = token.rsplit(".", 1)
    except ValueError:
        return False, "malformed"
    want = hmac.new(key.encode(), body.encode(), hashlib.sha512).hexdigest()
    if not hmac.compare_digest(want, sig):
        return False, "bad_signature"
    try:
        pad = "=" * (-len(body) % 4)
        claims = json.loads(base64.urlsafe_b64decode(body + pad))
    except Exception:
        return False, "bad_payload"
    if claims.get("creator_share") != 55 or claims.get("protocol_share") != 45:
        return False, "not_55_45"
    if claims["creator_share"] + claims["protocol_share"] != 100:
        return False, "split_not_100"
    if claims.get("gate") != 17:
        return False, "gate_not_17"
    if int(claims.get("exp", 0)) < int(time.time()):
        return False, "expired"
    return True, claims


def digest512(data: bytes) -> str:
    return hashlib.sha512(data).hexdigest()


def cid512(data: bytes) -> str:
    return "b512" + digest512(data)


class VaultIPLD:
    def __init__(self) -> None:
        self._store = {}

    def put(self, data: bytes) -> dict:
        c = cid512(data); self._store[c] = bytes(data)
        return {"cid": c, "bytes": len(data), "ts": int(time.time())}

    def get(self, cid: str) -> bytes:
        return self._store[cid]

    def __len__(self) -> int:
        return len(self._store)


class ChronoLog:
    def __init__(self) -> None:
        self.entries = []

    def append(self, event: dict) -> dict:
        prev = self.entries[-1]["digest"] if self.entries else "0" * 128
        payload = json.dumps({"i": len(self.entries), "prev": prev, "event": event},
                             sort_keys=True, separators=(",", ":")).encode()
        d = digest512(payload)
        e = {"index": len(self.entries), "prev": prev, "event": event, "digest": d}
        self.entries.append(e)
        return e

    def snapshot(self, i: int) -> dict:
        return self.entries[i]

    def verify(self):
        prev = "0" * 128
        for i, e in enumerate(self.entries):
            payload = json.dumps({"i": i, "prev": prev, "event": e["event"]},
                                 sort_keys=True, separators=(",", ":")).encode()
            if e["index"] != i or e["prev"] != prev or e["digest"] != digest512(payload):
                return False, i
            prev = e["digest"]
        return True, len(self.entries)


def _merkle(hashes):
    if not hashes:
        return digest512(b"")
    layer = [bytes.fromhex(h) for h in hashes]
    while len(layer) > 1:
        if len(layer) % 2:
            layer.append(layer[-1])
        layer = [hashlib.sha512(layer[i] + layer[i + 1]).digest()
                 for i in range(0, len(layer), 2)]
    return layer[0].hex()


def kernel_seal(root, exclude=(".git", "__pycache__")) -> dict:
    root = Path(root); files = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if any(part in rel.split("/") for part in exclude):
            continue
        files[rel] = digest512(p.read_bytes())
    return {"locked_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "handshake": "55-45-17", "policy": "PRESERVE_FIRST_ADD_IN_ONLY",
            "fabric": "n3xus_ultra", "excluded": list(exclude),
            "file_count": len(files), "merkle_root": _merkle(list(files.values())),
            "files": files}


def verify_seal(root, receipt: dict, exclude=(".git", "__pycache__")):
    declared = receipt.get("files", {}); actual = kernel_seal(root, exclude)
    problems = []
    for rel, h in declared.items():
        if rel not in actual["files"]:
            problems.append(f"missing {rel}")
        elif actual["files"][rel] != h:
            problems.append(f"changed {rel}")
    for rel in actual["files"]:
        if rel not in declared:
            problems.append(f"added {rel}")
    if actual["merkle_root"] != receipt.get("merkle_root"):
        problems.append("merkle_root mismatch")
    return (not problems), len(actual["files"]), problems
