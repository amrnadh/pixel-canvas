# Pixel Canvas engine API

The engine (`assets/engine.html`) provides the shared runtime:
- the pixel buffer and integer scaling;
- the colour table built from ramps, themes and time-of-day grading;
- light direction, wind and gusts;
- particles (`E.emit`), weather, and the sky with stars and moon;
- the control panel, pointer input and PNG or sprite-sheet export;
- URL state for snapshots.

A **scene** supplies the content. There are two kinds: the built-in sprite scene (`--asset` plus `config.json`) and a procedural `window.SCENE` (`--scene file.js`).

## Contents
1. config.json for sprite scenes
2. The window.SCENE interface (procedural)
3. The engine object `E`
4. State keys and URL parameters
5. Performance notes

---

## 1. config.json (sprite scenes)

```json
{
  "title": "Scarlet Macaw",
  "hint": "<b>Brush</b> the feathers · <b>click</b> to ruffle",
  "motion": [
    {"type": "flutter", "amount": 0.7, "materials": {"red": 1, "yellow": 0.3}},
    {"type": "bob", "amount": 0.3}
  ],
  "shed": {"materials": ["red"], "kind": "flutter", "size": 3, "rate": 0.25, "burst": 5},
  "shedLabel": "Loose feathers",
  "themes": [
    {"name": "Wild", "color": "#d22"},
    {"name": "Blue morph", "color": "#26c", "xf": {"red": {"hue": -150, "sat": 1.1}}},
    {"name": "Shadow", "color": "#333", "xf": {"*": {"sat": 0.3, "light": -0.08}}}
  ],
  "themeLabel": "Variant",
  "defaults": {"wind": 0.2, "hour": 16, "dither": 0.5},
  "studio": "#f1f1f4",
  "full": false,
  "px": null
}
```

