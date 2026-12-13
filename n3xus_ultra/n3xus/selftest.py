"""Dependency-free self-test for all 22 modules + core primitives."""
from __future__ import annotations
import base64, hashlib, hmac, json, sys, time
from pathlib import Path
from .core import ChronoLog, VaultIPLD, digest512, issue_token, verify_token
from .modules import LAYERS, REGISTRY, build_registry, run

PASS = 0; FAIL = 0
def check(n, c):
    global PASS, FAIL
    if c: PASS += 1
    else:
        FAIL += 1; print("FAIL", n)

SAMPLES = {
    "N3X:DER-AGGREGATOR": {"assets": [{"id": "solar1", "kw": 100}, {"id": "bess1", "kw": 50}], "dispatch_kw": 120},
    "N3X:COMPUTE-SHAPER": {"jobs": [{"id": "j1", "watt_kw": 40, "priority": 2}, {"id": "j2", "watt_kw": 80, "priority": 1, "interruptible": True}], "budget_kw": 100},
    "N3X:BESS-BUFFER": {"delta_kw": 30, "reserve_kwh": 10, "load_kw": 20},
    "N3X:GRID-SETTLE": {"receipts": [{"value": 100.0}, {"value": 50.5}]},
    "N3X:VSERVER-UPGRADE": {"profile": {"vcpu": 4, "mem_mib": 8192}},
    "N3X:CXL-FABRIC": {"size_mib": 1024, "tier": "HOT_CXL_TIER"},
    "N3X:PHOTONIC-BUS": {"src": "a", "dst": "b"},
    "N3X:GPU-SUPERGRID": {"a": [[1, 2], [3, 4]], "b": [[5, 6], [7, 8]]},
    "N3X:EXASCALE-SCHED": {"jobs": [{"id": "a", "watt_kw": 50, "priority": 2}, {"id": "b", "watt_kw": 60, "priority": 1}], "envelope_kw": 100},
    "N3X:ONTOLOGY-DAG": {"records": [{"id": "x", "links": ["y"]}, {"id": "y"}]},
    "N3X:AIP-LOCAL": {"task": {"action": "write", "target": "ledger"}, "guardrails": {"block_writes": True}},
    "N3X:GOTHAM-SPATIAL": {"entities": ["a", "b", "c", "d"], "links": [["a", "b"], ["b", "c"], ["c", "d"], ["a", "d"]]},
    "N3X:APOLLO-WASM": {"bundle": "hello", "manifest": {"sha512": digest512(b"hello")}},
    "N3X:VAULT-IPLD": {"payload": "payload-bytes"},
    "N3X:ZK-GATE": {"secret": "s3cr3t", "nonce": "n1"},
    "N3X:CHRONO-LOG": {"events": [{"e": 1}, {"e": 2}]},
    "N3X:MESH-RTC": {"origin": "node0", "event": "cid:abc", "peers": 3},
    "N3X:PULSE-K3S": {"slot": 2},
    "N3X:ORBIT-SIM": {"tier": "LEO_550KM"},
    "WELL-KNOWN-N3XUS": {},
    "PUABO:v-COS": {"viewport": "SPATIAL", "pillar": "all"},
    "N3X:AEGIS-PATCH-V3RT3X": {"existing_keys": ["a", "b"], "final_keys": ["a", "b", "c"]},
}

def main() -> int:
    ctx = {"vault": VaultIPLD(), "chrono": ChronoLog(), "clock": 0}
    total = sum(len(v) for v in LAYERS.values())
    check("22 modules", total == 22 and len(REGISTRY) == 22)
    for name in REGISTRY:
        try:
            out = run(name, SAMPLES[name], ctx)
            check(name + " receipt", out["receipt"]["cid"].startswith("b512"))
        except Exception as e:
            check(name + " (" + str(e) + ")", False)
    ok, _ = verify_token(issue_token()); check("handshake valid", ok)
    t = issue_token(); bad = t[:-1] + ("0" if t[-1] != "0" else "1")
    check("handshake tamper", not verify_token(bad)[0])
    cl = {"creator_share": 60, "protocol_share": 40, "gate": 17, "nonce": "x", "exp": int(time.time()) + 300}
    body = base64.urlsafe_b64encode(json.dumps(cl, sort_keys=True, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = hmac.new(b"n3xus-55-45-17-local", body.encode(), hashlib.sha512).hexdigest()
    check("handshake 60/40 rejected", not verify_token(body + "." + sig)[0])
    g = run("N3X:GRID-SETTLE", {"receipts": [{"value": 150.5}]}, ctx)
    check("80/20 exact", g["operator_80"] == 120.4 and g["treasury_20"] == 30.1)
    ap = run("N3X:APOLLO-WASM", {"bundle": "x", "manifest": {"sha512": "deadbeef"}}, ctx)
    check("apollo rollback", ap["verdict"] == "ROLLBACK_TRIGGERED")
    ag = run("N3X:AEGIS-PATCH-V3RT3X", {"existing_keys": ["a", "b"], "final_keys": ["a"]}, ctx)
    check("aegis removal fails", ag["verdict"] == "FAIL")
    lc = run("N3X:ORBIT-SIM", {"tier": "LOCAL_VBM"}, ctx)["rtt_ms"]
    ll = run("N3X:ORBIT-SIM", {"tier": "LEO_550KM"}, ctx)["rtt_ms"]
    check("LEO slower", ll > lc)
    gm = run("N3X:GPU-SUPERGRID", {"a": [[1, 2], [3, 4]], "b": [[5, 6], [7, 8]]}, ctx)
    check("matmul", gm["result"] == [[19, 22], [43, 50]])
    log = ChronoLog(); log.append({"a": 1}); log.append({"a": 2})
    check("chrono intact", log.verify()[0]); log.entries[0]["event"] = {"a": 9}
    check("chrono tamper", not log.verify()[0])
    v = VaultIPLD(); r = v.put(b"abc"); check("vault", v.get(r["cid"]) == b"abc")
    reg = build_registry()
    wd = Path(__file__).resolve().parent.parent / ".well-known"; wd.mkdir(exist_ok=True)
    (wd / "n3xus.json").write_text(json.dumps(reg, indent=2) + "\n")
    check("registry 22", len(reg["modules"]) == 22)
    print("\nRESULT: PASS=%d FAIL=%d" % (PASS, FAIL))
    return 0 if FAIL == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
