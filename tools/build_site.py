"""Render the Field Manual Markdown sources into a static site under site/.

Usage: python tools/build_site.py
Relative URLs everywhere, so the output works under /field-manual/ on GitHub Pages,
under any other base path, and from file:// with no server.
"""
from __future__ import annotations

import html as htmllib
import json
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
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m20 20-4.8-4.8"/></svg>',
    "sun": '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    "moon": '<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
}

# Thumb-index tab colours, one per zone, in zones.md order. Used for zone identity only.
ZONE_COLOURS = ["#5b2c8f", "#0066b3", "#f2c200", "#2d7d32", "#d22630", "#161616", "#ec6a12", "#00a0c6"]

LOGO = ('<svg viewBox="0 0 40 40" aria-hidden="true"><rect x="1.5" y="1.5" width="30" height="37" fill="#fff" stroke="#111" stroke-width="3"/>'
        + "".join(f'<rect x="31.5" y="{3 + i * 4.4:.1f}" width="7" height="4.4" fill="{c}"/>' for i, c in enumerate(ZONE_COLOURS))
        + '<path d="M7 11h18M7 17h18M7 23h12" stroke="#111" stroke-width="2.4"/></svg>')

THEME_INIT = ("<script>(function(){try{var t=localStorage.getItem('fm-theme');if(!t)t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';"
              "document.documentElement.setAttribute('data-theme',t)}catch(e){}})()</script>")

NAV = [("roles/index.html", "Chapters"), ("map.html", "Zone index"), ("tools/index.html", "Forms"),
       ("shared/index.html", "Shared"), ("downloads.html", "Supplements")]

FONT_PRELOAD: list[str] = []  # preload with crossorigin fails on file://, so fonts load from the stylesheet only

ZONES_CACHE: list[str] = []
TAB_LABEL = {"Detection & Response": "Det & Resp"}  # thumb tabs are narrow; full name stays in title and aria-label


def zone_names() -> list[str]:
    if not ZONES_CACHE:
        ZONES_CACHE.extend(fm.parse_zones()["zones"])
    return ZONES_CACHE


def zslug(name: str) -> str:
    return fm.ZONE_SLUG.get(name, slugify(name))


def thumbs_html(r: str, owned: list[str] | None, local: bool, contrib: list[str] | None = None) -> str:
    """Thumb-index tabs down the right edge. owned=None marks every tab filled (cover, index pages)."""
    tabs = ""
    for z in zone_names():
        s = zslug(z)
        on = owned is None or z in owned
        state = "filled" if on else ("contrib" if contrib and z in contrib else "")
        href = f"#zone-{s}" if local else f"{r}map.html#zone-{s}"
        note = "" if owned is None else (": owned by this role" if on else (": this role contributes" if state == "contrib" else ""))
        short = TAB_LABEL.get(z, z)
        tabs += f'<a class="tab z-{s} {state}" href="{href}" title="{esc(z)}" aria-label="Zone {esc(z)}{note}"><span aria-hidden="true">{esc(short)}</span></a>'
    return f'<nav class="thumbs" aria-label="Zone tabs">{tabs}</nav>'


