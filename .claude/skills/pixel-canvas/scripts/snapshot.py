#!/usr/bin/env python3
"""
snapshot.py: render a Pixel Canvas page to PNG with headless Chrome, so you can look at your result.

  python3 snapshot.py scene.html --out shot.png
  python3 snapshot.py scene.html --out grid.png --variants "hour=12" "hour=17.6&theme=1" "hour=23&weather=snow"

Any engine state key can be set in a variant (hour, theme, wind, lightA, relight, zoom, dither, sat, weather, seed...).
The panel and hint are hidden unless you pass --panel. Several variants are combined into one contact sheet.
Exits with an error message if no Chrome/Chromium is found: then open the page in a browser instead.
"""
import argparse, os, shutil, subprocess, sys, tempfile

CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
]

def find_chrome():
    for c in CANDIDATES:
        if os.path.exists(c):
            return c
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"):
        p = shutil.which(n)
        if p:
            return p
    return None

def shoot(chrome, page, query, out, size, wait_ms):
    url = "file://" + os.path.abspath(page) + "?" + query
    with tempfile.TemporaryDirectory() as prof:
        cmd = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
               f"--user-data-dir={prof}", f"--window-size={size}", f"--virtual-time-budget={wait_ms}", f"--screenshot={out}", url]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not os.path.exists(out):
        sys.exit(f"screenshot failed:\n{r.stderr[-1500:]}")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page")
    ap.add_argument("--out", required=True)
    ap.add_argument("--variants", nargs="*", default=[""], help="query strings, one per shot")
    ap.add_argument("--size", default="1280,800")
    ap.add_argument("--wait", type=int, default=3500, help="virtual ms to let the scene settle and animate")
    ap.add_argument("--panel", action="store_true", help="keep the control panel visible")
    a = ap.parse_args()
    chrome = find_chrome()
    if not chrome:
        sys.exit("no Chrome/Chromium found: open the HTML in a browser (or a browser tool) to check it visually")
    base = "" if a.panel else "ui=0"
    shots = []
    tmp = tempfile.mkdtemp()
    for i, v in enumerate(a.variants or [""]):
        q = "&".join(x for x in (base, v) if x)
        p = os.path.join(tmp, f"s{i}.png") if len(a.variants) > 1 else a.out
        shoot(chrome, a.page, q, p, a.size, a.wait)
        shots.append(p)
    if len(shots) > 1:
        from PIL import Image, ImageDraw
        ims = [Image.open(p).convert("RGB") for p in shots]
        w, h = ims[0].size
        cols = 2 if len(ims) <= 4 else 3
        rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (w * cols, h * rows), "white")
        d = ImageDraw.Draw(sheet)
        for i, (im, v) in enumerate(zip(ims, a.variants)):
            x, y = (i % cols) * w, (i // cols) * h
            sheet.paste(im, (x, y))
            d.text((x + 12, y + 10), v or "default", fill=(30, 30, 40))
        sheet.save(a.out)
    print(a.out)

if __name__ == "__main__":
    main()
