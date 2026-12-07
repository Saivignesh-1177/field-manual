"""Render the Field Manual Markdown sources into a static site under site/.

Usage: python tools/build_site.py
Relative URLs everywhere, so the output works under /field-manual/ on GitHub Pages,
under any other base path, and from file:// with no server.
"""
from __future__ import annotations

import html as htmllib
import json
import math
import random
import re
import shutil
import sys
from pathlib import Path, PurePosixPath

from markdown_it import MarkdownIt
from mdit_py_plugins.anchors import anchors_plugin
from mdit_py_plugins.tasklists import tasklists_plugin
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fm_common as fm  # noqa: E402

ROOT = fm.ROOT
SITE = fm.SITE_DIR
ASSETS_SRC = Path(__file__).resolve().parent / "site_assets"
SITE_NAME = "Security Field Manual"
SITE_TAG = "Field Manual"
VERSION = "1.0"

esc = fm.esc


# ================================================================ markdown
def slugify(s: str) -> str:
    s = htmllib.unescape(re.sub(r"<[^>]+>", "", s)).lower()
    s = re.sub(r"[`*_]", "", s)
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"\s+", "-", s.strip())
    return re.sub(r"-{2,}", "-", s) or "section"


LANG_LABEL = {"kql": "KQL", "kusto": "KQL", "powershell": "PowerShell", "bash": "Shell", "hcl": "HCL", "json": "JSON",
              "yaml": "YAML", "sql": "SQL", "spl": "SPL", "promql": "PromQL", "python": "Python", "text": "Text",
              "mermaid": "Mermaid diagram source", "": "Text"}

_fmt = HtmlFormatter(nowrap=True)


def code_html(code: str, lang: str) -> str:
    lang = (lang or "").strip().split()[0].lower() if lang else ""
    try:
        lexer = get_lexer_by_name(lang) if lang and lang not in ("text", "mermaid", "spl") else None
    except ClassNotFound:
        lexer = None
    body = highlight(code, lexer, _fmt) if lexer else esc(code)
    label = LANG_LABEL.get(lang, lang.upper() or "Text")
    return (f'<div class="code"><div class="code-head"><span>{esc(label)}</span></div>'
            f'<pre><code class="language-{esc(lang or "text")}">{body.rstrip()}</code></pre></div>\n')


def make_md() -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": False, "linkify": False, "typographer": False}).enable(["table", "strikethrough"])
    md.use(tasklists_plugin, enabled=False)
    md.use(anchors_plugin, min_level=2, max_level=3, slug_func=slugify, permalink=True, permalinkSymbol="#")

    def fence(tokens, idx, options, env):
        t = tokens[idx]
        return code_html(t.content, t.info)

    def code_block(tokens, idx, options, env):
        return code_html(tokens[idx].content, "")

    def table_open(tokens, idx, options, env):
        return '<div class="table-wrap"><table>\n'

    def table_close(tokens, idx, options, env):
        return "</table></div>\n"

    default_link = md.renderer.rules.get("link_open")

    def link_open(tokens, idx, options, env):
        t = tokens[idx]
        href = t.attrGet("href") or ""
        new, external = rewrite_href(href, env.get("src"), env.get("out"))
        t.attrSet("href", new)
        if external:
            t.attrSet("rel", "noopener")
        return md.renderer.renderToken(tokens, idx, options, env)

    md.renderer.rules["fence"] = fence
    md.renderer.rules["code_block"] = code_block
    md.renderer.rules["table_open"] = table_open
    md.renderer.rules["table_close"] = table_close
    md.renderer.rules["link_open"] = link_open
    return md


MD = None
SRC_TO_OUT: dict[str, str] = {}   # repo-relative posix source path -> site-relative output path
BROKEN: list[str] = []


def rel(from_out: str, to_out: str) -> str:
    """Relative URL from one site page to another site path."""
    fparts = PurePosixPath(from_out).parent.parts
    tparts = PurePosixPath(to_out).parts
    i = 0
    while i < len(fparts) and i < len(tparts) - 1 and fparts[i] == tparts[i]:
        i += 1
    up = [".."] * (len(fparts) - i)
    return "/".join(up + list(tparts[i:])) or "./"


def root_prefix(out: str) -> str:
    depth = len(PurePosixPath(out).parent.parts)
    return "../" * depth if depth else "./"


def rewrite_href(href: str, src: str | None, out: str | None) -> tuple[str, bool]:
    if not href or href.startswith(("#", "mailto:")):
        return href, False
    if re.match(r"^[a-z]+://", href):
        return href, True
    if src is None or out is None:
        return href, False
    path, _, frag = href.partition("#")
    target = (ROOT / PurePosixPath(src).parent / path).resolve()
    try:
        key = target.relative_to(ROOT).as_posix()
    except ValueError:
        BROKEN.append(f"{src}: {href} (outside repo)")
        return href, False
    if target.is_dir():
        for cand in (key + "/README.md",):
            if cand in SRC_TO_OUT:
                key = cand
                break
        else:
            idx = key.rstrip("/") + "/index"
            if idx in SRC_TO_OUT:
                key = idx
    if key in SRC_TO_OUT:
        dest = rel(out, SRC_TO_OUT[key])
        return dest + ("#" + frag if frag else ""), False
    BROKEN.append(f"{src}: {href}")
    return href, False


def render_md(text: str, src: str, out: str) -> str:
    return MD.render(text, {"src": src, "out": out})


def render_inline(text: str, src: str | None = None, out: str | None = None) -> str:
    return MD.renderInline(text, {"src": src, "out": out})


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def toc_from_html(body: str) -> list[tuple[int, str, str]]:
    out = []
    for m in re.finditer(r'<h([23]) id="([^"]+)">(.*?)</h\1>', body, re.S):
        text = strip_tags(re.sub(r'<a class="header-anchor".*?</a>', "", m.group(3)))
        out.append((int(m.group(1)), m.group(2), text))
    return out


# ================================================================ chrome
ICONS = {
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    "sun": '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    "moon": '<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
    "gauge": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 18a8 8 0 1 1 16 0"/><path d="m12 18 4-6"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    "grid": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18M15 3v18"/></svg>',
    "flag": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M5 21V4h11l-1.5 4L16 12H5"/></svg>',
    "form": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/></svg>',
    "down": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 4v11m0 0-4-4m4 4 4-4M5 20h14"/></svg>',
    "print": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M7 9V3h10v6M7 17H4v-7h16v7h-3M7 14h10v7H7z"/></svg>',
}

LOGO = ('<svg viewBox="0 0 40 40" aria-hidden="true"><defs><linearGradient id="lg" x1="0" x2="1" y1="0" y2="1">'
        '<stop offset="0" stop-color="#4ff0a8"/><stop offset="1" stop-color="#4a90ff"/></linearGradient></defs>'
        '<circle cx="20" cy="20" r="9.5" fill="#123a86"/><path d="M14 16l6-4 6 4v8l-6 4-6-4z" fill="#3d7dff" opacity=".9"/>'
        '<path d="M20 12v16M14 16l12 8M26 16l-12 8" stroke="#8fb8ff" stroke-width=".7" opacity=".7"/>'
        '<ellipse cx="20" cy="20" rx="17" ry="6.5" fill="none" stroke="url(#lg)" stroke-width="1.6" transform="rotate(-22 20 20)"/>'
        '<circle cx="35" cy="14" r="2.2" fill="#4ff0a8"/></svg>')

THEME_INIT = ("<script>(function(){try{var t=localStorage.getItem('fm-theme');if(!t)t=matchMedia('(prefers-color-scheme: light)').matches?'light':'dark';"
              "document.documentElement.setAttribute('data-theme',t)}catch(e){}})()</script>")

NAV = [("roles/index.html", "Roles"), ("map.html", "Zone map"), ("tools/index.html", "Tools"),
       ("shared/index.html", "Shared templates"), ("downloads.html", "Downloads")]