def page(out: str, title: str, body: str, *, desc: str = "", active: str = "", scripts: list[str] | None = None,
         head_extra: str = "", docno: str = "SFM", ctx: str = "", rev: str = f"Rev {VERSION}", owned: list[str] | None = None,
         contrib: list[str] | None = None, endmark: str = "", local_tabs: bool = False) -> str:
    r = root_prefix(out)
    nav = "".join(
        f'<a href="{r}{href}"{" aria-current=\"page\"" if active == href else ""}>{label}</a>' for href, label in NAV)
    data_html = "".join(f'<script src="{r}{s}"></script>' for s in (scripts or []) if "/data/" in s)
    scripts_html = "".join(f'<script src="{r}{s}"></script>' for s in (scripts or []) if "/data/" not in s)
    full_title = f"{title} | {SITE_NAME}" if title != SITE_NAME else SITE_NAME
    preload = "".join(f'<link rel="preload" href="{r}assets/fonts/{f}" as="font" type="font/woff2" crossorigin>' for f in FONT_PRELOAD)
    strip = (f'<div class="docstrip"><div class="ds-in"><span class="ds-no">{esc(docno)}</span>'
             f'<span class="ds-ctx">{esc(ctx)}</span><span class="ds-rev">{esc(rev)}</span></div></div>')
    end = endmark or f"End of {docno}"
    return f"""<!DOCTYPE html>
<html lang="en" data-root="{r}" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc or 'Open field manual for 14 cloud and security roles: handbooks, cheat sheets, templates and runbooks mapped to 8 security zones.')}">
<meta name="theme-color" content="#ffffff">
<link rel="icon" href="{r}assets/favicon.svg" type="image/svg+xml">
{preload}<link rel="stylesheet" href="{r}assets/site.css">
{THEME_INIT}
{head_extra}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="top-in">
    <a class="brand" href="{r}index.html" aria-label="{SITE_NAME} home"><span class="mark">SFM</span><span class="bt">Security Field Manual</span></a>
    <nav class="nav" id="site-nav" aria-label="Primary">{nav}</nav>
    <div class="top-actions">
      <button class="btn-search" type="button" data-open-search aria-label="Search the manual">{ICONS['search']}<span class="lbl">Search</span><kbd>Ctrl K</kbd></button>
      <button class="icon-btn" id="theme-toggle" type="button" aria-label="Toggle light or dark theme">{ICONS['sun']}{ICONS['moon']}</button>
      <button class="icon-btn menu-btn" id="menu-btn" type="button" aria-label="Open menu" aria-controls="site-nav" aria-expanded="false">{ICONS['menu']}</button>
    </div>
  </div>
  {strip}
</header>
{thumbs_html(r, owned, local_tabs, contrib)}
<main id="main" tabindex="-1">
{body}
</main>
<footer class="foot">
  <div class="foot-in">
    <div class="endmark"><span>{esc(end)}</span></div>
    <div class="foot-row">
      <span class="ds-no">{esc(docno)}</span><span>{esc(ctx)}</span><span>{esc(rev)}</span>
    </div>
    <div class="foot-row small">
      <span>{SITE_NAME}, web edition. Generated from Markdown sources by <code>tools/build_site.py</code>. Works offline. The web edition is the controlled copy; printed copies are for reference.</span>
      <span><a href="{r}style.html">House style</a> <a href="{r}downloads.html">Supplements</a> <a href="{r}map.html">Zone index</a></span>
    </div>
  </div>
</footer>
<dialog class="search" id="search-dialog" aria-label="Search">
  <div class="search-head">{ICONS['search']}<label for="search-input" class="sr-only">Search</label><input id="search-input" type="search" placeholder="Search commands, controls, runbooks" autocomplete="off" spellcheck="false"><button class="btn small" type="button" id="search-close">Esc</button></div>
  <ul class="search-res" id="search-results" aria-live="polite"><li class="search-empty">Loading index...</li></ul>
  <div class="search-foot"><span><kbd>&uarr;</kbd> <kbd>&darr;</kbd> move</span><span><kbd>Enter</kbd> open</span><span><kbd>/</kbd> or <kbd>Ctrl K</kbd> search</span></div>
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


# ================================================================ manual typography
CH: dict[str, int] = {}          # role slug -> chapter number
SHARED_NO: dict[str, str] = {}   # shared doc out path -> number

RESPONSE = {
    "check": "CHECKED", "confirm": "CONFIRMED", "verify": "VERIFIED", "revoke": "REVOKED", "disable": "DISABLED",
    "enable": "ENABLED", "block": "BLOCKED", "isolate": "ISOLATED", "contain": "CONTAINED", "notify": "NOTIFIED",
    "escalate": "ESCALATED", "record": "RECORDED", "document": "RECORDED", "capture": "CAPTURED", "snapshot": "CAPTURED",
    "collect": "COLLECTED", "preserve": "PRESERVED", "export": "EXPORTED", "find": "FOUND", "identify": "IDENTIFIED",
    "pull": "PULLED", "rotate": "ROTATED", "reset": "RESET", "remove": "REMOVED", "delete": "DELETED",
    "deactivate": "DEACTIVATED", "apply": "APPLIED", "tag": "TAGGED", "scope": "SCOPED", "open": "OPEN",
    "close": "CLOSED", "review": "REVIEWED", "restore": "RESTORED", "quarantine": "QUARANTINED", "stop": "STOPPED",
    "start": "STARTED", "update": "UPDATED", "deploy": "DEPLOYED", "test": "TESTED", "validate": "VALIDATED",
    "assign": "ASSIGNED", "create": "CREATED", "set": "SET", "list": "LISTED", "map": "MAPPED", "triage": "TRIAGED",
    "assess": "ASSESSED", "determine": "DETERMINED", "lock": "LOCKED", "freeze": "FROZEN", "patch": "PATCHED",
    "upgrade": "UPGRADED", "inventory": "LISTED", "declare": "DECLARED", "page": "PAGED", "rebuild": "REBUILT",
    "re-enable": "ENABLED", "communicate": "SENT", "inform": "INFORMED", "announce": "SENT", "attach": "ATTACHED",
    "save": "SAVED", "label": "LABELLED", "suspend": "SUSPENDED", "revert": "REVERTED", "purge": "PURGED",
    "measure": "MEASURED", "compare": "COMPARED", "query": "QUERIED", "search": "SEARCHED", "hunt": "HUNTED",
    "establish": "ESTABLISHED", "plan": "PLANNED", "schedule": "SCHEDULED", "approve": "APPROVED", "fix": "FIXED",
}
RESPONSE.update({"move": "MOVED", "add": "ADDED", "write": "WRITTEN", "agree": "AGREED", "receive": "RECEIVED", "hold": "HELD",
                 "build": "BUILT", "pause": "PAUSED", "decide": "DECIDED", "run": "RUN", "hand": "HANDED OVER",
                 "read": "READ", "turn": "SET", "send": "SENT", "file": "FILED", "share": "SHARED", "draft": "DRAFTED",
                 "invalidate": "INVALIDATED", "retire": "RETIRED", "merge": "MERGED", "publish": "PUBLISHED", "promote": "PROMOTED"})
WARN = "⚠️?"
_ITEM = r"([A-Za-z0-9`][^<>.;:()?!⚠]{1,50}?)"
LEAD_RE = re.compile(r"<li>(<p>)?(<strong>)?([A-Z][a-z\-]+)(?:\s+up)?\s+(?:the\s+|a\s+|an\s+|all\s+)?" + _ITEM + r"(?:</strong>)?[.:](?:</strong>)?(?=\s|<)")
LABEL_RE = re.compile(r"<li>(<p>)?<strong>([A-Z][^<>.;:()?!]{1,40}?)[.:]?</strong>[.:]?\s+([A-Z][a-z\-]+)\b")


def _lead(m: re.Match) -> str | None:
    if m.re is LEAD_RE:
        resp = RESPONSE.get(m.group(3).lower())
        item = m.group(4).strip()
        tail = ""
    else:
        resp = RESPONSE.get(m.group(3).lower())
        item = m.group(2).strip()
        tail = m.group(3)
        if resp and m.group(2).split()[0].lower() in RESPONSE:
            return None
    if not resp or "`" in item:
        return None
    item = item[:1].upper() + item[1:]
    return (f'<li class="cl">{m.group(1) or ""}<span class="qline"><span class="ql-i">{item}</span>'
            f'<span class="ql-l" aria-hidden="true"></span><span class="ql-r">{resp}</span></span> {tail}')


def checklist_lines(html: str) -> str:
    """Top-level steps of ordered lists become QRH challenge/response lines when the step opens with a short imperative."""
    out, pos, stack = [], 0, []
    for m in re.finditer(r"<(/?)(ol|ul|li)\b[^>]*>", html):
        closing, tag = m.group(1), m.group(2)
        if tag in ("ol", "ul"):
            if closing:
                if stack:
                    stack.pop()
            else:
                stack.append(tag)
            continue
        if closing or stack != ["ol"] or m.start() < pos:
            continue
        for rx in (LEAD_RE, LABEL_RE):
            nxt = rx.match(html, m.start())
            rep = _lead(nxt) if nxt else None
            if rep:
                out.append(html[pos:m.start()])
                out.append(rep)
                pos = nxt.end()
                break
    out.append(html[pos:])
    return "".join(out)


def callouts(html: str) -> str:
    def para(m: re.Match) -> str:
        inner = m.group(1)
        plain = strip_tags(inner)
        if plain.startswith("Note:"):
            inner = re.sub(r"^\s*Note:\s*", "", inner)
            return f'<div class="callout note" role="note"><div class="cl-h">Note</div><p>{inner}</p></div>'
        if re.match(r"\s*" + WARN, inner):
            double = re.match(r"\s*" + WARN + r"\s*" + WARN, inner) or "irreversible" in plain.lower()
            kind = "warning" if double else "caution"
            inner = re.sub(r"^\s*(?:" + WARN + r"\s*)+", "", inner)
            return f'<div class="callout {kind}" role="note"><div class="cl-h">{kind.title()}</div><p>{inner}</p></div>'
        return m.group(0)
    html = re.sub(r"<p>((?:(?!</p>).)*)</p>", para, html, flags=re.S)

    def li(m: re.Match) -> str:
        attrs, rest = m.group(1) or "", m.group(2)
        stop = re.search(r"<li\b|</li>|<ul\b|<ol\b", rest)
        seg = rest[:stop.start()] if stop else rest
        if not re.search(WARN, seg):
            return m.group(0)
        double = re.search(WARN + r"\s*" + WARN, seg) or "irreversible" in seg.lower()
        kind = "warning" if double else "caution"
        cls = re.search(r'class="([^"]*)"', attrs)
        attrs = (attrs.replace(cls.group(0), f'class="{cls.group(1)} haz-li {kind}"') if cls else f' class="haz-li {kind}"' + attrs)
        return f'<li{attrs}><span class="flag {kind}">{kind.title()}</span>{rest}'
    html = re.sub(r"<li((?:\s[^>]*)?)>((?:(?!<li\b|</li>).){0,4000})", li, html, flags=re.S)
    html = re.sub(WARN, '<span class="haz" role="img" aria-label="destructive">⚠️</span>', html)
    html = re.sub(r"<p>Use when:\s*", '<p class="usewhen"><b>Use when</b> ', html, count=1)
    return html


def number_headings(html: str) -> tuple[str, list[tuple[int, str, str, str]]]:
    """Number h2 and h3 like a manual (1, 1.1) and return (html, toc with numbers)."""
    toc = []
    n2 = n3 = 0
    # sources that number their own sections (cheat sheets: "0. Context") keep their numbers
    own = any(re.match(r"\s*\d+[.)]\s", strip_tags(m.group(1)))
              for m in re.finditer(r'<h2 id="[^"]+">(.*?)</h2>', html, flags=re.S))

    def sub(m: re.Match) -> str:
        nonlocal n2, n3
        lvl, hid, inner = int(m.group(1)), m.group(2), m.group(3)
        text = strip_tags(re.sub(r'<a class="header-anchor".*?</a>', "", inner))
        if own:
            mm = re.match(r"\s*(\d+)[.)]\s+(.*)", text) if lvl == 2 else None
            num, label = (mm.group(1), mm.group(2)) if mm else ("", text)
            toc.append((lvl, hid, label, num))
            if mm:
                inner = re.sub(r"^\s*\d+[.)]\s+", "", inner, count=1)
                return f'<h{lvl} id="{hid}"><span class="secno">{num}</span>{inner}</h{lvl}>'
            return m.group(0)
        if lvl == 2:
            n2 += 1
            n3 = 0
            num = f"{n2}"
        else:
            n3 += 1
            num = f"{n2}.{n3}" if n2 else f"0.{n3}"
        toc.append((lvl, hid, text, num))
        return f'<h{lvl} id="{hid}"><span class="secno">{num}</span>{inner}</h{lvl}>'
    html = re.sub(r'<h([23]) id="([^"]+)">(.*?)</h\1>', sub, html, flags=re.S)
    return html, toc


def zone_chips(names: list[str], kind: str = "") -> str:
    return "".join(f'<span class="zchip z-{zslug(z)} {kind}">{esc(z)}</span>' for z in names)


# ================================================================ page bodies
def crumbs(out: str, items: list[tuple[str, str | None]]) -> str:
    parts = []
    for label, href in items:
        parts.append(f'<a href="{rel(out, href)}">{esc(label)}</a>' if href else f'<span aria-current="page">{esc(label)}</span>')
    return '<nav class="crumbs" aria-label="Breadcrumb">' + ' <span class="sep" aria-hidden="true">/</span> '.join(parts) + "</nav>"


def toc_html(toc: list) -> tuple[str, str]:
    if len(toc) < 2:
        return "", ""
    items = "".join(f'<li class="l{lvl}"><a href="#{esc(i)}"><span class="n">{esc(n)}</span>{esc(t)}</a></li>' for lvl, i, t, n in toc)
    side = f'<aside class="toc" aria-label="Sections"><h2>Sections</h2><ol>{items}</ol></aside>'
    mob = f'<details class="toc-mobile"><summary>Sections</summary><ol>{items}</ol></details>'
    return side, mob


def short_title(d: Doc) -> str:
    t = re.sub(r"^(Runbook|Template)\s*[:\-]\s*", "", d.title, flags=re.I)
    t = re.sub(r"\s*\((template)\)\s*$", "", t, flags=re.I)
    return t


def role_sidebar(out: str, role: dict, roles: dict) -> str:
    ch = CH[role["slug"]]
    opts = "".join(f'<option value="roles/{s}/index.html"{" selected" if s == role["slug"] else ""}>{CH[s]}. {esc(r["short"])}</option>' for s, r in roles.items())

    def link(href_out, num, label):
        cur = ' aria-current="page"' if href_out == out else ""
        return f'<li><a href="{rel(out, href_out)}"{cur}><span class="n">{num}</span><span>{esc(label)}</span></a></li>'
    html = (f'<aside class="side" aria-label="Chapter contents"><label class="side-lbl" for="role-switch">Turn to chapter</label>'
            f'<select class="input role-switch" id="role-switch">{opts}</select>'
            f'<p class="side-ch"><span>Chapter {ch}</span>{esc(role["title"])}</p><ol class="side-list">')
    html += link(role["readme"].out, f"{ch}.1", "Handbook")
    if role["cheatsheet"]:
        html += link(role["cheatsheet"].out, f"{ch}.2", "Quick reference card")
    for k, (kind, label) in enumerate((("templates", "Templates"), ("runbooks", "Runbooks")), start=3):
        if role[kind]:
            idx = f"roles/{role['slug']}/{kind}/index.html"
            cur = ' aria-current="page"' if idx == out else ""
            html += f'<li><a href="{rel(out, idx)}"{cur}><span class="n">{ch}.{k}</span><span>{label}</span></a><ol>'
            html += "".join(link(d.out, f"{ch}.{k}.{j}", short_title(d)) for j, d in enumerate(role[kind], start=1))
            html += "</ol></li>"
    html += (f'</ol><p class="side-form"><a href="{rel(out, "tools/plan.html")}#{role["slug"]}">'
             f'<span class="n">PL-1</span><span>30/60/90 plan form</span></a></p></aside>')
    return html


def shared_sidebar(out: str, docs: list[Doc]) -> str:
    shared = [d for d in docs if d.src_key.startswith("shared/")]
    html = '<aside class="side" aria-label="Shared contents"><p class="side-ch"><span>Part S</span>Shared templates</p><ol class="side-list">'
    for d in shared:
        cur = ' aria-current="page"' if d.out == out else ""
        label = "Overview" if d.src.name == "README.md" else d.title
        html += f'<li><a href="{rel(out, d.out)}"{cur}><span class="n">{esc(SHARED_NO.get(d.out, "S"))}</span><span>{esc(label)}</span></a></li>'
    html += '</ol><p class="side-ch"><span>Forms</span>Fill in the browser</p><ol class="side-list">'
    html += (f'<li><a href="{rel(out, "tools/template-filler.html")}"><span class="n">TF-1</span><span>Fill a template</span></a></li>'
             f'<li><a href="{rel(out, "tools/raci.html")}"><span class="n">RA-1</span><span>RACI builder</span></a></li>'
             f'<li><a href="{rel(out, "map.html")}"><span class="n">0.1</span><span>Zone index</span></a></li></ol></aside>')
    return html


def doc_ident(d: Doc, roles: dict) -> tuple[str, str, str]:
    ver = d.fm.get("version", VERSION)
    date = d.fm.get("last_reviewed") or d.fm.get("review_date") or ""
    rev = f"Rev {ver}" + (f" · {date}" if date and "<" not in date else "")
    if d.role:
        r, ch = roles[d.role], CH[d.role]
        if d.kind == "Handbook":
            return f"SFM {ch}.1", f"Chapter {ch} · {r['title']} · Handbook", rev
        if d.kind == "Cheat sheet":
            return f"SFM {ch}.2", f"Chapter {ch} · {r['title']} · Quick reference card", rev
        kind = "templates" if d.kind == "Template" else "runbooks"
        k = r[kind].index(d) + 1
        sec = 3 if kind == "templates" else 4
        return f"SFM {ch}.{sec}.{k}", f"{r['title']} · {d.kind} {k} of {len(r[kind])}", rev
    if d.src_key.startswith("shared/"):
        return f"SFM {SHARED_NO.get(d.out, 'S')}", f"Part S · Shared · {d.title}", rev
    return "SFM 0.2", f"Front matter · {d.title}", rev


def doc_control(d: Doc, docno: str, rev: str) -> str:
    rows = [("Document", docno), ("Type", "Quick reference card" if d.kind == "Cheat sheet" else d.kind), ("Revision", rev.replace("Rev ", ""))]
    for k, label in (("owner", "Owner"), ("next_review", "Next review"), ("classification", "Class")):
        if d.fm.get(k):
            rows.append((label, d.fm[k]))
    return '<dl class="dctl">' + "".join(f"<div><dt>{esc(a)}</dt><dd>{esc(b)}</dd></div>" for a, b in rows) + "</dl>"


def docx_name(d: Doc) -> str | None:
    if d.src_key.startswith("shared/") and d.kind == "Shared template":
        return f"docx/shared/{d.src.stem}.docx"
    if d.role and d.kind == "Template":
        return f"docx/{d.role}/{d.src.stem}.docx"
    return None


def role_zones(zm: dict, slug: str) -> tuple[list[str], list[str]]:
    codes = zm["codes"].get(slug, {})
    return [z for z, c in codes.items() if c == "O"], [z for z, c in codes.items() if c == "C"]


def render_doc(d: Doc, docs: list[Doc], roles: dict, downloads: set[str], zm: dict) -> tuple[str, list[dict]]:
    body_md = re.sub(r"^#\s+.+\n", "", d.body, count=1)
    html_body = render_md(body_md, d.src_key, d.out)
    # search records: one per h2 section, from the clean render
    group = roles[d.role]["short"] if d.role else ("Shared" if d.src_key.startswith("shared/") else "Manual")
    recs = []
    parts = re.split(r'(<h2 id="[^"]+">.*?</h2>)', html_body, flags=re.S)
    recs.append({"u": d.out, "t": d.title, "s": "", "r": f"{group} / {d.kind}", "x": strip_tags(parts[0])[:1500]})
    for k in range(1, len(parts), 2):
        m = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', parts[k], re.S)
        sec_title = strip_tags(re.sub(r'<a class="header-anchor".*?</a>', "", m.group(2)))
        text = strip_tags(parts[k + 1] if k + 1 < len(parts) else "")
        recs.append({"u": f"{d.out}#{m.group(1)}", "t": d.title, "s": sec_title, "r": f"{group} / {d.kind}", "x": text[:3500]})

    html_body, toc = number_headings(html_body)
    if d.kind == "Runbook":
        html_body = checklist_lines(html_body)
    html_body = callouts(html_body)
    docno, ctx, rev = doc_ident(d, roles)
    qrc = d.kind == "Cheat sheet"
    side_toc, mob_toc = toc_html(toc)
    if qrc:
        side_toc = ""
    actions = []
    owned, contrib = [], []
    chips = ""
    if d.role:
        role = roles[d.role]
        owned, contrib = role_zones(zm, d.role)
        sidebar = role_sidebar(d.out, role, roles)
        cr = [("Contents", "roles/index.html"), (f"Chapter {CH[d.role]} {role['short']}", role["readme"].out)]
        if d.kind in ("Template", "Runbook"):
            cr.append((d.kind + "s", f"roles/{d.role}/{d.kind.lower()}s/index.html"))
        chips = ('<div class="zrow">' + (f'<span class="zl">Owns</span>{zone_chips(owned)}' if owned else '<span class="zl">Owns no zone</span>')
                 + (f'<span class="zl">Contributes</span>{zone_chips(contrib, "c")}' if contrib else "") + "</div>")
    else:
        sidebar = shared_sidebar(d.out, docs) if d.src_key.startswith("shared/") else ""
        cr = [("Cover", "index.html")]
        if d.src_key.startswith("shared/") and d.kind != "Shared":
            cr.append(("Part S Shared", "shared/index.html"))
    if d.kind == "Handbook":
        actions.append(f'<a class="btn small" href="{rel(d.out, "tools/plan.html")}#{d.role}">Form PL-1: 30/60/90 plan</a>')
        if roles[d.role]["cheatsheet"]:
            actions.append(f'<a class="btn small" href="{rel(d.out, roles[d.role]["cheatsheet"].out)}">Quick reference card</a>')
    if qrc:
        for name, label in ((f"pdf/{d.role}.pdf", "PDF card, A4"), (f"pdf/{d.role}-letter.pdf", "PDF card, US Letter")):
            if name in downloads:
                actions.append(f'<a class="btn small" href="{rel(d.out, "downloads/" + name)}" download>{label}</a>')
    dn = docx_name(d)
    if dn and dn in downloads:
        actions.append(f'<a class="btn small" href="{rel(d.out, "downloads/" + dn)}" download>Word (.docx)</a>')
    if d.kind == "Shared template":
        actions.append(f'<a class="btn small primary" href="{rel(d.out, "tools/template-filler.html")}#{d.src.stem}">Fill this template</a>')
    if d.kind == "Zone map":
        actions.append(f'<a class="btn small primary" href="{rel(d.out, "map.html")}">Open the zone index plate</a>')
    actions.append('<button class="btn small" type="button" onclick="window.print()">Print</button>')
    kicker = f'<p class="chapno">Chapter {CH[d.role]}</p>' if d.kind == "Handbook" else ""
    head = (crumbs(d.out, cr) + '<header class="dochead">' + kicker + f'<h1>{esc(d.title)}</h1>' + chips + doc_control(d, docno, rev) +
            f'<div class="page-actions no-print">{"".join(actions)}</div></header>')
    if qrc:
        role = roles[d.role]
        content = (f'<div class="qrc"><div class="qrc-head"><span class="qrc-no">{esc(docno)}</span><span class="qrc-t">Quick reference card</span>'
                   f'<span class="qrc-r">{esc(role["short"])}</span></div><div class="qrc-body">{html_body}</div></div>')
    else:
        content = html_body
    grid_cls = "doc-grid" + ("" if side_toc else " no-toc") + (" wide" if qrc else "")
    if not sidebar:
        grid_cls += " solo"
    art_cls = "doc kind-" + slugify(d.kind)
    body = f'<div class="{grid_cls}">{sidebar}<article class="{art_cls}">{head}{mob_toc}{content}</article>{side_toc}</div>'
    desc = d.purpose[:200] if d.purpose else d.title
    page_html = page(d.out, d.title, body, desc=strip_tags(render_inline(desc)),
                     active="shared/index.html" if d.src_key.startswith("shared/") else ("roles/index.html" if d.role else ""),
                     docno=docno, ctx=ctx, rev=rev, owned=owned if d.role else None, contrib=contrib if d.role else None)
    return page_html, recs


def folder_index(out: str, role: dict, kind: str, roles: dict, zm: dict) -> str:
    label = "Templates" if kind == "templates" else "Runbooks"
    ch, sec = CH[role["slug"]], (3 if kind == "templates" else 4)
    rows = ""
    for j, d in enumerate(role[kind], start=1):
        rows += (f'<li><a href="{rel(out, d.out)}"><span class="n">{ch}.{sec}.{j}</span><span class="t"><b>{esc(short_title(d))}</b>'
                 f'<small>{esc(strip_tags(render_inline(d.purpose)))}</small></span></a></li>')
    owned, contrib = role_zones(zm, role["slug"])
    body = (f'<div class="doc-grid no-toc">{role_sidebar(out, role, roles)}<article class="doc">'
            + crumbs(out, [("Contents", "roles/index.html"), (f"Chapter {ch} {role['short']}", role["readme"].out), (label, None)])
            + f'<header class="dochead"><p class="chapno">Section {ch}.{sec}</p><h1>{esc(role["short"])}: {label.lower()}</h1></header>'
            + f'<ol class="register">{rows}</ol></article></div>')
    return page(out, f'{role["short"]} {label.lower()}', body, active="roles/index.html", docno=f"SFM {ch}.{sec}",
                ctx=f"Chapter {ch} · {role['title']} · {label}", owned=owned, contrib=contrib)


def contents_list(out: str, roles: dict, zm: dict) -> str:
    rows = ""
    for s, r in roles.items():
        owned, contrib = role_zones(zm, s)
        active_z = owned + contrib
        purpose = fm.purpose_line(r["readme"].body)
        text = " ".join([r["title"], purpose, " ".join(active_z)]).lower()
        zl = zone_chips(owned) if owned else '<span class="zchip none">No owned zone</span>'
        rows += (f'<li data-text="{esc(text)}" data-zones="{esc("|".join(active_z))}"><a class="chap" href="{rel(out, r["readme"].out)}">'
                 f'<span class="cn">{CH[s]}</span><span class="ct"><b>{esc(r["title"])}</b>'
                 f'<small>{esc(strip_tags(render_inline(purpose)))[:200]}</small></span>'
                 f'<span class="cz">{zl}</span><span class="cc">{len(r["templates"])} templates, {len(r["runbooks"])} runbooks</span></a></li>')
    chips = "".join(f'<button type="button" class="fchip z-{zslug(z["name"])}" data-zone="{esc(z["name"])}" aria-pressed="false">{esc(z["name"])}</button>' for z in zm["zones"])
    return (f'<div data-role-picker><div class="picker-bar"><label class="fld"><span>Find a chapter</span>'
            f'<input class="input" id="role-q" type="search" placeholder="kubernetes, audit, KQL"></label>'
            f'<div class="fchips" role="group" aria-label="Filter by zone the role owns or contributes to">{chips}</div>'
            f'<span id="role-count" class="count" aria-live="polite"></span></div><ol class="contents">{rows}</ol></div>')


def zonemap_block(start: str = "") -> str:
    anchors = "".join(f'<span class="zanchor" id="zone-{zslug(z)}"></span>' for z in zone_names())
    return anchors + (f'<div class="zmap" data-zonemap{f" data-start=\"{esc(start)}\"" if start else ""}>'
            '<div class="zplate"><div class="zgrid-wrap"><table class="zgrid" aria-label="Zone ownership index: roles by zones. Select a cell for duties."></table></div></div>'
            '<aside class="zpanel" aria-live="polite"></aside></div>')


def legend_html(zm: dict) -> str:
    out = []
    for l in zm["legend"]:
        code = l["code"]
        out.append(f'<span><i class="sw {esc(code) or "none"}" aria-hidden="true"></i>{esc(l["meaning"].split(":")[0])}</span>')
    return '<div class="zlegend">' + "".join(out) + '<span class="kb">Arrow keys move between cells</span></div>'


TOOLS = [
    ("risk", "Risk score calculator", "SFM-RS-1", "Likelihood x impact on the 1 to 25 scale, with band, deadline, approver and appetite check."),
    ("vuln-sla", "Vulnerability SLA calculator", "SFM-VS-1", "KEV, EPSS, CVSS 4.0 and exposure in; tier, mitigate-by and remediate-by dates out."),
    ("raci", "RACI builder", "SFM-RA-1", "Build a matrix, check one A per row, export CSV or Markdown."),
    ("plan", "30/60/90 plan generator", "SFM-PL-1", "Pull the first-90-days plan from any role handbook, date it, track it, export it."),
    ("template-filler", "Fill a template", "SFM-TF-1", "Turn any shared template into a form and export a filled Markdown file."),
]


def forms_register(prefix: str = "tools/") -> str:
    rows = "".join(f'<tr><td class="fno"><a href="{prefix}{s}.html">{esc(n)}</a></td><td><a href="{prefix}{s}.html"><b>{esc(t)}</b></a></td><td>{esc(d)}</td></tr>'
                   for s, t, n, d in TOOLS)
    return f'<div class="table-wrap reg"><table><thead><tr><th scope="col">Form</th><th scope="col">Title</th><th scope="col">Use</th></tr></thead><tbody>{rows}</tbody></table></div>'


def landing(roles: dict, docs: list[Doc], zm: dict) -> str:
    out = "index.html"
    n_t = sum(len(r["templates"]) for r in roles.values()) + len([d for d in docs if d.kind == "Shared template"])
    n_rb = sum(len(r["runbooks"]) for r in roles.values())
    n_cs = sum(1 for r in roles.values() if r["cheatsheet"])
    first_owner = next(((s, z) for s in roles for z, c in zm["codes"].get(s, {}).items() if c == "O"), None)
    start = f"{first_owner[0]}:{first_owner[1]}" if first_owner else ""
    nz = len(zm["zones"])
    howto = [("Your role", "Row"), ("Zone", "Tab"), ("Duties", "Select cell"), ("Anything else", "Ctrl K")]
    howto_html = "".join(f'<li><span class="qline"><span class="ql-i">{a}</span><span class="ql-l" aria-hidden="true"></span><span class="ql-r">{b}</span></span></li>' for a, b in howto)
    body = f"""
