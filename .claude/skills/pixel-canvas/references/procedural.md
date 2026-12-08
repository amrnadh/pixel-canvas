# Procedural pixel art: techniques

Procedural scenes win when the subject's character lives in its **structure and behaviour**: how a tree's limbs fork and bend, how petals catch light in patches, how flames lick upward. These are the techniques behind the cherry tree (`references/cherry-tree.html`) and the template (`assets/examples/tree.scene.js`). For each, there's a note on when to reach for it.

## Contents
1. Workflow
2. Skeleton and springs
3. Volume as blobs and cells
4. Lighting that reads as pixel art
5. Themes and seasons that change structure
6. Ground, contact and scale cues
7. Interaction and shedding
8. Subject recipes
9. Common failures

---

## 1. Workflow

1. **Study the reference.** What is the silhouette? Where is the mass? What moves and what stays rigid? Where does the light come from? What are its 3–5 colour families?
2. **Extract the palette:** `pixelize.py ref.png --out /tmp/ref --materials 4 --tones 8`. Reuse its ramps, adjusted by eye.
3. **Copy the template** (`assets/examples/tree.scene.js`) and replace pieces, keeping the module shape (`build`, `update`, `draw`, the panel).
4. **Block in big shapes first.** Get the skeleton and silhouette right, snapshot, look. Then add volume, then lighting, then motion, then interaction.
5. **Snapshot at several states** after each step (`scripts/snapshot.py --variants …`), and fix what reads wrong.

Work in **design units** (`size()` returns the units-wide and units-tall bounding box). Multiply every length by `E.S`, so the scene fits any viewport and the Pixel size control works.

## 2. Skeleton and springs

A skeleton is a list of nodes: each has a parent, a rest offset (`vx, vy`) from that parent, a thickness, a level, and a spring (`off, vel, k, damp`).
- **Branches are curves of short segments** (about 3.6 units each), with the angle bending gradually across the segments. Long straight segments look like vector art.
- **Thickness tapers** along a branch and from parent to child (0.6–0.7×).
- **Flex depends on thickness:** `flex = .03 / thick^0.95`. Trunks barely move and twigs whip. This one line is most of the realism.
- **Wind response:** `vel += ((windAt(x) * flex + sway − off) * k − vel * damp) * dt`. Then run forward kinematics, accumulating rotation down the hierarchy. A gust front that travels (`windAt` uses `time − x/70`) makes the motion ripple across the subject.
- Click impulses add `vel` to nodes, weighted by distance to the click.

Use a skeleton for anything that bends: plants, hair strands, tails, tentacles, kelp, chains, rope, antennae.

## 3. Volume as blobs and cells

Masses (crowns, flower heads, clouds, fur, smoke) are made of **blobs** attached to skeleton nodes:
- Sample candidate points inside an **envelope** (an ellipsoid with sinusoidal lobes, `1 + .06 sin(3θ) + .04 sin(5θ)`), and keep only the **visible shell** (envelope value between about 0.58 and 0.92). The interior is never seen, so it's wasted work.
- Attach each blob to its nearest node. It inherits the node's motion, plus its own small spring for rustling.
- Split each blob into **cells**: a jittered, slightly wide hex grid (cell about 3.6 × 2.7 units). Each cell becomes one flat-shaded cluster, the "leaf patch". This is what makes it read as hand-placed pixel art instead of noise. Per-pixel randomness reads as noise; per-cluster variation reads as foliage.
- Add **rim irregularity** (vnoise on the inside test), a few **loose bits** outside the rim, and rare **gaps** where light comes through.
- Snap blob positions to whole pixels with hysteresis (move only when off by more than 0.72 px).

Change the cell shape to change the material:
- small round cells for leaves and blossom;
- long thin cells along a direction for fur, grass and feathers;
- big soft cells for clouds and smoke;
- triangles pointing up for flames.

## 4. Lighting that reads as pixel art

The value of a cell is computed from three parts:
- the **lobe normal** (where the cell sits on its blob), Lambert-shaded against the light, with a wrap term (`(n·L + .3)/1.3`) so shadows aren't pitch black;
- the **crown-level normal** (where the blob sits on the whole mass), so the far side of the crown falls into shade, which is self-shadowing in a cheap form;
- **ambient occlusion**: the interior and underside are darker, `ao = .5 + .5·radius^1.3 − .28·max(0, below centre)`.

