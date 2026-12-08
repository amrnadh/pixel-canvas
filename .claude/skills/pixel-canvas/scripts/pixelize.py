#!/usr/bin/env python3
"""
pixelize.py: turn an image into a relightable pixel-art asset for the Pixel Canvas engine.

The output is not a flat downscale. Every art pixel keeps:
  * a material (a hue family such as "red feathers" or "dark bark") with its own hand-style ramp, dark to light
  * a fractional tone inside that ramp, so the engine can dither, re-grade and relight it
  * an estimated surface normal and height, so light direction and depth can change at runtime
  * flags (bit 0 = outline pixel)

Usage:
  python3 pixelize.py INPUT --out DIR [--height 120] [--materials auto] [--tones 7]
                        [--bg auto|alpha|keep|#hex] [--outline selout|dark|none]
                        [--palette pico8|gameboy|hex,hex,...|file.hex] [--max-colors N]

Writes DIR/asset.json, DIR/preview.png (1x), DIR/preview@6x.png, DIR/palette.png, DIR/mask.png,
and prints a JSON summary (materials, sizes, light angle) for choosing motion and themes.
Needs: numpy, scipy, Pillow. scikit-learn is used if present (better clustering), otherwise numpy k-means.
"""
import argparse, base64, json, math, os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage as ndi

PALETTES = {
    "pico8": "000000 1d2b53 7e2553 008751 ab5236 5f574f c2c3c7 fff1e8 ff004d ffa300 ffec27 00e436 29adff 83769c ff77a8 ffccaa",
    "gameboy": "0f380f 306230 8bac0f 9bbc0f",
    "mono": "000000 555555 aaaaaa ffffff",
}

# ---------------------------------------------------------------- colour maths (sRGB <-> OKLab)
def s2l(c):
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def l2s(c):
    c = np.clip(c, 0, 1)
    return np.clip(np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055) * 255, 0, 255)

def lin_to_ok(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    l = np.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = np.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = np.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return np.stack([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s], -1)

def ok_to_lin(lab):
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return np.stack([4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
                     -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                     -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s], -1)

def ok_to_hex(lab):
    rgb = l2s(ok_to_lin(np.asarray(lab, dtype=np.float64)))
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in rgb)

def hex_to_ok(h):
    h = h.strip().lstrip("#")
    rgb = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)
    return lin_to_ok(s2l(rgb))