<section class="cover" aria-labelledby="cover-h">
  <div class="cover-in">
    <div class="cover-block">
      <h1 id="cover-h"><span>Security</span> <span>Field Manual</span></h1>
      <p class="cover-sub">Operations reference for cloud and security teams. Written to be usable at 2 a.m. during an incident, and good enough that a senior engineer keeps it open.</p>
      <dl class="issue">
        <div><dt>Edition</dt><dd>{VERSION}, December 2026</dd></div>
        <div><dt>Coverage</dt><dd>{len(roles)} roles &middot; {nz} zones</dd></div>
        <div><dt>Contents</dt><dd>{len(roles)} handbooks, {n_cs} quick reference cards, {n_t} templates, {n_rb} runbooks, {len(TOOLS)} forms</dd></div>
        <div><dt>Issued</dt><dd>Open publication. Text CC BY 4.0, code Apache 2.0. The web edition is the controlled copy.</dd></div>
      </dl>
      <div class="howto"><p class="howto-h">To use this manual</p><ol>{howto_html}</ol></div>
      <div class="cover-actions"><a class="btn primary" href="#contents">Contents</a><button class="btn" type="button" data-open-search>Search the manual</button></div>
    </div>
    <div class="plate-col" id="zones">
      <div class="plate-head"><span class="pl-no">Plate 1</span><h2 id="plate-h">Zone ownership index</h2><span class="pl-note">{len(roles)} roles &times; {nz} zones. Select a cell for the duty, a tab for the zone.</span></div>
      {zonemap_block(start)}
      {legend_html(zm)}
    </div>
  </div>
