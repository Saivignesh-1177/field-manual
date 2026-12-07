"""Build everything: spreadsheets, Word templates, PDF cheat sheets, the site, then lint and link check.

Usage: python tools/build_all.py [--skip-pdf] [--no-verify]
The site is built after dist/ so it can publish the downloads. Every step runs even if an
earlier one fails; the exit code is non-zero if any step failed.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


def main() -> int:
    steps = [["build_xlsx.py"] + (["--no-verify"] if "--no-verify" in sys.argv else []), ["build_docx.py"]]
    if "--skip-pdf" not in sys.argv:
        steps.append(["build_pdf.py"])
    steps += [["build_site.py"], ["lint.py"], ["check_links.py"]]
    results = []
    for step in steps:
        t = time.time()
        print(f"== {step[0]}", flush=True)
        rc = subprocess.call([sys.executable, str(TOOLS / step[0])] + step[1:], cwd=TOOLS.parent)
        results.append((step[0], rc, time.time() - t))
    print("\n== summary")
    for name, rc, sec in results:
        print(f"  {'ok  ' if rc == 0 else 'FAIL'} {name:18s} {sec:6.1f}s")
    return 1 if any(rc for _, rc, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
