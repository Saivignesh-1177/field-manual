"""Print one-page PDF cheat sheets per role into dist/pdf/ (A4 and US Letter).

Usage: python tools/build_pdf.py
Output: dist/pdf/<role>.pdf (A4) and dist/pdf/<role>-letter.pdf (US Letter).
Layout: dense 3-column HTML/CSS printed with Playwright (Chromium).
Fit policy, per paper size:
  1. One page if the sheet fits at 6.5 pt or larger.
  2. Otherwise two pages at the largest size (7.5 pt down to 5.5 pt) that fits.
  3. Otherwise the smallest size is kept, with as many pages as needed, and the role is
     reported as OVER LIMIT. Content is never cut: code wraps instead of clipping, and any
     element that still overflows its column is reported.
A fit report is written to dist/pdf/fit-report.txt.
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fm_common as fm  # noqa: E402
import build_site as bs  # noqa: E402

ROOT = fm.ROOT
OUT = fm.DIST_DIR / "pdf"
ONE_PAGE_MIN = 6.5
SIZES = [8.0, 7.5, 7.0, 6.75, 6.5, 6.25, 6.0, 5.75, 5.5]
PAPERS = {"a4": ("A4", ""), "letter": ("Letter", "-letter")}

CSS = """
@page { margin: 9mm 8mm 11mm 8mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font: %(fs).2fpt/1.28 "Segoe UI", "Helvetica Neue", Arial, sans-serif; color: #0c1628; }
.band { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2.2pt solid #0b1f3a; padding: 0 0 3pt; margin: 0 0 5pt; }
.band h1 { font: 700 %(h1).1fpt/1.05 Georgia, "Iowan Old Style", Cambria, serif; margin: 0; color: #0b1f3a; }
.band .k { font: 700 %(small).2fpt/1 Consolas, monospace; letter-spacing: .18em; color: #c2541b; text-transform: uppercase; margin-bottom: 2pt; }
.band .meta { font: %(small).2fpt/1.3 Consolas, monospace; color: #5a6b85; text-align: right; }
.band .bar { height: 2pt; width: 60pt; background: linear-gradient(90deg, #1faf73, #2f6fe0); margin-top: 3pt; margin-left: auto; }
.cols { column-count: 3; column-gap: 9pt; column-rule: .4pt solid #d5dce8; }
p { margin: 0 0 2.5pt; }
h2 { font: 700 %(h2).2fpt/1.15 "Segoe UI", Arial, sans-serif; color: #fff; background: #0b1f3a; margin: 4pt 0 2.5pt; padding: 1.6pt 4pt; border-radius: 2pt; break-after: avoid; }
h3 { font-weight: 700; font-size: %(h3).2fpt; color: #0b1f3a; margin: 3.5pt 0 1.5pt; border-bottom: .5pt solid #1faf73; break-after: avoid; }
h4 { font-weight: 700; margin: 3pt 0 1pt; break-after: avoid; }
ul, ol { margin: 0 0 3pt; padding-left: 9pt; }
li { margin: 0 0 1pt; }
a { color: #1f5fd1; text-decoration: none; }
code { font-family: Consolas, "Cascadia Mono", monospace; font-size: .94em; background: #eef2f8; padding: 0 1.5pt; border-radius: 1.5pt; overflow-wrap: anywhere; }
.code { margin: 1.5pt 0 3.5pt; border-left: 1.6pt solid #2f6fe0; background: #f3f6fb; }
.code-head { display: none; }
.code pre { margin: 0; padding: 2pt 3pt; font: %(code).2fpt/1.22 Consolas, "Cascadia Mono", monospace; white-space: pre-wrap; overflow-wrap: anywhere; word-break: break-word; color: #0c1628; }
.code pre span { color: inherit !important; font-style: normal !important; }
.code .c, .code .c1, .code .ch, .code .cm { color: #5a6b85 !important; }
.table-wrap { margin: 1.5pt 0 3.5pt; }
table { border-collapse: collapse; width: 100%%; table-layout: fixed; font-size: .95em; }
th, td { border: .4pt solid #c9d3e3; padding: 1pt 2pt; text-align: left; vertical-align: top; overflow-wrap: anywhere; word-break: break-word; }
th { background: #e4ecf8; color: #0b1f3a; }
blockquote { margin: 2pt 0; padding: 1pt 4pt; border-left: 1.6pt solid #1faf73; color: #3a4a63; font-style: italic; }
hr { border: 0; border-top: .4pt dashed #c9d3e3; margin: 3pt 0; }
.header-anchor { display: none; }
input[type=checkbox] { width: 6pt; height: 6pt; margin: 0 2pt 0 0; }
.task-list-item { list-style: none; margin-left: -8pt; }
"""

FOOTER = ('<div style="font: 6.5pt Consolas, monospace; color: #5a6b85; width: 100%%; padding: 0 8mm; display: flex; justify-content: space-between;">'
          '<span>Security Field Manual / %s cheat sheet / v%s</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>')


def sheet_html(slug: str, fs: float) -> tuple[str, str]:
    path = ROOT / "roles" / slug / "cheatsheet.md"
    meta, body = fm.load(path)
    title = fm.short_role_title(slug)
    body = re.sub(r"^#\s+.+\n", "", body, count=1)
    html = bs.render_md(body, f"roles/{slug}/cheatsheet.md", f"roles/{slug}/cheatsheet.html")
    html = re.sub(r'<a href="(?!http)[^"]*"[^>]*>(.*?)</a>', r"\1", html, flags=re.S)  # local links make no sense on paper
    css = CSS % {"fs": fs, "h1": fs * 2.4, "h2": fs * 1.12, "h3": fs * 1.02, "small": max(5.2, fs * 0.82), "code": fs * 0.9}
    ver = meta.get("version", "1.0")
    reviewed = meta.get("last_reviewed", meta.get("review_date", ""))
    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{fm.esc(title)} cheat sheet</title><style>{css}</style></head>
<body><div class="band"><div><div class="k">Security Field Manual / Cheat sheet</div><h1>{fm.esc(title)}</h1></div>
<div class="meta">v{fm.esc(ver)}{' / reviewed ' + fm.esc(reviewed) if reviewed and '<' not in reviewed else ''}<br>Full manual: field-manual site, roles/{fm.esc(slug)}<div class="bar"></div></div></div>
<div class="cols">{html}</div></body></html>"""
    return doc, title


def count_pages(pdf: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page(?!s)", pdf))


def main() -> int:
    bs.MD = bs.make_md()
    for s in fm.role_slugs():  # make the link rewriter quiet
        bs.SRC_TO_OUT[f"roles/{s}/README.md"] = f"roles/{s}/index.html"
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    report = []
    two_page, over = [], []
    with sync_playwright() as p:
        browser = fm.launch_chromium(p)
        page = browser.new_page()
        for slug in fm.role_slugs():
            if not (ROOT / "roles" / slug / "cheatsheet.md").exists():
                continue
            for key, (fmt, suffix) in PAPERS.items():
                chosen = None
                tried = {}
                for fs in SIZES:
                    html, title = sheet_html(slug, fs)
                    page.set_content(html, wait_until="load")
                    pdf = page.pdf(format=fmt, print_background=True, display_header_footer=True,
                                   header_template="<span></span>", footer_template=FOOTER % (fm.esc(title), "1.0"),
                                   margin={"top": "9mm", "bottom": "11mm", "left": "8mm", "right": "8mm"})
                    n = count_pages(pdf)
                    tried[fs] = (n, pdf)
                    if n == 1 and fs >= ONE_PAGE_MIN:
                        chosen = (fs, n, pdf)
                        break
                if not chosen:
                    for fs in SIZES:
                        n, pdf = tried[fs]
                        if n <= 2:
                            chosen = (fs, n, pdf)
                            break
                if not chosen:
                    fs = SIZES[-1]
                    chosen = (fs, tried[fs][0], tried[fs][1])
                fs, n, pdf = chosen
                # overflow check at the chosen size: anything wider than its column is reported, never hidden
                html, _ = sheet_html(slug, fs)
                page.set_viewport_size({"width": 794 if key == "a4" else 816, "height": 1123})
                page.set_content(html, wait_until="load")
                page.emulate_media(media="print")
                ovf = page.evaluate("""() => Array.from(document.querySelectorAll('pre, table, td, th, p, li'))
                    .filter(e => e.scrollWidth > e.clientWidth + 1).length""")
                out = OUT / f"{slug}{suffix}.pdf"
                out.write_bytes(pdf)
                status = "1 page" if n == 1 else (f"{n} pages" if n <= 2 else f"{n} pages OVER LIMIT")
                line = f"{slug:36s} {key:6s} {status:22s} body {fs:.2f} pt" + (f"  overflowing elements: {ovf}" if ovf else "")
                report.append(line)
                print("  " + line)
                if n == 2:
                    two_page.append(f"{slug} ({key})")
                if n > 2:
                    over.append(f"{slug} ({key}, {n} pages)")
        browser.close()
    (OUT / "fit-report.txt").write_text("Cheat sheet PDF fit report\n\n" + "\n".join(report) + "\n", encoding="utf-8")
    print(f"pdf: {len(report)} files; two pages: {len(two_page)}; over limit: {len(over)}")
    if over:
        print("  OVER LIMIT (content kept, needs trimming in the source): " + ", ".join(over))
    return 0


if __name__ == "__main__":
    sys.exit(main())