def page(out: str, title: str, body: str, *, desc: str = "", active: str = "", scripts: list[str] | None = None,
         head_extra: str = "") -> str:
    r = root_prefix(out)
    nav = "".join(
        f'<a href="{r}{href}"{" aria-current=\"page\"" if active == href else ""}>{label}</a>' for href, label in NAV)
    data_html = "".join(f'<script src="{r}{s}"></script>' for s in (scripts or []) if "/data/" in s)
    scripts_html = "".join(f'<script src="{r}{s}"></script>' for s in (scripts or []) if "/data/" not in s)
    full_title = f"{title} | {SITE_NAME}" if title != SITE_NAME else SITE_NAME
    return f"""<!DOCTYPE html>
<html lang="en" data-root="{r}" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc or 'Open field manual for 14 cloud and security roles: handbooks, cheat sheets, templates and runbooks mapped to 8 security zones.')}">
<meta name="theme-color" content="#050b16">
<link rel="icon" href="{r}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{r}assets/site.css">
{THEME_INIT}
{head_extra}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="top-in">
    <a class="brand" href="{r}index.html" aria-label="{SITE_NAME} home">{LOGO}<span><b>{SITE_TAG}</b><small>Security</small></span></a>
    <nav class="nav" id="site-nav" aria-label="Primary">{nav}</nav>
    <div class="top-actions">
      <button class="btn-search" type="button" data-open-search aria-label="Search the manual">{ICONS['search']}<span class="lbl">Search the manual</span><kbd>Ctrl K</kbd></button>
      <button class="icon-btn" id="theme-toggle" type="button" aria-label="Toggle light or dark theme">{ICONS['sun']}{ICONS['moon']}</button>
      <button class="icon-btn menu-btn" id="menu-btn" type="button" aria-label="Open menu" aria-controls="site-nav" aria-expanded="false">{ICONS['menu']}</button>
    </div>
  </div>
</header>
<main id="main" tabindex="-1">
{body}
</main>
<footer class="foot">
  <div class="wrap">
    <span>{SITE_NAME} v{VERSION}. Generated from Markdown sources by <code>tools/build_site.py</code>. Works offline.</span>
    <span><a href="{r}style.html">House style</a> &middot; <a href="{r}downloads.html">Downloads</a> &middot; <a href="{r}map.html">Zone map</a></span>
  </div>
</footer>
<dialog class="search" id="search-dialog" aria-label="Search">
  <div class="search-head">{ICONS['search']}<label for="search-input" class="sr-only">Search</label><input id="search-input" type="search" placeholder="Search commands, controls, runbooks..." autocomplete="off" spellcheck="false"><button class="btn small" type="button" id="search-close">Esc</button></div>
  <ul class="search-res" id="search-results" aria-live="polite"><li class="search-empty">Loading index...</li></ul>
  <div class="search-foot"><span><kbd>&uarr;</kbd> <kbd>&darr;</kbd> to move</span><span><kbd>Enter</kbd> to open</span><span><kbd>/</kbd> or <kbd>Ctrl K</kbd> to search</span></div>
</dialog>
{data_html}<script src="{r}assets/site.js"></script>
{scripts_html}
</body>
</html>
"""


def write(out: str, content: str) -> None:
    p = SITE / out
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8", newline="\n")


# ================================================================ inventory
class Doc:
    def __init__(self, src: Path, out: str, kind: str, role: str | None):
        self.src = src
        self.src_key = src.relative_to(ROOT).as_posix()
        self.out = out
        self.kind = kind
        self.role = role
        self.fm, self.body = fm.load(src)
        self.title = fm.first_heading(self.body) or src.stem.replace("-", " ").title()
        self.purpose = fm.purpose_line(self.body)
        self.use_when = fm.use_when(self.body)


def inventory() -> tuple[list[Doc], dict]:
    docs: list[Doc] = []
    roles = {}
    for slug in fm.role_slugs():
        base = f"roles/{slug}"
        r = {"slug": slug, "title": fm.role_title(slug), "short": fm.short_role_title(slug),
             "readme": None, "cheatsheet": None, "templates": [], "runbooks": []}
        d = Doc(ROOT / base / "README.md", f"{base}/index.html", "Handbook", slug)
        docs.append(d)
        r["readme"] = d
        cs = ROOT / base / "cheatsheet.md"
        if cs.exists():
            d = Doc(cs, f"{base}/cheatsheet.html", "Cheat sheet", slug)
            docs.append(d)
            r["cheatsheet"] = d
        for kind, label in (("templates", "Template"), ("runbooks", "Runbook")):
            for p in fm.role_files(slug, kind):
                d = Doc(p, f"{base}/{kind}/{p.stem}.html", label, slug)
                docs.append(d)
                r[kind].append(d)
        roles[slug] = r
    for p in sorted(fm.SHARED_DIR.glob("*.md")):
        out = "shared/index.html" if p.name == "README.md" else f"shared/{p.stem}.html"
        kind = "Shared" if p.name == "README.md" else ("Zone map" if p.name == "zones.md" else "Shared template")
        docs.append(Doc(p, out, kind, None))
    if (ROOT / "STYLE.md").exists():
        docs.append(Doc(ROOT / "STYLE.md", "style.html", "House style", None))
    return docs, roles


# ================================================================ hero art
def hero_svg() -> str:
    rnd = random.Random(7)
    cx, cy, R = 300, 300, 150
    n = 150
    pts = []
    ga = math.pi * (3 - math.sqrt(5))
    tilt = 0.45
    for i in range(n):
        y = 1 - (i / (n - 1)) * 2
        rad = math.sqrt(max(0.0, 1 - y * y))
        th = ga * i
        x, z = math.cos(th) * rad, math.sin(th) * rad
        y2 = y * math.cos(tilt) - z * math.sin(tilt)
        z2 = y * math.sin(tilt) + z * math.cos(tilt)
        pts.append((x, y2, z2))
    pts.sort(key=lambda p: p[2])
    light = (-0.5, -0.6, 0.62)
    facets = []
    for (x, y, z) in pts:
        px, py = cx + x * R, cy + y * R
        size = (13 + rnd.random() * 11) * (0.72 + 0.28 * z)
        a0 = rnd.random() * math.tau
        verts = []
        for k in range(3):
            a = a0 + k * math.tau / 3 + rnd.uniform(-0.35, 0.35)
            rr = size * rnd.uniform(0.75, 1.15)
            verts.append(f"{px + math.cos(a) * rr:.1f},{py + math.sin(a) * rr * 0.9:.1f}")
        lum = max(0.0, x * light[0] + y * light[1] + z * light[2])
        if z < 0:
            col = "#0b2a66"
            op = 0.35 + 0.25 * (z + 1)
        else:
            c1, c2 = (16, 52, 130), (82, 150, 255)
            t = min(1.0, 0.2 + lum)
            col = "#%02x%02x%02x" % tuple(int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3))
            op = 0.88
        facets.append(f'<polygon points="{" ".join(verts)}" fill="{col}" fill-opacity="{op:.2f}" stroke="#7fb0ff" stroke-opacity="{0.15 + 0.35 * max(z, 0):.2f}" stroke-width=".7"/>')
    nodes = []
    for (x, y, z) in pts:
        if z > 0.55 and rnd.random() < 0.16:
            nodes.append(f'<circle cx="{cx + x * R:.1f}" cy="{cy + y * R:.1f}" r="3.2" fill="#b6ffe0" filter="url(#glow)" class="twinkle" style="animation-delay:{rnd.random() * 3:.2f}s"/>')
    cons_pts = [(70, 120), (120, 70), (175, 108), (110, 160), (60, 205), (150, 225), (205, 180), (520, 470), (555, 520), (480, 540), (470, 95), (520, 60)]
    edges = [(0, 1), (1, 2), (0, 3), (3, 4), (3, 5), (5, 6), (2, 6), (7, 8), (7, 9), (10, 11)]
    cons = "".join(f'<line x1="{cons_pts[a][0]}" y1="{cons_pts[a][1]}" x2="{cons_pts[b][0]}" y2="{cons_pts[b][1]}" stroke="#4ff0a8" stroke-opacity=".35" stroke-width="1"/>' for a, b in edges)
    for i, (x, y) in enumerate(cons_pts):
        if i % 3 == 0:
            cons += f'<circle cx="{x}" cy="{y}" r="3.5" fill="#4ff0a8" filter="url(#glow)" class="twinkle" style="animation-delay:{i * 0.4:.1f}s"/>'
        else:
            cons += f'<rect x="{x - 3.5}" y="{y - 3.5}" width="7" height="7" fill="#2f6fe0" transform="rotate({rnd.randint(0, 80)} {x} {y})"/>'
    ring1 = ('<g class="orbit-ring"><ellipse cx="300" cy="300" rx="232" ry="74" fill="none" stroke="url(#og)" stroke-width="2.4" transform="rotate(-16 300 300)"/>'
             '<circle cx="80" cy="355" r="5" fill="#b6ffe0" filter="url(#glow)"/><circle cx="520" cy="244" r="5" fill="#b6ffe0" filter="url(#glow)"/>'
             '<circle cx="402" cy="364" r="4" fill="#4ff0a8" filter="url(#glow)"/></g>')
    ring2 = ('<g class="orbit-ring r2"><ellipse cx="300" cy="300" rx="214" ry="104" fill="none" stroke="#4a90ff" stroke-opacity=".75" stroke-width="1.6" transform="rotate(24 300 300)"/>'
             '<circle cx="196" cy="214" r="4" fill="#9cc2ff" filter="url(#glow)"/></g>')
    return (f'<svg viewBox="0 0 600 600" role="img" aria-label="Abstract orbit: a faceted sphere of security controls circled by two orbits">'
            '<defs><filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<linearGradient id="og" x1="0" x2="1"><stop offset="0" stop-color="#4ff0a8" stop-opacity=".15"/><stop offset=".5" stop-color="#4ff0a8"/><stop offset="1" stop-color="#4a90ff" stop-opacity=".5"/></linearGradient>'
            '<radialGradient id="halo"><stop offset="0" stop-color="#2f6fe0" stop-opacity=".35"/><stop offset="1" stop-color="#2f6fe0" stop-opacity="0"/></radialGradient></defs>'
            f'<circle cx="300" cy="300" r="250" fill="url(#halo)"/>{cons}{ring2}<g>{"".join(facets)}{"".join(nodes)}</g>{ring1}</svg>')


