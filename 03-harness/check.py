#!/usr/bin/env python3
"""
check.py -- the one command a reader runs. No network, no keys.

    python 03-harness/check.py

Runs verify.py (re-hash every source; confirm every claim resolves to an archived source)
then build.py --check (recompute the affordable-units tally and confirm it reproduces).

Exit 0 = trustworthy: hashes match, claims resolve, the numbers reproduce.
Exit 1 = something did not check out; the detail is printed above the verdict.
"""
import pathlib, subprocess, sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

H = pathlib.Path(__file__).resolve().parent
PY = sys.executable

def run(script, *a):
    r = subprocess.run([PY, str(H / script), *a], capture_output=True, text=True)
    return r.returncode, ((r.stdout or "") + (r.stderr or "")).rstrip()

def main():
    print("Checking the archive. Nothing here needs a network or a private key.\n")
    print("--- integrity + fact-check (verify.py) " + "-" * 22)
    v_rc, v_out = run("verify.py"); print(v_out)
    print("\n--- reproduction (build.py --check) " + "-" * 25)
    b_rc, b_out = run("build.py", "--check"); print(b_out)
    ok = (v_rc == 0 and b_rc == 0)
    print("\n" + "=" * 62)
    if ok:
        print("TRUSTED. Every source hashes clean, every claim resolves to an archived")
        print("source, and the affordable-units tally reproduces from the ledger.")
    else:
        print("NOT CLEAN. A check above failed. Read it before relying on the numbers.")
    print("=" * 62)
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