</section>

<section class="sect" id="contents" aria-labelledby="contents-h">
  <div class="wrap">
    <h2 class="sh" id="contents-h"><span class="secno">1</span>Contents</h2>
    <p class="sp">One chapter per role. Each chapter holds a handbook, a quick reference card, fill-in templates and runbooks. Filter by name, keyword, or a zone the role owns or contributes to.</p>
    {contents_list(out, roles, zm)}
  </div>
</section>

<section class="sect" aria-labelledby="org-h">
  <div class="wrap">
    <h2 class="sh" id="org-h"><span class="secno">2</span>Organization of this manual</h2>
    <div class="table-wrap org"><table>
      <thead><tr><th scope="col">Section</th><th scope="col">Document</th><th scope="col">What it holds</th><th scope="col" class="num">Count</th></tr></thead>
      <tbody>
        <tr><td class="fno">n.1</td><td><b>Handbook</b></td><td>What the role owns zone by zone, its cadence, first 90 days, metrics with formulas, RACI and failure modes.</td><td class="num">{len(roles)}</td></tr>
        <tr><td class="fno">n.2</td><td><b>Quick reference card</b></td><td>The queries, commands and decisions used most, copy-paste ready, each with a one-line why. Also as a printable PDF card.</td><td class="num">{n_cs}</td></tr>
        <tr><td class="fno">n.3</td><td><b>Templates</b></td><td>Front-matter, guidance, a worked example and a done-when list. Download as Word or fill in the browser.</td><td class="num">{n_t}</td></tr>
        <tr><td class="fno">n.4</td><td><b>Runbooks</b></td><td>Trigger, preconditions, exact steps, verification, rollback and the evidence to keep. Destructive steps carry a caution and a dry run.</td><td class="num">{n_rb}</td></tr>
      </tbody></table></div>
  </div>