# ================================================================ data builders
def zonemap_data(roles: dict) -> dict:
    z = fm.parse_zones()
    return {
        "zones": [{"name": n, "slug": fm.ZONE_SLUG.get(n, fm.slugify(n) if hasattr(fm, "slugify") else slugify(n)),
                   "scope": render_inline(z["scope"].get(n, ""))} for n in z["zones"]],
        "legend": [l for l in z["legend"]],
        "roles": [{"slug": s, "title": r["title"], "short": r["short"], "url": f"roles/{s}/index.html"} for s, r in roles.items()],
        "codes": {s: z["matrix"].get(s, {}) for s in roles},
        "snippets": {s: {zn: render_md(txt, f"roles/{s}/README.md", "map.html")
                         for zn, txt in fm.zone_snippets(s, z["zones"]).items()} for s in roles},
        "missing_in_map": [s for s in roles if s not in z["matrix"]],
        "extra_in_map": [s for s in z["matrix"] if s not in roles],
    }


def risk_data() -> dict:
    src = "roles/grc-analyst/templates/risk-register.md"
    _, body = fm.load(ROOT / src)
    lik, imp, bands, appetite = [], [], [], 11
    for t in fm.tables_in(body):
        h = [c.lower() for c in t["header"]]
        if h[:2] == ["score", "label"] and not lik:
            for r in t["rows"]:
                if r[0].strip().isdigit():
                    lik.append({"score": int(r[0]), "label": fm.strip_md_inline(r[1]), "html": render_inline(r[2])})
        elif h and h[0] == "score" and len(h) > 2 and "financial" in h[1] and not imp:
            for r in t["rows"]:
                if r[0].strip().isdigit():
                    parts = [f"<em>{esc(t['header'][k])}:</em> {render_inline(r[k])}" for k in range(1, len(r)) if r[k].strip()]
                    imp.append({"score": int(r[0]), "label": "", "html": "; ".join(parts)})
        elif h and h[0].startswith("residual score") and not bands:
            for r in t["rows"]:
                m = re.match(r"\s*(\d+)\s*-\s*(\d+)", r[0])
                if m:
                    bands.append({"min": int(m.group(1)), "max": int(m.group(2)), "band": fm.strip_md_inline(r[1]),
                                  "deadline": fm.strip_md_inline(r[2]), "accept": fm.strip_md_inline(r[3]),
                                  "maxlen": fm.strip_md_inline(r[4]) if len(r) > 4 else ""})
    m = re.search(r"appetite[^\n]*?above\s+(\d+)", body, re.I)
    if m:
        appetite = int(m.group(1))
    labels = {1: "Minimal", 2: "Minor", 3: "Moderate", 4: "Major", 5: "Severe"}
    for i in imp:
        i["label"] = labels.get(i["score"], "")
    if len(lik) != 5 or len(imp) != 5 or not bands:
        print(f"  WARN risk data parse: likelihood={len(lik)} impact={len(imp)} bands={len(bands)}")
    return {"likelihood": lik, "impact": imp, "bands": bands, "appetite": appetite,
            "source": "roles/grc-analyst/templates/risk-register.html"}


def parse_duration(s: str) -> dict:
    s = fm.strip_md_inline(s).replace("<", "").replace(">", "").strip()
    if not s or s.lower().startswith("n/a"):
        return {"none": True, "text": "n/a"}
    m = re.match(r"(\d+)\s*(hours?|days?|h\b|d\b)(.*)$", s, re.I)
    if not m:
        return {"none": True, "text": s}
    n, unit, rest = int(m.group(1)), m.group(2).lower(), m.group(3).strip()
    note = re.sub(r"^or\s+", "or ", rest).strip(" ,")
    if unit.startswith("h"):
        return {"hours": n, "text": s, "note": note}
    return {"days": n, "text": s, "note": note}


def vuln_data() -> dict:
    src = "roles/vulnerability-management-engineer/templates/vulnerability-management-standard.md"
    _, body = fm.load(ROOT / src)
    tiers = []
    for t in fm.tables_in(body):
        h = [c.lower() for c in t["header"]]
        if h and h[0] == "tier" and any("criteria" in x for x in h):
            ci = next(i for i, x in enumerate(h) if "criteria" in x)
            mi = next((i for i, x in enumerate(h) if x.startswith("mitigate")), None)
            ri = next((i for i, x in enumerate(h) if x.startswith("remediate")), None)
            ai = next((i for i, x in enumerate(h) if "approver" in x), None)
            for r in t["rows"]:
                m = re.match(r"\s*(P\d)\s*(.*)$", fm.strip_md_inline(r[0]))
                if not m:
                    continue
                tiers.append({"tier": m.group(1), "name": m.group(2).strip(), "criteria": r[ci],
                              "criteria_html": render_inline(r[ci]),
                              "mitigate": parse_duration(r[mi]) if mi is not None else {"none": True},
                              "remediate": parse_duration(r[ri]) if ri is not None else {"none": True},
                              "approver": fm.strip_md_inline(r[ai]).strip("<>") if ai is not None else ""})
            break
    crit = " ".join(t["criteria"] for t in tiers)
    m = re.search(r"EPSS\s*<?\s*([0-9]*\.?[0-9]+)\s*>?\s*\+", crit)
    epss = float(m.group(1)) if m else 0.1
    def thr(tier, default):
        t = next((x for x in tiers if x["tier"] == tier), None)
        if not t:
            return default
        mm = re.search(r"CVSS[^0-9]*([0-9]+\.[0-9])", t["criteria"])
        return float(mm.group(1)) if mm else default
    cvss = {"p1": thr("P1", 9.0), "p2": thr("P2", 7.0), "p3": thr("P3", 4.0)}
    # exception maximum durations
    exc = {}
    m = re.search(r"Maximum duration:\s*(.+)", body)
    if m:
        for mm in re.finditer(r"(P\d(?:\s*/\s*P\d)*)\s*<?([^,>.]+?)>?(?:,|\.|$)", m.group(1)):
            for p in re.findall(r"P\d", mm.group(1)):
                exc[p] = mm.group(2).strip()
    for t in tiers:
        t["exception"] = exc.get(t["tier"], "")
    rules = []
    sec = fm.section(body, r"risk tiers and slas")
    rm = re.search(r"Rules:\s*\n(.*)", sec, re.S)
    if rm:
        for b in fm.iter_blocks(rm.group(1)):
            if b["type"] == "list":
                rules = [render_inline(it["text"]) for it in b["items"]]
                break
    if len(tiers) != 5:
        print(f"  WARN vuln tiers parsed: {len(tiers)}")
    return {"tiers": tiers, "epss": epss, "cvss": cvss, "rules": rules,
            "source": "roles/vulnerability-management-engineer/templates/vulnerability-management-standard.html"}


