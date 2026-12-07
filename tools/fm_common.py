"""Shared helpers for the Field Manual build scripts.

Everything here reads from roles/ and shared/ and never writes to them.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROLES_DIR = ROOT / "roles"
SHARED_DIR = ROOT / "shared"
SITE_DIR = ROOT / "site"
DIST_DIR = ROOT / "dist"

ZONES_DEFAULT = [
    "Identity", "Network", "Data", "Workload", "Detection & Response",
    "Governance", "Delivery", "AI Systems",
]

ZONE_SLUG = {
    "Identity": "identity", "Network": "network", "Data": "data", "Workload": "workload",
    "Detection & Response": "detection-response", "Governance": "governance",
    "Delivery": "delivery", "AI Systems": "ai-systems",
}


# ---------------------------------------------------------------- reading
def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def split_frontmatter(text: str) -> tuple[dict, str]:
    """Return (front-matter dict, body). Simple key: value YAML only."""
    fm: dict = {}
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            block = text[4:end]
            for line in block.split("\n"):
                m = re.match(r"^([A-Za-z0-9_\-]+):\s*(.*)$", line)
                if m:
                    fm[m.group(1)] = m.group(2).strip().strip('"')
            rest = text[end + 4:]
            return fm, rest.lstrip("\n")
    return fm, text


def load(path: Path) -> tuple[dict, str]:
    return split_frontmatter(read_text(path))


def first_heading(body: str) -> str:
    m = re.search(r"^#\s+(.+)$", body, re.M)
    return m.group(1).strip() if m else ""


def purpose_line(body: str) -> str:
    """First non-heading prose line (the one-line purpose)."""
    for line in body.split("\n"):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith(">") or s.startswith("|"):
            continue
        if s.lower().startswith("use when"):
            continue
        s = re.sub(r"^purpose:\s*", "", s, flags=re.I)
        return s
    return ""


def use_when(body: str) -> str:
    m = re.search(r"^Use when:\s*(.+)$", body, re.M | re.I)
    return m.group(1).strip() if m else ""


# ---------------------------------------------------------------- roles
def role_slugs() -> list[str]:
    return sorted(p.name for p in ROLES_DIR.iterdir() if (p / "README.md").exists())


def role_title(slug: str) -> str:
    _, body = load(ROLES_DIR / slug / "README.md")
    t = first_heading(body) or slug.replace("-", " ").title()
    t = re.sub(r"\s*[:\-]?\s*\bhandbook\b\s*$", "", t, flags=re.I).strip(" :")
    return t


def short_role_title(slug: str) -> str:
    t = role_title(slug)
    return re.sub(r"\s*\(.*\)\s*$", "", t)


def role_files(slug: str, kind: str) -> list[Path]:
    d = ROLES_DIR / slug / kind
    return sorted(d.glob("*.md")) if d.exists() else []


def shared_templates() -> list[Path]:
    return [p for p in sorted(SHARED_DIR.glob("*.md")) if p.name not in ("README.md", "zones.md")]


# ---------------------------------------------------------------- tables
def split_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, in_code, i = [], "", False, 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur += "|"
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append(cur.strip())
            cur = ""
        else:
            cur += ch
        i += 1
    cells.append(cur.strip())
    return cells


def is_sep_row(line: str) -> bool:
    return bool(re.match(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$", line))


def parse_table(lines: list[str]) -> tuple[list[str], list[list[str]]]:
    header = split_row(lines[0])
    rows = [split_row(l) for l in lines[2:]] if len(lines) > 1 and is_sep_row(lines[1]) else [split_row(l) for l in lines[1:]]
    width = len(header)
    rows = [(r + [""] * width)[:width] for r in rows]
    return header, rows


def tables_in(text: str) -> list[dict]:
    """All pipe tables with the nearest heading above them."""
    out, lines, i, heading = [], text.split("\n"), 0, ""
    in_code = False
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            in_code = not in_code
        if not in_code and re.match(r"^#{1,6}\s", line):
            heading = line.lstrip("#").strip()
        if not in_code and line.strip().startswith("|") and i + 1 < len(lines) and is_sep_row(lines[i + 1]):
            j = i
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            header, rows = parse_table(lines[i:j])
            out.append({"heading": heading, "header": header, "rows": rows, "line": i})
            i = j
            continue
        i += 1
    return out


def section(body: str, pattern: str) -> str:
    """Text under the first heading matching pattern, up to the next heading of the same or higher level."""
    lines = body.split("\n")
    start, level = None, 0
    in_code = False
    for idx, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_code = not in_code
        if in_code:
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if not m:
            continue
        if start is None:
            if re.search(pattern, m.group(2), re.I):
                start, level = idx + 1, len(m.group(1))
        elif len(m.group(1)) <= level:
            return "\n".join(lines[start:idx]).strip("\n")
    return "\n".join(lines[start:]).strip("\n") if start is not None else ""


def strip_md_inline(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"(?<!\w)\*([^*]+)\*(?!\w)", r"\1", s)
    s = s.replace("`", "")
    return s.strip()


# ---------------------------------------------------------------- blocks
def iter_blocks(body: str) -> list[dict]:
    """Line-based block splitter: heading, para, quote, table, list, code, hr."""
    lines = body.split("\n")
    blocks: list[dict] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith("```") or s.startswith("~~~"):
            fence = s[:3]
            lang = s[3:].strip()
            j = i + 1
            code = []
            while j < len(lines) and not lines[j].strip().startswith(fence):
                code.append(lines[j])
                j += 1
            indent = len(line) - len(line.lstrip())
            code = [c[indent:] if c[:indent].strip() == "" else c for c in code]
            blocks.append({"type": "code", "lang": lang, "text": "\n".join(code)})
            i = j + 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            blocks.append({"type": "heading", "level": len(m.group(1)), "text": m.group(2).strip()})
            i += 1
            continue
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):
            blocks.append({"type": "hr"})
            i += 1
            continue
        if s.startswith(">"):
            q = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            blocks.append({"type": "quote", "text": "\n".join(q)})
            continue
        if s.startswith("|") and i + 1 < len(lines) and is_sep_row(lines[i + 1]):
            j = i
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            header, rows = parse_table(lines[i:j])
            blocks.append({"type": "table", "header": header, "rows": rows})
            i = j
            continue
        if re.match(r"^([-*+]|\d+[.)])\s+", s):
            items = []
            ordered = bool(re.match(r"^\d+[.)]", s))
            while i < len(lines):
                l2 = lines[i]
                s2 = l2.strip()
                mm = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", l2)
                if mm:
                    items.append({"indent": len(mm.group(1)), "text": mm.group(3)})
                    i += 1
                    continue
                if s2 and l2.startswith((" ", "\t")) and items:
                    if s2.startswith("```"):
                        # nested code inside a list item: emit as its own block after the list
                        break
                    if s2.startswith("|"):
                        break
                    items[-1]["text"] += " " + s2
                    i += 1
                    continue
                if not s2 and i + 1 < len(lines) and re.match(r"^(\s*)([-*+]|\d+[.)])\s+", lines[i + 1]):
                    i += 1
                    continue
                break
            for it in items:
                cm = re.match(r"^\[( |x|X)\]\s+(.*)$", it["text"])
                if cm:
                    it["check"] = cm.group(1).lower() == "x"
                    it["text"] = cm.group(2)
            blocks.append({"type": "list", "ordered": ordered, "items": items})
            continue
        para = []
        while i < len(lines):
            s2 = lines[i].strip()
            if not s2 or s2.startswith(("#", ">", "```", "|")) or re.match(r"^([-*+]|\d+[.)])\s+", s2) or re.match(r"^-{3,}$", s2):
                break
            para.append(s2)
            i += 1
        if para:
            blocks.append({"type": "para", "text": "\n".join(para)})
        else:
            i += 1
    return blocks


def template_part(body: str) -> tuple[str, str]:
    """Split a template body into (fillable part, worked example and after)."""
    m = re.search(r"^##\s+Worked example.*$", body, re.M | re.I)
    if not m:
        return body, ""
    head = body[: m.start()].rstrip()
    head = re.sub(r"\n-{3,}\s*$", "", head).rstrip()
    return head, body[m.start():]


def done_when(body: str) -> str:
    return section(body, r"^Done when")


# ---------------------------------------------------------------- zones
def parse_zones() -> dict:
    fm, body = load(SHARED_DIR / "zones.md")
    zones, legend, matrix, scope = [], [], {}, {}
    for t in tables_in(body):
        h = [c.lower() for c in t["header"]]
        if h[:2] == ["code", "meaning"]:
            for r in t["rows"]:
                code = strip_md_inline(r[0])
                if code.startswith("("):
                    code = ""
                legend.append({"code": code, "meaning": strip_md_inline(r[1])})
        elif h[:2] == ["zone", "scope in one line"]:
            for r in t["rows"]:
                zones.append(strip_md_inline(r[0]))
                scope[strip_md_inline(r[0])] = r[1]
        elif h and h[0].startswith("role"):
            cols = [strip_md_inline(c) for c in t["header"][1:]]
            for r in t["rows"]:
                slug = strip_md_inline(r[0]).strip()
                matrix[slug] = {cols[k]: strip_md_inline(r[k + 1]) for k in range(len(cols))}
    if not zones:
        zones = list(ZONES_DEFAULT)
    return {"zones": zones, "legend": legend, "matrix": matrix, "scope": scope,
            "purpose": purpose_line(body), "body": body}


def zone_match(label: str, zones: list[str]) -> str | None:
    l = strip_md_inline(label).lower().strip()
    for z in sorted(zones, key=len, reverse=True):
        if l == z.lower() or l.startswith(z.lower() + " ") or l.startswith(z.lower() + "(") or l.startswith(z.lower() + ":"):
            return z
    return None


def zone_snippets(slug: str, zones: list[str]) -> dict[str, str]:
    """Markdown describing what the role does in each zone, from its handbook."""
    _, body = load(ROLES_DIR / slug / "README.md")
    sec = section(body, r"zone-by-zone")
    out: dict[str, str] = {}
    if not sec:
        return out
    # Variant 1: ### <Zone> subsections
    parts = re.split(r"^###\s+(.+)$", sec, flags=re.M)
    if len(parts) > 1:
        for k in range(1, len(parts), 2):
            z = zone_match(parts[k], zones)
            if z:
                out[z] = parts[k + 1].strip()
    # Variant 2: a table whose first column is the zone
    if not out:
        for t in tables_in(sec):
            for r in t["rows"]:
                z = zone_match(r[0], zones)
                if z:
                    lines = []
                    for hname, cell in zip(t["header"][1:], r[1:]):
                        if cell.strip():
                            lines.append(f"- **{hname}:** {cell}")
                    out[z] = "\n".join(lines)
    return out


def plan_phases(slug: str) -> list[dict]:
    """First 30/60/90 days from a role handbook as [{title, items:[md]}]."""
    _, body = load(ROLES_DIR / slug / "README.md")
    sec = section(body, r"30\s*/\s*60")
    phases: list[dict] = []
    if not sec:
        return phases
    blocks = iter_blocks(sec)
    for b in blocks:
        if b["type"] == "table" and not phases:
            hdr = b["header"]
            for r in b["rows"]:
                title = strip_md_inline(r[0])
                if re.match(r"^\d", title):
                    title = "Days " + title
                items = []
                for hname, cell in zip(hdr[1:], r[1:]):
                    if not cell.strip():
                        continue
                    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9`\[])", cell) if s.strip()]
                    for s in sentences:
                        items.append({"kind": hname, "text": s})
                phases.append({"title": title, "items": items})
            continue
        if b["type"] == "heading" and re.search(r"days?", b["text"], re.I):
            phases.append({"title": b["text"], "items": []})
            continue
        if b["type"] == "para":
            m = re.match(r"^\*\*(Days?[^*]+)\*\*\s*(.*)$", b["text"], re.S)
            if m:
                phases.append({"title": m.group(1).strip().rstrip(":"), "items": []})
                rest = m.group(2).strip()
                if rest:
                    phases[-1]["items"].append({"kind": "", "text": rest})
                continue
            if phases:
                phases[-1]["items"].append({"kind": "", "text": b["text"]})
            continue
        if b["type"] == "list" and phases:
            for it in b["items"]:
                phases[-1]["items"].append({"kind": "", "text": it["text"]})
    return phases


def esc(s: str) -> str:
    return html.escape(s, quote=True)


BANNED = ["comprehensive", "robust", "leverage", "delve", "seamless", "cutting-edge", "empower"]


def launch_chromium(p):
    """Launch Playwright chromium; fall back to any locally installed build if the bundled one is missing."""
    import os
    exe = os.environ.get("FM_CHROMIUM")
    if exe:
        return p.chromium.launch(executable_path=exe)
    try:
        return p.chromium.launch()
    except Exception as first:  # noqa: BLE001
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "ms-playwright"
        cands = sorted(base.glob("chromium-*/chrome-win*/chrome.exe"), reverse=True) + \
            sorted(base.glob("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe"), reverse=True)
        cands += sorted((Path.home() / ".cache/ms-playwright").glob("chromium-*/chrome-linux*/chrome"), reverse=True)
        for c in cands:
            try:
                return p.chromium.launch(executable_path=str(c))
            except Exception:  # noqa: BLE001
                continue
        raise first
