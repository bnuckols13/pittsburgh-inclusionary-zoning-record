#!/usr/bin/env python3
"""
make_workbook.py -- build the shareable .xlsx from the committed CSVs.

House style follows the OTB chart-data workbook: a "Start here" tab, one tab per view,
and a Sources tab. Everything derives from 02-data/ and 01-sources-archive/sources.json, so
the workbook never disagrees with the harness. Regenerate; never hand-edit the .xlsx.

    python 03-harness/make_workbook.py
"""
import csv, json, pathlib, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "02-data"
OUT = ROOT / "spreadsheet" / "Pittsburgh-IZ-Record.xlsx"
OUT.parent.mkdir(exist_ok=True)

INK = "0B0B0B"; ACCENT = "2A78D6"; PAPER = "FBFAF7"; MUTE = "52514E"
head_fill = PatternFill("solid", fgColor=ACCENT)
head_font = Font(color="FFFFFF", bold=True, size=11, name="Calibri")
title_font = Font(color=INK, bold=True, size=15, name="Calibri")
mute_font = Font(color=MUTE, size=10, name="Calibri")
thin = Side(style="thin", color="D9D6CE")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

def load(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        r = list(csv.reader(f))
    return r[0], r[1:]

def sheet_from_csv(wb, title, csvname, widths=None):
    header, rows = load(csvname)
    ws = wb.create_sheet(title)
    ws.append(header)
    for c in range(1, len(header) + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill = head_fill; cell.font = head_font
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.border = border
    for row in rows:
        ws.append(row)
    ws.freeze_panes = "A2"
    for i, w in enumerate((widths or []), start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    if not widths:
        for i in range(1, len(header) + 1):
            ws.column_dimensions[get_column_letter(i)].width = 20
    for r in range(2, ws.max_row + 1):
        for c in range(1, len(header) + 1):
            ws.cell(row=r, column=c).alignment = Alignment(vertical="top", wrap_text=True)
    return ws

wb = Workbook()
# --- Start here ---
ws = wb.active; ws.title = "Start here"
ws.sheet_view.showGridLines = False
ws["A1"] = "Pittsburgh Inclusionary Zoning Record"; ws["A1"].font = title_font
lines = [
    "",
    "The project-level dataset behind Brian Nuckols's Public Source story on Mayor Gainey's",
    "citywide inclusionary-zoning proposal (published Sept 10, 2025).",
    "",
    "The story's finding is a data vacuum: six years in, no one had compiled how many affordable",
    "units the mandate has actually produced. This workbook is that compilation, each row sourced.",
    "",
    "Tabs:",
    "  Projects            every IZ-relevant development, disaggregated by stage (completed / building / proposed / avoided)",
    "  Summary             the headline tally (35 completed, 16 under construction, 100+ claimed pipeline, 3 bunched-out)",
    "  Parameters          the policy rules (20 units, 10%, $37,600 at 50% AMI, 35 years, 4 to 90 neighborhoods)",
    "  Timeline            the overlay's history, 2015 to the Sept 2025 hearing",
    "  Hearing             who testified (70 spoke: 40 for, 30 against)",
    "  Contested claims    the dueling evidence, each claim traced to what its source actually says",
    "  Neighborhood data   the opposition study's construction figures (not statistically significant)",
    "  Sources             every archived, hashed source, with its origin URL",
    "",
    "Every figure reproduces from the public repository:  python 03-harness/check.py",
    "Data CC BY 4.0 · code MIT · byline Brian Nuckols · Public Source",
]
for i, t in enumerate(lines, start=2):
    ws.cell(row=i, column=1, value=t).font = mute_font if t.startswith("  ") or "reproduce" in t or "CC BY" in t else Font(color=INK, size=11)
ws.column_dimensions["A"].width = 110

sheet_from_csv(wb, "Projects", "iz_projects.csv",
               [26, 22, 16, 13, 11, 12, 16, 12, 18, 46])
# Summary
header, rows = load("iz_summary.csv")
ws = wb.create_sheet("Summary")
ws.append(header)
for c in range(1, len(header)+1):
    cell = ws.cell(row=1, column=c); cell.fill = head_fill; cell.font = head_font; cell.border = border
for row in rows: ws.append(row)
ws.column_dimensions["A"].width = 36; ws.column_dimensions["B"].width = 10; ws.column_dimensions["C"].width = 70
for r in range(2, ws.max_row+1):
    ws.cell(row=r, column=3).alignment = Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "A2"

sheet_from_csv(wb, "Parameters", "iz_parameters.csv", [34, 14, 16, 60, 20])
sheet_from_csv(wb, "Timeline", "iz_timeline.csv", [14, 66, 22, 22])
sheet_from_csv(wb, "Hearing", "hearing_tally.csv", [30, 10, 60, 20])
sheet_from_csv(wb, "Contested claims", "contested_claims.csv", [10, 10, 52, 26, 22, 60, 34])
sheet_from_csv(wb, "Neighborhood data", "neighborhood_construction.csv",
               [18, 16, 11, 13, 12, 13, 16, 16, 16, 20])

# --- Sources ---
cfg = json.loads((ROOT / "01-sources-archive" / "sources.json").read_text(encoding="utf-8"))
ws = wb.create_sheet("Sources")
hdr = ["id", "title", "publisher", "url", "archived_path", "supports"]
ws.append(hdr)
for c in range(1, len(hdr)+1):
    cell = ws.cell(row=1, column=c); cell.fill = head_fill; cell.font = head_font; cell.border = border
for s in cfg["sources"]:
    ws.append([s["id"], s.get("title",""), s.get("publisher",""), s["url"], s["path"], s.get("supports","")])
for i, w in enumerate([20, 46, 24, 50, 26, 50], start=1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = "A2"

wb.save(OUT)
print(f"wrote {OUT.relative_to(ROOT)} with {len(wb.sheetnames)} tabs: {', '.join(wb.sheetnames)}")
