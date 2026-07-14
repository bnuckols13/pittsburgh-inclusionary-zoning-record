#!/usr/bin/env python3
"""
verify.py -- the check a reader runs. No network, no keys.

Two jobs:
  1. Integrity: re-hash every archived source and compare to its recorded .sha256 sidecar.
  2. The runnable fact-check: every source_id cited in 02-data/ (and every row of the
     contested-claims ledger) must resolve to a source that is in sources.json and captured.
     A claim whose evidence is not in the archive does not pass.

    python 03-harness/verify.py

Exit 0 = every source hashes clean and every cited claim resolves to an archived source.
Exit 1 = a hash changed, a file is missing, or a claim cites evidence that is not archived.
"""
import csv, hashlib, json, pathlib, sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCH = ROOT / "01-sources-archive"
DATA = ROOT / "02-data"

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def main():
    cfg = json.loads((ARCH / "sources.json").read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in cfg["sources"]}

    # 1 -- integrity
    print("Integrity (re-hash every archived source):")
    ok = missing = bad = 0
    for s in cfg["sources"]:
        p = ARCH / s["path"]
        side = p.with_suffix(p.suffix + ".sha256")
        if not p.exists():
            print(f"  NOT CAPTURED  {s['id']}"); missing += 1; continue
        if not side.exists():
            print(f"  NO SIDECAR    {s['id']}"); bad += 1; continue
        recorded = side.read_text(encoding="utf-8").split()[0]
        actual = sha256(p)
        if recorded == actual:
            print(f"  OK            {s['id']}  {actual[:16]}...") ; ok += 1
        else:
            print(f"  HASH MISMATCH {s['id']}\n     recorded {recorded}\n     actual   {actual}"); bad += 1

    # 2 -- the runnable fact-check: cited source_ids must be archived
    print("\nFact-check (every cited claim resolves to an archived source):")
    unresolved = 0
    cited = set()
    for name in ("iz_projects.csv", "iz_parameters.csv", "iz_timeline.csv",
                 "hearing_tally.csv", "neighborhood_construction.csv", "contested_claims.csv"):
        fp = DATA / name
        if not fp.exists():
            continue
        with open(fp, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                sid = (row.get("source_id") or "").strip()
                if sid:
                    cited.add(sid)
    captured_ids = {s["id"] for s in cfg["sources"]
                    if (ARCH / s["path"]).exists() and (ARCH / s["path"]).with_suffix(
                        (ARCH / s["path"]).suffix + ".sha256").exists()}
    for sid in sorted(cited):
        if sid in captured_ids:
            print(f"  RESOLVES      {sid}")
        elif sid in by_id:
            print(f"  NOT CAPTURED  {sid}  (in sources.json, bytes missing)"); unresolved += 1
        else:
            print(f"  UNKNOWN       {sid}  (cited in data, absent from sources.json)"); unresolved += 1

    # Per-claim confirmation for the contested-claims ledger specifically.
    claims = list(csv.DictReader(open(DATA / "contested_claims.csv", newline="", encoding="utf-8")))
    claim_unresolved = [c["claim_id"] for c in claims if c["source_id"].strip() not in captured_ids]
    print(f"\n{len(claims)} contested claims; "
          f"{len(claims) - len(claim_unresolved)} resolve to an archived source, "
          f"{len(claim_unresolved)} do not"
          + (f": {', '.join(claim_unresolved)}" if claim_unresolved else "."))

    print(f"\n{ok} verified, {missing} not captured, {bad} failed; {unresolved} cited source(s) unresolved.")
    return 0 if (bad == 0 and missing == 0 and unresolved == 0) else 1

if __name__ == "__main__":
    sys.exit(main())
