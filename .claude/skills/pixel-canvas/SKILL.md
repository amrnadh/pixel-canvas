---
name: pixel-canvas
description: Turn any image, photo, sketch or game asset into refined, living pixel art. The result is a single self-contained HTML scene in which the art sways in the wind, relights under a movable light, moves through themes or seasons and times of day, sheds particles you can brush loose, and exports transparent PNGs and sprite sheets. Use this skill whenever someone wants pixel art made from a reference ("pixelate this", "make a pixel-art version of my character / logo / photo", "turn this into a sprite", "16-bit / retro / PICO-8 style", "animated pixel asset", "sprite sheet from this image"). Also use it when they want a procedural, animated pixel-art object or scene such as a tree, plant, flower, fire, water or creature, like the cherry tree in this repo, even if no image is given or they never say "pixel canvas".
---

# Pixel Canvas

Make pixel art that looks hand-made and feels alive, not a blurry downscale with a palette filter. Each art pixel keeps a **material ramp** (a hand-style dark-to-light palette per hue family), a **fractional tone**, a **surface normal** and a **height**. The engine can therefore dither, re-grade (time of day, themes), relight (movable light), depth-sort and animate every pixel at runtime.

Everything here exists because quick pixelation fails in predictable ways:
- muddy, noisy colour from photo texture;
- background fringes and halos;
- palettes with no structure, which read as posterised rather than drawn;
- flat lighting that can't change;
- motion that smears or opens holes.

The scripts handle those mechanically, so your effort goes into art direction.

## What you deliver

1. **`<name>.html`**: one self-contained page (no network, no build step). It opens in any browser, has a control panel (theme, time of day, light, wind and motion, look, export) and pointer interaction. Its PNG and Sprite sheet buttons export at 1×, 2×, 4× or 8×.
2. **Preview images** you rendered and actually looked at: a contact sheet of a few states.
3. A short note covering what you made, which knobs matter, and how to change things.

Put outputs where the user asked, or next to their input image.

## Choose a path

Look at the image first (Read it). Then pick one:

| Subject | Path | Why |
|---|---|---|
| Characters, creatures, objects, food, logos, icons, vehicles, buildings, props, portraits | **Sprite**: `pixelize.py`, then the engine's built-in sprite scene | Their identity is their exact silhouette and markings. Convert faithfully, then animate with motion fields. |
| Trees, shrubs, flowers, grass, crops, fire, smoke, clouds, water, hair or fur masses, coral | **Procedural**: write a `window.SCENE` from `assets/examples/tree.scene.js` | Their identity is structure plus behaviour. A rebuilt skeleton bends, sheds and grows in ways a converted bitmap can't. |
| A whole landscape or illustration | Sprite with `--bg keep` (a full-frame scene), with ripple, flicker or shimmer on chosen materials | Keeps the composition and brings parts of it to life. |
| The user wants both fidelity and rich motion | Procedural, using `pixelize.py` only to **extract ramps** from the reference (its summary prints ramps per material) | The palette matches the reference and the structure stays alive. |

If it's genuinely unclear, briefly say which path you're taking and why, then proceed. The user can redirect.

## Sprite path

```bash
S=<this skill's directory>
python3 $S/scripts/pixelize.py input.png --out out/ --height 112
```

Then **Read `out/preview@6x.png`, `out/mask.png` and `out/palette.png`**, along with the JSON summary it prints (materials with names, shares, ramps, bounding boxes, and the estimated light angle). Judge the result before going further. The table maps problems to fixes:

| You see | Fix |
|---|---|
| Background or halo left on the subject | `--bg '#rrggbb'` (the actual background colour), raise `--bg-tol` to 0.12–0.16, add `--drop-shadow` for soft grey cast shadows, or pass `--mask mask.png`. OpenCV (if installed) is used automatically for busy photo backgrounds. |
| Subject cut off or partly removed | Lower `--bg-tol`, or `--crop x0,y0,x1,y1` (fractions) to frame it first |
| Noisy, grainy, "photo" look | Raise `--smooth` (0.9–1.0), lower `--tones` (5–6), lower `--height` |
| Flat or plasticky | Lower `--smooth` (0.6), raise `--contrast` 1.15, raise `--hue-shift` 0.8 |
| Two parts share one colour family (for example, feathers and beak) | Raise `--materials` by 1–2. Too many tiny families: lower it. |
| Small details lost (eyes, buttons) | Raise `--height`. Detail needs roughly 3 or more art pixels across a feature. |
| Needs a strict retro look | `--palette pico8` / `gameboy` / `'hex,hex,…'` / a `.hex` file, or `--max-colors 16` |
| Outline too heavy or too light | `--outline selout` (default, selective rim), `dark` (1px outer line, classic sprite), `none` |

Resolution guide: icons 32–48, game sprites 48–80, "16-bit hero art" 96–128, detailed showcase 128–180. Bigger is not better: pixel art reads through economy.

Next, write `config.json` (see `references/engine-api.md` for every field) and build:

```bash
python3 $S/scripts/build.py --asset out/asset.json --config config.json --out out/<name>.html
```

Pick motion by material, because that's what makes it feel alive rather than wobbling as a single sheet:

- **sway**: bends from an anchor. Use it for plants, antennae, tails, tall things in wind.
- **flutter**: local noisy ruffle, stronger in wind. Use it for feathers, fur, leaves and hair.
- **bob**: breathing or idle bounce, for characters and creatures.
- **wobble**: a playful dance or jelly motion, for cookies, slimes and mascots.
- **flicker**: flames, glows and magic.
- **ripple**: water, flags and capes (anchor `left`/`right` for flags).
- **float**: a hovering object.
- **shimmer**: glints on metal, gems, icing and water highlights.

Combine 1–3 of them. Keep amounts modest (0.3–0.8) and put the stronger motion on the parts that would really move.

**Shed** gives the scene a toy-like interactivity, like the cherry tree's petals. Choose the material that would plausibly come loose and the matching physics:
- `flutter` for petals, leaves and feathers;
- `tumble` for crumbs, pebbles and fruit;
- `rise` for sparks, bubbles and embers.

**Themes** are variants the user can blend between: seasons, day and night outfits, "fresh / burnt / frosted", team colours, or a rare shiny version. Each theme recolours materials by full ramps or by simple transforms (`hue`, `sat`, `light`). Two to four good themes beat many weak ones.

## Procedural path

Read `references/procedural.md` (techniques and how to map a subject onto them), then copy `assets/examples/tree.scene.js` and adapt it. That file is a complete working scene showing:
- a spring skeleton;
- leaf-patch blobs;
- per-cell lighting;
- seasons that drop and regrow cells;
- shedding;
- a grass patch.

For deeper tricks, such as buttress roots, snow caps on branches, the falling-petal pendulum or wind sound, the original showcase is `references/cherry-tree.html`. Search it by its `/* ===== section ===== */` headers instead of reading it all.

```bash
python3 $S/scripts/build.py --scene my.scene.js --out <name>.html
```

Derive ramps from the reference image: run `pixelize.py ref.png --out /tmp/ref --materials 4 --tones 8` and reuse the printed ramps. Matching the reference's colours is most of what makes a procedural rebuild read as "that thing".

## Look at your result: always

You can't judge pixel art from code. Render states and inspect them:

```bash
python3 $S/scripts/snapshot.py out/<name>.html --out out/preview.png \
  --variants "hour=12" "hour=17.6&theme=1" "hour=23&weather=fireflies" "lightA=30&relight=1.5"
```

Any state key works in a variant: `hour, theme, wind, gust, lightA, lightE, relight, motion, zoom, dither, shadeK, bright, sat, hue, weather, seed, shadow, sky`. Read the PNG. If Chrome isn't available, use any browser tool you have, or tell the user what to open.

Check against this bar before delivering (the reasons are in `references/art-direction.md`):
- The silhouette reads instantly at 1× and at the displayed size, with no stray specks, halos or background remnants.
- Every material has a clear ramp: about 4–8 tones, shadows leaning cool and highlights warm, with no muddy near-duplicates.
- There's no salt-and-pepper noise. Dither appears only in deliberate transitions.
- Light reads from one direction, and moving the Light slider visibly reshapes the form.
- Motion stays pixel-crisp (no holes or smearing). Rigid parts stay rigid and soft parts move.
- Golden hour and night both still look good, not just midday.
- No console errors. Frame time stays under about 4 ms (`window.__pc.ms` in a browser).

Iterate (parameters, config, scene code) until it meets the bar. Most good results take 2–3 rounds.

## Mapping user requests to knobs

| Request | Change |
|---|---|
| "chunkier / more retro" | lower `--height`, `--outline dark`, `--tones 4-5`, maybe `--palette` |
| "more detail / higher res" | raise `--height` (and `--tones 7-8`) |
| "more vivid / softer / moodier" | `--sat`, `--contrast`, `--hue-shift`, or config `defaults` such as `{sat, shadeK, hour}` |
| "match this palette" | `--palette` with their hex list or file |
| "make it move like X" | motion types per material and the `amount` / `speed` values |
| "transparent PNG / sprite sheet for my game" | tell them about the Export section, or set `defaults.scale` / `defaults.frames` |
| "night version / seasons / variants" | themes, plus starting `defaults` (`hour`, `theme`) |
| "no background / studio" | `defaults: {"sky": false}`, and `studio: "#hex"` in the config for the plain backdrop colour |

## Files

- `scripts/pixelize.py`: image to asset (mask, linear-light downscale, materials, hue-shifted ramps, despeckle, selective outline, normals and height, light estimate, previews). Run `--help` for all flags.
- `scripts/build.py`: assembles the single HTML page and validates config material names.
- `scripts/snapshot.py`: headless-Chrome renders and contact sheets.
- `assets/engine.html`: the runtime (palette table, time-of-day grading, light, wind, particles, weather, sky, panel, export, sprite scene). Rarely needs editing.
- `assets/examples/tree.scene.js`: procedural template.
- `references/engine-api.md`: the config schema and the `window.SCENE` interface. Read it before writing either.
- `references/procedural.md`: organic-subject techniques. Read it for the procedural path.
- `references/art-direction.md`: the pixel-art craft behind the quality bar. Read it when a result looks "off" and you're not sure why.
- `references/cherry-tree.html`: the full original showcase, for advanced techniques.

Dependencies are Python 3 with numpy, scipy and Pillow. scikit-learn and opencv-python-headless are optional and improve clustering and background removal. Chrome or Chromium is optional, for snapshots.
