#!/usr/bin/env bash
# Dumps the 12 minting accounts from the local n3xuscoin account service.
# Read-only. No network beyond 127.0.0.1. No invented figures.
set -uo pipefail
OUT=$HOME/PUABO_MINT_NUMBERS_$(date +%Y%m%dT%H%M%SZ)
mkdir -p "$OUT"
echo "== account service 127.0.0.1:8088 =="
for p in / /health /accounts /api/accounts /v1/accounts /api/v1/accounts /balances /api/balances; do
  code=$(curl -s -o "$OUT/acc$(echo "$p" | tr '/' '_').json" -w '%{http_code}' --max-time 3 "http://127.0.0.1:8088$p" 2>/dev/null)
  echo "  $p -> ${code:-000}"
done

echo "== account source files =="
find /opt/n3xcoin -maxdepth 5 -type f \( -name '*.db' -o -name '*.sqlite' -o -name '*.sqlite3' -o -name '*.json' \) 2>/dev/null | head -30 | tee "$OUT/source_files.txt"

echo "== parsed accounts =="
python3 - "$OUT" <<'PY'
import json, glob, sys, os
out = sys.argv[1]

def rows(x):
    if isinstance(x, list):
        return x
    if isinstance(x, dict):
        for k in ("accounts", "data", "items", "result", "balances", "wallets"):
            if isinstance(x.get(k), list):
                return x[k]
    return None

found = False
for f in sorted(glob.glob(out + "/acc*.json")):
    try:
        d = json.load(open(f))
    except Exception:
        continue
    r = rows(d)
    if r is None:
        continue
    found = True
    print(f"SOURCE {os.path.basename(f)} COUNT {len(r)}")
    for i, a in enumerate(r, 1):
        if isinstance(a, dict):
            addr = a.get("address") or a.get("id") or a.get("account") or a.get("name") or a.get("pubkey")
            bal = a.get("balance") or a.get("amount") or a.get("value") or a.get("coins")
            print(f"{i:02d}  {addr}  {bal}")
        else:
            print(f"{i:02d}  {a}")

if not found:
    print("NO_JSON_ACCOUNT_LIST")
PY

echo "== sqlite candidates =="
for db in $(grep -E '\.(db|sqlite|sqlite3)$' "$OUT/source_files.txt" 2>/dev/null | head -5); do
  echo "-- $db"
  python3 - "$db" <<'PY'
import sqlite3, sys
db = sys.argv[1]
try:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    cur = con.cursor()
    tabs = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
    print("  tables:", ", ".join(tabs[:20]))
    for t in tabs:
        if any(k in t.lower() for k in ("account", "wallet", "balance")):
            try:
                n = cur.execute(f"select count(*) from {t}").fetchone()[0]
                print(f"  {t}: {n} rows")
                for row in cur.execute(f"select * from {t} limit 12"):
                    print("   ", row)
            except Exception as e:
                print("   ", t, "ERR", e)
except Exception as e:
    print("  ERR", e)
PY
done

echo "report dir: $OUT"