</section>

<section class="sect" aria-labelledby="forms-h">
  <div class="wrap">
    <h2 class="sh" id="forms-h"><span class="secno">3</span>Forms</h2>
    <p class="sp">Worksheets that run in your browser with no account and no server. Scales, tiers and plans are read from the same Markdown you can review on this site.</p>
    {forms_register()}
  </div>
</section>

<section class="sect" aria-labelledby="dl-h">
  <div class="wrap">
    <h2 class="sh" id="dl-h"><span class="secno">4</span>Supplements</h2>
    <p class="sp">Risk register, POA&amp;M, access review, vulnerability SLA tracker, RACI, detection coverage and control crosswalk workbooks with live formulas. Word versions of the shared, GRC and incident response templates. Printable quick reference cards for every role.</p>
    <p><a class="btn primary" href="downloads.html">Open supplements</a></p>
  </div>
</section>
"""
    return page(out, SITE_NAME, body, scripts=["assets/data/zonemap.js"], docno="SFM 0", ctx=f"Cover · {len(roles)} roles · {nz} zones",
                rev=f"Rev {VERSION} · December 2026", local_tabs=True, endmark="End of cover",
                desc=f"Open field manual for {len(roles)} cloud and security roles: handbooks, cheat sheets, templates and runbooks mapped to {nz} security zones.")


def simple_head(out: str, cr: list, kicker: str, title: str, lede: str = "") -> str:
    return (crumbs(out, cr) + '<header class="dochead">' + (f'<p class="chapno">{kicker}</p>' if kicker else "") + f'<h1>{title}</h1>'
            + (f'<p class="lede">{lede}</p>' if lede else "") + "</header>")


def map_page(zm: dict, roles: dict) -> str:
    out = "map.html"
    first_owner = next(((s, z) for s in roles for z, c in zm["codes"].get(s, {}).items() if c == "O"), None)
    start = f"{first_owner[0]}:{first_owner[1]}" if first_owner else ""
    zl = "".join(f'<tr><td><span class="zchip z-{esc(z["slug"])}">{esc(z["name"])}</span></td><td>{z["scope"]}</td></tr>' for z in zm["zones"])
    body = ('<div class="wrap page-pad">' + simple_head(out, [("Cover", "index.html"), ("Zone index", None)], "Plate 1", "Zone ownership index",
            "Who owns, contributes to, or is informed on each zone. Select a cell to read what the role does in that zone, straight from its handbook; select a zone tab to list owners and contributors.")
            + f'<div class="plate-col full">{zonemap_block(start)}{legend_html(zm)}</div>'
            f'<h2 class="sh"><span class="secno">1</span>The zones</h2><div class="table-wrap"><table><thead><tr><th scope="col">Zone</th><th scope="col">Scope</th></tr></thead><tbody>{zl}</tbody></table></div>'
            '<p><a href="shared/zones.html">Read the zone map source page</a> for the rules on using it.</p></div>')
    return page(out, "Zone index", body, active="map.html", scripts=["assets/data/zonemap.js"], docno="SFM 0.1",
                ctx="Front matter · Zone ownership index", local_tabs=True,
                desc="Interactive index of 8 security zones by 14 roles: who owns, contributes or is consulted.")


def roles_page(roles: dict, zm: dict) -> str:
    out = "roles/index.html"
    body = ('<div class="wrap page-pad">' + simple_head(out, [("Cover", "index.html"), ("Contents", None)], "", "Contents",
            f"{len(roles)} chapters, one per role. Each holds a handbook, a quick reference card, templates and runbooks.")
            + f'<div class="mt">{contents_list(out, roles, zm)}</div></div>')
    return page(out, "Contents", body, active="roles/index.html", docno="SFM 0.0", ctx=f"Front matter · Contents · {len(roles)} chapters")


def tool_shell(slug: str, title: str, intro: str, inner: str, data_js: str) -> str:
    out = f"tools/{slug}.html"
    form_no = next(n for s, _, n, _ in TOOLS if s == slug)
    others = "".join(f'<li><a href="{s}.html"{" aria-current=\"page\"" if s == slug else ""}><span class="n">{esc(n.replace("SFM-", ""))}</span><span>{esc(t)}</span></a></li>' for s, t, n, _ in TOOLS)
    body = ('<div class="doc-grid no-toc"><aside class="side" aria-label="Forms"><p class="side-ch"><span>Part F</span>Forms</p>'
            f'<ol class="side-list">{others}</ol></aside><article class="doc form-sheet">'
            + crumbs(out, [("Cover", "index.html"), ("Forms", "tools/index.html"), (title, None)]) +
            f'<header class="formhead"><div class="fh-top"><span class="fh-no">Form {esc(form_no)}</span><span class="fh-rev">Rev {VERSION}</span></div>'
            f'<h1>{esc(title)}</h1><p class="fh-ins"><b>Instructions</b> {intro}</p></header>{inner}</article></div>')
    return page(out, title, body, active="tools/index.html", scripts=[f"assets/data/tool-{slug}.js", "assets/tools.js"],
                docno=f"Form {form_no}", ctx=f"Part F · Forms · {title}", endmark=f"End of form {form_no}")


def build_tools(roles: dict, shared_docs: list) -> dict[str, str]:
    pages = {}
    pages["risk"] = tool_shell("risk", "Risk score calculator",
        "Score a risk the way the GRC risk register does: pick the highest likelihood and impact anchors that apply. The form gives the band, treatment deadline, who may accept it and whether it sits above appetite.",
        '<div class="tool-layout" id="tool-risk"><div class="panel" id="risk-inputs"></div><div id="risk-output" class="sticky-preview"></div></div>', "risk")
    pages["vuln-sla"] = tool_shell("vuln-sla", "Vulnerability SLA calculator",
        "Set the tier for a finding from CISA KEV status, EPSS, CVSS 4.0 and exposure, then read the mitigate-by and remediate-by dates. First matching tier wins, exactly as in the standard.",
        '<div class="tool-layout" id="tool-vuln"><div class="panel" id="vuln-inputs"></div><div id="vuln-output" class="sticky-preview"></div></div>', "vuln-sla")
    pages["raci"] = tool_shell("raci", "RACI builder",
        "Name the process, add roles and activities, set R, A, C or I per cell. The checker flags rows without exactly one A or without an R, overloaded roles and roles that only watch. Your matrix is saved in this browser.",
        '<div id="tool-raci"><div class="panel"><div class="field"><label for="raci-process">Process name</label>'
        '<input class="input wide-in" id="raci-process" placeholder="for example: quarterly user access review"></div>'
        '<div class="row-actions"><label class="sr-only" for="raci-add-role">Add a role</label><select class="input" id="raci-add-role"></select>'
        '<button class="btn small" type="button" id="raci-add-row">Add activity</button><button class="btn small" type="button" id="raci-example">Load worked example</button>'
        '<button class="btn small" type="button" id="raci-clear">Clear</button></div></div>'
        '<div class="raci-wrap"><table class="raci" id="raci-table"></table></div><div id="raci-checks" class="panel checks"></div>'
        '<div class="row-actions"><button class="btn small primary" type="button" id="raci-csv">Download CSV</button><button class="btn small" type="button" id="raci-md">Download Markdown</button>'
        '<button class="btn small" type="button" id="raci-copy">Copy Markdown</button></div><h2 class="sh small">Markdown preview</h2><pre class="out-md" id="raci-out"></pre></div>', "raci")
    pages["plan"] = tool_shell("plan", "30/60/90 plan generator",
        "Choose a role and a start date. The plan comes straight from the role handbook's first 30/60/90 days section. Tick items, add your own, then export or print.",
        '<div id="tool-plan" data-hash-route><div class="panel no-print inline-fields">'
        '<div class="field"><label for="plan-role">Role</label><select class="input" id="plan-role"></select></div>'
        '<div class="field"><label for="plan-start">Start date</label><input class="input" type="date" id="plan-start"></div>'
        '<div class="row-actions"><button class="btn small primary" type="button" id="plan-md">Download Markdown</button><button class="btn small" type="button" id="plan-copy">Copy</button>'
        '<button class="btn small" type="button" id="plan-print">Print</button></div></div><div class="phases" id="plan-phases"></div>'
        '<h2 class="sh small no-print">Markdown preview</h2><pre class="out-md no-print" id="plan-out"></pre></div>', "plan")
    pages["template-filler"] = tool_shell("template-filler", "Fill a template",
        "Pick a shared template. Every field, table and checklist becomes a form; grey italic text is guidance. The preview shows the Markdown you will export, with front-matter.",
        '<div id="tool-fill" data-hash-route><div class="panel inline-fields">'
        '<div class="field"><label for="fill-tpl">Template</label><select class="input" id="fill-tpl"></select></div>'
        '<label class="tick"><input type="checkbox" id="fill-guidance"> Keep guidance in export</label>'
        '<div class="row-actions"><button class="btn small primary" type="button" id="fill-md">Download .md</button><button class="btn small" type="button" id="fill-copy">Copy</button>'
        '<button class="btn small" type="button" id="fill-reset">Reset</button></div></div>'
        '<div class="tool-grid-2"><div class="panel" id="fill-form"></div><div class="sticky-preview"><h2 class="sh small">Markdown output</h2><pre class="out-md tall" id="fill-out"></pre></div></div></div>', "template-filler")
    idx = ('<div class="wrap page-pad">' + simple_head("tools/index.html", [("Cover", "index.html"), ("Forms", None)], "Part F", "Forms",
           "Worksheets that run in your browser; nothing leaves it. Every scale and list is generated from the Markdown sources at build time.")
           + f'<div class="mt">{forms_register("")}</div></div>')
    pages["index"] = page("tools/index.html", "Forms", idx, active="tools/index.html", docno="SFM F", ctx="Part F · Forms register")
    return pages


def downloads_page(files: list[str]) -> str:
    out = "downloads.html"
    groups = [("xlsx/", "Spreadsheets", "Live formulas, dropdowns, conditional formatting and a README sheet in each workbook."),
              ("docx/", "Word templates", "Heading styles, tables, grey italic guidance and a cover block with version, owner and review date."),
              ("pdf/", "Quick reference cards (PDF)", "One page per role where it fits (two at most), A4 and US Letter.")]
    html = ""
    for gi, (prefix, title, desc) in enumerate(groups, start=1):
        fs = [f for f in files if f.startswith(prefix)]
        html += f'<h2 class="sh"><span class="secno">{gi}</span>{title}</h2>'
        if not fs:
            html += '<p class="notice">Not built yet. Run <code>python tools/build_all.py</code>.</p>'
            continue
        items = ""
        for f in fs:
            ext = f.rsplit(".", 1)[-1]
            name = f.split("/")[-1].rsplit(".", 1)[0]
            folder = "/".join(f.split("/")[1:-1])
            size = (SITE / "downloads" / f).stat().st_size
            items += (f'<li><a href="downloads/{f}" download><span class="ext">{ext}</span><span class="dn">{esc(name.replace("-", " "))}</span>'
                      f'<span class="dl-l" aria-hidden="true"></span><small>{esc(folder + " / " if folder else "")}{size // 1024} KB</small></a></li>')
        html += f'<p class="sp">{desc}</p><ul class="dl-list">{items}</ul>'
    body = ('<div class="wrap page-pad"><article class="doc">' + simple_head(out, [("Cover", "index.html"), ("Supplements", None)], "Part D", "Supplements",
            "Every file is generated from the same Markdown as this site, so a fix in a page shows up in its download on the next build.") + f'{html}</article></div>')
    return page(out, "Supplements", body, active="downloads.html", docno="SFM D", ctx="Part D · Supplements")


def not_found() -> str:
    body = ('<div class="wrap page-pad"><header class="dochead"><p class="chapno">Page 404</p><h1>Page not found</h1>'
            '<p class="lede">This page is not in the current edition. Try search, or go back to the cover.</p></header>'
            '<p class="row-actions"><button class="btn" type="button" data-open-search>Search</button> <a class="btn primary" href="index.html">Cover</a></p></div>')
    # 404 is served from any depth on GitHub Pages, so use absolute base for this one page.
    html = page("404.html", "Not found", body, docno="SFM 404", ctx="Page not found")
    return html.replace('data-root="./"', 'data-root="/field-manual/"').replace(
        'href="./', 'href="/field-manual/').replace('src="./assets/', 'src="/field-manual/assets/')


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
    for i, slug in enumerate(roles, start=1):
        CH[slug] = i
    k = 0
    for d in docs:
        if d.src_key.startswith("shared/"):
            SHARED_NO[d.out] = "S" if d.src.name == "README.md" else f"S.{(k := k + 1)}"
    for d in docs:
        SRC_TO_OUT[d.src_key] = d.out
    for s in roles:
        for kind in ("templates", "runbooks"):
            SRC_TO_OUT[f"roles/{s}/{kind}/index"] = f"roles/{s}/{kind}/index.html"

    # assets
    (SITE / "assets").mkdir(parents=True, exist_ok=True)
    for f in ASSETS_SRC.iterdir():
        if f.is_dir():
            shutil.copytree(f, SITE / "assets" / f.name)
        else:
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
        html_page, recs = render_doc(d, docs, roles, dl_set, zm)
        write(d.out, html_page)
        search.extend(recs)
    for s, r in roles.items():
        for kind in ("templates", "runbooks"):
            if r[kind]:
                write(f"roles/{s}/{kind}/index.html", folder_index(f"roles/{s}/{kind}/index.html", r, kind, roles, zm))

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
    for slug, t, n, d in TOOLS:
        search.append({"u": f"tools/{slug}.html", "t": t, "s": "", "r": f"Form {n}", "x": d})
    search.append({"u": "map.html", "t": "Zone ownership index", "s": "", "r": "Plate 1", "x": "Zone map: who owns, contributes or is consulted per zone and role."})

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
