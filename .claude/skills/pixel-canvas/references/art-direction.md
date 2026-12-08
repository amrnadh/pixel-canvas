# Art direction: what makes pixel art look refined

Read this when a result looks "off" and you're not sure why. Each principle names the knob that controls it.

## Readability first
Pixel art is judged at a glance. The **silhouette** must read as solid black, with no specks, single stray pixels or broken outlines. Detail needs space: a feature narrower than about 3 art pixels turns into noise. When detail is lost, either raise resolution (`--height`) or **exaggerate** the feature (bigger eyes, thicker limbs) by editing the source or with a procedural part. Don't just add pixels.

## Ramps, not palettes
Good pixel art uses a few **ramps**: per-material sequences from dark to light.
- About 4–8 tones per ramp. Fewer is more stylised and chunkier; more is smoother and needs higher resolution.
- **Hue shifting:** shadows move toward cool (blue or purple) and highlights toward warm (yellow). A ramp that only changes lightness looks like a grey gradient that has been tinted. Use `--hue-shift` (default 0.6).
- **Saturation peaks in the midtones** and drops at the extremes. pixelize does this automatically.
- Steps must be clearly distinct. Near-duplicate tones look muddy (pixelize merges tones closer than ΔL 0.035).
- Different materials can share their darkest tones. That unifies the image and is classic practice.

## Clusters, not pixels
The eye reads **clusters**: groups of same-colour pixels. Refined art has deliberate clusters with clean shapes. Two kinds of noise ruin it:
- single orphan pixels of slightly different tone (pixelize's despeckle removes low-contrast orphans, but deliberately keeps high-contrast single pixels such as eye glints);
- photo grain surviving the downscale (`--smooth` flattens texture inside each material before quantising).

In procedural scenes, vary tone **per cell**, never per pixel.

## Dithering is a transition tool
Ordered (Bayer) dither belongs in the boundary between two tones, to soften a gradient. Spread across flat areas, it turns into a checkerboard texture that reads as noise. The sprite scene defaults `dither` to 0.5. Ramps are built on smoothed lightness so plateaus fall on tone centres. Outline pixels are never dithered.

## One light, everywhere
Pick a light direction and keep it consistent across all parts (the default is upper left, unless the photo says otherwise; pixelize estimates it). Shade the form: lit planes, core shadow, reflected light at the rim. The engine's normals let light move at runtime. Check that a moved light still looks plausible (the snapshot variant `lightA=30&relight=1.5`).

## Outlines
- **Selective outline (selout):** a darker rim inside the silhouette, darker on the shadow side and lighter on the lit side. It's modern and soft. This is the default.
- **Dark outline:** a 1px outer line in each material's darkest tone. It's crisp and gamey, and best at low resolution and for sprites on busy backgrounds.
- **None:** for full-frame scenes and soft subjects (clouds, fire).
Avoid pure black outlines on everything. They flatten colour.

## Anti-aliasing and jaggies
Lines should step in regular patterns (1-1-1, 2-2-2, 1-2-1-2). Irregular steps ("jaggies") look careless. Downscaled photos produce them along curves. Lower resolution and stronger smoothing help. In procedural code, draw thin lines with whole-pixel steps (Bresenham-style) rather than antialiased strokes.

## Motion
- **Rigid things stay rigid.** Restrict motion to soft materials (`motion[].materials`). A whole sprite wobbling looks like jelly unless it's meant to.
- Motion amplitude grows **away from the anchor** (root, hinge, shoulder).
- A **travelling** wave (phase that varies with position) reads as wind. A synchronised wave reads as a machine.
- Keep motion in whole pixels with hysteresis. Sub-pixel motion done by blending destroys the pixel look.
- Idle motion should be small (1–2 px). Big motion is for interaction (click, brush, gusts).

## Time of day and themes
A refined asset holds up in every light. Golden hour warms the highlights and adds a sun glow. Night darkens, cools and desaturates, adding stars and a moon. Check both. Themes should change **meaning** (season, variant, mood), not just hue. Full replacement ramps (`themes[].ramps`) give art-directed control. Transforms (`xf`) are a quick way to make variants.

## Quality bar (checklist)
1. The silhouette is clean: no halo, no background remnants, no specks.
2. Each material is a clear, hue-shifted ramp. The palette totals about 16–40 colours for sprites.
3. There's no noise: clusters are intentional and dither sits only in transitions.
4. Lighting is consistent, and relighting works.
5. Motion is crisp, plausible and limited to the right parts.
6. It looks good at midday, golden hour and night.
7. The interaction does something delightful: brush, click, shed, regrow.
8. Export works: the PNG is transparent, and the sprite sheet loops reasonably.
