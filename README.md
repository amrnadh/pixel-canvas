<div align="center">

# Pixel Canvas

**Living pixel art, grown in the browser.**

Procedurally generated 2D pixel-art scenes that sway in the wind, move through the seasons and light up at golden hour. Everything is drawn pixel by pixel on a Canvas2D buffer, in one self-contained HTML file.

<img src="docs/hero.png" alt="A pixel-art cherry tree in full blossom at golden hour" width="720">

</div>

---

## The cherry tree

[`cherry.html`](cherry.html) is a blossoming cherry tree with hand-drawn-style leaf patches, ordered (Bayer) dithering and a baked light ramp. Every tree comes from a seed, so you can reroll it into endless variations or dial in the one you like.

<p align="center">
  <img src="docs/seasons.png" alt="The same tree in spring, summer, autumn and a snowy winter night">
  <br>
  <sub>Spring blossom · summer at golden hour · autumn · a winter night</sub>
</p>

### What it does

| | |
|---|---|
| 🌬️ **Wind** | A travelling gust field bends the branches through a hierarchy of damped springs. Leaf patches flutter loose and grow back later. |
| 🖐️ **Touch** | Brush the crown to shake petals free. Click and the branches bend, then spring back. |
| 🌸 **Falling petals** | Petals sway like pendulums, flip like wings and settle into the grass. |
| 🍂 **Seasons** | Spring blossom, summer green, autumn reds and golds, bare winter branches under snow. The blossom returns patch by patch. Scrub through the year or let it cycle. |
| 🌙 **Time of day** | Split-toned grading, from cool moonlight to warm golden hour, with a matching sky. At night, stars twinkle beside a pixel crescent moon. |
| 🎛️ **Control panel** | Tune the season, the time, the wind, how petals behave, the tree's shape and the look: pixel size, dither, contrast, brightness, grass, skeleton view and sound. |
| 🖼️ **Export** | Download an 8-frame transparent PNG sprite sheet in the current season and light, ready for your game or animation. |

## Run it

No build step and no dependencies. Serve the folder over HTTP:

```bash
python3 -m http.server 8766
```

Then open **http://127.0.0.1:8766/cherry.html**.

## How it's made

- **One pixel buffer.** The scene renders into a low-resolution `Uint32Array` that is scaled up with `image-rendering: pixelated`, so every pixel is a real pixel.
- **Indexed colour.** Each pixel stores an index into a live colour table, so a change of season or time of day recolours the whole scene in one step.
- **Seeded generation.** The branch skeleton, crown lobes and leaf patches all come from a seeded PRNG, so a seed always gives the same tree.
- **Physics, lightly.** The branches form a spring hierarchy driven by a moving gust field. Petals follow a pendulum-and-flip model as they fall.

## The Pixel Canvas skill

The cherry tree's techniques are also packaged as a [Claude Code skill](.claude/skills/pixel-canvas/SKILL.md). It turns any image or idea into living pixel art like this, as a single HTML page with the same wind, seasons, time of day, movable light and sprite-sheet export. Characters and objects are converted from the image; plants, trees and fire are rebuilt procedurally.

Claude Code picks it up automatically in this repo. To use it in every project, copy [`.claude/skills/pixel-canvas`](.claude/skills/pixel-canvas) into `~/.claude/skills/`.

**Was it worth it?** I compared Claude with and without the skill on three images. The honest answer was "not clearly". The skill made the results more consistent, but a strong model on its own was often as good. The comparison, images and lessons are in the [case study](docs/skill-case-study.md).

<div align="center">
<sub>Made with pixels and patience.</sub>
</div>
