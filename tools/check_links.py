"""Link checker for the built site.

Usage: python tools/check_links.py [--external]
Checks every href and src in site/*.html: relative targets must exist and #fragments must
match an id in the target page. With --external, http(s) links are also requested (HEAD,
then GET) with a short timeout; external failures are reported as warnings only.
Exit code 1 when any internal link is broken.
"""
from __future__ import annotations

import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fm_common as fm  # noqa: E402

SITE = fm.SITE_DIR


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: list[str] = []
        self.ids: set[str] = set()
        self.hash_route = False

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src") and v is not None:
                self.links.append(v)
            if k in ("id", "name") and v:
                self.ids.add(v)
            if k == "data-hash-route":
                self.hash_route = True  # fragment is read by page script, not an anchor


def parse(p: Path) -> Collector:
    c = Collector()
    c.feed(p.read_text(encoding="utf-8"))
    return c


def main() -> int:
    if not SITE.exists():
        print("check_links: site/ not built")
        return 1
    pages = {p: parse(p) for p in SITE.rglob("*.html")}
    broken, external = [], set()
    for p, c in pages.items():
        if p.name == "404.html":
            continue  # uses absolute /field-manual/ paths on purpose
        for link in c.links:
            if re.match(r"^(mailto:|javascript:|data:)", link):
                continue
            if re.match(r"^https?://", link):
                external.add(link)
                continue
            path, _, frag = link.partition("#")
            path = urllib.parse.unquote(path)
            target = (p.parent / path).resolve() if path else p
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                broken.append(f"{p.relative_to(SITE)} -> {link} (missing file)")
                continue
            if frag and target.suffix == ".html":
                tc = pages[target] if target in pages else parse(target)
                if not tc.hash_route and urllib.parse.unquote(frag) not in tc.ids:
                    broken.append(f"{p.relative_to(SITE)} -> {link} (missing #{frag})")
    for b in sorted(set(broken)):
        print("BROKEN " + b)
    if "--external" in sys.argv:
        bad = 0
        for url in sorted(external):
            try:
                req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "field-manual-link-check"})
                urllib.request.urlopen(req, timeout=10)
            except Exception:  # noqa: BLE001
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "field-manual-link-check"})
                    urllib.request.urlopen(req, timeout=10)
                except Exception as e:  # noqa: BLE001
                    bad += 1
                    print(f"WARN external {url}: {e}")
        print(f"external: {len(external)} checked, {bad} warnings")
    print(f"check_links: {len(pages)} pages, {len(set(broken))} broken internal links, {len(external)} external links")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
