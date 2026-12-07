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

FONT_DIR = Path(__file__).resolve().parent / "site_assets" / "fonts"


def font_faces() -> str:
    """Embed the manual's fonts as data URLs: set_content pages cannot load file:// fonts."""
    import base64
    out = []
    for fam, file, wt, st in (("Barlow Condensed", "barlowcondensed-600", 600, "normal"), ("Barlow Condensed", "barlowcondensed-700", 700, "normal"),
                              ("Barlow", "barlow-400", 400, "normal"), ("Barlow", "barlow-400i", 400, "italic"), ("Barlow", "barlow-600", 600, "normal"),
                              ("Barlow", "barlow-700", 700, "normal"), ("IBM Plex Mono", "ibmplexmono-400", 400, "normal"), ("IBM Plex Mono", "ibmplexmono-600", 600, "normal")):
        f = FONT_DIR / f"{file}.woff2"
        if f.exists():
            data = base64.b64encode(f.read_bytes()).decode()
            out.append(f'@font-face {{ font-family: "{fam}"; font-weight: {wt}; font-style: {st}; src: url(data:font/woff2;base64,{data}) format("woff2"); }}')
    return "\n".join(out)


FONTS_CSS = ""
ZONE_COLOURS = dict(zip(["Identity", "Network", "Data", "Workload", "Detection & Response", "Governance", "Delivery", "AI Systems"],
                        [("#5b2c8f", "#fff"), ("#0066b3", "#fff"), ("#f2c200", "#111"), ("#2d7d32", "#fff"),
                         ("#d22630", "#fff"), ("#161616", "#fff"), ("#ec6a12", "#111"), ("#00a0c6", "#111")]))

CSS = """
@page { margin: 9mm 8mm 11mm 8mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font: %(fs).2fpt/1.27 "Barlow", "Segoe UI", Arial, sans-serif; color: #111; }
.band { display: flex; align-items: stretch; border: 1.6pt solid #111; border-radius: 5pt; overflow: hidden; margin: 0 0 5pt; }
.band .no { background: #111; color: #fff; font: 700 %(h2).1fpt/1 "Barlow Condensed", "Arial Narrow", sans-serif; padding: 3pt 6pt; display: flex; flex-direction: column; justify-content: center; text-transform: uppercase; letter-spacing: .04em; }
.band .no small { display: block; font-weight: 600; font-size: .8em; opacity: .75; margin-top: 1.5pt; }
.band .t { flex: 1; padding: 2.5pt 7pt 3pt; }
.band h1 { font: 700 %(h1).1fpt/1 "Barlow Condensed", "Arial Narrow", sans-serif; margin: 0; text-transform: uppercase; letter-spacing: .005em; }
.band .sub { font: 600 %(small).2fpt/1.2 "Barlow Condensed", "Arial Narrow", sans-serif; text-transform: uppercase; letter-spacing: .05em; color: #444; margin-top: 1.5pt; }
.band .z { display: flex; flex-direction: column; justify-content: center; gap: 1pt; padding: 2pt 4pt; border-left: .6pt solid #111; }
.zchip { font: 700 %(small).2fpt/1 "Barlow Condensed", "Arial Narrow", sans-serif; text-transform: uppercase; letter-spacing: .04em; padding: 1.3pt 3pt 1pt; text-align: center; }
.band .meta { font: 600 %(small).2fpt/1.35 "Barlow Condensed", "Arial Narrow", sans-serif; color: #333; text-align: right; padding: 2.5pt 7pt; display: flex; flex-direction: column; justify-content: center; border-left: .6pt solid #111; letter-spacing: .03em; }
.cols { column-count: 3; column-gap: 9pt; column-rule: .5pt solid #bbb; }
p { margin: 0 0 2.5pt; }
h2 { font: 700 %(h2).2fpt/1.15 "Barlow Condensed", "Arial Narrow", sans-serif; text-transform: uppercase; letter-spacing: .03em; color: #fff; background: #111; margin: 4pt 0 2.5pt; padding: 1.6pt 4pt 1.2pt; break-after: avoid; }
h3 { font: 700 %(h3).2fpt/1.2 "Barlow", Arial, sans-serif; color: #111; margin: 3.5pt 0 1.5pt; border-bottom: .6pt solid #111; break-after: avoid; }
h4 { font-weight: 700; margin: 3pt 0 1pt; break-after: avoid; }
ul, ol { margin: 0 0 3pt; padding-left: 9pt; }
li { margin: 0 0 1pt; }
a { color: #111; text-decoration: none; }
code { font-family: "IBM Plex Mono", Consolas, monospace; font-size: .9em; background: #f1f0ec; padding: 0 1.2pt; overflow-wrap: anywhere; }
.code { margin: 1.5pt 0 3.5pt; border-left: 1.6pt solid #111; background: #f4f3ef; }
.code-head { display: none; }
.code pre { margin: 0; padding: 2pt 3pt; font: %(code).2fpt/1.22 "IBM Plex Mono", Consolas, monospace; white-space: pre-wrap; overflow-wrap: anywhere; word-break: break-word; color: #111; }
.code pre span { color: inherit !important; font-style: normal !important; }
.code .c, .code .c1, .code .ch, .code .cm { color: #5a5a5a !important; }
.table-wrap { margin: 1.5pt 0 3.5pt; border-top: .9pt solid #111; border-bottom: .6pt solid #111; }
table { border-collapse: collapse; width: 100%%; table-layout: fixed; font-size: .95em; }
th, td { border-bottom: .4pt solid #bbb; padding: 1pt 2pt; text-align: left; vertical-align: top; overflow-wrap: anywhere; word-break: break-word; }
th + th, td + td { border-left: .4pt solid #ddd; }
th { font-family: "Barlow Condensed", "Arial Narrow", sans-serif; font-weight: 700; text-transform: uppercase; letter-spacing: .03em; border-bottom: .6pt solid #111; }
blockquote { margin: 2pt 0; padding: 1pt 4pt; border-left: 1.6pt solid #111; color: #333; font-style: italic; }
hr { border: 0; border-top: .5pt solid #111; margin: 3pt 0; }
.header-anchor { display: none; }
input[type=checkbox] { width: 6pt; height: 6pt; margin: 0 2pt 0 0; }
.task-list-item { list-style: none; margin-left: -8pt; }
.haz { font-family: "Segoe UI Emoji", sans-serif; }
"""

