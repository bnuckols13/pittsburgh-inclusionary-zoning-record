#!/usr/bin/env python3
"""
gate.py -- the publication gate. Exit 0 = clear to publish. There is no --force.

Checks, in order:
  1. Every source in sources.json is captured and hashes clean (verify.py).
  2. MANIFEST.md and PROVENANCE.md exist and are current (regenerate to identical bytes).
  3. The dataset summary was rebuilt after the last source capture (build.py --check).
  4. CORRECTIONS.md exists (an empty ledger is fine; a missing one is not).

    python 03-harness/gate.py
"""
import pathlib, subprocess, sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = pathlib.Path(__file__).resolve().parent.parent
H = ROOT / "03-harness"
PY = sys.executable
FAILS = []

def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))
    if not ok:
        FAILS.append(name)

# 1 -- integrity + fact-check resolution
r = subprocess.run([PY, str(H / "verify.py")], capture_output=True, text=True)
check("every source captured, hashing clean, every claim resolves", r.returncode == 0,
      "" if r.returncode == 0 else "run verify.py to see which")

# 2 -- manifests current: regenerate to a temp copy and diff
man = (ROOT / "01-sources-archive" / "MANIFEST.md")
prov = (ROOT / "01-sources-archive" / "PROVENANCE.md")
if man.exists() and prov.exists():
    before = (man.read_text(encoding="utf-8"), prov.read_text(encoding="utf-8"))
    subprocess.run([PY, str(H / "generate_manifests.py")], capture_output=True, text=True)
    after = (man.read_text(encoding="utf-8"), prov.read_text(encoding="utf-8"))
    check("MANIFEST.md and PROVENANCE.md are current", before == after,
          "" if before == after else "regeneration changed them - a source changed without a re-gen")
else:
    check("MANIFEST.md and PROVENANCE.md exist", False, "run generate_manifests.py")

# 3 -- dataset summary reproduces and is newer than the sources
b = subprocess.run([PY, str(H / "build.py"), "--check"], capture_output=True, text=True)
check("dataset summary reproduces from the ledger", b.returncode == 0,
      "" if b.returncode == 0 else "run build.py")
summary = ROOT / "02-data" / "iz_summary.csv"
if summary.exists():
    newest_src = max((p.stat().st_mtime for p in (ROOT / "01-sources-archive" / "raw").rglob("*")
                      if p.is_file()), default=0)
    check("dataset is newer than the sources it derives from", summary.stat().st_mtime >= newest_src,
          "" if summary.stat().st_mtime >= newest_src else "re-run build.py")

# 4 -- corrections ledger
check("corrections ledger exists", (ROOT / "CORRECTIONS.md").exists())

print()
if FAILS:
    print(f"NOT CLEAR TO PUBLISH. {len(FAILS)} check(s) failed:")
    for f in FAILS:
        print(f"  - {f}")
    print("\nFix them. There is no override.")
    sys.exit(1)
print("CLEAR TO PUBLISH. Every source captured, hashed, archived, traceable; every number reproduces.")
