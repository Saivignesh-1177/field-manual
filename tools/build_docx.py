"""Build Word (.docx) versions of the Field Manual templates into dist/docx/.

Usage: python tools/build_docx.py
Covers: every template in shared/ (not README or the zone map), every template in
roles/grc-analyst/templates and roles/incident-responder/templates, and the AI use policy.
Each document gets a cover block (title, purpose, version / owner / review date fields),
real heading styles, tables with a repeating header row, guidance (Markdown blockquotes)
as gray italic text, and the worked example and done-when checklist from the source.
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from markdown_it import MarkdownIt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fm_common as fm  # noqa: E402

ROOT = fm.ROOT
OUT = fm.DIST_DIR / "docx"
NAVY = RGBColor(0x0B, 0x1F, 0x3A)
BLUE = RGBColor(0x1F, 0x5F, 0xD1)
GRAY = RGBColor(0x5F, 0x6B, 0x7D)
PH_COLOR = RGBColor(0x1F, 0x5F, 0xD1)
MD = MarkdownIt("commonmark").enable(["table", "strikethrough"])
ISSUES: list[str] = []


def sources() -> list[tuple[Path, str]]:
    out = [(p, "shared") for p in fm.shared_templates()]
    for role in ("grc-analyst", "incident-responder"):
        out += [(p, role) for p in fm.role_files(role, "templates")]
    ai = ROOT / "roles/ai-security-engineer/templates/ai-use-policy.md"
    if ai.exists():
        out.append((ai, "ai-security-engineer"))
    return out


# ---------------------------------------------------------------- styles
def setup_styles(doc: Document):
    st = doc.styles
    normal = st["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    normal.paragraph_format.space_after = Pt(4)
    for name, size, color in (("Title", 24, NAVY), ("Heading 1", 15, NAVY), ("Heading 2", 12.5, NAVY), ("Heading 3", 11, BLUE)):
        s = st[name]
        s.font.name = "Calibri"
        s.font.size = Pt(size)
        s.font.color.rgb = color
        s.font.bold = True
        rpr = s.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.append(rf)
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(a), "Calibri")
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(a)) is not None:
                del rf.attrib[qn(a)]
    st["Heading 1"].paragraph_format.space_before = Pt(16)
    st["Heading 2"].paragraph_format.space_before = Pt(12)
    g = st.add_style("Guidance", WD_STYLE_TYPE.PARAGRAPH)
    g.base_style = st["Normal"]
    g.font.italic = True
    g.font.color.rgb = GRAY
    g.font.size = Pt(9.5)
    g.paragraph_format.left_indent = Cm(0.5)
    g.paragraph_format.space_after = Pt(4)
    c = st.add_style("Code Block", WD_STYLE_TYPE.PARAGRAPH)
    c.base_style = st["Normal"]
    c.font.name = "Consolas"
    c.font.size = Pt(8.5)
    c.paragraph_format.space_after = Pt(0)
    c.paragraph_format.left_indent = Cm(0.3)
    sub = st.add_style("Cover Subtitle", WD_STYLE_TYPE.PARAGRAPH)
    sub.base_style = st["Normal"]
    sub.font.size = Pt(11.5)
    sub.font.color.rgb = GRAY
    ic = st.add_style("Inline Code", WD_STYLE_TYPE.CHARACTER)
    ic.font.name = "Consolas"
    ic.font.size = Pt(9)


def shade(cell, hex_fill: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def para_shade(p, hex_fill: str):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    pPr.append(shd)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def add_field(run, instr: str):
    for tag, text in (("begin", None), (None, instr), ("separate", None), ("end", None)):
        if tag:
            f = OxmlElement("w:fldChar")
            f.set(qn("w:fldCharType"), tag)
            run._r.append(f)
        else:
            t = OxmlElement("w:instrText")
            t.set(qn("xml:space"), "preserve")
            t.text = text
            run._r.append(t)


# ---------------------------------------------------------------- inline
PH_SPLIT = re.compile(r"(<[^<>\n]{1,120}>)")


def add_text(p, text: str, bold=False, italic=False, code=False, color=None, link=None):
    parts = PH_SPLIT.split(text) if not code else [text]
    for part in parts:
        if not part:
            continue
        r = p.add_run(part)
        r.bold = bold or None
        r.italic = italic or None
        if code:
            r.style = p.part.document.styles["Inline Code"]
        if PH_SPLIT.fullmatch(part) and not code:
            r.font.color.rgb = PH_COLOR
        elif color is not None:
            r.font.color.rgb = color
        elif link:
            r.font.color.rgb = BLUE
            r.underline = True


def add_inline(p, md_text: str, base_italic=False, color=None):
    md_text = md_text.replace("<br>", "\n")
    tokens = MD.parseInline(md_text)
    if not tokens:
        return
    bold = italic = False
    link = None
    for t in tokens[0].children or []:
        if t.type == "text":
            add_text(p, t.content, bold, italic or base_italic, color=color, link=link)
        elif t.type == "strong_open":
            bold = True
        elif t.type == "strong_close":
            bold = False
        elif t.type == "em_open":
            italic = True
        elif t.type == "em_close":
            italic = False
        elif t.type == "code_inline":
            add_text(p, t.content, bold, italic, code=True)
        elif t.type == "link_open":
            link = t.attrGet("href") or ""
        elif t.type == "link_close":
            if link and re.match(r"^https?://", link):
                add_text(p, f" ({link})", italic=True, color=GRAY)
            link = None
        elif t.type in ("softbreak", "hardbreak"):
            p.add_run().add_break()
        elif t.type == "html_inline":
            add_text(p, t.content, bold, italic, color=color)
        elif t.type in ("s_open", "s_close"):
            pass
        else:
            add_text(p, t.content or "", bold, italic, color=color)


# ---------------------------------------------------------------- blocks
def add_table(doc, header: list[str], rows: list[list[str]], guidance=False):
    if not rows:  # header-only template table: give the user blank rows to fill
        rows = [[""] * len(header) for _ in range(3)]
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.style = doc.styles["Table Grid"]
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    small = len(header) >= 7
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        c.text = ""
        p = c.paragraphs[0]
        add_inline(p, h)
        for r in p.runs:
            r.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            if small:
                r.font.size = Pt(8)
        shade(c, "0B1F3A")
    repeat_header(t.rows[0])
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            c = t.rows[i].cells[j]
            c.text = ""
            add_inline(c.paragraphs[0], val)
            if small:
                for r in c.paragraphs[0].runs:
                    r.font.size = Pt(8)
            if i % 2 == 0:
                shade(c, "F3F6FB")
    doc.add_paragraph()


def render_blocks(doc, body: str, src: str):
    for b in fm.iter_blocks(body):
        t = b["type"]
        if t == "heading":
            level = max(1, min(3, b["level"] - 1))
            p = doc.add_heading(level=level)
            add_inline(p, b["text"])
        elif t == "para":
            p = doc.add_paragraph()
            add_inline(p, b["text"])
        elif t == "quote":
            for sub in fm.iter_blocks(b["text"]):
                if sub["type"] == "list":
                    for it in sub["items"]:
                        p = doc.add_paragraph(style="Guidance")
                        p.paragraph_format.left_indent = Cm(1.0)
                        add_text(p, "- ", italic=True, color=GRAY)
                        add_inline(p, it["text"], base_italic=True, color=GRAY)
                elif sub["type"] == "table":
                    add_table(doc, sub["header"], sub["rows"])
                elif sub["type"] == "code":
                    for line in sub["text"].split("\n"):
                        p = doc.add_paragraph(style="Code Block")
                        add_text(p, line or " ", code=True)
                else:
                    p = doc.add_paragraph(style="Guidance")
                    add_inline(p, sub.get("text", ""), base_italic=True, color=GRAY)
        elif t == "list":
            for it in b["items"]:
                if "check" in it:
                    p = doc.add_paragraph(style="List Bullet")
                    add_text(p, ("☑ " if it["check"] else "☐ "))
                else:
                    p = doc.add_paragraph(style="List Number" if b["ordered"] else "List Bullet")
                if it["indent"] >= 2:
                    p.paragraph_format.left_indent = Cm(0.63 + 0.63 * (it["indent"] // 2))
                add_inline(p, it["text"])
        elif t == "table":
            add_table(doc, b["header"], b["rows"])
        elif t == "code":
            if b["lang"] == "mermaid":
                ISSUES.append(f"{src}: Mermaid diagram kept as source text (Word has no Mermaid renderer)")
                p = doc.add_paragraph(style="Guidance")
                add_text(p, "Diagram source (Mermaid). Paste into a Mermaid renderer to draw it.", italic=True, color=GRAY)
            for line in b["text"].split("\n"):
                p = doc.add_paragraph(style="Code Block")
                para_shade(p, "F2F4F7")
                add_text(p, line or " ", code=True)
            doc.add_paragraph()
        elif t == "hr":
            p = doc.add_paragraph()
            pPr = p._p.get_or_add_pPr()
            bdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "C9D3E3")):
                bottom.set(qn(k), v)
            bdr.append(bottom)
            pPr.append(bdr)


def cover(doc, title: str, purpose: str, use_when: str, meta: dict, group: str):
    p = doc.add_paragraph()
    r = p.add_run("SECURITY FIELD MANUAL  /  " + ("SHARED TEMPLATE" if group == "shared" else group.replace("-", " ").upper()))
    r.font.size = Pt(8.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0xC2, 0x54, 0x1B)
    doc.add_paragraph(title, style="Title")
    if purpose:
        sp = doc.add_paragraph(style="Cover Subtitle")
        add_inline(sp, purpose, color=GRAY)
    ordered = ["version", "owner", "review_date", "next_review", "last_reviewed", "classification"]
    labels = {"version": "Version", "owner": "Owner", "review_date": "Review date", "next_review": "Next review",
              "last_reviewed": "Last reviewed", "classification": "Classification"}
    rows = []
    for k in ordered:
        if k in meta:
            rows.append((labels[k], meta[k]))
    if not any(k in meta for k in ("review_date", "next_review")):
        rows.append(("Review date", "<yyyy-mm-dd>"))
    if "version" not in meta:
        rows.insert(0, ("Version", "<1.0>"))
    if "owner" not in meta:
        rows.insert(1, ("Owner", "<role>"))
    rows.append(("Approved by", "<role>"))
    if "status" not in meta:
        rows.append(("Status", "<draft | approved | retired>"))
    skip = set(ordered) | {"title", "role", "type", "template"}
    for k, v in meta.items():
        if k not in skip:
            rows.append((k.replace("_", " ").capitalize(), v))
    t = doc.add_table(rows=len(rows), cols=2)
    t.style = doc.styles["Table Grid"]
    for i, (k, v) in enumerate(rows):
        a, b = t.rows[i].cells
        a.text = ""
        ra = a.paragraphs[0].add_run(k)
        ra.bold = True
        ra.font.color.rgb = NAVY
        shade(a, "EAF2FF")
        b.text = ""
        add_inline(b.paragraphs[0], v)
    for row in t.rows:
        row.cells[0].width = Cm(4.5)
        row.cells[1].width = Cm(12)
    if use_when:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        r = p.add_run("Use when: ")
        r.bold = True
        r.font.color.rgb = NAVY
        add_inline(p, use_when)
    g = doc.add_paragraph(style="Guidance")
    add_text(g, "Gray italic text is guidance: follow it, then delete it before publishing. Blue text in angle brackets is a placeholder to replace.",
             italic=True, color=GRAY)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def build_one(src: Path, group: str) -> Path:
    meta, body = fm.load(src)
    title = fm.first_heading(body) or src.stem
    title_clean = re.sub(r"\s*\((template)\)\s*$", "", title, flags=re.I)
    purpose = fm.purpose_line(body)
    use_when = fm.use_when(body)
    # drop H1, purpose line and use-when line from the body (they are on the cover)
    lines = body.split("\n")
    out_lines, dropped_purpose = [], False
    for ln in lines:
        s = ln.strip()
        if re.match(r"^#\s", s):
            continue
        if not dropped_purpose and s and fm.strip_md_inline(re.sub(r"^purpose:\s*", "", s, flags=re.I)) == fm.strip_md_inline(purpose):
            dropped_purpose = True
            continue
        if re.match(r"^Use when:", s, re.I):
            continue
        out_lines.append(ln)
    body2 = "\n".join(out_lines)
    doc = Document()
    setup_styles(doc)
    sec = doc.sections[0]
    max_cols = max((len(b["header"]) for b in fm.iter_blocks(body2) if b["type"] == "table"), default=0)
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    if max_cols >= 8:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = sec.page_height, sec.page_width
        ISSUES.append(f"{src.relative_to(ROOT).as_posix()}: {max_cols}-column table, document set to landscape")
    for side in ("left_margin", "right_margin"):
        setattr(sec, side, Cm(2.0))
    sec.top_margin = sec.bottom_margin = Cm(1.8)
    fp = sec.footer.paragraphs[0]
    fr = fp.add_run(f"{title_clean}  |  Security Field Manual  |  Page ")
    fr.font.size = Pt(8)
    fr.font.color.rgb = GRAY
    pr = fp.add_run()
    pr.font.size = Pt(8)
    add_field(pr, "PAGE")
    doc.core_properties.title = title_clean
    doc.core_properties.subject = "Security Field Manual template"
    doc.core_properties.author = "Security Field Manual"
    doc.core_properties.comments = f"Generated from {src.relative_to(ROOT).as_posix()} by tools/build_docx.py"
    cover(doc, title_clean, purpose, use_when, meta, group)
    render_blocks(doc, body2, src.relative_to(ROOT).as_posix())
    out = OUT / group / f"{src.stem}.docx"
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out)
    return out


def check(path: Path, src: Path) -> None:
    """Round-trip check: every table row and heading in the source made it into the document."""
    d = Document(str(path))
    _, body = fm.load(src)
    n_tables_src = sum(1 for b in fm.iter_blocks(body) if b["type"] == "table") + \
        sum(1 for b in fm.iter_blocks(body) if b["type"] == "quote" for s in fm.iter_blocks(b["text"]) if s["type"] == "table")
    n_tables_doc = len(d.tables) - 1  # minus cover table
    if n_tables_doc != n_tables_src:
        ISSUES.append(f"{src.relative_to(ROOT).as_posix()}: {n_tables_src} tables in source, {n_tables_doc} in docx")
    text = "\n".join(p.text for p in d.paragraphs)
    for b in fm.iter_blocks(body):
        if b["type"] == "heading" and b["level"] >= 2:
            if fm.strip_md_inline(b["text"])[:30] not in text:
                ISSUES.append(f"{src.relative_to(ROOT).as_posix()}: heading missing: {b['text'][:40]}")


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    built = []
    for src, group in sources():
        p = build_one(src, group)
        check(p, src)
        built.append(p)
    print(f"docx: {len(built)} documents")
    for i in ISSUES:
        print("  NOTE " + i)
    return 0


if __name__ == "__main__":
    sys.exit(main())
