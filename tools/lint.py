"""Style lint for the Field Manual: no em or en dashes, no banned filler words.

Usage: python tools/lint.py [--sources-only]
Checks the Markdown sources (roles/, shared/), the site assets, and the generated HTML in site/
when it exists. STYLE.md is checked for dashes only, because it lists the banned words.
Exit code 1 when anything is found.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fm_common as fm  # noqa: E402

ROOT = fm.ROOT
DASHES = {"—": "em dash", "–": "en dash"}
WORD_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in fm.BANNED) + r")\w*\b", re.I)


def targets(sources_only: bool) -> list[tuple[Path, bool]]:
    out: list[tuple[Path, bool]] = []  # (path, check banned words)
    for d in (fm.ROLES_DIR, fm.SHARED_DIR):
        out += [(p, True) for p in sorted(d.rglob("*.md"))]
    if (ROOT / "STYLE.md").exists():
        out.append((ROOT / "STYLE.md", False))
    if sources_only:
        return out
    out += [(p, True) for p in sorted((ROOT / "tools" / "site_assets").glob("*")) if p.is_file() and p.suffix in (".css", ".js")]
    if fm.SITE_DIR.exists():
        for p in sorted(fm.SITE_DIR.rglob("*.html")):
            out.append((p, p.name != "style.html"))
    return out


def main() -> int:
    sources_only = "--sources-only" in sys.argv
    problems = 0
    for path, words in targets(sources_only):
        text = path.read_text(encoding="utf-8", errors="replace")
        is_html = path.suffix == ".html"
        for n, line in enumerate(text.split("\n"), start=1):
            check = html.unescape(re.sub(r"<[^>]+>", " ", line)) if is_html else line
            for ch, name in DASHES.items():
                if ch in check:
                    problems += 1
                    print(f"{path.relative_to(ROOT)}:{n}: {name}: {check.strip()[:110]}")
            if words:
                for m in WORD_RE.finditer(check):
                    problems += 1
                    print(f"{path.relative_to(ROOT)}:{n}: banned word '{m.group(0)}': {check.strip()[:110]}")
    print(f"lint: {problems} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
