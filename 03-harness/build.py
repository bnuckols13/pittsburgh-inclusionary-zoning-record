#!/usr/bin/env python3
"""
build.py -- aggregate the IZ project ledger into the tally the city never published.

The story's finding is a data vacuum: after six years, no one had compiled how many
affordable units inclusionary zoning has actually produced. 02-data/iz_projects.csv is
that compilation, each row sourced. This script reduces it to the headline figures and
writes 02-data/iz_summary.csv, so the number in the showcase traces to rows a reader can
open, not to a claim in a hearing.

    python 03-harness/build.py           # write iz_summary.csv
    python 03-harness/build.py --check   # recompute in memory and compare; write nothing

Deterministic and offline: it reads only the committed CSVs.
"""
import argparse, csv, pathlib, sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ap = argparse.ArgumentParser()
ap.add_argument("--check", action="store_true",
                help="recompute and compare against the committed summary; write nothing")
ARGS = ap.parse_args()

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "02-data"

def num(x):
    x = (x or "").strip()
    return int(x) if x.isdigit() else 0

def rows(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

projects = rows("iz_projects.csv")

# The disaggregation the dueling claims blur together: completed vs under construction vs
# proposed vs avoided. "IZ-attributable" excludes the LIHTC project that was exempt.
completed_iz  = sum(num(r["affordable_units"]) for r in projects
                    if r["iz_status"] == "subject" and r["stage"] == "completed")
under_constr  = sum(num(r["affordable_units"]) for r in projects if r["stage"] == "under_construction")
proposed      = sum(num(r["affordable_units"]) for r in projects if r["stage"] == "proposed")
bunched_out   = sum(1 for r in projects if r["iz_status"] == "bunched_out")
exempt_lihtc  = sum(num(r["affordable_units"]) for r in projects if r["iz_status"] == "exempt")

summary = [
    ("affordable_units_completed_iz", completed_iz,
     "Deed-restricted affordable units delivered by COMPLETED market-rate projects subject to IZ. This is the 'fewer than 40 units' the opposition cites."),
    ("affordable_units_under_construction", under_constr,
     "Affordable units in projects under construction (e.g. The Caroline, 16 of 159). Not yet occupiable."),
    ("affordable_units_proposed_pipeline", proposed,
     "Affordable units claimed in the proposed pipeline (Boykowycz: 100+ across five Oakland projects). Attributed to testimony, not itemized."),
    ("projects_bunched_out", bunched_out,
     "Projects documented as downsized to 19 units to avoid the 20-unit IZ trigger. Deliver zero affordable units."),
    ("affordable_units_exempt_lihtc", exempt_lihtc,
     "Affordable units from a 100% LIHTC project (Sixth Ward Flats) that is NOT attributable to the IZ mandate."),
]

# Guardrails: the numbers that anchor the showcase must not drift silently.
assert completed_iz == 35, f"completed IZ-attributable affordable units drifted from 35 (got {completed_iz})"
assert bunched_out == 3, f"documented bunching projects drifted from 3 (got {bunched_out})"

out = DATA / "iz_summary.csv"
if ARGS.check:
    import io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["metric", "value", "definition"])
    for k, v, d in summary:
        w.writerow([k, v, d])
    fresh = buf.getvalue()
    committed = out.read_text(encoding="utf-8") if out.exists() else ""
    if fresh.replace("\r\n", "\n") != committed.replace("\r\n", "\n"):
        print("REPRODUCTION FAILED: recomputed summary differs from the committed iz_summary.csv")
        sys.exit(1)
    print(f"reproduced iz_summary.csv; completed IZ-attributable affordable units = {completed_iz}, "
          f"under construction = {under_constr}, proposed pipeline = {proposed}, bunched-out = {bunched_out}")
    sys.exit(0)

with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["metric", "value", "definition"])
    for k, v, d in summary:
        w.writerow([k, v, d])

print(f"wrote {out.name}")
print(f"  completed, IZ-attributable, occupiable affordable units: {completed_iz}")
print(f"  under construction: {under_constr}   proposed pipeline (testimony): {proposed}   bunched-out projects: {bunched_out}")
print("  the gap between 35 completed and a 100+ pipeline claim is the data vacuum the story reports.")