Then:
- **Auto-level** to use the full ramp (the cherry tree sorts all cell values and maps the 4th–97th percentiles onto tones 0–7.7). Without this, everything lands in 3 middle tones.
- Add a small **per-cell random offset** (±0.65 tone) for natural variation.
- Inside a cell, add the blob's continuous light gradient (`dv`) plus `bayer(x, y)·0.9`, then floor. This gives soft, **hand-dithered transitions only along tone boundaries**.
- Cylinders (trunks, stems, limbs) use **tone bands** across the width: dark edge, body, lit band, rim. Don't use smooth gradients: banding is the pixel-art idiom.

Recompute per-cell lighting each frame from `E.L` so the Light panel works (the template does this). It's cheap.

## 5. Themes and seasons that change structure

Themes do more than recolour:
- Give each cell a hashed threshold `rr` (0–1). The cell is visible while `rr < foliage(theme)`, so the canopy thins patch by patch and regrows in a different order.
- Give each cell a stage (0–3) with small theme offsets, so autumn turns unevenly: four ramps, mixed.
- When foliage drops between frames, shed those cells as falling pieces. The season change is then visible as falling leaves, not a fade.
- Snow, frost, moss and blossom are overlays gated by a theme amount. In the cherry tree's `limb()`, snow caps ride on the upper side of sloped branches.

## 6. Ground, contact and scale cues

A subject floating in space looks like a sticker. Give it contact:
- an organic **grass or soil patch**, lit from the light side, darker under the mass, with an earthy front rim;
- **tufts** along the back edge, and a few in front of the base so the subject grows out of the ground;
- a **contact shadow** (`E.groundShadow`);
- for trees, a **flared base and surface roots** (cherry `buildBase`).

Litter that has landed (`E.emit` pieces) collects on the ground and fades when the user regrows the subject.

## 7. Interaction and shedding

- **Brush** (pointer moving over the subject): rustle the blobs under it (spring impulse, plus a brief tone shimmer), and release about 1–3 pieces per second scaled by pointer speed. Use a budget accumulator rather than per-frame randomness, so the rate is steady.
- **Click**: push the skeleton away from the click and release 4–8 pieces nearby.
- **Pieces** are whole cells (only the pixels actually visible), so what falls is exactly what disappeared. Use `E.emit` with `kind: "flutter"`. Its pendulum fall (fastest mid-swing, hovering at the ends, flipping like a wing) is what makes petals convincing.
- **Regrowth**: cells come back after `st.regrow` seconds, fading in pixel by pixel in hashed order.

## 8. Subject recipes

| Subject | Skeleton | Volume | Motion | Themes |
|---|---|---|---|---|
| Deciduous tree, shrub | recursive branches (the template) | leaf-patch blobs on the crown shell | wind springs | seasons |
| Conifer | trunk plus tiered horizontal branches shortening upward | drooping cells along each branch, darker inside | stiff springs, small tip sway | snow load |
| Sunflower, tulip, poppy | single stem (2–3 branches), leaves as short side branches | flower head: radial petals (each petal a cell row), seed disk as a spiral (golden-angle) dot field | heavy head lags the stem (lower k), petals flutter | bud → bloom → wilt |
| Grass, wheat, reeds | many 1–2 px stems from the ground, varying height | seed heads at the tips | travelling gust waves (`windAt`) are essential | green → gold |
| Fire, torch | none: particles plus a noise field | rows of flame cells whose height follows noise rising over time; tones from white-yellow core to red tips | upward flicker, wind leans the flame | colour (normal, blue, green magic) |
| Water, pond, waterfall | none | horizontal bands; highlight dashes that slide | ripple offsets, shimmer | day, night, frozen |
| Cloud, smoke | none | big soft cells in a lobed envelope, light top, dark base | slow drift, cells dissolve and re-form | sunset tint, storm |
| Creature with fur or feathers | spine plus limbs | fur cells elongated along the body direction | breathing (scale the y-offset of cells), flutter | coat colours |

If a subject is mostly rigid with a few soft parts (a character with a cape, a lamp with a flame), use the **sprite path** for the rigid body. Then either add a motion field limited to the soft material, or write a small procedural scene that draws the converted sprite (load `asset.json` yourself) and adds procedural parts such as the flame.

## 9. Common failures

- **Noise instead of texture:** per-pixel random tones. Vary per cell, not per pixel.
- **Mush:** too many tones, or tones too close. Use 6–8 tones with clear steps, and auto-level.
- **Floating subject:** add the ground patch, shadow and base flare.
- **Rubber trees:** flex too uniform. Make it depend on thickness, and keep the trunk nearly rigid.
- **Shimmering edges while still:** add the snapping hysteresis.
- **Everything moves in sync:** use a travelling gust (`windAt`) and per-node phase or stiffness variation.
- **Dead at night:** check `hour=23` in a snapshot. The grade darkens and cools everything, so make sure the silhouette still reads (stars and moon help).
