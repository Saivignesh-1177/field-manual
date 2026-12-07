"""Capture review screenshots of the built site at 1440, 720 and 390 widths, light and dark.

Usage: python tools/screenshots.py <output-dir> [--quick]
Needs playwright with chromium. Reads site/ over file://, so no server is required.
Also reports console errors and horizontal overflow per page. --quick shoots the light theme at 1440 only.
"""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fm_common as fm  # noqa: E402

SITE = Path(__file__).resolve().parent.parent / "site"

# name, url, action, full page
SHOTS = [
    ("landing", "index.html", None, False),
    ("landing-full", "index.html", None, True),
    ("role", "roles/cloud-security-engineer/index.html", None, False),
    ("runbook", "roles/soc-analyst/runbooks/cloud-privilege-escalation.html", "steps", False),
    ("runbook-callouts", "roles/information-security-analyst/runbooks/lost-device.html", "warn", False),
    ("cheatsheet", "roles/cloud-security-engineer/cheatsheet.html", "qrc", False),
    ("zonemap", "map.html", "click_cell", False),
    ("tool-risk", "tools/risk.html", None, False),
    ("tool-vuln-sla", "tools/vuln-sla.html", "vuln", False),
    ("tool-raci", "tools/raci.html", "raci", False),
    ("tool-plan", "tools/plan.html#grc-analyst", None, False),
    ("tool-template-filler", "tools/template-filler.html#security-exception", None, False),
    ("search", "index.html", "search", False),
]
CORE = {"runbook-callouts", "landing", "landing-full", "role", "runbook", "cheatsheet", "zonemap", "tool-risk", "tool-vuln-sla"}


def act(page, action):
    if action == "click_cell":
        page.click('.zcell[data-r="3"][data-z="4"]')
    elif action == "steps":
        page.evaluate("document.querySelector('#steps') && document.querySelector('#steps').scrollIntoView()")
    elif action == "warn":
        page.evaluate("(document.querySelector('.callout.warning, li.warning') || document.body).scrollIntoView({block: 'center'})")
    elif action == "qrc":
        page.evaluate("document.querySelector('.qrc').scrollIntoView()")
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
    page.wait_for_timeout(300)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quick = "--quick" in sys.argv
    out = Path(args[0] if args else "shots")
    out.mkdir(parents=True, exist_ok=True)
    problems = []
    sizes = [(1440, 900)] if quick else [(1440, 900), (720, 1000), (390, 844)]
    themes = ["light"] if quick else ["light", "dark"]
    with sync_playwright() as p:
        b = fm.launch_chromium(p)
        for theme in themes:
            for width, height in sizes:
                ctx = b.new_context(viewport={"width": width, "height": height}, device_scale_factor=1, color_scheme=theme)
                ctx.add_init_script(f"try{{localStorage.setItem('fm-theme','{theme}')}}catch(e){{}}")
                page = ctx.new_page()
                errors = []
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: errors.append(str(e)))
                for name, url, action, full in SHOTS:
                    if theme == "dark" and name not in CORE:
                        continue
                    errors.clear()
                    page.goto((SITE / url.split("#")[0]).as_uri() + ("#" + url.split("#")[1] if "#" in url else ""))
                    page.wait_for_timeout(350)
                    if action:
                        act(page, action)
                    sw = page.evaluate("document.documentElement.scrollWidth")
                    if sw > width + 1:
                        culprits = page.evaluate("""(w) => Array.from(document.querySelectorAll('body *')).filter(e => {
                            const r = e.getBoundingClientRect(); if (r.right <= w + 1 || r.width === 0) return false;
                            for (let p = e.parentElement; p; p = p.parentElement) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'hidden' || o === 'scroll') return false; }
                            return true; }).slice(0, 4).map(e => e.tagName + '.' + e.className + ' ' + Math.round(e.getBoundingClientRect().right))""", width)
                        problems.append(f"{name}@{width}/{theme}: horizontal overflow {sw}px {culprits}")
                    if errors:
                        problems.append(f"{name}@{width}/{theme}: console errors {errors[:3]}")
                    f = out / f"{name}-{width}-{theme}.png"
                    page.screenshot(path=str(f), full_page=full)
                    print(f)
                ctx.close()
        b.close()
    for pr in problems:
        print("PROBLEM", pr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
