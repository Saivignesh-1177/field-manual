"""Build the Field Manual spreadsheets into dist/xlsx/ from the Markdown templates.

Usage: python tools/build_xlsx.py [--no-verify]
Every workbook gets a README sheet, frozen headers, data validation, conditional formatting,
real formulas and the worked-example rows from the source template.
Verification: if LibreOffice is installed, each workbook is recalculated headless and every
formula cell is checked for errors. Otherwise formula strings are checked for balance only.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fm_common as fm  # noqa: E402

ROOT = fm.ROOT
OUT = fm.DIST_DIR / "xlsx"
MAXR = 300  # rows pre-filled with formulas and validation

NAVY = "0B1F3A"
GREEN = "1FAF73"
BLUE = "2F6FE0"
EXAMPLE_FILL = PatternFill("solid", fgColor="EAF2FF")
HEAD_FILL = PatternFill("solid", fgColor=NAVY)
HEAD_FONT = Font(bold=True, color="FFFFFF")
CALC_FILL = PatternFill("solid", fgColor="F2F4F7")
THIN = Side(style="thin", color="C9D3E3")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
FILLS = {
    "Critical": "FF6B6B", "High": "FFA15C", "Medium": "FFD966", "Low": "8FE3B5",
    "P0": "FF6B6B", "P1": "FFA15C", "P2": "FFD966", "P3": "8FE3B5", "P4": "A9C4FF",
}
DATE_FMT = "yyyy-mm-dd"
SUMMARY = []


# ================================================================ helpers
def md_plain(s: str) -> str:
    s = fm.strip_md_inline(s or "")
    return s.replace("<br>", "\n").strip()


def to_date(s: str):
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s or "")
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def header(ws, cols: list[tuple[str, int]], row: int = 1, calc: set[int] | None = None):
    for i, (name, width) in enumerate(cols, start=1):
        c = ws.cell(row=row, column=i, value=name)
        c.fill = HEAD_FILL if not (calc and i in calc) else PatternFill("solid", fgColor="24477F")
        c.font = HEAD_FONT
        c.alignment = Alignment(wrap_text=True, vertical="center")
        c.border = BORDER
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.row_dimensions[row].height = 34
    ws.freeze_panes = ws.cell(row=row + 1, column=1)
    ws.auto_filter.ref = f"A{row}:{get_column_letter(len(cols))}{row + MAXR}"


def style_body(ws, first: int, last: int, ncols: int, calc_cols: set[int] = frozenset(), date_cols: set[int] = frozenset(),
               example_rows: int = 0):
    for r in range(first, last + 1):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=r, column=c)
            cell.alignment = WRAP
            cell.border = BORDER
            if c in calc_cols:
                cell.fill = CALC_FILL
            elif r < first + example_rows:
                cell.fill = EXAMPLE_FILL
            if c in date_cols:
                cell.number_format = DATE_FMT


def dv_list(ws, rng: str, values: list[str] | str, prompt: str = ""):
    formula = values if isinstance(values, str) else '"' + ",".join(values) + '"'
    dv = DataValidation(type="list", formula1=formula, allow_blank=True, showDropDown=False)
    dv.error = "Pick a value from the list."
    dv.errorTitle = "Invalid value"
    if prompt:
        dv.prompt = prompt
        dv.showInputMessage = True
    ws.add_data_validation(dv)
    dv.add(rng)


def dv_whole(ws, rng: str, lo: int, hi: int):
    dv = DataValidation(type="whole", operator="between", formula1=str(lo), formula2=str(hi), allow_blank=True)
    dv.error = f"Enter a whole number from {lo} to {hi}."
    ws.add_data_validation(dv)
    dv.add(rng)


def dv_decimal(ws, rng: str, lo: float, hi: float):
    dv = DataValidation(type="decimal", operator="between", formula1=str(lo), formula2=str(hi), allow_blank=True)
    dv.error = f"Enter a number from {lo} to {hi}."
    ws.add_data_validation(dv)
    dv.add(rng)


def dv_date(ws, rng: str):
    dv = DataValidation(type="date", operator="greaterThan", formula1="36526", allow_blank=True)
    dv.error = "Enter a date (yyyy-mm-dd)."
    ws.add_data_validation(dv)
    dv.add(rng)


def band_cf(ws, rng: str, values: list[str]):
    first = rng.split(":")[0]
    for v in values:
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{v}"'], fill=PatternFill("solid", fgColor=FILLS.get(v, "DDDDDD")), font=Font(bold=True)))


def flag_cf(ws, rng: str, text: str, color: str = "C0392B"):
    first = rng.split(":")[0].replace("$", "")
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'ISNUMBER(SEARCH("{text}",{first}))'], font=Font(bold=True, color="FFFFFF"),
                                                   fill=PatternFill("solid", fgColor=color)))


def readme(wb: Workbook, title: str, src: str, purpose: str, use_when: str, sheets: list[tuple[str, str]], notes: list[str]):
    ws = wb.active
    ws.title = "README"
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 110
    ws["A1"] = title
    ws["A1"].font = Font(bold=True, size=18, color=NAVY)
    ws["A2"] = "Security Field Manual"
    ws["A2"].font = Font(italic=True, color="5A6B85")
    rows = [("Purpose", purpose), ("Use when", use_when), ("Source", src + " (this workbook is generated from it by tools/build_xlsx.py)"),
            ("Built", dt.date.today().isoformat()), ("", "")]
    rows += [("Sheet: " + n, d) for n, d in sheets]
    rows += [("", ""), ("Colour key", "Navy header: you fill it. Lighter blue header and gray cells: formula, do not overwrite. Light blue rows: worked example from the template (fictional), delete them when you start.")]
    rows += [("Note", n) for n in notes]
    r = 4
    for k, v in rows:
        ws.cell(row=r, column=1, value=k).font = Font(bold=True, color=NAVY)
        c = ws.cell(row=r, column=2, value=v)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        r += 1
    return ws


def src_meta(path: str) -> tuple[str, str, dict, str]:
    meta, body = fm.load(ROOT / path)
    return md_plain(fm.purpose_line(body)), md_plain(fm.use_when(body)), meta, body


def defname(wb, name, ref):
    dn = DefinedName(name, attr_text=ref)
    try:
        wb.defined_names[name] = dn
    except TypeError:
        wb.defined_names.append(dn)


def lists_sheet(wb, lists: dict[str, list[str]]):
    ws = wb.create_sheet("Lists")
    for i, (name, vals) in enumerate(lists.items(), start=1):
        col = get_column_letter(i)
        ws.cell(row=1, column=i, value=name).font = Font(bold=True)
        ws.column_dimensions[col].width = max(14, max((len(v) for v in vals), default=10) + 2)
        for j, v in enumerate(vals, start=2):
            ws.cell(row=j, column=i, value=v)
        defname(wb, "L_" + re.sub(r"\W", "_", name), f"Lists!${col}$2:${col}${len(vals) + 1}")
    ws.sheet_state = "visible"
    return ws


def save(wb: Workbook, name: str, sheets_note: str = ""):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    wb.save(p)
    SUMMARY.append(p)
    print(f"  wrote {p.relative_to(ROOT)}")


# ================================================================ 1. risk register
def risk_register():
    src = "roles/grc-analyst/templates/risk-register.md"
    purpose, use_when, meta, body = src_meta(src)
    zones = fm.parse_zones()["zones"]
    lik, imp, bands, treat = [], [], [], []
    for t in fm.tables_in(body):
        h = [c.lower() for c in t["header"]]
        if h[:2] == ["score", "label"] and not lik:
            lik = [[md_plain(c) for c in r] for r in t["rows"]]
        elif h and h[0] == "score" and len(h) > 2 and "financial" in h[1] and not imp:
            imp = [t["header"]] + [[md_plain(c) for c in r] for r in t["rows"]]
        elif h and h[0].startswith("residual score") and not bands:
            bands = [[md_plain(c) for c in r] for r in t["rows"]]
        elif h and h[0] == "option" and not treat:
            treat = [md_plain(r[0]) for r in t["rows"]]
    m = re.search(r"appetite[^\n]*?above\s+(\d+)", body, re.I)
    appetite = int(m.group(1)) if m else 11
    statuses, trends = ["Open", "In treatment", "Accepted", "Closed"], ["Up", "Flat", "Down", "New"]
    for t in fm.tables_in(body):
        for r in t["rows"]:
            if md_plain(r[0]) == "Status" and "/" in r[1]:
                statuses = [x.strip() for x in md_plain(r[1]).split("/")]
            if md_plain(r[0]) == "Trend" and "/" in r[1]:
                trends = [x.strip() for x in md_plain(r[1]).split("/")] + (["New"] if "New" not in r[1] else [])

    wb = Workbook()
    readme(wb, "Risk register", src, purpose, use_when, [
        ("Register", "One row per risk. Scores, bands, appetite check and review due date are formulas."),
        ("Scales", "Likelihood and impact anchors, score bands and the appetite threshold (cell B2 on this sheet). Change appetite there."),
        ("Heat map", "Count of open risks per residual likelihood x impact cell, live from the Register."),
        ("Lists", "Values behind the dropdowns."),
    ], [f"Score = Likelihood x Impact (1-25). Band lookup uses the Scales sheet. Appetite: residual score above {appetite} needs a funded plan or signed acceptance.",
        "Review due = Last reviewed + 90 days for High and Critical (from the template). For Medium and Low the workbook uses 180 days: a suggested default, change it in Scales!B3.",
        "Worked-example 'Last reviewed' text is split into a date and a 'Reviewed by' column."])

    sc = wb.create_sheet("Scales")
    sc["A1"], sc["B1"] = "Setting", "Value"
    sc["A2"], sc["B2"] = "Risk appetite: residual score above", appetite
    sc["A3"], sc["B3"] = "Review interval Medium/Low (days, suggested default)", 180
    sc["A4"], sc["B4"] = "Review interval High/Critical (days)", 90
    defname(wb, "Appetite", "Scales!$B$2")
    defname(wb, "ReviewLow", "Scales!$B$3")
    defname(wb, "ReviewHigh", "Scales!$B$4")
    r = 6
    sc.cell(row=r, column=1, value="Bands").font = Font(bold=True)
    r += 1
    for i, h in enumerate(["Min", "Max", "Band", "Treatment deadline", "Who may accept", "Max acceptance length"], start=1):
        sc.cell(row=r, column=i, value=h).font = Font(bold=True)
    band_rows = []
    for b in sorted(bands, key=lambda x: int(re.match(r"\d+", x[0]).group())):
        mm = re.match(r"(\d+)\s*-\s*(\d+)", b[0])
        r += 1
        sc.cell(row=r, column=1, value=int(mm.group(1)))
        sc.cell(row=r, column=2, value=int(mm.group(2)))
        for k, v in enumerate(b[1:], start=3):
            sc.cell(row=r, column=k, value=v)
        sc.cell(row=r, column=3).fill = PatternFill("solid", fgColor=FILLS.get(b[1], "DDDDDD"))
        band_rows.append(r)
    b0, b1 = band_rows[0], band_rows[-1]
    defname(wb, "BandMin", f"Scales!$A${b0}:$A${b1}")
    defname(wb, "BandName", f"Scales!$C${b0}:$C${b1}")
    r += 2
    sc.cell(row=r, column=1, value="Likelihood (next 12 months)").font = Font(bold=True)
    r += 1
    for i, h in enumerate(["Score", "Label", "Anchor"], start=1):
        sc.cell(row=r, column=i, value=h).font = Font(bold=True)
    for row in lik:
        r += 1
        for k, v in enumerate(row, start=1):
            sc.cell(row=r, column=k, value=int(v) if k == 1 and v.isdigit() else v).alignment = WRAP
    r += 2
    sc.cell(row=r, column=1, value="Impact (score the highest dimension)").font = Font(bold=True)
    for k, row in enumerate(imp):
        r += 1
        for j, v in enumerate(row, start=1):
            c = sc.cell(row=r, column=j, value=int(v) if j == 1 and str(v).isdigit() else md_plain(v))
            c.alignment = WRAP
            if k == 0:
                c.font = Font(bold=True)
    for col, w in zip("ABCDEF", (44, 14, 40, 30, 30, 30)):
        sc.column_dimensions[col].width = w

    lists_sheet(wb, {"Zone": zones, "Treatment": treat or ["Mitigate", "Transfer", "Avoid", "Accept"], "Status": statuses, "Trend": trends})

    ws = wb.create_sheet("Register", 1)
    cols = [("Risk ID", 13), ("Title", 26), ("Risk statement", 48), ("Zone", 16), ("Assets / services", 22), ("Risk owner", 20),
            ("Existing controls", 30), ("Inherent L", 9), ("Inherent I", 9), ("Inherent score", 9), ("Inherent band", 11),
            ("Residual L", 9), ("Residual I", 9), ("Residual score", 9), ("Residual band", 11), ("Above appetite", 10),
            ("Treatment", 12), ("Treatment plan link", 34), ("Target L", 8), ("Target I", 8), ("Target score", 9), ("Target date", 12),
            ("Framework mapping", 28), ("Status", 13), ("Last reviewed", 12), ("Reviewed by", 22), ("Review due", 12), ("Review overdue", 11), ("Trend", 9)]
    calc = {10, 11, 14, 15, 16, 21, 27, 28}
    header(ws, cols, calc=calc)
    # worked example (transposed table)
    ex = []
    exsec = fm.section(body, r"worked example")
    for t in fm.tables_in(exsec):
        if t["header"] and t["header"][0].lower() == "field":
            ids = t["header"][1:]
            fields = {md_plain(r[0]).lower(): r[1:] for r in t["rows"]}
            for k, rid in enumerate(ids):
                def g(*names):
                    for n in names:
                        for key, vals in fields.items():
                            if key.startswith(n):
                                return md_plain(vals[k])
                    return ""
                def lis(s):
                    nums = re.findall(r"\d+", s)
                    return (int(nums[0]), int(nums[1])) if len(nums) >= 2 else (None, None)
                inh, res, tgt = lis(g("inherent")), lis(g("residual")), lis(g("target"))
                lr = g("last reviewed")
                ex.append([rid, g("title"), g("risk statement"), g("zone"), g("assets"), g("risk owner"), g("existing controls"),
                           inh[0], inh[1], None, None, res[0], res[1], None, None, None, g("treatment"), g("treatment plan"),
                           tgt[0], tgt[1], None, to_date(g("target")), g("mapping", "framework"), g("status"), to_date(lr),
                           re.sub(r"^\s*\d{4}-\d{2}-\d{2},?\s*", "", lr), None, None, g("trend")])
            break
    for i, row in enumerate(ex, start=2):
        for j, v in enumerate(row, start=1):
            if v is not None and j not in calc:
                ws.cell(row=i, column=j, value=v)
    for r in range(2, MAXR + 2):
        ws.cell(row=r, column=10, value=f'=IF(AND(ISNUMBER(H{r}),ISNUMBER(I{r})),H{r}*I{r},"")')
        ws.cell(row=r, column=11, value=f'=IF(J{r}="","",LOOKUP(J{r},BandMin,BandName))')
        ws.cell(row=r, column=14, value=f'=IF(AND(ISNUMBER(L{r}),ISNUMBER(M{r})),L{r}*M{r},"")')
        ws.cell(row=r, column=15, value=f'=IF(N{r}="","",LOOKUP(N{r},BandMin,BandName))')
        ws.cell(row=r, column=16, value=f'=IF(N{r}="","",IF(N{r}>Appetite,"YES","no"))')
        ws.cell(row=r, column=21, value=f'=IF(AND(ISNUMBER(S{r}),ISNUMBER(T{r})),S{r}*T{r},"")')
        ws.cell(row=r, column=27, value=f'=IF(OR(Y{r}="",X{r}="Closed"),"",Y{r}+IF(OR(O{r}="Critical",O{r}="High"),ReviewHigh,ReviewLow))')
        ws.cell(row=r, column=28, value=f'=IF(AA{r}="","",IF(TODAY()>AA{r},"OVERDUE","ok"))')
    style_body(ws, 2, MAXR + 1, len(cols), calc_cols=calc, date_cols={22, 25, 27}, example_rows=len(ex))
    last = MAXR + 1
    dv_list(ws, f"D2:D{last}", "L_Zone")
    for col in "HILMST":
        dv_whole(ws, f"{col}2:{col}{last}", 1, 5)
    dv_list(ws, f"Q2:Q{last}", "L_Treatment")
    dv_list(ws, f"X2:X{last}", "L_Status")
    dv_list(ws, f"AC2:AC{last}", "L_Trend")
    dv_date(ws, f"V2:V{last}")
    dv_date(ws, f"Y2:Y{last}")
    band_cf(ws, f"K2:K{last}", ["Critical", "High", "Medium", "Low"])
    band_cf(ws, f"O2:O{last}", ["Critical", "High", "Medium", "Low"])
    flag_cf(ws, f"P2:P{last}", "YES")
    flag_cf(ws, f"AB2:AB{last}", "OVERDUE")

    hm = wb.create_sheet("Heat map")
    hm["A1"] = "Residual heat map: count of risks not Closed per cell"
    hm["A1"].font = Font(bold=True, size=13)
    hm["A3"] = "Impact \\ Likelihood"
    for l in range(1, 6):
        hm.cell(row=3, column=l + 1, value=l).font = Font(bold=True)
    for k, i in enumerate(range(5, 0, -1)):
        rr = 4 + k
        hm.cell(row=rr, column=1, value=i).font = Font(bold=True)
        for l in range(1, 6):
            c = hm.cell(row=rr, column=l + 1, value=f'=COUNTIFS(Register!$L$2:$L${last},{l},Register!$M$2:$M${last},{i},Register!$X$2:$X${last},"<>Closed")')
            s = l * i
            name = next((b[1] for b in bands if int(re.match(r"(\d+)", b[0]).group(1)) <= s <= int(re.search(r"-\s*(\d+)", b[0]).group(1))), "")
            c.fill = PatternFill("solid", fgColor=FILLS.get(name, "DDDDDD"))
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.font = Font(bold=True, size=13)
            c.border = BORDER
        hm.row_dimensions[rr].height = 34
    hm.column_dimensions["A"].width = 20
    for col in "BCDEF":
        hm.column_dimensions[col].width = 12
    hm["A10"] = "Totals by residual band"
    hm["A10"].font = Font(bold=True)
    for k, b in enumerate(bands):
        hm.cell(row=11 + k, column=1, value=b[1]).fill = PatternFill("solid", fgColor=FILLS.get(b[1], "DDDDDD"))
        hm.cell(row=11 + k, column=2, value=f'=COUNTIFS(Register!$O$2:$O${last},"{b[1]}",Register!$X$2:$X${last},"<>Closed")')
    hm.cell(row=12 + len(bands), column=1, value="Above appetite").font = Font(bold=True)
    hm.cell(row=12 + len(bands), column=2, value=f'=COUNTIFS(Register!$P$2:$P${last},"YES",Register!$X$2:$X${last},"<>Closed")')
    save(wb, "risk-register.xlsx")


# ================================================================ 2. POA&M
def poam():
    src = "roles/grc-analyst/templates/poam.md"
    purpose, use_when, meta, body = src_meta(src)
    sev, statuses, ex = [], [], []
    for t in fm.tables_in(body):
        h = [c.lower() for c in t["header"]]
        if h and h[0] == "severity" and any("due" in x for x in h) and not sev:
            for r in t["rows"]:
                d = re.search(r"(\d+)", r[-1])
                sev.append((md_plain(r[0]), md_plain(r[1]), int(d.group(1)) if d else None))
        if h[:2] == ["field", "rule"]:
            for r in t["rows"]:
                if md_plain(r[0]).lower() == "status":
                    statuses = [x.strip() for x in md_plain(r[1]).split("/")]
        if h and h[0] == "id" and "weakness" in h:
            ex = [(t["header"], r) for r in t["rows"]]
    wb = Workbook()
    readme(wb, "Plan of Action and Milestones (POA&M)", src, purpose, use_when, [
        ("POA&M", "One row per weakness. Original due date comes from severity; current due, status and flags drive the summary."),
        ("Severity", "Severity to due-date table from the template. Change days here and every due date follows."),
        ("Summary", "Monthly summary for leadership, live from the POA&M sheet."),
        ("Lists", "Values behind the dropdowns."),
    ], ["Original due = Opened + days for the severity (Severity sheet).",
        "For worked-example rows the template gives only the due dates, so 'Opened' is back-calculated as Original due minus the severity days.",
        "Overdue = not Closed / Risk accepted and today is after Current due. Delayed rows must have a delay reason; past-due rows must name a compensating control (template rules)."])
    sv = wb.create_sheet("Severity")
    header(sv, [("Severity", 12), ("Typical source", 70), ("Due days from opened", 14)])
    for i, (a, b, c) in enumerate(sev, start=2):
        sv.cell(row=i, column=1, value=a).fill = PatternFill("solid", fgColor=FILLS.get(a, "DDDDDD"))
        sv.cell(row=i, column=2, value=b).alignment = WRAP
        sv.cell(row=i, column=3, value=c)
    defname(wb, "SevName", f"Severity!$A$2:$A${len(sev) + 1}")
    defname(wb, "SevDays", f"Severity!$C$2:$C${len(sev) + 1}")
    sv.auto_filter.ref = None
    lists_sheet(wb, {"Severity": [s[0] for s in sev], "Status": statuses or ["Open", "In progress", "Delayed", "Pending verification", "Closed", "Risk accepted"]})
    ws = wb.create_sheet("POA&M", 1)
    cols = [("POA&M ID", 14), ("Weakness", 34), ("Source", 22), ("Control IDs", 24), ("Affected assets", 18), ("Severity", 10),
            ("Owner (role)", 18), ("Resources needed", 16), ("Milestones", 48), ("Opened", 12), ("Original due", 12), ("Current due", 12),
            ("Status", 16), ("Delay reason", 26), ("Compensating control", 26), ("Closure evidence", 34), ("Closed date", 12),
            ("Days to current due", 10), ("Flag", 22)]
    calc = {11, 18, 19}
    header(ws, cols, calc=calc)
    sev_days = {s[0]: s[2] for s in sev}
    for i, (hdr, r) in enumerate(ex, start=2):
        hm = {h.lower(): md_plain(v) for h, v in zip(hdr, r)}
        s = hm.get("sev", hm.get("severity", ""))
        orig = to_date(hm.get("orig due", ""))
        status = hm.get("status", "")
        delay = ""
        mm = re.match(r"([^()]+)\((.+)\)", status)
        if mm:
            status, delay = mm.group(1).strip(), mm.group(2).strip()
        vals = {1: hm.get("id"), 2: hm.get("weakness"), 3: hm.get("source"), 4: hm.get("controls"), 5: hm.get("assets"), 6: s,
                7: hm.get("owner"), 9: hm.get("milestones"), 10: (orig - dt.timedelta(days=sev_days.get(s) or 0)) if orig else None,
                12: to_date(hm.get("current due", "")), 13: status, 14: delay, 16: hm.get("evidence of closure", "")}
        for c, v in vals.items():
            if v not in (None, ""):
                ws.cell(row=i, column=c, value=v)
    # delay record line in template gives a compensating control for the delayed example
    dm = re.search(r"\*\*Delay record,\s*(POA-[\d-]+):\*\*.*?compensating control:\s*(.+)$", body, re.M)
    if dm:
        for i in range(2, len(ex) + 2):
            if ws.cell(row=i, column=1).value == dm.group(1):
                ws.cell(row=i, column=15, value=md_plain(dm.group(2)))
    last = MAXR + 1
    for r in range(2, last + 1):
        ws.cell(row=r, column=11, value=f'=IF(OR(J{r}="",F{r}=""),"",J{r}+INDEX(SevDays,MATCH(F{r},SevName,0)))')
        ws.cell(row=r, column=18, value=f'=IF(OR(L{r}="",M{r}="Closed",M{r}="Risk accepted"),"",L{r}-TODAY())')
        ws.cell(row=r, column=19, value=(f'=IF(A{r}="","",IF(AND(M{r}="Closed",Q{r}=""),"Closed without date",'
                                         f'IF(AND(M{r}="Delayed",N{r}=""),"Needs delay reason",'
                                         f'IF(AND(L{r}<>"",M{r}<>"Closed",M{r}<>"Risk accepted",M{r}<>"Pending verification",TODAY()>L{r}),IF(O{r}="","OVERDUE: needs compensating control","OVERDUE"),'
                                         f'IF(AND(L{r}<>"",K{r}<>"",L{r}>K{r}),"Date moved","")))))'))
    style_body(ws, 2, last, len(cols), calc_cols=calc, date_cols={10, 11, 12, 17}, example_rows=len(ex))
    dv_list(ws, f"F2:F{last}", "L_Severity")
    dv_list(ws, f"M2:M{last}", "L_Status")
    for col in "JLQ":
        dv_date(ws, f"{col}2:{col}{last}")
    band_cf(ws, f"F2:F{last}", [s[0] for s in sev])
    flag_cf(ws, f"S2:S{last}", "OVERDUE")
    flag_cf(ws, f"S2:S{last}", "Needs", "D35400")
    ws.conditional_formatting.add(f"R2:R{last}", FormulaRule(formula=["AND(ISNUMBER(R2),R2<0)"], font=Font(bold=True, color="C0392B")))
    sm = wb.create_sheet("Summary", 2)
    header(sm, [("Severity", 12), ("Open", 9), ("Overdue", 9), ("Closed this month", 12), ("Oldest open (days)", 14), ("Date moved", 10)])
    sm.auto_filter.ref = None
    P = "'POA&M'!"
    for i, (s, _, _) in enumerate(sev, start=2):
        sm.cell(row=i, column=1, value=s).fill = PatternFill("solid", fgColor=FILLS.get(s, "DDDDDD"))
        rng = lambda c: f"{P}${c}$2:${c}${last}"
        sm.cell(row=i, column=2, value=f'=COUNTIFS({rng("F")},A{i},{rng("M")},"<>Closed",{rng("M")},"<>Risk accepted")')
        sm.cell(row=i, column=3, value=f'=COUNTIFS({rng("F")},A{i},{rng("S")},"OVERDUE*")')
        sm.cell(row=i, column=4, value=f'=COUNTIFS({rng("F")},A{i},{rng("M")},"Closed",{rng("Q")},">="&DATE(YEAR(TODAY()),MONTH(TODAY()),1))')
        sm.cell(row=i, column=5).number_format = "0"
        sm.cell(row=i, column=5, value=f'=IF(B{i}=0,"n/a",TODAY()-_xlfn.MINIFS({rng("J")},{rng("F")},A{i},{rng("M")},"<>Closed",{rng("M")},"<>Risk accepted"))')
        sm.cell(row=i, column=6, value=f'=COUNTIFS({rng("F")},A{i},{rng("S")},"Date moved")')
    save(wb, "poam.xlsx")


# ================================================================ 3. quarterly access review
def access_review():
    src = "roles/grc-analyst/runbooks/quarterly-access-review.md"
    purpose, use_when, meta, body = src_meta(src)
    flags = []
    for t in fm.tables_in(body):
        if t["header"] and t["header"][0].lower() == "flag":
            flags = [[md_plain(c) for c in r] for r in t["rows"]]
    dormant_days = 90
    for f in flags:
        if f[0].lower() == "dormant":
            m = re.search(r"(\d+)\s*days", f[1])
            if m:
                dormant_days = int(m.group(1))
    m = re.search(r"due in (\d+) business days", body)
    due_bd = int(m.group(1)) if m else 10
    rem = [int(x) for x in re.findall(r"day (\d+)", re.search(r"Reminder at ([^.]+)\.", body).group(1))] if re.search(r"Reminder at ([^.]+)\.", body) else [5, 8]
    m = re.search(r"within (\d+) business days of the decision", body)
    removal_bd = int(m.group(1)) if m else 5
    wb = Workbook()
    readme(wb, "Quarterly user access review", src, purpose, use_when, [
        ("Systems", "One row per in-scope system (one ticket each). Due, reminder, escalation and removal deadlines are business-day formulas."),
        ("Entitlements", "One row per account and entitlement from the export, joined to HR data. Flags and checks are formulas."),
        ("Flag rules", "Pre-processing flags and default actions from the runbook, plus the dormant threshold."),
        ("Summary", "The metrics-pack line: entitlements reviewed, removals by reason, reversals, on-time completion."),
        ("Lists", "Values behind the dropdowns."),
    ], [f"Due = ticket opened + {due_bd} business days; reminders at business day {', '.join(map(str, rem))}; escalation at day {due_bd}; removals within {removal_bd} business days of the decision.",
        f"Dormant = no sign-in for {dormant_days} days before the export as-of date (Flag rules!B2).",
        "Example rows are fictional and use generic IDs, not real users.",
        "Steps 2, 5 and 9 of the runbook (export, remove leavers, verify) happen in the source systems; record their dates and hashes here as evidence."])
    fr = wb.create_sheet("Flag rules")
    fr["A1"], fr["B1"] = "Dormant threshold (days)", dormant_days
    defname(wb, "DormantDays", "'Flag rules'!$B$1")
    for i, h in enumerate(["Flag", "Rule", "Default action"], start=1):
        c = fr.cell(row=3, column=i, value=h)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
    for i, f in enumerate(flags, start=4):
        for j, v in enumerate(f, start=1):
            fr.cell(row=i, column=j, value=v).alignment = WRAP
    fr.column_dimensions["A"].width, fr.column_dimensions["B"].width, fr.column_dimensions["C"].width = 24, 60, 50
    lists_sheet(wb, {"YesNo": ["Y", "N"], "HRStatus": ["Active", "Terminated", "Not found"], "Decision": ["Keep", "Remove"],
                     "SysStatus": ["Not started", "Export done", "With reviewer", "Removals in progress", "Verifying", "Closed"]})
    sy = wb.create_sheet("Systems", 1)
    cols = [("System", 18), ("System owner (role)", 20), ("Review period", 12), ("Export as-of", 12), ("Export SHA-256", 24),
            ("Export row count", 10), ("Console / 2nd API count", 10), ("Completeness", 12), ("Ticket opened", 12), ("Review due", 12),
            ("Reminder 1", 12), ("Reminder 2", 12), ("Escalate on", 12), ("Decisions received", 12), ("Removals due", 12),
            ("Removals done", 12), ("Verification export", 12), ("Closed", 12), ("On time", 9), ("Status", 16)]
    calc = {8, 10, 11, 12, 13, 15, 19}
    header(sy, cols, calc=calc)
    systems = [("Entra ID", "Head of IT Operations", "Q4 2026", dt.date(2026, 10, 1), 3412, 3412, dt.date(2026, 10, 1), dt.date(2026, 10, 8), dt.date(2026, 10, 12), dt.date(2026, 10, 13), dt.date(2026, 10, 14), "Closed"),
               ("CRM", "VP Sales Operations", "Q4 2026", dt.date(2026, 10, 1), 640, 641, dt.date(2026, 10, 1), dt.date(2026, 10, 20), None, None, None, "Removals in progress"),
               ("AWS Identity Center", "Cloud platform lead", "Q4 2026", dt.date(2026, 10, 1), 212, 212, dt.date(2026, 10, 2), None, None, None, None, "With reviewer")]
    for i, s in enumerate(systems, start=2):
        for c, v in zip((1, 2, 3, 4, 6, 7, 9, 14, 16, 17, 18, 20), s):
            if v is not None:
                sy.cell(row=i, column=c, value=v)
        sy.cell(row=i, column=5, value="<sha256 of export file>")
    last = MAXR + 1
    for r in range(2, last + 1):
        sy.cell(row=r, column=8, value=f'=IF(OR(F{r}="",G{r}=""),"",IF(F{r}=G{r},"MATCH","MISMATCH"))')
        sy.cell(row=r, column=10, value=f'=IF(I{r}="","",WORKDAY(I{r},{due_bd}))')
        sy.cell(row=r, column=11, value=f'=IF(I{r}="","",WORKDAY(I{r},{rem[0] if rem else 5}))')
        sy.cell(row=r, column=12, value=f'=IF(I{r}="","",WORKDAY(I{r},{rem[-1] if rem else 8}))')
        sy.cell(row=r, column=13, value=f'=IF(I{r}="","",WORKDAY(I{r},{due_bd}))')
        sy.cell(row=r, column=15, value=f'=IF(N{r}="","",WORKDAY(N{r},{removal_bd}))')
        sy.cell(row=r, column=19, value=f'=IF(OR(R{r}="",J{r}=""),IF(AND(J{r}<>"",TODAY()>J{r},R{r}=""),"LATE",""),IF(R{r}<=J{r},"Yes","No"))')
    style_body(sy, 2, last, len(cols), calc_cols=calc, date_cols={4, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18}, example_rows=len(systems))
    dv_list(sy, f"T2:T{last}", "L_SysStatus")
    flag_cf(sy, f"H2:H{last}", "MISMATCH")
    flag_cf(sy, f"S2:S{last}", "LATE")
    flag_cf(sy, f"S2:S{last}", "No", "D35400")
    en = wb.create_sheet("Entitlements", 2)
    cols = [("Account ID", 14), ("System", 16), ("Entitlement / role", 20), ("Employee ID", 12), ("HR status", 12), ("HR end date", 12),
            ("Last sign-in", 12), ("Privileged (Y/N)", 10), ("Dept changed (Y/N)", 10), ("Non-human (Y/N)", 10), ("Named owner (non-human)", 18),
            ("Flags", 26), ("Default action", 30), ("Reviewer decision", 11), ("Reason", 30), ("Decision date", 12), ("Removal ticket", 14),
            ("Removal verified (Y/N)", 10), ("Reversed (Y/N)", 9), ("Check", 28)]
    calc = {12, 13, 20}
    header(en, cols, calc=calc)
    rows = [
        ("u-1001", "Entra ID", "Member", "E1001", "Active", None, dt.date(2026, 9, 28), "N", "N", "N", "", "Keep", "", dt.date(2026, 10, 8), "", "", "N"),
        ("u-1002", "Entra ID", "Global Administrator (eligible)", "E1002", "Active", None, dt.date(2026, 9, 30), "Y", "N", "N", "", "Keep", "On-call platform admin, PIM eligible only", dt.date(2026, 10, 8), "", "", "N"),
        ("u-1003", "Entra ID", "Member", "E1003", "Terminated", dt.date(2026, 9, 15), dt.date(2026, 9, 14), "N", "N", "N", "", "Remove", "Leaver, removed in step 5", dt.date(2026, 10, 2), "CHG-4411", "Y", "N"),
        ("u-1004", "CRM", "Sales manager", "E1004", "Active", None, dt.date(2026, 5, 2), "N", "N", "N", "", "Keep", "", dt.date(2026, 10, 18), "", "", "N"),
        ("u-1005", "CRM", "Admin", "E1005", "Active", None, dt.date(2026, 9, 29), "Y", "Y", "N", "", "Remove", "Moved to finance, admin no longer needed", dt.date(2026, 10, 18), "CHG-4420", "", "N"),
        ("svc-etl", "AWS Identity Center", "DataPipelineWrite", "", "Not found", None, dt.date(2026, 9, 30), "Y", "N", "Y", "Data platform lead", "", "", None, "", "", ""),
        ("u-1007", "AWS Identity Center", "ReadOnly", "", "Not found", None, dt.date(2026, 3, 1), "N", "N", "N", "", "", "", None, "", "", ""),
    ]
    for i, row in enumerate(rows, start=2):
        for c, v in zip((1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14, 15, 16, 17, 18, 19), row):
            if v not in (None, ""):
                en.cell(row=i, column=c, value=v)
    for r in range(2, last + 1):
        asof = f'IFERROR(INDEX(Systems!$D$2:$D${last},MATCH(B{r},Systems!$A$2:$A${last},0)),TODAY())'
        en.cell(row=r, column=12, value=(f'=IF(A{r}="","",TRIM('
                                         f'IF(OR(E{r}="Terminated",AND(ISNUMBER(F{r}),F{r}<{asof})),"Leaver ","")'
                                         f'&IF(AND(E{r}="Not found",J{r}<>"Y"),"Unknown ","")'
                                         f'&IF(AND(ISNUMBER(G{r}),{asof}-G{r}>DormantDays),"Dormant ","")'
                                         f'&IF(H{r}="Y","Privileged ","")&IF(I{r}="Y","Mover ","")&IF(J{r}="Y","Non-human ","")))'))
        en.cell(row=r, column=13, value=(f'=IF(L{r}="","",IF(OR(ISNUMBER(SEARCH("Leaver",L{r})),ISNUMBER(SEARCH("Unknown",L{r}))),"Remove now, do not wait for reviewer",'
                                         f'IF(ISNUMBER(SEARCH("Dormant",L{r})),"Reviewer must justify or remove",'
                                         f'IF(ISNUMBER(SEARCH("Privileged",L{r})),"Reviewer must justify each",'
                                         f'IF(ISNUMBER(SEARCH("Mover",L{r})),"Reviewer must confirm role still needed",'
                                         f'IF(ISNUMBER(SEARCH("Non-human",L{r})),"Must show named owner; review with owner",""))))))'))
        en.cell(row=r, column=20, value=(f'=IF(A{r}="","",IF(N{r}="","Decision missing",'
                                         f'IF(AND(N{r}="Keep",OR(H{r}="Y",ISNUMBER(SEARCH("Dormant",L{r}))),O{r}=""),"Keep needs a reason",'
                                         f'IF(AND(N{r}="Keep",ISNUMBER(SEARCH("Leaver",L{r}))),"Leaver kept: escalate",'
                                         f'IF(AND(J{r}="Y",K{r}=""),"Non-human without owner",'
                                         f'IF(AND(N{r}="Remove",Q{r}=""),"Removal ticket missing",'
                                         f'IF(AND(N{r}="Remove",R{r}<>"Y"),"Removal not verified","OK")))))))'))
    style_body(en, 2, last, len(cols), calc_cols=calc, date_cols={6, 7, 16}, example_rows=len(rows))
    dv_list(en, f"B2:B{last}", f"=Systems!$A$2:$A${last}")
    dv_list(en, f"E2:E{last}", "L_HRStatus")
    for col in "HIJRS":
        dv_list(en, f"{col}2:{col}{last}", "L_YesNo")
    dv_list(en, f"N2:N{last}", "L_Decision")
    ws_cf = en.conditional_formatting
    ws_cf.add(f"T2:T{last}", FormulaRule(formula=['AND(T2<>"",T2<>"OK")'], font=Font(bold=True, color="FFFFFF"), fill=PatternFill("solid", fgColor="C0392B")))
    ws_cf.add(f"T2:T{last}", CellIsRule(operator="equal", formula=['"OK"'], font=Font(bold=True, color="1E7F4F")))
    flag_cf(en, f"L2:L{last}", "Leaver")
    flag_cf(en, f"L2:L{last}", "Unknown", "D35400")
    sm = wb.create_sheet("Summary", 3)
    sm.column_dimensions["A"].width, sm.column_dimensions["B"].width = 44, 16
    E = lambda c: f"Entitlements!${c}$2:${c}${last}"
    items = [("In-scope systems", f'=COUNTA(Systems!$A$2:$A${last})'),
             ("Entitlements reviewed (decision recorded)", f'=COUNTIF({E("N")},"Keep")+COUNTIF({E("N")},"Remove")'),
             ("Entitlements without decision", f'=COUNTA({E("A")})-B3'),
             ("Removals", f'=COUNTIF({E("N")},"Remove")'),
             ("  of which leavers", f'=COUNTIFS({E("N")},"Remove",{E("L")},"*Leaver*")'),
             ("  of which dormant", f'=COUNTIFS({E("N")},"Remove",{E("L")},"*Dormant*")'),
             ("  of which excess privilege", f'=COUNTIFS({E("N")},"Remove",{E("H")},"Y")'),
             ("Removals reversed", f'=COUNTIFS({E("N")},"Remove",{E("S")},"Y")'),
             ("Reversal rate (over 2% means reviewers got poor data)", '=IF(B5=0,0,B9/B5)'),
             ("Reviews closed on time", f'=COUNTIF(Systems!$S$2:$S${last},"Yes")'),
             ("Reviews closed late or overdue", f'=COUNTIF(Systems!$S$2:$S${last},"No")+COUNTIF(Systems!$S$2:$S${last},"LATE")'),
             ("Open checks (Entitlements Check not OK)", f'=COUNTA({E("A")})-COUNTIF({E("T")},"OK")')]
    sm["A1"] = "Metrics-pack line"
    sm["A1"].font = Font(bold=True, size=13)
    for i, (k, f) in enumerate(items, start=2):
        sm.cell(row=i, column=1, value=k)
        sm.cell(row=i, column=2, value=f).fill = CALC_FILL
    sm["B10"].number_format = "0.0%"
    sm.conditional_formatting.add("B10", CellIsRule(operator="greaterThan", formula=["0.02"], font=Font(bold=True, color="C0392B")))
    save(wb, "quarterly-access-review.xlsx")


# ================================================================ 4. vulnerability SLA tracker
def vuln_tracker():
    src = "roles/vulnerability-management-engineer/templates/vulnerability-management-standard.md"
    purpose, use_when, meta, body = src_meta(src)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import build_site as bs
    bs.MD = bs.make_md()
    V = bs.vuln_data()
    wb = Workbook()
    readme(wb, "Vulnerability SLA tracker", src, purpose, use_when, [
        ("Findings", "One row per finding. Tier, clock start, mitigate-by, remediate-by, days left and breach flags are formulas."),
        ("Tiers", "Tier table from the standard: criteria, SLA days, approver, maximum exception. Thresholds for EPSS and CVSS sit above it."),
        ("Summary", "Open findings, breaches and SLA compliance per tier."),
        ("Lists", "Values behind the dropdowns."),
    ], ["Tier logic (first match wins): P0 = (KEV or confirmed exploited) and (internet-facing or tier-0); P1 = KEV on any asset, or CVSS >= P1 threshold with internet-facing or EPSS >= threshold; "
        "P2 = CVSS >= P2 threshold or EPSS >= threshold; P3 = CVSS >= P3 threshold; else P4.",
        "Clock start = first detection, or KEV dateAdded if later (rule 1 of the standard). Mitigation does not stop the remediation clock.",
        "Hour-based SLAs (for example 48 hours) are stored as fractions of a day.",
        "Worked-example rows come from the standard; their detection dates are illustrative (2027-02-11), the 'Expected tier' column is the standard's answer so you can check the formula."])
    tw = wb.create_sheet("Tiers")
    tw["A1"], tw["B1"] = "EPSS threshold", V["epss"]
    tw["A2"], tw["B2"] = "CVSS threshold P1", V["cvss"]["p1"]
    tw["A3"], tw["B3"] = "CVSS threshold P2", V["cvss"]["p2"]
    tw["A4"], tw["B4"] = "CVSS threshold P3", V["cvss"]["p3"]
    for n, ref in (("EPSSThr", "Tiers!$B$1"), ("CvssP1", "Tiers!$B$2"), ("CvssP2", "Tiers!$B$3"), ("CvssP3", "Tiers!$B$4")):
        defname(wb, n, ref)
    hdr = ["Tier", "Name", "Criteria (first match wins)", "Mitigate within (days)", "Remediate within (days)", "Exception approver", "Max exception"]
    for i, h in enumerate(hdr, start=1):
        c = tw.cell(row=6, column=i, value=h)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
    def days(d):
        if d.get("none"):
            return "n/a"
        return round(d["hours"] / 24, 4) if d.get("hours") else d["days"]
    for i, t in enumerate(V["tiers"], start=7):
        for j, v in enumerate([t["tier"], t["name"], md_plain(t["criteria"]).replace("<", "").replace(">", ""), days(t["mitigate"]), days(t["remediate"]), t["approver"], t["exception"]], start=1):
            c = tw.cell(row=i, column=j, value=v)
            c.alignment = WRAP
        tw.cell(row=i, column=1).fill = PatternFill("solid", fgColor=FILLS.get(t["tier"], "DDDDDD"))
    n = len(V["tiers"])
    defname(wb, "TierName", f"Tiers!$A$7:$A${6 + n}")
    defname(wb, "TierMit", f"Tiers!$D$7:$D${6 + n}")
    defname(wb, "TierRem", f"Tiers!$E$7:$E${6 + n}")
    defname(wb, "TierAppr", f"Tiers!$F$7:$F${6 + n}")
    for col, w in zip("ABCDEFG", (18, 12, 60, 14, 14, 20, 14)):
        tw.column_dimensions[col].width = w
    lists_sheet(wb, {"YesNo": ["Y", "N"], "Status": ["Open", "Mitigated", "Remediated", "Exception", "Risk accepted", "False positive"]})
    ws = wb.create_sheet("Findings", 1)
    cols = [("Finding ID", 12), ("CVE", 16), ("Asset", 22), ("Description", 30), ("Internet-facing (Y/N)", 9), ("Tier-0 asset (Y/N)", 9),
            ("In KEV (Y/N)", 8), ("KEV dateAdded", 12), ("Confirmed exploited (Y/N)", 9), ("EPSS (0-1)", 8), ("CVSS 4.0 (BTE or B)", 9),
            ("First detected", 12), ("Tier", 7), ("Clock start", 12), ("Mitigate by", 12), ("Remediate by", 12), ("Exception approver", 16),
            ("Status", 12), ("Mitigated on", 12), ("Remediated on", 12), ("Days left", 8), ("SLA flag", 24), ("Expected tier / notes", 30)]
    calc = {13, 14, 15, 16, 17, 21, 22}
    header(ws, cols, calc=calc)
    ex_rows = []
    sec = fm.section(body, r"worked example")
    for t in fm.tables_in(sec):
        h = [c.lower() for c in t["header"]]
        if h and h[0].startswith("finding"):
            for k, r in enumerate(t["rows"], start=1):
                finding, asset, ctx, tier, why = [md_plain(x) for x in r[:5]]
                lc = ctx.lower()
                cve = re.search(r"CVE-\d{4}-\d+", finding)
                internet = "Y" if "internet-facing" in lc and "not internet" not in lc else "N"
                kev = "Y" if re.search(r"\bin kev\b|kev added|\+ ?kev", lc) and "not kev" not in lc else "N"
                kevd = to_date(re.search(r"kev added (\S+)", lc).group(1)) if re.search(r"kev added (\S+)", lc) else None
                epss = re.search(r"epss ([0-9.]+)", lc)
                bte = re.search(r"cvss-bte ([0-9.]+)", (why + " " + ctx).lower())
                b = re.search(r"cvss-b ([0-9.]+)", lc)
                cv = float(bte.group(1)) if bte else (float(b.group(1)) if b else None)
                ex_rows.append({1: f"VF-{k:03d}", 2: cve.group(0) if cve else "", 3: asset, 4: finding, 5: internet, 6: "N", 7: kev, 8: kevd,
                                9: "N", 10: float(epss.group(1).rstrip(".")) if epss else None, 11: cv, 12: kevd or dt.date(2027, 2, 11),
                                18: "Open", 23: f"Expected {tier}. {why}"})
    for i, row in enumerate(ex_rows, start=2):
        for c, v in row.items():
            if v not in (None, ""):
                ws.cell(row=i, column=c, value=v)
    last = MAXR + 1
    for r in range(2, last + 1):
        ws.cell(row=r, column=13, value=(f'=IF(A{r}="","",IF(AND(OR(G{r}="Y",I{r}="Y"),OR(E{r}="Y",F{r}="Y")),"P0",'
                                         f'IF(G{r}="Y","P1",IF(AND(N(K{r})>=CvssP1,OR(E{r}="Y",N(J{r})>=EPSSThr)),"P1",'
                                         f'IF(OR(N(K{r})>=CvssP2,N(J{r})>=EPSSThr,I{r}="Y"),"P2",IF(N(K{r})>=CvssP3,"P3","P4"))))))'))
        ws.cell(row=r, column=14, value=f'=IF(L{r}="","",IF(AND(G{r}="Y",ISNUMBER(H{r})),MAX(L{r},H{r}),L{r}))')
        ws.cell(row=r, column=15, value=f'=IF(OR(N{r}="",M{r}=""),"",IF(ISNUMBER(INDEX(TierMit,MATCH(M{r},TierName,0))),N{r}+INDEX(TierMit,MATCH(M{r},TierName,0)),"n/a"))')
        ws.cell(row=r, column=16, value=f'=IF(OR(N{r}="",M{r}=""),"",N{r}+INDEX(TierRem,MATCH(M{r},TierName,0)))')
        ws.cell(row=r, column=17, value=f'=IF(M{r}="","",INDEX(TierAppr,MATCH(M{r},TierName,0)))')
        ws.cell(row=r, column=21, value=f'=IF(OR(P{r}="",ISNUMBER(T{r}),R{r}="False positive"),"",INT(P{r}-TODAY()))')
        ws.cell(row=r, column=22, value=(f'=IF(P{r}="","",IF(ISNUMBER(T{r}),IF(T{r}>P{r},"BREACHED (closed late)","Met"),'
                                         f'IF(OR(R{r}="Exception",R{r}="Risk accepted",R{r}="False positive"),R{r},'
                                         f'IF(TODAY()>P{r},"BREACHED",IF(AND(ISNUMBER(O{r}),NOT(ISNUMBER(S{r})),TODAY()>O{r}),"MITIGATION BREACHED",'
                                         f'IF(P{r}-TODAY()<=7,"Due within 7 days",""))))))'))
    style_body(ws, 2, last, len(cols), calc_cols=calc, date_cols={8, 12, 14, 15, 16, 19, 20}, example_rows=len(ex_rows))
    for col in "EFGI":
        dv_list(ws, f"{col}2:{col}{last}", "L_YesNo")
    dv_decimal(ws, f"J2:J{last}", 0, 1)
    dv_decimal(ws, f"K2:K{last}", 0, 10)
    dv_list(ws, f"R2:R{last}", "L_Status")
    for col in "HLST":
        dv_date(ws, f"{col}2:{col}{last}")
    band_cf(ws, f"M2:M{last}", ["P0", "P1", "P2", "P3", "P4"])
    flag_cf(ws, f"V2:V{last}", "BREACHED")
    flag_cf(ws, f"V2:V{last}", "Due within", "D35400")
    sm = wb.create_sheet("Summary", 2)
    header(sm, [("Tier", 8), ("Open", 9), ("Breached open", 10), ("Closed", 9), ("Closed within SLA", 10), ("SLA compliance", 12)])
    sm.auto_filter.ref = None
    F = lambda c: f"Findings!${c}$2:${c}${last}"
    for i, t in enumerate(V["tiers"], start=2):
        sm.cell(row=i, column=1, value=t["tier"]).fill = PatternFill("solid", fgColor=FILLS.get(t["tier"], "DDDDDD"))
        sm.cell(row=i, column=2, value=f'=COUNTIFS({F("M")},A{i},{F("T")},"")')
        sm.cell(row=i, column=3, value=f'=COUNTIFS({F("M")},A{i},{F("V")},"BREACHED")')
        sm.cell(row=i, column=4, value=f'=COUNTIFS({F("M")},A{i},{F("T")},"<>")')
        sm.cell(row=i, column=5, value=f'=COUNTIFS({F("M")},A{i},{F("V")},"Met")')
        c = sm.cell(row=i, column=6, value=f'=IF(D{i}=0,"n/a",E{i}/D{i})')
        c.number_format = "0%"
    save(wb, "vulnerability-sla-tracker.xlsx")


# ================================================================ 5. RACI matrix
def raci():
    zm = fm.parse_zones()
    src = "shared/zones.md + shared/raci-matrix.md"
    _, rbody = fm.load(ROOT / "shared/raci-matrix.md")
    codes = [l["code"] for l in zm["legend"] if l["code"]]
    wb = Workbook()
    readme(wb, "RACI matrix", src, "Zone ownership for all roles, plus a process RACI with the one-A-per-row check.",
           md_plain(fm.use_when(rbody)), [
               ("Zone RACI", f"{len(fm.role_slugs())} roles x {len(zm['zones'])} zones from shared/zones.md. Check rows count owners per zone (exactly one O)."),
               ("Process RACI", "The worked example from shared/raci-matrix.md with live checks: exactly one A and at least one R per row, R load per role."),
               ("Legend", "Code meanings from both source files."),
               ("Lists", "Values behind the dropdowns."),
           ], ["Zone codes: " + "; ".join(f"{l['code'] or '(blank)'} = {l['meaning']}" for l in zm["legend"]),
               "Roles in the zone map that have no folder under roles/ are listed after the role rows, so nothing from the source is dropped."])
    lg = wb.create_sheet("Legend")
    lg["A1"] = "Zone map codes"
    lg["A1"].font = Font(bold=True)
    for i, l in enumerate(zm["legend"], start=2):
        lg.cell(row=i, column=1, value=l["code"] or "(blank)")
        lg.cell(row=i, column=2, value=l["meaning"]).alignment = WRAP
    r0 = len(zm["legend"]) + 3
    lg.cell(row=r0, column=1, value="Process RACI codes").font = Font(bold=True)
    for i, (k, v) in enumerate([("R", "Responsible: does the work"), ("A", "Accountable: one per row, can say no and fund the fix"),
                                ("A/R", "Accountable and does the work (small teams)"), ("C", "Consulted: two-way input before the work"),
                                ("I", "Informed: one-way notice after")], start=r0 + 1):
        lg.cell(row=i, column=1, value=k)
        lg.cell(row=i, column=2, value=v)
    lg.column_dimensions["A"].width, lg.column_dimensions["B"].width = 14, 90
    lists_sheet(wb, {"ZoneCode": codes, "RACI": ["R", "A", "A/R", "C", "I"]})
    ws = wb.create_sheet("Zone RACI", 1)
    zones = zm["zones"]
    cols = [("Role", 34)] + [(z, 13) for z in zones] + [("Owns (count)", 10), ("Contributes (count)", 12)]
    header(ws, cols, calc={len(zones) + 2, len(zones) + 3})
    ws.auto_filter.ref = None
    roles = fm.role_slugs()
    extra = [s for s in zm["matrix"] if s not in roles]
    all_rows = roles + extra
    for i, slug in enumerate(all_rows, start=2):
        ws.cell(row=i, column=1, value=fm.role_title(slug) if slug in roles else f"{slug} (in zones.md, no role folder)")
        for j, z in enumerate(zones, start=2):
            v = zm["matrix"].get(slug, {}).get(z, "")
            if v:
                ws.cell(row=i, column=j, value=v)
            ws.cell(row=i, column=j).alignment = Alignment(horizontal="center")
            ws.cell(row=i, column=j).border = BORDER
        lc = get_column_letter(len(zones) + 1)
        ws.cell(row=i, column=len(zones) + 2, value=f'=COUNTIF(B{i}:{lc}{i},"O")').fill = CALC_FILL
        ws.cell(row=i, column=len(zones) + 3, value=f'=COUNTIF(B{i}:{lc}{i},"C")').fill = CALC_FILL
    last = len(all_rows) + 1
    cr = last + 2
    ws.cell(row=cr, column=1, value="Owners (O) in zone").font = Font(bold=True)
    ws.cell(row=cr + 1, column=1, value="Check: exactly one O").font = Font(bold=True)
    ws.cell(row=cr + 2, column=1, value="Contributors (C) in zone").font = Font(bold=True)
    for j in range(2, len(zones) + 2):
        L = get_column_letter(j)
        ws.cell(row=cr, column=j, value=f'=COUNTIF({L}2:{L}{last},"O")').fill = CALC_FILL
        ws.cell(row=cr + 1, column=j, value=f'=IF({L}{cr}=1,"OK",IF({L}{cr}=0,"NO OWNER","TOO MANY"))').fill = CALC_FILL
        ws.cell(row=cr + 2, column=j, value=f'=COUNTIF({L}2:{L}{last},"C")').fill = CALC_FILL
    rng = f"B2:{get_column_letter(len(zones) + 1)}{last}"
    dv_list(ws, rng, "L_ZoneCode")
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"O"'], fill=PatternFill("solid", fgColor="4FF0A8"), font=Font(bold=True)))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"C"'], fill=PatternFill("solid", fgColor="B9D3FF")))
    for c in codes:
        if c not in ("O", "C"):
            ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{c}"'], font=Font(color="5A6B85", italic=True)))
    chk = f"B{cr + 1}:{get_column_letter(len(zones) + 1)}{cr + 1}"
    ws.conditional_formatting.add(chk, CellIsRule(operator="notEqual", formula=['"OK"'], fill=PatternFill("solid", fgColor="C0392B"), font=Font(bold=True, color="FFFFFF")))
    ws.conditional_formatting.add(chk, CellIsRule(operator="equal", formula=['"OK"'], font=Font(bold=True, color="1E7F4F")))
    ws.freeze_panes = "B2"

    # process RACI from the worked example
    pr = wb.create_sheet("Process RACI", 2)
    ex = fm.section(rbody, r"^worked example")
    hm = re.search(r"^##\s+Worked example:?\s*(.*)$", rbody, re.M | re.I)
    tbl = next((t for t in fm.tables_in(ex) if len(t["header"]) > 3 and t["header"][1].lower() == "activity"), None)
    abbr_line = re.search(r"^Roles:\s*(.+)$", ex, re.M)
    if tbl:
        h = tbl["header"]
        role_cols = [c for c in h[2:] if not c.lower().startswith("evidence")]
        nroles = len(role_cols)
        cols = [("#", 5), ("Activity (verb + object)", 44)] + [(c, 8) for c in role_cols] + [("Evidence produced", 30), ("A count", 8), ("R count", 8), ("Row check", 14)]
        pr.cell(row=1, column=1, value=f"Process: {hm.group(1).strip() if hm else ''}").font = Font(bold=True, size=13)
        pr.cell(row=2, column=1, value="Roles: " + (md_plain(abbr_line.group(1)) if abbr_line else "")).alignment = Alignment(wrap_text=False)
        header(pr, cols, row=4, calc={nroles + 4, nroles + 5, nroles + 6})
        rows = tbl["rows"]
        for i, r in enumerate(rows, start=5):
            pr.cell(row=i, column=1, value=int(r[0]) if r[0].strip().isdigit() else r[0])
            pr.cell(row=i, column=2, value=md_plain(r[1]))
            for k in range(nroles):
                v = r[2 + k].strip()
                if v:
                    pr.cell(row=i, column=3 + k, value=v)
                pr.cell(row=i, column=3 + k).alignment = Alignment(horizontal="center")
            ev_i = next((k for k, c in enumerate(h) if c.lower().startswith("evidence")), None)
            if ev_i is not None:
                pr.cell(row=i, column=3 + nroles, value=md_plain(r[ev_i]))
        lastp = 4 + len(rows) + 40
        fc, lc = get_column_letter(3), get_column_letter(2 + nroles)
        for i in range(5, lastp + 1):
            pr.cell(row=i, column=nroles + 4, value=f'=IF(B{i}="","",COUNTIF({fc}{i}:{lc}{i},"A")+COUNTIF({fc}{i}:{lc}{i},"A/R"))')
            pr.cell(row=i, column=nroles + 5, value=f'=IF(B{i}="","",COUNTIF({fc}{i}:{lc}{i},"R")+COUNTIF({fc}{i}:{lc}{i},"A/R"))')
            ac, rc = get_column_letter(nroles + 4), get_column_letter(nroles + 5)
            pr.cell(row=i, column=nroles + 6, value=f'=IF(B{i}="","",IF(AND({ac}{i}=1,{rc}{i}>=1),"OK",IF({ac}{i}<>1,"Needs one A","Needs an R")))')
        style_body(pr, 5, lastp, len(cols), calc_cols={nroles + 4, nroles + 5, nroles + 6}, example_rows=len(rows))
        dv_list(pr, f"{fc}5:{lc}{lastp}", "L_RACI")
        chk = f"{get_column_letter(nroles + 6)}5:{get_column_letter(nroles + 6)}{lastp}"
        pr.conditional_formatting.add(chk, FormulaRule(formula=[f'AND({get_column_letter(nroles + 6)}5<>"",{get_column_letter(nroles + 6)}5<>"OK")'],
                                                       fill=PatternFill("solid", fgColor="C0392B"), font=Font(bold=True, color="FFFFFF")))
        rr = f"{fc}5:{lc}{lastp}"
        pr.conditional_formatting.add(rr, FormulaRule(formula=[f'LEFT({fc}5,1)="A"'], fill=PatternFill("solid", fgColor="4FF0A8"), font=Font(bold=True)))
        pr.conditional_formatting.add(rr, CellIsRule(operator="equal", formula=['"R"'], fill=PatternFill("solid", fgColor="B9D3FF")))
        lr = lastp + 2
        pr.cell(row=lr, column=2, value="R share per role (flag over 60%)").font = Font(bold=True)
        for k in range(nroles):
            L = get_column_letter(3 + k)
            c = pr.cell(row=lr, column=3 + k, value=f'=IF(COUNTA($B$5:$B${lastp})=0,0,(COUNTIF({L}5:{L}{lastp},"R")+COUNTIF({L}5:{L}{lastp},"A/R"))/COUNTA($B$5:$B${lastp}))')
            c.number_format = "0%"
            c.fill = CALC_FILL
        pr.conditional_formatting.add(f"{fc}{lr}:{lc}{lr}", CellIsRule(operator="greaterThan", formula=["0.6"], font=Font(bold=True, color="C0392B")))
        pr.freeze_panes = "C5"
    save(wb, "raci-matrix.xlsx")


# ================================================================ 6. detection coverage
TACTICS = ["Reconnaissance", "Resource Development", "Initial Access", "Execution", "Persistence", "Privilege Escalation",
           "Defense Evasion", "Credential Access", "Discovery", "Lateral Movement", "Collection", "Command and Control",
           "Exfiltration", "Impact"]


def detection_coverage():
    src = "roles/detection-engineer/templates/detection-coverage-map.md"
    purpose, use_when, meta, body = src_meta(src)
    zones = fm.parse_zones()["zones"]
    levels, ex = [], []
    for t in fm.tables_in(body):
        h = [c.lower() for c in t["header"]]
        if h and h[0] == "level" and not levels:
            levels = [[md_plain(c) for c in r] for r in t["rows"]]
    exsec = fm.section(body, r"worked example")
    for t in fm.tables_in(exsec):
        h = [c.lower() for c in t["header"]]
        if h and h[0] == "tactic":
            ex = t["rows"]
            break
    level_vals = ["4", "3", "2", "1", "0", "N/A"]
    wb = Workbook()
    readme(wb, "Detection coverage map", src, purpose, use_when, [
        ("Coverage", "One row per technique in your threat profile. Coverage counts only level 4 (rule tested in the last 90 days)."),
        ("Summary", "Coverage % (level 4 / applicable), counts by zone and level, and by tactic and level. All live."),
        ("ATT&CK matrix", "Tactic columns with the techniques present at build time and their current level (live lookup). Add new techniques on Coverage; rebuild or extend this sheet by hand."),
        ("Levels", "Coverage level definitions from the template."),
        ("Lists", "Values behind the dropdowns."),
    ], ["Level 4 with a last test older than 90 days is flagged RETEST: it no longer meets the level 4 definition.",
        "N/A rows are excluded from the denominator and need a reason in the gap column.",
        "Tactic names follow MITRE ATT&CK Enterprise (https://attack.mitre.org/tactics/enterprise/)."])
    lv = wb.create_sheet("Levels")
    header(lv, [("Level", 22), ("Meaning", 70), ("Counts toward coverage %", 26)])
    lv.auto_filter.ref = None
    for i, r in enumerate(levels, start=2):
        for j, v in enumerate(r, start=1):
            lv.cell(row=i, column=j, value=v).alignment = WRAP
    lists_sheet(wb, {"Level": level_vals, "Tactic": TACTICS, "Zone": zones})
    ws = wb.create_sheet("Coverage", 1)
    cols = [("Tactic", 18), ("Technique ID", 12), ("Technique", 30), ("Zone", 16), ("Telemetry (tables)", 28), ("Rules", 22), ("Level", 7),
            ("Last test", 12), ("Gap / next action", 36), ("Backlog ticket", 12), ("Counts (L4)", 8), ("Test age (days)", 9), ("Flag", 16)]
    calc = {11, 12, 13}
    header(ws, cols, calc=calc)
    for i, r in enumerate(ex, start=2):
        vals = [md_plain(c) for c in r]
        for j, v in enumerate(vals[:10], start=1):
            if j == 7:
                ws.cell(row=i, column=j, value=int(v) if v.isdigit() else v)
            elif j == 8:
                d = to_date(v)
                ws.cell(row=i, column=j, value=d if d else (v if v else None))
            elif v:
                ws.cell(row=i, column=j, value=v)
    last = MAXR + 1
    for r in range(2, last + 1):
        ws.cell(row=r, column=11, value=f'=IF(B{r}="","",IF(AND(G{r}&""="4",N(L{r})<=90,ISNUMBER(H{r})),1,0))')
        ws.cell(row=r, column=12, value=f'=IF(ISNUMBER(H{r}),INT(TODAY()-H{r}),"")')
        ws.cell(row=r, column=13, value=(f'=IF(B{r}="","",IF(AND(G{r}&""="4",OR(NOT(ISNUMBER(H{r})),N(L{r})>90)),"RETEST",'
                                         f'IF(AND(G{r}&""="N/A",I{r}=""),"N/A needs reason",IF(G{r}&""="0","BLIND",""))))'))
    style_body(ws, 2, last, len(cols), calc_cols=calc, date_cols={8}, example_rows=len(ex))
    dv_list(ws, f"A2:A{last}", "L_Tactic")
    dv_list(ws, f"D2:D{last}", "L_Zone")
    dv_list(ws, f"G2:G{last}", "L_Level")
    for v, col in (("4", "4FF0A8"), ("3", "B9F5D8"), ("2", "FFD966"), ("1", "FFA15C"), ("0", "FF6B6B")):
        ws.conditional_formatting.add(f"G2:G{last}", FormulaRule(formula=[f'G2&""="{v}"'], fill=PatternFill("solid", fgColor=col), font=Font(bold=True)))
    flag_cf(ws, f"M2:M{last}", "RETEST", "D35400")
    flag_cf(ws, f"M2:M{last}", "BLIND")
    sm = wb.create_sheet("Summary", 2)
    C = lambda c: f"Coverage!${c}$2:${c}${last}"
    sm["A1"] = "Coverage"
    sm["A1"].font = Font(bold=True, size=13)
    sm["A2"], sm["B2"] = "Techniques in profile", f'=COUNTA({C("B")})'
    sm["A3"], sm["B3"] = "Not applicable", f'=COUNTIF({C("G")},"N/A")'
    sm["A4"], sm["B4"] = "Applicable", "=B2-B3"
    sm["A5"], sm["B5"] = "Level 4 and tested in 90 days", f'=SUM({C("K")})'
    sm["A6"], sm["B6"] = "Coverage % (level 4 / applicable)", '=IF(B4=0,0,B5/B4)'
    sm["B6"].number_format = "0%"
    for rr in range(2, 7):
        sm.cell(row=rr, column=2).fill = CALC_FILL
    sm["A8"] = "By zone"
    sm["A8"].font = Font(bold=True)
    hdrs = ["Zone", "Techniques", "L4", "L3", "L2", "L1", "L0", "N/A"]
    for j, h in enumerate(hdrs, start=1):
        c = sm.cell(row=9, column=j, value=h)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
    for i, z in enumerate(zones, start=10):
        sm.cell(row=i, column=1, value=z)
        sm.cell(row=i, column=2, value=f'=COUNTIF({C("D")},A{i})')
        for j, lvl in enumerate(["4", "3", "2", "1", "0"], start=3):
            sm.cell(row=i, column=j, value=f'=COUNTIFS({C("D")},$A{i},{C("G")},{lvl})')
        sm.cell(row=i, column=8, value=f'=COUNTIFS({C("D")},$A{i},{C("G")},"N/A")')
    t0 = 10 + len(zones) + 2
    sm.cell(row=t0 - 1, column=1, value="By tactic").font = Font(bold=True)
    for j, h in enumerate(["Tactic"] + hdrs[1:], start=1):
        c = sm.cell(row=t0, column=j, value=h)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
    for i, t in enumerate(TACTICS, start=t0 + 1):
        sm.cell(row=i, column=1, value=t)
        sm.cell(row=i, column=2, value=f'=COUNTIF({C("A")},A{i})')
        for j, lvl in enumerate(["4", "3", "2", "1", "0"], start=3):
            sm.cell(row=i, column=j, value=f'=COUNTIFS({C("A")},$A{i},{C("G")},{lvl})')
        sm.cell(row=i, column=8, value=f'=COUNTIFS({C("A")},$A{i},{C("G")},"N/A")')
    sm.column_dimensions["A"].width = 34
    for col in "BCDEFGH":
        sm.column_dimensions[col].width = 11
    sm.conditional_formatting.add(f"G10:G{t0 + len(TACTICS)}", CellIsRule(operator="greaterThan", formula=["0"], fill=PatternFill("solid", fgColor="FF6B6B")))
    mx = wb.create_sheet("ATT&CK matrix", 3)
    mx["A1"] = "Tactic x technique (level looked up live from Coverage)"
    mx["A1"].font = Font(bold=True, size=13)
    by_tactic: dict[str, list[tuple[str, str]]] = {t: [] for t in TACTICS}
    for r in ex:
        t = md_plain(r[0])
        by_tactic.setdefault(t, []).append((md_plain(r[1]), md_plain(r[2])))
    col = 1
    for t in TACTICS:
        c = mx.cell(row=3, column=col, value=t)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
        mx.merge_cells(start_row=3, start_column=col, end_row=3, end_column=col + 1)
        mx.column_dimensions[get_column_letter(col)].width = 22
        mx.column_dimensions[get_column_letter(col + 1)].width = 6
        for k, (tid, name) in enumerate(by_tactic.get(t, []), start=4):
            mx.cell(row=k, column=col, value=f"{tid} {name}").alignment = WRAP
            mx.cell(row=k, column=col + 1, value=f'=IFERROR(INDEX({C("G")},MATCH("{tid}",{C("B")},0))&"","")').alignment = Alignment(horizontal="center")
        col += 2
    area = f"A4:{get_column_letter(col)}40"
    for v, colr in (("4", "4FF0A8"), ("3", "B9F5D8"), ("2", "FFD966"), ("1", "FFA15C"), ("0", "FF6B6B")):
        mx.conditional_formatting.add(area, CellIsRule(operator="equal", formula=[f'"{v}"'], fill=PatternFill("solid", fgColor=colr), font=Font(bold=True)))
    mx.freeze_panes = "A4"
    save(wb, "detection-coverage-map.xlsx")


# ================================================================ 7. control crosswalk
def crosswalk():
    src = "roles/grc-analyst/templates/control-crosswalk.md"
    purpose, use_when, meta, body = src_meta(src)
    sec = fm.section(body, r"^crosswalk$")
    rows = []
    for t in fm.tables_in(sec):
        h = [c.lower() for c in t["header"]]
        if h and h[0] == "#":
            zone = re.sub(r"\s*\(.*$", "", t["heading"]).strip() if t["heading"].lower() != "crosswalk" else ""
            for r in t["rows"]:
                rows.append([zone] + [md_plain(c) for c in r[:7]])
    notes = []
    for b in fm.iter_blocks(fm.section(body, r"notes on rows")):
        if b["type"] == "list":
            notes += [md_plain(it["text"]) for it in b["items"]]
    wb = Workbook()
    readme(wb, "Control crosswalk", src, purpose, use_when, [
        ("Crosswalk", f"{len(rows)} control objectives mapped to NIST SP 800-53 r5, ISO/IEC 27001:2022, SOC 2 TSC, HIPAA Security Rule and PCI DSS 4.0.1, with tracking columns for your own control library."),
        ("Coverage summary", "Objectives per zone, how many are implemented, and how many have no direct requirement per framework."),
        ("Worked example", "One internal control (quarterly access review) traced across every framework."),
        ("Notes", "The template's notes on rows marked 'see note'."),
        ("Lists", "Values behind the dropdowns."),
    ], ["A mapping means 'addresses the same objective', not identical wording and not automatic compliance. Read the official source before claiming coverage.",
        "Framework version notes from the template front-matter: " + meta.get("frameworks", "")])
    lists_sheet(wb, {"Implemented": ["Yes", "Partial", "No", "Not applicable"], "Result": ["Effective", "Exception", "Not tested"]})
    ws = wb.create_sheet("Crosswalk", 1)
    cols = [("Zone", 14), ("#", 6), ("Control objective", 36), ("NIST SP 800-53 r5", 22), ("ISO/IEC 27001:2022", 18), ("SOC 2 TSC", 16),
            ("HIPAA Security Rule", 24), ("PCI DSS 4.0.1", 20), ("Partial mappings", 9), ("Internal control ID", 14), ("Control owner (role)", 18),
            ("Implemented", 12), ("Evidence location", 24), ("Last tested", 12), ("Test result", 12)]
    header(ws, cols, calc={9})
    for i, r in enumerate(rows, start=2):
        for j, v in enumerate(r, start=1):
            ws.cell(row=i, column=j, value=v)
        ws.cell(row=i, column=9, value=f'=SUMPRODUCT(--ISNUMBER(SEARCH("partial",D{i}:H{i})))')
    last = len(rows) + 1 + 100
    for i in range(len(rows) + 2, last + 1):
        ws.cell(row=i, column=9, value=f'=IF(C{i}="","",SUMPRODUCT(--ISNUMBER(SEARCH("partial",D{i}:H{i}))))')
    style_body(ws, 2, last, len(cols), calc_cols={9}, date_cols={14})
    dv_list(ws, f"L2:L{last}", "L_Implemented")
    dv_list(ws, f"O2:O{last}", "L_Result")
    dv_date(ws, f"N2:N{last}")
    ws.conditional_formatting.add(f"D2:H{last}", FormulaRule(formula=['LEFT(D2,3)="n/a"'], font=Font(color="8A97AD", italic=True)))
    ws.conditional_formatting.add(f"D2:H{last}", FormulaRule(formula=['ISNUMBER(SEARCH("partial",D2))'], fill=PatternFill("solid", fgColor="FFF4D6")))
    ws.conditional_formatting.add(f"L2:L{last}", CellIsRule(operator="equal", formula=['"No"'], fill=PatternFill("solid", fgColor="FF6B6B")))
    ws.conditional_formatting.add(f"L2:L{last}", CellIsRule(operator="equal", formula=['"Partial"'], fill=PatternFill("solid", fgColor="FFD966")))
    ws.conditional_formatting.add(f"L2:L{last}", CellIsRule(operator="equal", formula=['"Yes"'], fill=PatternFill("solid", fgColor="8FE3B5")))
    ws.freeze_panes = "D2"
    sm = wb.create_sheet("Coverage summary", 2)
    hdrs = ["Zone", "Objectives", "Implemented: Yes", "Partial", "No", "Not set", "NIST n/a", "ISO n/a", "SOC 2 n/a", "HIPAA n/a", "PCI n/a"]
    header(sm, [(h, 12 if k else 30) for k, h in enumerate(hdrs)])
    sm.auto_filter.ref = None
    zones = []
    for r in rows:
        if r[0] not in zones:
            zones.append(r[0])
    X = lambda c: f"Crosswalk!${c}$2:${c}${last}"
    for i, z in enumerate(zones + ["All"], start=2):
        sm.cell(row=i, column=1, value=z)
        zc = f'{X("A")},A{i},' if z != "All" else ""
        sm.cell(row=i, column=2, value=f'=COUNTIFS({zc}{X("C")},"<>")' if z != "All" else f'=COUNTA({X("C")})')
        for j, v in enumerate(["Yes", "Partial", "No"], start=3):
            sm.cell(row=i, column=j, value=f'=COUNTIFS({zc}{X("L")},"{v}")')
        sm.cell(row=i, column=6, value=f'=B{i}-C{i}-D{i}-E{i}-COUNTIFS({zc}{X("L")},"Not applicable")')
        for j, col in enumerate("DEFGH", start=7):
            sm.cell(row=i, column=j, value=f'=COUNTIFS({zc}{X(col)},"n/a*")')
        for j in range(2, 12):
            sm.cell(row=i, column=j).fill = CALC_FILL
    exw = wb.create_sheet("Worked example", 3)
    exsec = fm.section(body, r"worked example")
    r0 = 1
    for b in fm.iter_blocks(exsec):
        if b["type"] in ("para", "quote"):
            exw.cell(row=r0, column=1, value=md_plain(b["text"])).alignment = Alignment(wrap_text=True)
            exw.merge_cells(start_row=r0, start_column=1, end_row=r0, end_column=3)
            exw.row_dimensions[r0].height = max(18, 15 * (len(b["text"]) // 120 + 1))
            r0 += 1
        elif b["type"] == "table":
            for j, h in enumerate(b["header"], start=1):
                c = exw.cell(row=r0, column=j, value=h)
                c.font, c.fill = HEAD_FONT, HEAD_FILL
            for rr in b["rows"]:
                r0 += 1
                for j, v in enumerate(rr, start=1):
                    exw.cell(row=r0, column=j, value=md_plain(v)).alignment = WRAP
            r0 += 2
    exw.column_dimensions["A"].width, exw.column_dimensions["B"].width, exw.column_dimensions["C"].width = 22, 26, 90
    nt = wb.create_sheet("Notes", 4)
    nt.column_dimensions["A"].width = 140
    for i, n in enumerate(notes, start=1):
        nt.cell(row=i, column=1, value=n).alignment = Alignment(wrap_text=True)
    save(wb, "control-crosswalk.xlsx")


# ================================================================ verify
ERR_RE = re.compile(r"^(#(VALUE!|NAME\?|REF!|DIV/0!|N/A|NUM!|NULL!)|Err:\d+)")


def find_soffice() -> str | None:
    for c in (os.environ.get("SOFFICE"), shutil.which("soffice"), shutil.which("libreoffice"),
              r"C:\Program Files\LibreOffice\program\soffice.exe", r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
              "/usr/bin/soffice", "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if c and Path(c).exists():
            return c
    return None


def verify(files: list[Path]) -> int:
    problems = 0
    for p in files:  # static check: balanced parentheses and quotes in every formula
        wb = load_workbook(p)
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("="):
                        f = c.value
                        if f.count("(") != f.count(")") or f.count('"') % 2:
                            print(f"  FORMULA SYNTAX {p.name}!{ws.title}!{c.coordinate}: {f[:80]}")
                            problems += 1
    soffice = find_soffice()
    if not soffice:
        print("  LibreOffice not found: static formula check only")
        return problems
    with tempfile.TemporaryDirectory() as td:
        prof = Path(td) / "profile"
        outd = Path(td) / "out"
        outd.mkdir()
        cmd = [soffice, f"-env:UserInstallation={prof.as_uri()}", "--headless", "--calc", "--convert-to", "xlsx:Calc MS Excel 2007 XML",
               "--outdir", str(outd)] + [str(f) for f in files]
        subprocess.run(cmd, check=False, capture_output=True, timeout=600)
        for p in files:
            q = outd / p.name
            if not q.exists():
                print(f"  VERIFY could not recalculate {p.name}")
                problems += 1
                continue
            wbf = load_workbook(p)
            wbv = load_workbook(q, data_only=True)
            n_formula = n_err = n_none = 0
            for ws in wbf.worksheets:
                wv = wbv[ws.title]
                for row in ws.iter_rows():
                    for c in row:
                        if isinstance(c.value, str) and c.value.startswith("="):
                            n_formula += 1
                            v = wv[c.coordinate].value
                            if v is None:
                                n_none += 1
                            elif isinstance(v, str) and ERR_RE.match(v):
                                n_err += 1
                                if n_err <= 5:
                                    print(f"  ERROR {p.name}!{ws.title}!{c.coordinate} = {v}  <- {c.value[:90]}")
            print(f"  verified {p.name}: {n_formula} formulas, {n_err} errors, {n_none} empty results (recalculated with LibreOffice)")
            problems += n_err
    return problems


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    risk_register()
    poam()
    access_review()
    vuln_tracker()
    raci()
    detection_coverage()
    crosswalk()
    print(f"xlsx: {len(SUMMARY)} workbooks")
    if "--no-verify" in sys.argv:
        return 0
    bad = verify(SUMMARY)
    if bad:
        print(f"xlsx verification: {bad} problems")
        return 1
    print("xlsx verification: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
