#!/usr/bin/env python3
"""Render a .drawio file to PNG with the official diagrams.net viewer in headless Chrome.

    drawio_preview.py docs/architecture/architecture.drawio [out.png] [--page N]

Use it to check what people will see when they open the file in diagrams.net. Writes <name>.drawio.png next to
the input by default. Needs Chrome, Chromium or Edge and network access (the viewer script loads from
viewer.diagrams.net). Standard library only.
"""
import argparse
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from archdiagram import find_chrome  # noqa: E402

VIEWER_JS = "https://viewer.diagrams.net/js/viewer-static.min.js"


def page_size(xml, page):
    """Extent of the chosen page from its cell geometries."""
    pages = re.findall(r"<diagram\b.*?</diagram>", xml, flags=re.S) or [xml]
    body = pages[min(page, len(pages) - 1)]
    w = h = 400.0
    for g in re.finditer(r"<mxGeometry\b([^>]*)", body):
        a = dict(re.findall(r'(\w+)="([^"]*)"', g.group(1)))
        try:
            w = max(w, float(a.get("x", 0)) + float(a.get("width", 0)))
            h = max(h, float(a.get("y", 0)) + float(a.get("height", 0)))
        except ValueError:
            continue
    for px, py in re.findall(r'<mxPoint x="([-\d.]+)" y="([-\d.]+)"', body):
        w, h = max(w, float(px)), max(h, float(py))
    return int(w + 40), int(h + 40)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("drawio")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--page", type=int, default=0, help="page index for multi-page files (default 0)")
    ap.add_argument("--scale", type=float, default=1.5)
    a = ap.parse_args()

    src = pathlib.Path(a.drawio)
    out = pathlib.Path(a.out or f"{src}.png").resolve()
    xml = src.read_text(encoding="utf-8")
    W, H = page_size(xml, a.page)
    chrome = find_chrome()
    if not chrome:
        sys.exit("no Chrome/Chromium/Edge found; set CHROME_PATH")
    cfg = json.dumps({"xml": xml, "page": a.page, "toolbar": "", "nav": False, "resize": False, "border": 20})
    tmp = pathlib.Path(tempfile.mkdtemp())
    pg = tmp / "view.html"
    pg.write_text('<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#fff}'
                  f'</style></head><body><div class="mxgraph" data-mxgraph="{html.escape(cfg, quote=True)}"></div>'
                  f'<script src="{VIEWER_JS}"></script></body></html>', encoding="utf-8")
    cmd = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={a.scale}",
           "--virtual-time-budget=15000", f"--screenshot={out}", f"--window-size={W},{H}",
           f"--user-data-dir={tmp / 'profile'}", pg.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode != 0 or not out.exists():
        sys.exit("Chrome failed: " + r.stderr[-400:])
    print(f"{out}  ({W}x{H} at {a.scale:g}x)")


if __name__ == "__main__":
    main()
