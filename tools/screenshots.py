"""Capture review screenshots of the built site at 1440 and 390 widths.

Usage: python tools/screenshots.py <output-dir>
Needs playwright with chromium. Reads site/ over file://, so no server is required.
Also reports console errors and horizontal overflow per page.
"""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fm_common as fm  # noqa: E402

SITE = Path(__file__).resolve().parent.parent / "site"

SHOTS = [
    ("landing", "index.html", None, True),
    ("zonemap", "map.html", "click_cell", False),
    ("role", "roles/soc-analyst/index.html", None, False),
    ("cheatsheet", "roles/soc-analyst/cheatsheet.html", None, False),
    ("tool-risk", "tools/risk.html", None, True),
    ("tool-vuln-sla", "tools/vuln-sla.html", "vuln", True),
    ("tool-raci", "tools/raci.html", "raci", True),
    ("tool-plan", "tools/plan.html#grc-analyst", None, True),
    ("tool-template-filler", "tools/template-filler.html#security-exception", None, False),
    ("search", "index.html", "search", False),
    ("landing-light", "index.html", "light", False),
]


def act(page, action):
    if action == "click_cell":
        page.click('.zcell[data-r="3"][data-z="4"]')
    elif action == "vuln":
        page.click('#vuln-inputs .seg button:has-text("Yes")')
        page.fill("#v-cvss", "9.1")
        page.dispatch_event("#v-cvss", "input")
    elif action == "raci":
        page.once("dialog", lambda d: d.accept())
        page.click("#raci-example")
    elif action == "search":
        page.keyboard.press("Control+k")
        page.wait_for_timeout(400)
        page.fill("#search-input", "mfa fatigue")
        page.dispatch_event("#search-input", "input")
    elif action == "light":
        page.click("#theme-toggle")
    page.wait_for_timeout(300)


def main() -> int:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "shots")
    out.mkdir(parents=True, exist_ok=True)
    problems = []
    with sync_playwright() as p:
        b = fm.launch_chromium(p)
        for width, height in ((1440, 900), (390, 844)):
            ctx = b.new_context(viewport={"width": width, "height": height}, device_scale_factor=1, color_scheme="dark")
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            for name, url, action, full in SHOTS:
                errors.clear()
                page.goto((SITE / url.split("#")[0]).as_uri() + ("#" + url.split("#")[1] if "#" in url else ""))
                page.evaluate("localStorage.clear()")
                page.reload()
                page.wait_for_timeout(250)
                if action:
                    act(page, action)
                sw = page.evaluate("document.documentElement.scrollWidth")
                if sw > width + 1:
                    culprits = page.evaluate("""(w) => Array.from(document.querySelectorAll('body *')).filter(e => {
                        const r = e.getBoundingClientRect(); if (r.right <= w + 1 || r.width === 0) return false;
                        for (let p = e.parentElement; p; p = p.parentElement) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'hidden' || o === 'scroll') return false; }
                        return true; }).slice(0, 4).map(e => e.tagName + '.' + e.className + ' ' + Math.round(e.getBoundingClientRect().right))""", width)
                    problems.append(f"{name}@{width}: horizontal overflow {sw}px {culprits}")
                if errors:
                    problems.append(f"{name}@{width}: console errors {errors[:3]}")
                f = out / f"{name}-{width}.png"
                page.screenshot(path=str(f), full_page=full)
                print(f)
            ctx.close()
        b.close()
    for pr in problems:
        print("PROBLEM", pr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