# ---------------------------------------------------------------- clustering
def kmeans(X, k, iters=30, seed=0, w=None):
    try:
        from sklearn.cluster import KMeans
        km = KMeans(n_clusters=k, n_init=4, random_state=seed).fit(X, sample_weight=w)
        return km.cluster_centers_, km.labels_, km.inertia_
    except Exception:
        rng = np.random.default_rng(seed)
        C = X[rng.choice(len(X), k, replace=False)]
        for _ in range(iters):
            d = ((X[:, None, :] - C[None]) ** 2).sum(-1)
            lab = d.argmin(1)
            for j in range(k):
                if (lab == j).any():
                    C[j] = X[lab == j].mean(0)
        d = ((X[:, None, :] - C[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        return C, lab, d.min(1).sum()

def kmeans1d(v, k, iters=40):
    """1D k-means on lightness, initialised on quantiles, returns sorted centres."""
    c = np.quantile(v, np.linspace(0.04, 0.97, k))
    for _ in range(iters):
        lab = np.abs(v[:, None] - c[None]).argmin(1)
        for j in range(k):
            if (lab == j).any():
                c[j] = v[lab == j].mean()
    return np.sort(c)

# ---------------------------------------------------------------- naming
def colour_name(lab):
    L, a, b = lab
    C = math.hypot(a, b)
    h = (math.degrees(math.atan2(b, a)) + 360) % 360
    if C < 0.035:
        return "black" if L < 0.3 else "white" if L > 0.86 else "grey"
    if L < 0.52 and 30 <= h < 110 and C < 0.14:
        return "brown"
    for lim, name in [(20, "pink"), (45, "red"), (70, "orange"), (110, "yellow"), (160, "lime"),
                      (195, "green"), (230, "teal"), (275, "blue"), (320, "purple"), (350, "magenta"), (361, "pink")]:
        if h < lim:
            return name
    return "colour"

# ---------------------------------------------------------------- pipeline
def load(path, max_side=1100):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
    s = max(im.size) / max_side
    if s > 1:
        im = im.resize((round(im.size[0] / s), round(im.size[1] / s)), Image.LANCZOS)
    a = np.asarray(im).astype(np.float64)
    return a[..., :3], a[..., 3] / 255.0

def find_mask(rgb, alpha, mode, tol, log, drop_shadow=False):
    H, W = alpha.shape
    if mode == "keep":
        return np.ones((H, W), bool)
    if mode == "alpha" or (mode == "auto" and (alpha < 0.98).mean() > 0.01):
        log("background: using the image's alpha channel")
        return alpha > 0.5
    lab = lin_to_ok(s2l(rgb))
    ring = max(2, int(min(H, W) * 0.02))
    border = np.zeros((H, W), bool)
    border[:ring] = border[-ring:] = True
    border[:, :ring] = border[:, -ring:] = True
    if mode.startswith("#"):
        centres = hex_to_ok(mode)[None]
        log(f"background: colour {mode}")
    else:
        B = lab[border]
        k = int(min(4, max(1, len(np.unique(np.round(B, 2), axis=0)))))
        C, labels, _ = kmeans(B, k)
        share = np.bincount(labels, minlength=k) / len(labels)
        main = share.argmax()
        # background = the dominant border colour, plus border colours close to it or almost as common
        # a background colour runs along several sides; a subject that touches the frame usually covers one or two
        sides = [np.zeros((H, W), bool) for _ in range(4)]
        sides[0][:ring] = True; sides[1][-ring:] = True; sides[2][:, :ring] = True; sides[3][:, -ring:] = True
        lab_full = np.full((H, W), -1); lab_full[border] = labels
        def n_sides(j):
            return sum(((lab_full == j) & sd).sum() > 0.3 * sd.sum() for sd in sides)
        keep = [j for j in range(k) if j == main or (share[j] > 0.25 and n_sides(j) >= 2) or np.linalg.norm(C[j] - C[main]) < tol * 1.6]
        centres = np.unique(np.round(C[keep], 3), axis=0)
        log(f"background: {len(keep)} border colour(s), {', '.join(ok_to_hex(c) for c in centres)}")
    d = np.min(np.linalg.norm(lab[:, :, None, :] - centres[None, None], axis=-1), axis=-1)
    cand = d < tol
    lbl, _ = ndi.label(cand)
    touching = np.unique(lbl[border & cand])
    bg = np.isin(lbl, touching[touching > 0])
    if drop_shadow:
        # a soft cast shadow: same neutral colour as the background, only darker, and touching it
        bgL = centres[:, 0].max()
        C = np.hypot(lab[..., 1], lab[..., 2]) - np.hypot(centres[:, 1], centres[:, 2]).min()
        shade = (C < 0.035) & (lab[..., 0] < bgL - 0.05) & (lab[..., 0] > bgL - 0.42)
        lbl2, _ = ndi.label(bg | shade)
        t2 = np.unique(lbl2[border & (bg | shade)])
        grown = np.isin(lbl2, t2[t2 > 0])
        log(f"drop shadow: removed {(grown & ~bg).mean():.1%} of the frame")
        bg = grown
    mask = ~bg
    refined = grabcut_refine(rgb, bg, border, lab, centres, tol, log)
    if refined is not None:
        mask = refined
    mask = ndi.binary_opening(mask, iterations=2)
    mask = ndi.binary_fill_holes(mask)
    lbl, n = ndi.label(mask)
    if n:
        sizes = ndi.sum(mask, lbl, range(1, n + 1))
        mask = np.isin(lbl, 1 + np.where(sizes >= sizes.max() * 0.03)[0])
    cov = mask.mean()
    if cov > 0.97 or cov < 0.02:
        log(f"background: could not separate a subject (coverage {cov:.0%}); keeping the full frame. "
            "Pass --bg keep, --bg '#hex', or --mask to control this.")
        return np.ones((H, W), bool)
    return mask

def grabcut_refine(rgb, bg, border, lab, centres, tol, log):
    """If OpenCV is installed, refine the flood-fill guess with GrabCut (colour models + edges).
    Busy or out-of-focus photo backgrounds need this; plain studio backgrounds do not."""
    try:
        import cv2
    except Exception:
        log("background: OpenCV not installed, using flood fill only (pip install opencv-python-headless for photos)")
        return None
    H, W = bg.shape
    s = min(1.0, 420 / max(H, W))
    small = lambda a, interp: cv2.resize(a, (max(8, int(W * s)), max(8, int(H * s))), interpolation=interp)
    img = small(np.clip(rgb, 0, 255).astype(np.uint8)[..., ::-1].copy(), cv2.INTER_AREA)
    d = np.min(np.linalg.norm(lab[:, :, None, :] - centres[None, None], axis=-1), axis=-1)
    gc = np.full(bg.shape, cv2.GC_PR_FGD, np.uint8)
    gc[bg] = cv2.GC_PR_BGD
    gc[bg & (d < tol * 0.6)] = cv2.GC_BGD                       # confidently background-coloured and connected to the border
    gc[border & bg] = cv2.GC_BGD
    yy, xx = np.mgrid[0:H, 0:W]
    centre = (np.abs(yy / H - 0.5) < 0.12) & (np.abs(xx / W - 0.5) < 0.12) & ~bg
    gc[centre] = cv2.GC_FGD
    gcs = small(gc, cv2.INTER_NEAREST)
    if not ((gcs == cv2.GC_BGD).any() and ((gcs == cv2.GC_FGD) | (gcs == cv2.GC_PR_FGD)).any()):
        return None
    bgm, fgm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(img, gcs, None, bgm, fgm, 5, cv2.GC_INIT_WITH_MASK)
    except Exception as e:
        log(f"background: GrabCut failed ({e}); using flood fill")
        return None
    m = ((gcs == cv2.GC_FGD) | (gcs == cv2.GC_PR_FGD)).astype(np.uint8) * 255
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR) > 127
    log("background: refined with GrabCut")
    return m

def downscale(rgb, mask, th, max_w):
    ys, xs = np.where(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb, mask = rgb[y0:y1, x0:x1], mask[y0:y1, x0:x1]
    h, w = mask.shape
    s = min(th / h, max_w / w)
    tw, tht = max(4, round(w * s)), max(4, round(h * s))
    lin = s2l(rgb) * mask[..., None]                     # premultiplied linear light: no background fringe
    def rs(ch):
        return np.asarray(Image.fromarray(ch.astype(np.float32), "F").resize((tw, tht), Image.BOX))
    cov = rs(mask.astype(np.float64))
    out = np.stack([rs(lin[..., i]) for i in range(3)], -1) / np.maximum(cov, 1e-4)[..., None]
    return np.clip(out, 0, 1), cov > 0.5

def sharpen_L(lab, mask, amount):
    if amount <= 0:
        return lab
    L = lab[..., 0]
    blur = ndi.gaussian_filter(np.where(mask, L, 0), 0.9) / np.maximum(ndi.gaussian_filter(mask.astype(float), 0.9), 1e-4)
    lab = lab.copy()
    lab[..., 0] = np.where(mask, np.clip(L + (L - blur) * amount, 0, 1), L)
    return lab

def choose_materials(lab, mask, k_req, log):
    P = lab[mask]
    X = np.stack([P[:, 1], P[:, 2], P[:, 0] * 0.32], -1)     # cluster mostly by hue/chroma, a little by lightness
    rng = np.random.default_rng(1)
    S = X[rng.choice(len(X), min(len(X), 6000), replace=False)]
    if k_req:
        k = k_req
    else:
        prev, k = None, 1
        for kk in range(1, 9):
            C, lab_s, inert = kmeans(S, kk)
            share = np.bincount(lab_s, minlength=kk) / len(lab_s)
            if prev is not None and (inert > prev * 0.72 or share.min() < 0.025):
                break
            prev, k = inert, kk
        k = max(2, k)
    C, _, _ = kmeans(S, k)
    d = ((X[:, None, :] - C[None]) ** 2).sum(-1)
    labels = np.full(mask.shape, 255, np.uint8)
    labels[mask] = d.argmin(1)
    log(f"materials: {k}")
    return labels, k

def majority_filter(labels, mask, passes=1):
    for _ in range(passes):
        out = labels.copy()
        H, W = labels.shape
        pad = np.pad(labels, 1, constant_values=255)
        neigh = np.stack([pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx], -1)
        for y, x in zip(*np.where(mask)):
            n = neigh[y, x]
            n = n[n != 255]
            if len(n) < 5:
                continue
            vals, cnt = np.unique(n, return_counts=True)
            if labels[y, x] not in vals or cnt[vals == labels[y, x]][0] <= 1:
                if cnt.max() >= 5:
                    out[y, x] = vals[cnt.argmax()]
        labels = out
    return labels

def build_ramps(lab, labels, k, tones, max_colors, hue_shift, sat, contrast):
    mats = []
    total = (labels != 255).sum()
    shares = np.array([(labels == j).sum() / total for j in range(k)])
    if max_colors:
        budget = np.maximum(3, np.round(shares / shares.sum() * max_colors)).astype(int)
        while budget.sum() > max_colors and budget.max() > 3:
            budget[budget.argmax()] -= 1
    for j in range(k):
        sel = labels == j
        P = lab[sel]
        T = int(min(8, budget[j] if max_colors else tones))
        Lc = kmeans1d(P[:, 0], T)
        # keep steps readable: merge tones closer than 0.035 in lightness
        keep = [Lc[0]]
        for v in Lc[1:]:
            if v - keep[-1] > 0.035:
                keep.append(v)
        Lc = np.array(keep)
        if len(Lc) < 3:                                   # flat material: give it a small ramp anyway
            m = Lc.mean()
            Lc = np.array([m - 0.08, m, m + 0.07])
        mid = Lc.mean()
        Lc = np.clip(mid + (Lc - mid) * contrast, 0.04, 0.985)
        T = len(Lc)
        lab_ = np.abs(P[:, 0][:, None] - Lc[None]).argmin(1)
        ramp = []
        base_ab = np.median(P[:, 1:], 0)
        base_h = math.atan2(base_ab[1], base_ab[0])
        for t in range(T):
            ab = P[lab_ == t, 1:].mean(0) if (lab_ == t).any() else base_ab
            a, b = ab
            C = math.hypot(a, b) * sat
            h = math.atan2(b, a) if C > 0.02 else base_h
            # hue shifting, the pixel-art way: shadows lean cool, highlights lean warm; chroma peaks mid-ramp
            u = t / max(1, T - 1)
            shift = hue_shift * math.radians(14) * (0.5 - u) * 2
            cool, warm = math.radians(265), math.radians(95)
            target = cool if u < 0.5 else warm
            dh = math.atan2(math.sin(target - h), math.cos(target - h))
            h += max(-abs(shift), min(abs(shift), dh))
            C *= 0.8 + 0.4 * math.sin(math.pi * (0.15 + 0.7 * u))
            ramp.append([Lc[t], math.cos(h) * C, math.sin(h) * C])
        ramp = np.array(ramp)
        mats.append({"L": Lc, "ramp_ok": ramp, "share": float(shares[j]), "centre": np.median(P, 0)})
    return mats

def snap_palette(mats, pal_ok):
    for m in mats:
        R = m["ramp_ok"]
        d = ((R[:, None, :] - pal_ok[None]) ** 2 * np.array([2.0, 1, 1])).sum(-1)
        idx = d.argmin(1)
        uniq = []
        for i in idx:
            if not uniq or uniq[-1] != i:
                uniq.append(i)
        snapped = pal_ok[uniq]
        order = np.argsort(snapped[:, 0])
        m["ramp_ok"] = snapped[order]
        m["L"] = m["ramp_ok"][:, 0]
    return mats

def tone_of(L, Lc):
    j = np.clip(np.searchsorted(Lc, L) - 1, 0, len(Lc) - 2)
    lo, hi = Lc[j], Lc[j + 1]
    return np.clip(j + (L - lo) / np.maximum(hi - lo, 1e-4), 0, len(Lc) - 1)

def despeckle(mat, tone, mask, mats):
    """Remove low-contrast orphan pixels (noise) but keep high-contrast single pixels (eye glints, sparkles)."""
    H, W = mask.shape
    q = np.where(mask, np.round(tone), -1).astype(int)
    out_t = tone.copy()
    for y, x in zip(*np.where(mask)):
        nb = [(y + dy, x + dx) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) if 0 <= y + dy < H and 0 <= x + dx < W and mask[y + dy, x + dx]]
        if len(nb) < 3:
            continue
        pairs = [(mat[p], q[p]) for p in nb]
        me = (mat[y, x], q[y, x])
        if me in pairs:
            continue
        vals, cnt = np.unique(np.array(pairs), axis=0, return_counts=True)
        best = vals[cnt.argmax()]
        if cnt.max() >= 3 and best[0] == me[0] and abs(best[1] - me[1]) <= 2:
            out_t[y, x] = best[1]
    return out_t

def normals_and_height(mask, L, relief, full):
    H, W = mask.shape
    if full:
        dome = np.ones((H, W)) * 0.5
    else:
        dist = ndi.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]
        dome = np.sqrt(dist / max(1, dist.max()))
    Ls = ndi.gaussian_filter(np.where(mask, L, L[mask].mean() if mask.any() else 0), 1.0)
    Ln = (Ls - Ls[mask].min()) / max(1e-4, np.ptp(Ls[mask]))
    hgt = ndi.gaussian_filter(dome, 1.2) * 0.7 + Ln * 0.3
    gy, gx = np.gradient(hgt * relief * max(H, W) * 0.08)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n, hgt, dome

def estimate_light(n, L, mask):
    """Least squares: lightness ~ a + bx*nx + by*ny. The fitted direction is where the light comes from."""
    sel = mask & (n[..., 2] < 0.995)
    if sel.sum() < 30:
        return np.array([-0.45, -0.55, 0.7]), 135
    A = np.stack([np.ones(sel.sum()), n[..., 0][sel], n[..., 1][sel]], -1)
    coef, *_ = np.linalg.lstsq(A, L[sel], rcond=None)
    lx, ly = coef[1], coef[2]
    r2 = 1 - ((A @ coef - L[sel]) ** 2).sum() / max(1e-9, ((L[sel] - L[sel].mean()) ** 2).sum())
    if math.hypot(lx, ly) < 1e-3 or r2 < 0.04:      # shading does not follow the shape: assume classic top-left key light
        lx, ly = -0.55, -0.6
    ang = (math.degrees(math.atan2(-ly, lx)) + 360) % 360
    v = np.array([lx, ly, 0])
    v = v / np.linalg.norm(v) * 0.8
    v[2] = 0.6
    return v / np.linalg.norm(v), round(ang)

def render_preview(mat, tone, flags, mats, dither=0.5):
    H, W = mat.shape
    out = np.zeros((H, W, 4), np.uint8)
    B = (np.array([0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]) / 16 - 0.47).reshape(4, 4)
    for y in range(H):
        for x in range(W):
            m = mat[y, x]
            if m == 255:
                continue
            R = mats[m]["hex"]
            v = tone[y, x] + (0 if flags[y, x] & 1 else B[y & 3, x & 3] * dither)
            q = int(min(len(R) - 1, max(0, round(v))))
            h = R[q].lstrip("#")
            out[y, x] = [int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255]
    return Image.fromarray(out, "RGBA")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--out", default="pixel-out")
    ap.add_argument("--name")
    ap.add_argument("--height", type=int, default=120, help="art height in pixels (detail vs chunkiness). 48-80 chunky, 96-140 detailed, 160+ very fine")
    ap.add_argument("--max-width", type=int, default=0, help="cap art width (default 1.6 x height)")
    ap.add_argument("--materials", type=int, default=0, help="number of hue families (0 = auto)")
    ap.add_argument("--tones", type=int, default=7, help="tones per ramp (3-8)")
    ap.add_argument("--max-colors", type=int, default=0, help="total colour budget across all ramps")
    ap.add_argument("--palette", default="", help="snap to a fixed palette: pico8, gameboy, mono, 'hex,hex,...' or a .hex/.txt file")
    ap.add_argument("--bg", default="auto", help="auto | alpha | keep | #rrggbb (background colour to remove)")
    ap.add_argument("--bg-tol", type=float, default=0.085, help="OKLab distance treated as background (raise for noisy backgrounds)")
    ap.add_argument("--drop-shadow", action="store_true", help="also remove a soft grey cast shadow around the subject")
    ap.add_argument("--smooth", type=float, default=0.85, help="0-1: flatten photo texture inside each material before quantising (higher = cleaner, more 'drawn')")
    ap.add_argument("--mask", help="optional mask image (white = subject); overrides --bg")
    ap.add_argument("--crop", help="x0,y0,x1,y1 as fractions of the image, applied first")
    ap.add_argument("--outline", default="selout", choices=["selout", "dark", "none"])
    ap.add_argument("--hue-shift", type=float, default=0.6, help="0 = natural ramps, 1 = strong cool shadows / warm lights")
    ap.add_argument("--sat", type=float, default=1.08, help="ramp saturation multiplier")
    ap.add_argument("--contrast", type=float, default=1.06, help="ramp lightness spread multiplier")
    ap.add_argument("--sharpen", type=float, default=0.6, help="detail recovery after downscaling")
    ap.add_argument("--relief", type=float, default=1.0, help="strength of the estimated surface relief (normals)")
    ap.add_argument("--despeckle", type=int, default=2, help="cleanup passes")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    logs = []
    log = lambda s: (logs.append(s), print("·", s, file=sys.stderr))

    rgb, alpha = load(args.input)
    if args.crop:
        x0, y0, x1, y1 = [float(v) for v in args.crop.split(",")]
        H0, W0 = alpha.shape
        sl = (slice(int(y0 * H0), int(y1 * H0)), slice(int(x0 * W0), int(x1 * W0)))
        rgb, alpha = rgb[sl], alpha[sl]
    if args.mask:
        m = Image.open(args.mask).convert("L").resize((alpha.shape[1], alpha.shape[0]))
        mask = np.asarray(m) > 127
    else:
        mask = find_mask(rgb, alpha, args.bg, args.bg_tol, log, args.drop_shadow)
    full = bool(mask.all())
    Image.fromarray((mask * 255).astype(np.uint8)).save(os.path.join(args.out, "mask.png"))

    max_w = args.max_width or int(args.height * 1.6)
    lin, m2 = downscale(rgb, mask, args.height, max_w)
    pad = 2
    lin = np.pad(lin, ((pad, pad), (pad, pad), (0, 0)))
    m2 = np.pad(m2, pad) if not full else np.pad(m2, pad, constant_values=False)
    if full:
        m2[pad:-pad, pad:-pad] = True
    lab = lin_to_ok(lin)
    lab = sharpen_L(lab, m2, args.sharpen)
    H, W = m2.shape

    labels, k = choose_materials(lab, m2, args.materials, log)
    labels = majority_filter(labels, m2, passes=1)
    if args.smooth > 0:
        # normalized convolution per material: removes grain without blurring across material borders
        Ls = lab[..., 0].copy()
        for j in range(k):
            sel = (labels == j).astype(float)
            num = ndi.gaussian_filter(lab[..., 0] * sel, 1.1)
            den = ndi.gaussian_filter(sel, 1.1)
            Ls = np.where(sel > 0, lab[..., 0] * (1 - args.smooth) + num / np.maximum(den, 1e-4) * args.smooth, Ls)
        lab = lab.copy(); lab[..., 0] = Ls
    mats = build_ramps(lab, labels, k, max(3, min(8, args.tones)), args.max_colors, args.hue_shift, args.sat, args.contrast)
    if args.palette:
        src = args.palette
        if os.path.isfile(src):
            src = " ".join(l.strip() for l in open(src) if l.strip() and not l.startswith(";"))
        src = PALETTES.get(src, src)
        pal = np.array([hex_to_ok(h) for h in src.replace(",", " ").split()])
        mats = snap_palette(mats, pal)
        log(f"palette: snapped to {len(pal)} colours")

    tone = np.zeros((H, W))
    for j, m in enumerate(mats):
        sel = labels == j
        tone[sel] = tone_of(lab[..., 0][sel], m["L"])
    for _ in range(args.despeckle):
        tone = despeckle(labels, tone, m2, mats)

    n, hgt, dome = normals_and_height(m2, lab[..., 0], args.relief, full)
    light, light_ang = estimate_light(n, lab[..., 0], m2)

    flags = np.zeros((H, W), np.uint8)
    if args.outline != "none" and not full:
        pad_m = np.pad(m2, 1)
        edge = m2 & ~(pad_m[:-2, 1:-1] & pad_m[2:, 1:-1] & pad_m[1:-1, :-2] & pad_m[1:-1, 2:])
        if args.outline == "selout":
            # selective outline: darken the rim, more on the side facing away from the light
            facing = (n[..., 0] * light[0] + n[..., 1] * light[1]) > 0.05
            tone = np.where(edge, np.maximum(0, np.round(tone) - np.where(facing, 1, 2)), tone)
            flags[edge] = 1
        else:
            # dark: add a 1px outer ring in the darkest tone of the material it touches
            ring = ndi.binary_dilation(m2) & ~m2
            near = ndi.grey_dilation(np.where(m2, labels.astype(int), -1), size=3)
            for y, x in zip(*np.where(ring)):
                if near[y, x] >= 0:
                    labels[y, x] = near[y, x]
                    tone[y, x] = 0
                    flags[y, x] = 1
                    hgt[y, x] = 0
            m2 = m2 | ring

    for j, m in enumerate(mats):
        m["hex"] = [ok_to_hex(c) for c in m["ramp_ok"]]
        m["name"] = colour_name(m["centre"])
    seen = {}
    for m in mats:
        seen[m["name"]] = seen.get(m["name"], 0) + 1
        if seen[m["name"]] > 1:
            m["name"] = f"{m['name']}-{seen[m['name']]}"

    # z for the depth buffer: dome height, outline slightly behind, 1..250
    z = np.clip(hgt / max(1e-4, hgt.max()) * 240 + 8, 1, 250)
    z[flags == 1] -= 4
    mat = np.where(m2, labels, 255).astype(np.uint8)
    nrm = np.stack([np.clip((n[..., 0] + 1) * 127.5, 0, 255), np.clip((n[..., 1] + 1) * 127.5, 0, 255)], -1).astype(np.uint8)
    b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).astype(np.uint8).tobytes()).decode()
    name = args.name or os.path.splitext(os.path.basename(args.input))[0].replace("-", " ").replace("_", " ").title()
    asset = {
        "name": name, "w": W, "h": H, "full": full,
        "materials": [{"name": m["name"], "ramp": m["hex"], "share": round(m["share"], 4)} for m in mats],
        "swatch": int(np.argmax([m["share"] for m in mats])),
        "light": [round(float(v), 4) for v in light], "lightAngle": light_ang,
        "mat": b64(mat), "tone": b64(np.clip(np.where(m2, tone, 0) * 32, 0, 255)),
        "normal": b64(nrm), "height": b64(np.where(m2, z, 0)), "flags": b64(flags),
    }
    with open(os.path.join(args.out, "asset.json"), "w") as f:
        json.dump(asset, f, separators=(",", ":"))

    prev = render_preview(mat, np.where(m2, tone, 0), flags, mats)
    prev.save(os.path.join(args.out, "preview.png"))
    big = prev.resize((W * 6, H * 6), Image.NEAREST)
    bg = Image.new("RGBA", big.size, (241, 241, 244, 255)); bg.alpha_composite(big)
    bg.convert("RGB").save(os.path.join(args.out, "preview@6x.png"))
    sw = max(len(m["hex"]) for m in mats)
    pal = Image.new("RGB", (sw * 24, len(mats) * 24), (255, 255, 255))
    for j, m in enumerate(mats):
        for t, h in enumerate(m["hex"]):
            pal.paste(tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)), (t * 24, j * 24, t * 24 + 24, j * 24 + 24))
    pal.save(os.path.join(args.out, "palette.png"))

    regions = []
    for j, m in enumerate(mats):
        ys, xs = np.where(mat == j)
        if len(ys):
            regions.append({"material": j, "name": m["name"], "share": round(m["share"], 3), "tones": len(m["hex"]),
                            "bbox_frac": [round(xs.min() / W, 2), round(ys.min() / H, 2), round(xs.max() / W, 2), round(ys.max() / H, 2)],
                            "ramp": m["hex"]})
    summary = {"asset": os.path.join(args.out, "asset.json"), "size": [W, H], "full_frame": full, "light_angle": light_ang,
               "colours": int(sum(len(m["hex"]) for m in mats)), "materials": regions, "notes": logs}
    print(json.dumps(summary, indent=1))

if __name__ == "__main__":
    main()