def raci_data(roles: dict) -> dict:
    _, body = fm.load(ROOT / "shared/raci-matrix.md")
    names = [r["short"] for r in roles.values()]
    extra = ["Application owner", "System owner", "People manager", "Security lead (CISO office)", "Internal audit",
             "Legal / Privacy", "Service desk", "Executive sponsor"]
    example = {"process": "", "roles": [], "rows": []}
    ex = fm.section(body, r"^worked example")
    hm = re.search(r"^##\s+Worked example:?\s*(.*)$", body, re.M | re.I)
    if hm:
        example["process"] = hm.group(1).strip()
    abbr = {}
    rm = re.search(r"^Roles:\s*(.+)$", ex, re.M)
    if rm:
        for part in rm.group(1).rstrip(".").split(","):
            if "=" in part:
                a, b = [x.strip() for x in part.split("=", 1)]
                b = re.sub(r"\s*\(.*?\)", "", b) if b in roles else b
                if b in roles:
                    full = roles[b]["short"]
                else:
                    full = b[:1].upper() + b[1:]
                abbr[a] = full
    for t in fm.tables_in(ex):
        h = t["header"]
        if len(h) > 3 and h[1].lower() == "activity":
            role_cols = [c for c in h[2:] if not c.lower().startswith("evidence")]
            example["roles"] = [abbr.get(c, c) for c in role_cols]
            ev_i = next((i for i, c in enumerate(h) if c.lower().startswith("evidence")), None)
            for r in t["rows"]:
                cells = {abbr.get(c, c): r[2 + k].strip() for k, c in enumerate(role_cols)}
                example["rows"].append({"a": fm.strip_md_inline(r[1]), "c": cells, "ev": fm.strip_md_inline(r[ev_i]) if ev_i else ""})
            break
    return {"roles": names + extra, "example": example}


def plans_data(roles: dict) -> list:
    out = []
    for slug, r in roles.items():
        phases = []
        for ph in fm.plan_phases(slug):
            items = []
            for it in ph["items"]:
                text = it["text"]
                items.append({"kind": it["kind"], "html": render_inline(text, f"roles/{slug}/README.md", "tools/plan.html"),
                              "md": re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)})
            phases.append({"title": fm.strip_md_inline(ph["title"]), "items": items})
        if phases:
            out.append({"slug": slug, "title": r["title"], "phases": phases})
    return out


PH_RE = re.compile(r"<[^<>\n]{1,120}>")


