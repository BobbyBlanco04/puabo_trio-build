"""Kernel-lock CLI: seal the module tree (sha512 per file + merkle root + receipt)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .core import kernel_seal, verify_seal


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="n3xus.kernel_lock")
    ap.add_argument("mode", choices=("build", "verify"))
    ap.add_argument("--root", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(argv); root = Path(a.root).resolve(); out = Path(a.out).resolve()
    if a.mode == "build":
        r = kernel_seal(root); out.write_text(json.dumps(r, indent=2) + "\n")
        print("sealed %d files  merkle=%s  -> %s" % (r["file_count"], r["merkle_root"][:16], out))
        return 0
    r = json.loads(out.read_text()); ok, n, problems = verify_seal(root, r)
    print("examined %d files; problems %d" % (n, len(problems)))
    for p in problems: print("  ", p)
    print("RESULT:", "INTACT" if ok else "DRIFTED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
