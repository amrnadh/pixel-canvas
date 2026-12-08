#!/usr/bin/env python3
"""
build.py: assemble a single self-contained Pixel Canvas HTML page.

Sprite scene (from pixelize.py):
  python3 build.py --asset out/asset.json --config config.json --out scene.html
Procedural scene (your own window.SCENE):
  python3 build.py --scene my-scene.js [--config config.json] --out scene.html

config.json (all optional) for sprite scenes:
  {
    "title": "Parrot", "hint": "<b>Brush</b> the feathers · <b>click</b> to ruffle",
    "motion": [ {"type": "sway", "amount": 0.6, "anchor": "bottom"},
                {"type": "flutter", "amount": 0.8, "materials": {"red": 1, "white": 0.4}} ],
    "shed":   {"materials": ["red"], "kind": "flutter", "size": 3, "rate": 0.3, "burst": 5},
    "themes": [ {"name": "Day", "color": "#e33"}, {"name": "Neon", "color": "#f0f", "xf": {"*": {"hue": 40, "sat": 1.3}}} ],
    "defaults": {"wind": 0.2, "hour": 17.6}
  }
Material selectors are names from pixelize's summary (e.g. "red", "green-2") or indices.
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, "..", "assets", "engine.html")
MOTIONS = {"sway", "bob", "wobble", "flutter", "flicker", "ripple", "float", "shimmer"}
ANCHORS = {"bottom", "top", "left", "right", "center", "none"}

def check_config(cfg, asset):
    warn = []
    names = [m["name"] for m in asset["materials"]] if asset else []
    def sel_ok(s):
        return isinstance(s, int) and 0 <= s < len(names) or (isinstance(s, str) and (s in names or s.isdigit()))
    for m in cfg.get("motion", []):
        if m.get("type") not in MOTIONS:
            warn.append(f"motion type {m.get('type')!r} unknown (use {sorted(MOTIONS)})")
        if m.get("anchor", "bottom") not in ANCHORS:
            warn.append(f"anchor {m.get('anchor')!r} unknown (use {sorted(ANCHORS)})")
        sels = m.get("materials") or {}
        for s in (sels if isinstance(sels, list) else sels.keys()):
            if asset and not sel_ok(s):
                warn.append(f"motion material {s!r} not in {names}")
    for s in (cfg.get("shed") or {}).get("materials", []):
        if asset and not sel_ok(s):
            warn.append(f"shed material {s!r} not in {names}")
    for t in cfg.get("themes", []):
        for s in list((t.get("ramps") or {}).keys()) + [k for k in (t.get("xf") or {}).keys() if k != "*"]:
            if asset and not sel_ok(s):
                warn.append(f"theme {t.get('name')!r} material {s!r} not in {names}")
    return warn

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--asset")
    ap.add_argument("--config")
    ap.add_argument("--scene", help="JS file that sets window.SCENE (procedural scenes)")
    ap.add_argument("--title")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if not a.asset and not a.scene:
        sys.exit("need --asset (sprite scene) or --scene (procedural scene)")

    html = open(ENGINE, encoding="utf-8").read()
    asset = json.load(open(a.asset)) if a.asset else None
    cfg = json.load(open(a.config)) if a.config else {}
    for w in check_config(cfg, asset):
        print("warning:", w, file=sys.stderr)
    scene = open(a.scene, encoding="utf-8").read() if a.scene else ""
    title = a.title or cfg.get("title") or (asset or {}).get("name") or "Pixel Canvas"

    safe = lambda s: s.replace("</", "<\\/")
    html = html.replace("/*__ASSET__*/null", safe(json.dumps(asset, separators=(",", ":"))) if asset else "null", 1)
    html = html.replace("/*__CONFIG__*/{}", safe(json.dumps(cfg)), 1)
    html = html.replace("/*__SCENE__*/", safe(scene), 1)
    html = html.replace("__TITLE__", re.sub(r"[<>&]", "", title), 1)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, "w", encoding="utf-8").write(html)
    print(f"wrote {a.out} ({len(html) // 1024} KB)")

if __name__ == "__main__":
    main()