def template_schema(p: Path) -> dict:
    meta, body = fm.load(p)
    src = p.relative_to(ROOT).as_posix()
    out_page = "tools/template-filler.html"
    head, _ = fm.template_part(body)
    dw = fm.done_when(body)
    title = fm.first_heading(body)
    fields = []
    for k, v in meta.items():
        if PH_RE.search(v) or not v:
            fields.append({"key": k, "ph": v, "val": ""})
        else:
            fields.append({"key": k, "ph": v, "val": v})
    blocks = []
    first_para = True
    for b in fm.iter_blocks(head):
        t = b["type"]
        if t == "heading" and b["level"] == 1:
            continue
        if t == "hr":
            continue
        if t == "heading":
            blocks.append({"t": "h", "level": b["level"], "text": fm.strip_md_inline(b["text"])})
        elif t == "quote":
            blocks.append({"t": "guide", "md": b["text"], "html": render_md(b["text"], src, out_page)})
        elif t == "para":
            txt = b["text"]
            if first_para or txt.lower().startswith("use when"):
                blocks.append({"t": "guide", "md": txt, "html": render_md(txt, src, out_page)})
                first_para = False
            elif PH_RE.search(txt):
                blocks.append({"t": "text", "md": txt})
            else:
                blocks.append({"t": "static", "md": txt, "html": render_md(txt, src, out_page)})
        elif t == "list":
            items = b["items"]
            md_list = "\n".join(("  " * (it["indent"] // 2)) + ("1. " if b["ordered"] else "- ") +
                                (("[ ] " if "check" in it else "")) + it["text"] for it in items)
            if all("check" in it for it in items):
                blocks.append({"t": "checks", "items": [{"md": it["text"], "html": render_inline(it["text"], src, out_page)} for it in items]})
            elif PH_RE.search(md_list):
                blocks.append({"t": "text", "md": md_list})
            else:
                blocks.append({"t": "static", "md": md_list, "html": render_md(md_list, src, out_page)})
        elif t == "code":
            md_code = f"```{b['lang']}\n{b['text']}\n```"
            if PH_RE.search(b["text"]):
                blocks.append({"t": "text", "md": md_code})
            else:
                blocks.append({"t": "static", "md": md_code, "html": render_md(md_code, src, out_page)})
        elif t == "table":
            hdr, rows = b["header"], b["rows"]
            fillable = (not rows) or any((not c.strip()) or PH_RE.search(c) for r in rows for c in r[1:]) or any(PH_RE.search(r[0]) for r in rows)
            if not fillable:
                md_t = "| " + " | ".join(hdr) + " |\n|" + "|".join("---" for _ in hdr) + "|\n" + "\n".join("| " + " | ".join(r) + " |" for r in rows)
                blocks.append({"t": "static", "md": md_t, "html": render_md(md_t, src, out_page)})
                continue
            label_col = bool(rows) and len(hdr) >= 2 and all(r[0].strip() and not PH_RE.fullmatch(r[0].strip()) for r in rows)
            out_rows = []
            for r in rows or [[""] * len(hdr)]:
                cells = []
                for ci, c in enumerate(r):
                    c = c.strip()
                    if ci == 0 and label_col:
                        cells.append({"label": True, "md": c, "html": render_inline(c, src, out_page)})
                    elif not c:
                        cells.append({"v": "", "ph": ""})
                    elif PH_RE.fullmatch(c):
                        cells.append({"v": "", "ph": c.strip("<>")})
                    elif PH_RE.search(c):
                        cells.append({"v": "", "ph": c})
                    else:
                        cells.append({"v": c, "ph": ""})
                out_rows.append(cells)
            blocks.append({"t": "table", "header": hdr, "rows": out_rows, "grow": not label_col})
    if dw:
        blocks.append({"t": "h", "level": 2, "text": "Done when"})
        for b in fm.iter_blocks(dw):
            if b["type"] == "list":
                blocks.append({"t": "checks", "items": [{"md": it["text"], "html": render_inline(it["text"], src, out_page)} for it in b["items"]]})
    return {"slug": p.stem, "title": title, "fm": fields, "blocks": blocks,
            "source": f"shared/{p.stem}.html"}


# ================================================================ page bodies
def crumbs(out: str, items: list[tuple[str, str | None]]) -> str:
    parts = []
    for label, href in items:
        parts.append(f'<a href="{rel(out, href)}">{esc(label)}</a>' if href else f"<span>{esc(label)}</span>")
    return '<nav class="crumbs" aria-label="Breadcrumb">' + " <span aria-hidden=\"true\">/</span> ".join(parts) + "</nav>"


def toc_html(toc: list) -> tuple[str, str]:
    if len(toc) < 2:
        return "", ""
    items = "".join(f'<li class="l{lvl}"><a href="#{esc(i)}">{esc(t)}</a></li>' for lvl, i, t in toc)
    side = f'<aside class="toc" aria-label="On this page"><h2>On this page</h2><ol>{items}</ol></aside>'
    mob = f'<details class="toc-mobile"><summary>On this page</summary><ol>{items}</ol></details>'
    return side, mob


def role_sidebar(out: str, role: dict, roles: dict) -> str:
    opts = "".join(f'<option value="roles/{s}/index.html"{" selected" if s == role["slug"] else ""}>{esc(r["short"])}</option>' for s, r in roles.items())
    def link(d, label=None):
        cur = ' aria-current="page"' if d.out == out else ""
        return f'<li><a href="{rel(out, d.out)}"{cur}>{esc(label or d.title)}</a></li>'
    html = (f'<aside class="side" aria-label="Role navigation"><label class="sr-only" for="role-switch">Switch role</label>'
            f'<select class="input role-switch" id="role-switch">{opts}</select><h2>Role</h2><ul>')
    html += link(role["readme"], "Handbook")
    if role["cheatsheet"]:
        html += link(role["cheatsheet"], "Cheat sheet")
    html += f'<li><a href="{rel(out, "tools/plan.html")}#{role["slug"]}">30/60/90 plan builder</a></li></ul>'
    for kind, label in (("templates", "Templates"), ("runbooks", "Runbooks")):
        if role[kind]:
            html += f"<h2>{label}</h2><ul>" + "".join(link(d, short_title(d)) for d in role[kind]) + "</ul>"
    html += "</aside>"
    return html


def short_title(d: Doc) -> str:
    t = re.sub(r"^(Runbook|Template)\s*[:\-]\s*", "", d.title, flags=re.I)
    t = re.sub(r"\s*\((template)\)\s*$", "", t, flags=re.I)
    return t


def shared_sidebar(out: str, docs: list[Doc]) -> str:
    shared = [d for d in docs if d.src_key.startswith("shared/")]
    html = '<aside class="side" aria-label="Shared navigation"><h2>Shared</h2><ul>'
    for d in shared:
        cur = ' aria-current="page"' if d.out == out else ""
        label = "Overview" if d.src.name == "README.md" else d.title
        html += f'<li><a href="{rel(out, d.out)}"{cur}>{esc(label)}</a></li>'
    html += f'</ul><h2>Tools</h2><ul><li><a href="{rel(out, "tools/template-filler.html")}">Fill a template</a></li>'
    html += f'<li><a href="{rel(out, "tools/raci.html")}">RACI builder</a></li><li><a href="{rel(out, "map.html")}">Zone map</a></li></ul></aside>'
    return html


def meta_chips(meta: dict) -> str:
    keys = [("version", "Version"), ("owner", "Owner"), ("review_date", "Review"), ("last_reviewed", "Reviewed"),
            ("next_review", "Next review"), ("classification", "Class")]
    chips = [f'<span class="chip">{label} <b>{esc(meta[k])}</b></span>' for k, label in keys if meta.get(k)]
    return f'<div class="meta">{"".join(chips)}</div>' if chips else ""


def docx_name(d: Doc) -> str | None:
    if d.src_key.startswith("shared/") and d.kind == "Shared template":
        return f"docx/shared/{d.src.stem}.docx"
    if d.role and d.kind == "Template":
        return f"docx/{d.role}/{d.src.stem}.docx"
    return None


def render_doc(d: Doc, docs: list[Doc], roles: dict, downloads: set[str]) -> tuple[str, list[dict]]:
    body_md = re.sub(r"^#\s+.+\n", "", d.body, count=1)
    html_body = render_md(body_md, d.src_key, d.out)
    toc = toc_from_html(html_body)
    side_toc, mob_toc = toc_html(toc)
    actions = []
    if d.role:
        role = roles[d.role]
        sidebar = role_sidebar(d.out, role, roles)
        cr = [("Home", "index.html"), ("Roles", "roles/index.html"), (role["short"], role["readme"].out)]
        if d.kind in ("Template", "Runbook"):
            cr.append((d.kind + "s", f"roles/{d.role}/{d.kind.lower()}s/index.html"))
        if d.kind != "Handbook":
            cr.append((short_title(d), None))
    else:
        sidebar = shared_sidebar(d.out, docs) if d.src_key.startswith("shared/") else ""
        cr = [("Home", "index.html")]
        if d.src_key.startswith("shared/"):
            cr.append(("Shared", "shared/index.html"))
        cr.append((d.title, None))
    if d.kind == "Handbook":
        actions.append(f'<a class="btn small" href="{rel(d.out, "tools/plan.html")}#{d.role}">{ICONS["flag"]} Build my 30/60/90 plan</a>')
        if roles[d.role]["cheatsheet"]:
            actions.append(f'<a class="btn small" href="{rel(d.out, roles[d.role]["cheatsheet"].out)}">Cheat sheet</a>')
    if d.kind == "Cheat sheet":
        for name, label in ((f"pdf/{d.role}.pdf", "PDF (A4)"), (f"pdf/{d.role}-letter.pdf", "PDF (US Letter)")):
            if name in downloads:
                actions.append(f'<a class="btn small" href="{rel(d.out, "downloads/" + name)}" download>{ICONS["down"]} {label}</a>')
    dn = docx_name(d)
    if dn and dn in downloads:
        actions.append(f'<a class="btn small" href="{rel(d.out, "downloads/" + dn)}" download>{ICONS["down"]} Word (.docx)</a>')
    if d.kind == "Shared template":
        actions.append(f'<a class="btn small primary" href="{rel(d.out, "tools/template-filler.html")}#{d.src.stem}">{ICONS["form"]} Fill this template</a>')
    if d.kind == "Zone map":
        actions.append(f'<a class="btn small primary" href="{rel(d.out, "map.html")}">Open the interactive map</a>')
    actions.append(f'<button class="btn small" type="button" onclick="window.print()">{ICONS["print"]} Print</button>')
    head = (crumbs(d.out, cr) + f'<div class="page-kind">{esc(d.kind)}</div><h1>{esc(d.title)}</h1>' + meta_chips(d.fm) +
            f'<div class="page-actions no-print">{"".join(actions)}</div>')
    grid_cls = "doc-grid" + ("" if side_toc else " no-toc")
    if not sidebar:
        grid_cls += " solo"
    body = (f'<div class="{grid_cls}"{" style=\"grid-template-columns:minmax(0,1fr) 220px\"" if not sidebar and side_toc else ""}>{sidebar}'
            f'<article>{head}{mob_toc}{html_body}</article>{side_toc}</div>')
    desc = d.purpose[:200] if d.purpose else d.title
    page_html = page(d.out, d.title, body, desc=strip_tags(render_inline(desc)),
                     active="shared/index.html" if d.src_key.startswith("shared/") else ("roles/index.html" if d.role else ""))
    # search records: one per h2 section
    group = roles[d.role]["short"] if d.role else ("Shared" if d.src_key.startswith("shared/") else "Manual")
    recs = []
    parts = re.split(r'(<h2 id="[^"]+">.*?</h2>)', html_body, flags=re.S)
    intro = strip_tags(parts[0])
    recs.append({"u": d.out, "t": d.title, "s": "", "r": f"{group} / {d.kind}", "x": intro[:1500]})
    for k in range(1, len(parts), 2):
        m = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', parts[k], re.S)
        sec_title = strip_tags(re.sub(r'<a class="header-anchor".*?</a>', "", m.group(2)))
        text = strip_tags(parts[k + 1] if k + 1 < len(parts) else "")
        recs.append({"u": f"{d.out}#{m.group(1)}", "t": d.title, "s": sec_title, "r": f"{group} / {d.kind}", "x": text[:3500]})
    return page_html, recs


def folder_index(out: str, role: dict, kind: str, roles: dict) -> str:
    label = "Templates" if kind == "templates" else "Runbooks"
    cards = ""
    for d in role[kind]:
        cards += (f'<a class="card" href="{rel(out, d.out)}"><div class="mono-id">{esc(d.kind)}</div><h3>{esc(short_title(d))}</h3>'
                  f'<p>{esc(strip_tags(render_inline(d.purpose)))}</p></a>')
    body = (f'<div class="doc-grid no-toc">{role_sidebar(out, role, roles)}<article>'
            + crumbs(out, [("Home", "index.html"), ("Roles", "roles/index.html"), (role["short"], role["readme"].out), (label, None)])
            + f'<div class="page-kind">{label}</div><h1>{esc(role["short"])}: {label.lower()}</h1><div class="cards" style="margin-top:20px">{cards}</div></article></div>')
    return page(out, f'{role["short"]} {label.lower()}', body, active="roles/index.html")


def role_cards(out: str, roles: dict, zm: dict) -> str:
    cards = ""
    for s, r in roles.items():
        codes = zm["codes"].get(s, {})
        owns = [z for z, c in codes.items() if c == "O"]
        active_z = [z for z, c in codes.items() if c in ("O", "C")]
        purpose = fm.purpose_line(r["readme"].body)
        text = " ".join([r["title"], purpose, " ".join(active_z)]).lower()
        owns_html = "".join(f'<span class="own">Owns {esc(z)}</span>' for z in owns) or '<span class="own" style="color:var(--muted);border-color:var(--line-2)">Contributor role</span>'
        cards += (f'<a class="card" href="{rel(out, r["readme"].out)}" data-text="{esc(text)}" data-zones="{esc("|".join(active_z))}">'
                  f'<div class="owns">{owns_html}</div><h3>{esc(r["title"])}</h3><p>{esc(strip_tags(render_inline(purpose)))[:220]}</p>'
                  f'<div class="counts"><span>{len(r["templates"])} templates</span><span>{len(r["runbooks"])} runbooks</span>'
                  f'<span>{"cheat sheet" if r["cheatsheet"] else ""}</span></div></a>')
    chips = "".join(f'<button type="button" class="fchip" data-zone="{esc(z["name"])}" aria-pressed="false">{esc(z["name"])}</button>' for z in zm["zones"])
    return (f'<div data-role-picker><div class="picker-bar"><label class="sr-only" for="role-q">Filter roles</label>'
            f'<input class="input" id="role-q" type="search" placeholder="Filter roles: kubernetes, audit, KQL..." style="min-width:260px;flex:1;max-width:380px">'
            f'<div class="fchips" role="group" aria-label="Filter by zone (owns or contributes)">{chips}</div>'
            f'<span id="role-count" class="chip" aria-live="polite"></span></div><div class="cards">{cards}</div></div>')


def zonemap_block(start: str = "") -> str:
    return (f'<div class="zmap" data-zonemap{f" data-start=\"{esc(start)}\"" if start else ""}>'
            '<div><div class="zgrid-wrap"><table class="zgrid" aria-label="Zone ownership: roles by zones. Select a cell for details."></table></div>'
            '<div class="zlegend" id="zlegend"></div></div>'
            '<aside class="zpanel" aria-live="polite"></aside></div>')


def legend_html(zm: dict) -> str:
    out = []
    for l in zm["legend"]:
        code = l["code"]
        badge = f'<span class="zb {esc(code)}">{esc(code)}</span>' if code else '<span class="zb none"></span>'
        out.append(f"<span>{badge} {esc(l['meaning'].split(':')[0])}</span>")
    return '<div class="zlegend">' + "".join(out) + '<span>Use arrow keys to move between cells.</span></div>'


TOOLS = [
    ("risk", "Risk score calculator", "gauge", "Likelihood x impact on the 1 to 25 scale, with band, deadline, approver and appetite check."),
    ("vuln-sla", "Vulnerability SLA calculator", "clock", "KEV, EPSS, CVSS 4.0 and exposure in; tier, mitigate-by and remediate-by dates out."),
    ("raci", "RACI builder", "grid", "Build a matrix, check one A per row, export CSV or Markdown."),
    ("plan", "30/60/90 plan generator", "flag", "Pull the first-90-days plan from any role handbook, date it, track it, export it."),
    ("template-filler", "Fill a template", "form", "Turn any shared template into a form and export a filled Markdown file."),
]


def landing(roles: dict, docs: list[Doc], zm: dict) -> str:
    out = "index.html"
    n_t = sum(len(r["templates"]) for r in roles.values()) + len([d for d in docs if d.kind == "Shared template"])
    n_rb = sum(len(r["runbooks"]) for r in roles.values())
    n_code = sum(d.body.count("```") // 2 for d in docs)
    zones_line = " &middot; ".join(esc(z["name"]) for z in zm["zones"][:4])
    first_owner = next(((s, z) for s in roles for z, c in zm["codes"].get(s, {}).items() if c == "O"), None)
    start = f"{first_owner[0]}:{first_owner[1]}" if first_owner else ""
    tool_cards = "".join(f'<a class="tool-card" href="tools/{slug}.html"><div class="ic">{ICONS[ic]}</div><h3>{esc(t)}</h3><p>{esc(d)}</p></a>' for slug, t, ic, d in TOOLS)
    body = f"""
<section class="hero">
  <div class="hero-in">
    <div>
      <p class="eyebrow">{zones_line} &middot; +{len(zm['zones']) - 4} zones</p>
      <h1>Know the job.<br>Run the play.<br><em>Prove it worked.</em></h1>
      <p class="lede">An open field manual for {len(roles)} cloud and security roles. Each role gets a handbook, a one-page cheat sheet, fill-in templates and step-by-step runbooks, all mapped to the same {len(zm['zones'])} security zones. Written to be usable at 2 a.m. during an incident, and good enough that a senior engineer keeps it open.</p>
      <div class="term" aria-label="Example"><span class="p">$</span> fm open soc-analyst/runbooks/mfa-fatigue &nbsp;<span class="ok">&#10003; steps, KQL, evidence list</span></div>
      <div class="hero-ctas">
        <a class="btn primary" href="#roles">Pick your role</a>
        <a class="btn" href="#zones">Explore the zone map</a>
        <button class="btn" type="button" data-open-search>{ICONS['search']} Search everything</button>
      </div>
      <div class="stats" role="list">
        <div class="stat" role="listitem"><b>{len(roles)}</b><span>Roles</span></div>
        <div class="stat" role="listitem"><b>{n_t}</b><span>Templates</span></div>
        <div class="stat" role="listitem"><b>{n_rb}</b><span>Runbooks</span></div>
        <div class="stat" role="listitem"><b>{n_code}</b><span>Code blocks</span></div>
      </div>
    </div>
    <div class="hero-art">{hero_svg()}</div>
  </div>
</section>

<section class="section" aria-labelledby="inside-h">
  <div class="wrap">
    <div class="section-head"><div><div class="kicker">What is inside</div><h2 id="inside-h">Four kinds of page, one voice</h2>
    <p>Every page starts with what it is for and when to use it. Commands are real and current, destructive steps carry a warning and a dry run, and every template ends with a "done when" checklist.</p></div></div>
    <div class="pillars">
      <div class="pillar"><div class="n">{len(roles)}</div><h3>Handbooks</h3><p>What the role owns, zone by zone, its cadence, first 90 days, metrics with formulas, RACI and failure modes.</p></div>
      <div class="pillar"><div class="n">{sum(1 for r in roles.values() if r['cheatsheet'])}</div><h3>Cheat sheets</h3><p>The queries, commands and decisions used most, copy-paste ready, each with a one-line why. Also as one-page PDFs.</p></div>
      <div class="pillar"><div class="n">{n_t}</div><h3>Templates</h3><p>Front-matter, guidance, a worked example and a done-when list. Download as Word or fill in the browser.</p></div>
      <div class="pillar"><div class="n">{n_rb}</div><h3>Runbooks</h3><p>Trigger, preconditions, exact steps, verification, rollback and the evidence to keep.</p></div>
    </div>
  </div>
</section>

<section class="section" id="zones" aria-labelledby="zones-h">
  <div class="wrap">
    <div class="section-head"><div><div class="kicker">Zone map</div><h2 id="zones-h">Who owns what, in {len(zm['zones'])} zones</h2>
    <p>{len(roles)} roles across {len(zm['zones'])} zones. Select any cell to see what that role does in that zone, straight from its handbook. Select a zone heading to see who owns it.</p></div>
    <a class="btn small" href="map.html">Full-screen map</a></div>
    {zonemap_block(start)}
    {legend_html(zm)}
  </div>
</section>

<section class="section" id="roles" aria-labelledby="roles-h">
  <div class="wrap">
    <div class="section-head"><div><div class="kicker">Role picker</div><h2 id="roles-h">Start from your job</h2>
    <p>Filter by name or keyword, or by a zone the role owns or builds controls in.</p></div></div>
    {role_cards(out, roles, zm)}
  </div>
</section>

<section class="section" aria-labelledby="tools-h">
  <div class="wrap">
    <div class="section-head"><div><div class="kicker">Built-in tools</div><h2 id="tools-h">Calculators and builders that read the manual</h2>
    <p>Each tool runs in your browser with no account and no server. Scales, tiers and plans are read from the same Markdown you can review on this site.</p></div>
    <a class="btn small" href="tools/index.html">All tools</a></div>
    <div class="tool-cards">{tool_cards}</div>
  </div>
</section>

<section class="section" aria-labelledby="dl-h" style="border-bottom:0">
  <div class="wrap">
    <div class="section-head"><div><div class="kicker">Take it with you</div><h2 id="dl-h">Spreadsheets, Word templates and printable cheat sheets</h2>
    <p>Risk register, POA&amp;M, access review, vulnerability SLA tracker, RACI, detection coverage and control crosswalk workbooks with live formulas. Word versions of the shared, GRC and incident response templates. One-page PDF cheat sheets for every role.</p></div>
    <a class="btn primary" href="downloads.html">{ICONS['down']} Downloads</a></div>
  </div>
</section>
"""
    return page(out, SITE_NAME, body, scripts=["assets/data/zonemap.js"],
                desc=f"Open field manual for {len(roles)} cloud and security roles: handbooks, cheat sheets, templates and runbooks mapped to {len(zm['zones'])} security zones.")


def map_page(zm: dict, roles: dict) -> str:
    out = "map.html"
    first_owner = next(((s, z) for s in roles for z, c in zm["codes"].get(s, {}).items() if c == "O"), None)
    start = f"{first_owner[0]}:{first_owner[1]}" if first_owner else ""
    zl = "".join(f'<tr><th scope="row">{esc(z["name"])}</th><td>{z["scope"]}</td></tr>' for z in zm["zones"])
    body = (f'<div class="wrap" style="padding-top:26px;padding-bottom:60px">' + crumbs(out, [("Home", "index.html"), ("Zone map", None)]) +
            f'<div class="page-kind">Interactive</div><h1 style="font-family:var(--serif);font-weight:600;font-size:clamp(1.9rem,3.4vw,2.6rem);margin:0 0 10px">Zone ownership map</h1>'
            f'<p class="lede">{esc(strip_tags(render_inline(zm.get("purpose", ""))))} Select a cell to see what the role does in that zone, or a zone heading to list owners and contributors.</p>'
            f'<div style="margin:22px 0">{zonemap_block(start)}{legend_html(zm)}</div>'
            f'<h2 style="font-family:var(--serif);font-weight:600">The zones</h2><div class="table-wrap"><table><thead><tr><th>Zone</th><th>Scope</th></tr></thead><tbody>{zl}</tbody></table></div>'
            f'<p><a href="shared/zones.html">Read the zone map source page</a> for the rules on using it.</p></div>')
    return page(out, "Zone map", body, active="map.html", scripts=["assets/data/zonemap.js"],
                desc="Interactive map of 8 security zones by 14 roles: who owns, contributes or is consulted.")


def roles_page(roles: dict, zm: dict) -> str:
    out = "roles/index.html"
    body = (f'<div class="wrap" style="padding-top:26px;padding-bottom:60px">' + crumbs(out, [("Home", "index.html"), ("Roles", None)]) +
            f'<div class="page-kind">Role picker</div><h1 style="font-family:var(--serif);font-weight:600;font-size:clamp(1.9rem,3.4vw,2.6rem);margin:0 0 10px">{len(roles)} roles</h1>'
            f'<p class="lede">Pick a role for its handbook, cheat sheet, templates and runbooks.</p><div style="margin-top:22px">{role_cards(out, roles, zm)}</div></div>')
    return page(out, "Roles", body, active="roles/index.html")


def tool_shell(slug: str, title: str, intro: str, inner: str, data_js: str) -> str:
    out = f"tools/{slug}.html"
    others = "".join(f'<li><a href="{s}.html"{" aria-current=\"page\"" if s == slug else ""}>{esc(t)}</a></li>' for s, t, _, _ in TOOLS)
    body = (f'<div class="doc-grid no-toc"><aside class="side" aria-label="Tools"><h2>Tools</h2><ul>{others}</ul></aside><article>'
            + crumbs(out, [("Home", "index.html"), ("Tools", "tools/index.html"), (title, None)]) +
            f'<div class="page-kind">Tool</div><h1>{esc(title)}</h1><p class="lede">{intro}</p>{inner}</article></div>')
    return page(out, title, body, active="tools/index.html", scripts=[f"assets/data/tool-{slug}.js", "assets/tools.js"])


def build_tools(roles: dict, shared_docs: list) -> dict[str, str]:
    pages = {}
    pages["risk"] = tool_shell("risk", "Risk score calculator",
        "Score a risk the way the GRC risk register does: pick the highest likelihood and impact anchors that apply. The tool gives the band, treatment deadline, who may accept it and whether it sits above appetite.",
        '<div class="tool-layout" id="tool-risk" style="margin-top:22px"><div class="panel" id="risk-inputs"></div><div id="risk-output" class="sticky-preview"></div></div>', "risk")
    pages["vuln-sla"] = tool_shell("vuln-sla", "Vulnerability SLA calculator",
        "Set the tier for a finding from CISA KEV status, EPSS, CVSS 4.0 and exposure, then get the mitigate-by and remediate-by dates. First matching tier wins, exactly as in the standard.",
        '<div class="tool-layout" id="tool-vuln" style="margin-top:22px"><div class="panel" id="vuln-inputs"></div><div id="vuln-output" class="sticky-preview"></div></div>', "vuln-sla")
    pages["raci"] = tool_shell("raci", "RACI builder",
        "Name the process, add roles and activities, set R, A, C or I per cell. The checker flags rows without exactly one A or without an R, overloaded roles and roles that only watch. Your matrix is saved in this browser.",
        '<div id="tool-raci" style="margin-top:22px"><div class="panel" style="margin-bottom:16px"><div class="field"><label for="raci-process">Process name</label>'
        '<input class="input" id="raci-process" placeholder="for example: quarterly user access review" style="width:100%;max-width:520px"></div>'
        '<div class="row-actions" style="margin-top:0"><label class="sr-only" for="raci-add-role">Add a role</label><select class="input" id="raci-add-role"></select>'
        '<button class="btn small" type="button" id="raci-add-row">Add activity</button><button class="btn small" type="button" id="raci-example">Load worked example</button>'
        '<button class="btn small" type="button" id="raci-clear">Clear</button></div></div>'
        '<div class="raci-wrap"><table class="raci" id="raci-table"></table></div><div id="raci-checks" class="panel" style="margin-top:16px"></div>'
        '<div class="row-actions"><button class="btn small primary" type="button" id="raci-csv">Download CSV</button><button class="btn small" type="button" id="raci-md">Download Markdown</button>'
        '<button class="btn small" type="button" id="raci-copy">Copy Markdown</button></div><h2>Markdown preview</h2><pre class="out-md" id="raci-out"></pre></div>', "raci")
    pages["plan"] = tool_shell("plan", "30/60/90 plan generator",
        "Choose a role and a start date. The plan comes straight from the role handbook's first 30/60/90 days section. Tick items, add your own, then export or print.",
        '<div id="tool-plan" data-hash-route style="margin-top:22px"><div class="panel no-print" style="margin-bottom:16px;display:flex;flex-wrap:wrap;gap:16px;align-items:end">'
        '<div class="field" style="margin:0"><label for="plan-role">Role</label><select class="input" id="plan-role"></select></div>'
        '<div class="field" style="margin:0"><label for="plan-start">Start date</label><input class="input" type="date" id="plan-start"></div>'
        '<div class="row-actions" style="margin:0"><button class="btn small primary" type="button" id="plan-md">Download Markdown</button><button class="btn small" type="button" id="plan-copy">Copy</button>'
        '<button class="btn small" type="button" id="plan-print">Print</button></div></div><div class="phases" id="plan-phases"></div>'
        '<h2 class="no-print">Markdown preview</h2><pre class="out-md no-print" id="plan-out"></pre></div>', "plan")
    pages["template-filler"] = tool_shell("template-filler", "Fill a template",
        "Pick a shared template. Every field, table and checklist becomes a form; gray italic text is guidance. The preview shows the Markdown you will export, with front-matter.",
        '<div id="tool-fill" data-hash-route style="margin-top:22px"><div class="panel" style="margin-bottom:16px;display:flex;flex-wrap:wrap;gap:16px;align-items:end">'
        '<div class="field" style="margin:0"><label for="fill-tpl">Template</label><select class="input" id="fill-tpl"></select></div>'
        '<label style="display:flex;gap:8px;align-items:center;font-size:.9rem"><input type="checkbox" id="fill-guidance"> Keep guidance in export</label>'
        '<div class="row-actions" style="margin:0"><button class="btn small primary" type="button" id="fill-md">Download .md</button><button class="btn small" type="button" id="fill-copy">Copy</button>'
        '<button class="btn small" type="button" id="fill-reset">Reset</button></div></div>'
        '<div class="tool-grid-2"><div class="panel" id="fill-form"></div><div class="sticky-preview"><h2 style="margin-top:0;border:0;padding:0;font-size:1.1rem">Markdown output</h2><pre class="out-md" id="fill-out" style="max-height:calc(100vh - 160px)"></pre></div></div></div>', "template-filler")
    cards = "".join(f'<a class="tool-card" href="{s}.html"><div class="ic">{ICONS[ic]}</div><h3>{esc(t)}</h3><p>{esc(d)}</p></a>' for s, t, ic, d in TOOLS)
    idx = (f'<div class="wrap" style="padding-top:26px;padding-bottom:60px">' + crumbs("tools/index.html", [("Home", "index.html"), ("Tools", None)]) +
           '<div class="page-kind">Built-in tools</div><h1 style="font-family:var(--serif);font-weight:600;font-size:clamp(1.9rem,3.4vw,2.6rem);margin:0 0 10px">Tools</h1>'
           f'<p class="lede">Pure client-side, nothing leaves your browser. Every scale and list is generated from the Markdown sources at build time.</p><div class="tool-cards" style="margin-top:22px">{cards}</div></div>')
    pages["index"] = page("tools/index.html", "Tools", idx, active="tools/index.html")
    return pages


def downloads_page(files: list[str]) -> str:
    out = "downloads.html"
    groups = [("xlsx/", "Spreadsheets", "Live formulas, dropdowns, conditional formatting and a README sheet in each workbook."),
              ("docx/", "Word templates", "Heading styles, tables, gray italic guidance and a cover block with version, owner and review date."),
              ("pdf/", "Cheat sheet PDFs", "One page per role where it fits (two at most), A4 and US Letter.")]
    html = ""
    for prefix, title, desc in groups:
        fs = [f for f in files if f.startswith(prefix)]
        if not fs:
            html += f'<h2>{title}</h2><p class="notice">Not built yet. Run <code>python tools/build_all.py</code>.</p>'
            continue
        items = ""
        for f in fs:
            ext = f.rsplit(".", 1)[-1]
            name = f.split("/")[-1].rsplit(".", 1)[0]
            folder = "/".join(f.split("/")[1:-1])
            size = (SITE / "downloads" / f).stat().st_size
            items += (f'<a href="downloads/{f}" download><span class="ext {ext}">{ext}</span><span>{esc(name.replace("-", " "))}'
                      f'<small>{esc(folder + " / " if folder else "")}{size // 1024} KB</small></span></a>')
        html += f'<h2>{title}</h2><p class="lede">{desc}</p><div class="dl-list">{items}</div>'
    body = (f'<div class="wrap" style="padding-top:26px;padding-bottom:60px"><article>' + crumbs(out, [("Home", "index.html"), ("Downloads", None)]) +
            f'<div class="page-kind">Downloads</div><h1>Downloads</h1><p class="lede">Every file is generated from the same Markdown as this site, so a fix in a page shows up in its download on the next build.</p>{html}</article></div>')
    return page(out, "Downloads", body, active="downloads.html")


def not_found() -> str:
    body = ('<div class="wrap" style="padding:80px 22px"><div class="page-kind">404</div><h1 style="font-family:var(--serif)">Page not found</h1>'
            '<p class="lede">Try search, or go back to the start.</p><p><button class="btn" type="button" data-open-search>Search</button> <a class="btn primary" href="index.html">Home</a></p></div>')
    # 404 is served from any depth on GitHub Pages, so use absolute base for this one page.
    return page("404.html", "Not found", body).replace('data-root="./"', 'data-root="/field-manual/"').replace(
        'href="./assets/', 'href="/field-manual/assets/').replace('src="./assets/', 'src="/field-manual/assets/')


# ================================================================ main
def js_data(name: str, var: str, data) -> None:
    p = SITE / "assets" / "data" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"window.{var}=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")


def main() -> int:
    global MD
    MD = make_md()
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)
    docs, roles = inventory()
    for d in docs:
        SRC_TO_OUT[d.src_key] = d.out
    for s in roles:
        for kind in ("templates", "runbooks"):
            SRC_TO_OUT[f"roles/{s}/{kind}/index"] = f"roles/{s}/{kind}/index.html"

    # assets
    (SITE / "assets").mkdir(parents=True, exist_ok=True)
    for f in ASSETS_SRC.iterdir():
        shutil.copy2(f, SITE / "assets" / f.name)
    (SITE / "assets" / "favicon.svg").write_text(LOGO.replace('aria-hidden="true"', 'xmlns="http://www.w3.org/2000/svg"'), encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")

    # downloads (copied from dist/ if present)
    downloads = []
    if fm.DIST_DIR.exists():
        for f in sorted(fm.DIST_DIR.rglob("*")):
            if f.is_file() and f.suffix in (".xlsx", ".docx", ".pdf"):
                relp = f.relative_to(fm.DIST_DIR).as_posix()
                dest = SITE / "downloads" / relp
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dest)
                downloads.append(relp)
    dl_set = set(downloads)

    zm = zonemap_data(roles)
    js_data("zonemap.js", "FM_ZONEMAP", zm)

    search = []
    for d in docs:
        html_page, recs = render_doc(d, docs, roles, dl_set)
        write(d.out, html_page)
        search.extend(recs)
    for s, r in roles.items():
        for kind in ("templates", "runbooks"):
            if r[kind]:
                write(f"roles/{s}/{kind}/index.html", folder_index(f"roles/{s}/{kind}/index.html", r, kind, roles))

    write("index.html", landing(roles, docs, zm))
    write("map.html", map_page(zm, roles))
    write("roles/index.html", roles_page(roles, zm))

    shared_docs = [d for d in docs if d.kind == "Shared template"]
    js_data("tool-risk.js", "FM_TOOLDATA", {"risk": risk_data()})
    js_data("tool-vuln-sla.js", "FM_TOOLDATA", {"vuln": vuln_data()})
    js_data("tool-raci.js", "FM_TOOLDATA", {"raci": raci_data(roles)})
    js_data("tool-plan.js", "FM_TOOLDATA", {"plans": plans_data(roles)})
    js_data("tool-template-filler.js", "FM_TOOLDATA", {"templates": [template_schema(d.src) for d in shared_docs]})
    for slug, html_page in build_tools(roles, shared_docs).items():
        write(f"tools/{slug}.html" if slug != "index" else "tools/index.html", html_page)
    for slug, t, _, d in TOOLS:
        search.append({"u": f"tools/{slug}.html", "t": t, "s": "", "r": "Tool", "x": d})
    search.append({"u": "map.html", "t": "Zone ownership map", "s": "", "r": "Interactive", "x": "Who owns, contributes or is consulted per zone and role."})

    write("downloads.html", downloads_page(downloads))
    write("404.html", not_found())
    js_data("search-index.js", "FM_SEARCH", search)

    n_pages = len(list(SITE.rglob("*.html")))
    print(f"site: {n_pages} HTML pages, {len(search)} search records, {len(downloads)} downloads copied")
    if zm["missing_in_map"] or zm["extra_in_map"]:
        print(f"  NOTE zones.md: roles missing from matrix {zm['missing_in_map']}, matrix rows with no role folder {zm['extra_in_map']}")
    if BROKEN:
        print(f"  WARN {len(BROKEN)} source links did not resolve:")
        for b in sorted(set(BROKEN)):
            print("    " + b)
    return 0


if __name__ == "__main__":
    sys.exit(main())