FOOTER = ('<div style="font: 600 6.5pt \'Arial Narrow\', Arial, sans-serif; letter-spacing: .03em; color: #333; width: 100%%; padding: 0 8mm; display: flex; justify-content: space-between; text-transform: uppercase;">'
          '<span>%s</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>')


def sheet_html(slug: str, fs: float) -> tuple[str, str]:
    global FONTS_CSS
    if not FONTS_CSS:
        FONTS_CSS = font_faces()
    path = ROOT / "roles" / slug / "cheatsheet.md"
    meta, body = fm.load(path)
    title = fm.short_role_title(slug)
    body = re.sub(r"^#\s+.+\n", "", body, count=1)
    html = bs.render_md(body, f"roles/{slug}/cheatsheet.md", f"roles/{slug}/cheatsheet.html")
    html = re.sub(r'<a href="(?!http)[^"]*"[^>]*>(.*?)</a>', r"\1", html, flags=re.S)  # local links make no sense on paper
    css = CSS % {"fs": fs, "h1": fs * 2.5, "h2": fs * 1.12, "h3": fs * 1.02, "small": max(5.2, fs * 0.84), "code": fs * 0.88}
    ver = meta.get("version", "1.0")
    reviewed = meta.get("last_reviewed", meta.get("review_date", ""))
    ch = fm.role_slugs().index(slug) + 1
    zones = fm.parse_zones()
    owned = [z for z, c in zones["matrix"].get(slug, {}).items() if c == "O"]
    chips = "".join(f'<span class="zchip" style="background:{ZONE_COLOURS.get(z, ("#111", "#fff"))[0]};color:{ZONE_COLOURS.get(z, ("#111", "#fff"))[1]}">{fm.esc(z)}</span>' for z in owned)
    zcol = f'<div class="z">{chips}</div>' if chips else ""
    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{fm.esc(title)} quick reference card</title><style>{FONTS_CSS}{css}</style></head>
<body><div class="band"><div class="no">SFM {ch}.2<small>QRC</small></div><div class="t"><h1>{fm.esc(title)}</h1><div class="sub">Security Field Manual &middot; Quick reference card &middot; Chapter {ch}</div></div>
{zcol}<div class="meta">Rev {fm.esc(ver)}{'<br>' + fm.esc(reviewed) if reviewed and '<' not in reviewed else ''}<br>Read-only unless marked</div></div>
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
                                   header_template="<span></span>", footer_template=FOOTER % (f"SFM {fm.role_slugs().index(slug) + 1}.2 &middot; {fm.esc(title)} &middot; Quick reference card &middot; Rev 1.0",),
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