| Field | Meaning |
|---|---|
| `motion[]` | One or more motion fields, summed. `type`: `sway`, `bob`, `wobble`, `flutter`, `flicker`, `ripple`, `float`, `shimmer`. `amount` (0–2, usually 0.3–0.8). `speed` (multiplier). `anchor`: `bottom` (default), `top` (hanging), `left`/`right` (flags), `center`, `none`. `materials`: a list or a `{name: weight}` map restricting the motion. Leave it out to apply to everything. `region`: `{x0,x1,y0,y1}` fractions of the sprite. |
| `shed` | Pieces that come loose under brushing, clicks and wind. `materials` (names or indices). `kind`: `flutter` (petals, leaves, feathers), `tumble` (crumbs, pebbles), `rise` (sparks, bubbles; they fade and don't land). `size`: cluster width in px (2–4). `rate`: ambient wind shedding. `burst`: pieces per click. Optional `flutter` and `fall` multipliers. |
| `themes[]` | Blendable variants. `name`, `color` (a swatch for the slider), `mid` (an offset added to the integer index when a theme button is clicked, as in seasons). Either `ramps: {material: ["#hex",...]}` with full replacement ramps of the same length (preferred for strong, art-directed changes), or `xf: {material or "*": {hue: deg, sat: k, light: ±ΔL}}` for quick transforms. |
| `defaults` | Starting values for any state key (section 4). |
| `studio` | The backdrop colour when Sky is off. |
| `full` | `true` for full-frame assets (`pixelize --bg keep`). They're centred with no ground shadow. Set automatically from the asset. |
| `px` | Force an integer pixel size instead of auto-fit. |

Material names come from `pixelize.py`'s summary (`red`, `yellow`, `grey-2`, …). You can also use indices (`"0"`, `1`). `build.py` warns about names that don't exist.

### How the sprite scene renders a pixel

```
v = (tone - mid) * shadeK + mid + bright          // tone = fractional position in its ramp
  + (n·L - n·L0) * relight * 3.2                    // relight: L = current light, L0 = light in the photo
  + motion tone jitter + brush ruffle
  + bayer(x, y) * dither * 0.9                      // not on outline pixels
colour = CL[ramp(material) + round(v)]              // CL is regraded each frame (theme, hue, sat, time of day)
```

So **relight = 0** reproduces the conversion exactly. With relight above 0, moving the light reshapes the form using the estimated normals.

---

## 2. window.SCENE (procedural scenes)

```js
window.SCENE = {
  title: "Sunflower",
  hint: "<b>Brush</b> the petals · <b>click</b> to shake",
  ramps: { petal: ["#…" x 6-8 dark→light], seed: [...], stem: [...], leaf: [...], grass: [...] },
  themes: [ {name, color, ramps: {petal: [...]}} | {name, color, xf: {...}} ],   // optional
  themeLabel: "Season",                       // panel section title for themes
  swatch: "petal",                            // which ramp the header swatch shows
  defaults: { seed: 3, wind: .2, myKey: 1 },  // your own state keys live in E.st too
  uses: { light: true, wind: true },          // hide core panel sections you don't support
  size(E) { return { w: 120, h: 160 }; },     // design units; the engine fits them -> E.S (art px per unit)
  panel: [ { sec: "Shape", note: "regrows", items: [
      { t: "seed", label: "New flower" },
      { t: "range", key: "myKey", label: "Petal count", min: 8, max: 34, step: 1, rebuild: true, fmt: v => v },
      { t: "seg",   key: "kind", label: "Kind", opts: [["Tall", 0], ["Dwarf", 1]], rebuild: true },
      { t: "toggle", key: "bees", label: "Bees" },
      { t: "chips", opts: [["Calm", 0], ["Storm", 1]], on: (v, E) => { E.st.wind = v ? 1.1 : 0; } },
      { t: "button", label: "Bloom now", on: E => { … } } ] } ],
  build(E) { … },          // (re)create geometry. Called on load, resize, seed and rebuild. MUST set E.box.
  update(E, dt) { … },     // simulation step (springs, growth, shedding)
  draw(E) { … },           // write pixels with E.zpx / E.px / E.blend
  brush(E, dt) { … },      // optional: pointer is over the canvas (E.mouse, in art px)
  click(E, x, y) { … },    // optional: pointer down at art-pixel x, y
  regrow(E) { … },         // optional: the "Grow back" button (shown when E.removed > regrowAt)
  regrowAt: 120,
  status(E) { return "Sunflower"; },   // header subtitle
  frameDt: .1,             // sprite-sheet frame interval in seconds
};
```

Control types: `range`, `seg`, `chips`, `toggle`, `seed`, `button`. `rebuild: true` re-runs `build` (debounced). `on(v, E)` runs after a value changes. `fmt(v)` formats the readout. `E.fmt` has `x`, `pct`, `sec`, `signed`, `deg`, `hour` and `wind`.

The engine adds these core sections itself:
- **Theme** (if there are 2 or more themes);
- **Time of day**;
- **Light** (direction, height, relight strength, follow the sun);
- **Wind & motion** (presets, speed, gusts, direction, motion amount and speed);
- **Look** (pixel size, dither, contrast, brightness, saturation, hue, atmosphere, shadow, sound);
- **Export** (scale, frames).

Your `panel` sections go between Wind and Look.

---

## 3. The engine object `E`

| Member | Use |
|---|---|
| `E.W, E.H, E.PX` | buffer size in art pixels, and screen pixels per art pixel |
| `E.S` | art pixels per design unit (from `size()`). Multiply all geometry by it. |
| `E.cx, E.groundY` | horizontal centre of the free area, and the ground line, in art px |
| `E.box` | `{x,y,w,h}` export crop. **Set it in `build`** to the bounds of everything you draw, plus a few px. |
| `E.st` | live state (section 4 plus your defaults) |
| `E.time, E.wind, E.gust` | seconds since start; smoothed signed wind (about −1.5 to 1.5); current gust (0 to 1) |
| `E.windAt(x)` | wind at a column, with a gust front travelling across the scene |
| `E.L` | unit light vector `[x, y, z]` (y down, z toward the viewer) from the Light panel, or the sun when following it |
| `E.night, E.tod` | 0–1 night amount, and the current grade (`ex` exposure, sky colours) |
| `E.c(ramp, t)` | packed colour of tone `t` (clamped) of a ramp, already graded |
| `E.ci(ramp, t)` | colour-table index (for particles, which regrade while falling) |
| `E.rampLen(ramp)` | number of tones |
| `E.zpx(x, y, z, colour, owner)` | depth-tested pixel. A higher `z` is in front. `owner` (≥ 0) is written to `E.own`, which you use for picking under the pointer. |
| `E.px(x, y, colour)` | unconditional pixel (ground, background details) |
| `E.blend(x, y, [r,g,b], a)` | alpha blend (glows, shadows, mist) |
| `E.groundShadow(cx, y, halfW, halfH?, strength?)` | soft dithered contact shadow (respects the Shadow toggle) |
| `E.emit(x, y, [[dx,dy,ci],...], {kind, vx, vy, flutter, fall, land, keep, life})` | release a piece. Kinds: `flutter`, `tumble`, `rise`. Pieces land on `E.groundY` (or `land`) as litter. |
| `E.removed` | count of pixels currently missing. Increase it when the user knocks pieces off, and decrease it on regrowth. |
| `E.rustle(n)` | rustle sound (when sound is on) |
| `E.mouse` | `{x, y, vx, vy, active}` in art px and art px per second |
| helpers | `mulberry32(seed)`, `hash2(x,y,s)`, `vnoise(x,y,s)`, `bayer(x,y)` (−0.47 to 0.47), `clamp`, `lerp`, `smooth`, `SIN[256]`, `hex`, `pack`, `packA`, `adjust(rgb, hueDeg, sat)`, `toOk`, `fromOk`, `scheduleRebuild()`, `exporting` (true while capturing export frames; skip non-asset decoration then) |

Use **seeded randomness** (`E.mulberry32(E.st.seed)`) in `build` so a seed always gives the same result. Use `Math.random` only for runtime events.

---

## 4. State keys and URL parameters

Core keys:
- `hour`, `dayCycle`, `dayLen`, `sky`;
- `theme` (float: 1.5 is halfway between themes 1 and 2), `themeCycle`, `themeLen`;
- `wind`, `gust`, `dir`, `motion`, `speed`;
- `lightA` (degrees: 0 = from the right, 90 = from above), `lightE` (0.1–0.95), `relight`, `followSun`;
- `zoom` (−1 to 2), `dither`, `shadeK`, `bright`, `sat`, `hue`, `shadow`;
- `weather` (`none`, `snow`, `rain`, `fireflies`, `embers`, `dust`), `sound`;
- `fallRate`, `brushK`, `regrow`, `seed`, `frames`, `scale`.

Any key can be set from the URL: `scene.html?hour=17.6&theme=2&wind=.6&lightA=40`. Page switches: `panel=0` (start with the panel closed), `hint=0`, `ui=0` (hide all chrome, used by snapshot.py). In a browser, `window.__pc` reports `{ms, PX, W, H, box, flakes, removed}`, and `window.__export()` returns the current frame as a PNG data URL.

---

## 5. Performance notes

- The whole frame is one `putImageData` of a low-res buffer, which is cheap. The cost is your per-pixel loops: keep `draw` under about 3 ms at typical sizes (about 300×200 art px).
- Precompute everything that doesn't change per frame in `build` (pixel lists per blob, cell membership, normals). `draw` should be tight array loops with no allocation.
- Snap moving clusters to whole pixels with hysteresis (move only when the target drifts more than 0.7 px) so slow motion doesn't shimmer.
- Recompute per-cell values (lighting) per frame only if they depend on `E.L` or the theme. Otherwise bake them in `build`.
