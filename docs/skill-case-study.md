# Case study: does a pixel-art skill beat a strong model on its own?

After building the cherry tree, I packaged its techniques as a reusable [Claude Code skill](../.claude/skills/pixel-canvas/SKILL.md). The goal was to turn any image into living pixel art at the same standard. Then I tested whether the skill actually makes the results better.

**Short answer:** not clearly, at least not with a strong model and three test images. The skill made the results more consistent and gave every one a richer runtime. A capable model working without it was often just as good, and sometimes better. The skill is kept here as a working tool and as a record of the experiment.

## What the skill does

- **Two paths.** Hard-edged subjects (characters, objects, logos) are converted from the image. Organic subjects (plants, trees, fire) are rebuilt procedurally, the way the cherry tree was.
- **Image conversion** ([`pixelize.py`](../.claude/skills/pixel-canvas/scripts/pixelize.py)) handles:
  - background removal (GrabCut when OpenCV is installed);
  - downscaling in linear light;
  - grouping colours into hand-style palettes per part, with cool shadows and warm highlights;
  - cleaning up stray pixels;
  - a selective outline;
  - estimated surface normals, so the light can be moved afterwards.
- **A shared engine** ([`engine.html`](../.claude/skills/pixel-canvas/assets/engine.html)). This is the cherry tree's runtime made reusable. It provides themes or seasons, time of day, a movable light, wind, falling pieces, weather, the control panel and PNG or sprite-sheet export.
- **A procedural template** ([`tree.scene.js`](../.claude/skills/pixel-canvas/assets/examples/tree.scene.js)) for organic subjects.
- **A snapshot script** so the agent renders its own result and looks at it before finishing.

## The test

There were three prompts, each run once **with** the skill and once **without** it, using the same model (Claude Opus 5.5) and the same input image. The inputs were macOS sample photos.

| Case | The request |
|---|---|
| Gingerbread | Turn a cookie photo into a dancing game sprite that sheds crumbs when poked, with a transparent sprite sheet |
| Parrot | A chunky, more saturated 16-bit parrot from a busy photo, with feathers that ruffle in the wind and PNG export |
| Sunflower | A whole living sunflower plant that sways and moves through bud, bloom, autumn and winter, built as an interactive toy |

Each run was graded against eight checks, covering:
- whether it loads offline without errors;
- whether the subject is cleanly cut out;
- whether it reads as deliberate pixel art;
- whether it has the requested motion and interaction;
- whether it exports;
- whether the agent visually checked its own result.

## Results

| | With the skill | Without the skill |
|---|---|---|
| Checks passed | 24 / 24 | 24 / 24 |
| Average time | 298 s | 296 s |
| Average tokens | 124k | 94k |

The checks didn't tell the two apart: a strong model meets every functional requirement either way. The differences show up in the images.

### Gingerbread
![Gingerbread with and without the skill](case-study/gingerbread.png)

The skill's sprite has more volume and shading, relights and comes with themes. The run without it delivered a smaller, flatter sprite. Its packaging was more game-ready, though: a JSON frame map, a drop-in playback class and separate idle, dance and poke animations.

### Parrot
![Parrot with and without the skill](case-study/parrot.png)

The run without the skill looks better here. It has a crisp hand-placed eye and a clean black beak. With the skill, background removal cut off the beak tip, so the agent drew a mask by hand. The skill's colour hue-shifting also tinted the black beak teal.

### Sunflower
![Sunflower with and without the skill](case-study/sunflower.png)

The two results are about equal. The skill's plant has finer shading, relights, and works at night and in snow. The other has more charm and staging (a floating island, clouds, a bee) and fills the frame better.

## What I learned

1. **A strong model is already good at this.** Most of what the skill encodes, it rediscovered unaided: palettes, outlines, spring physics, seasons.
2. **The skill's real value is consistency, not a higher ceiling.** Every skill run got the same polished control panel, relighting, time of day and export. Each run without it built a different, thinner interface.
3. **A skill's scripts can make things worse.** Each time the conversion script made a wrong call, the agent had to notice and repair it by hand. It cost more than starting from scratch would have.
4. **Functional checks can't measure art.** They confirmed both versions worked, but couldn't show which looked better. That needs a visual comparison with the source hidden, and several runs per case.
5. **Skills probably matter more for smaller models.** Testing a cheaper model with and without the skill is the obvious next experiment.

## Known weaknesses, if anyone picks this up

- Background removal struggles when a subject touches the frame edge against a busy background.
- Near-black and near-white colours pick up a tint from hue shifting.
- The sprite-sheet frame interval can't be set from the config.
- Pieces knocked off a converted sprite leave see-through holes until they regrow.
- There's no frame-map export for game engines yet.

## Using the skill

It lives in [`.claude/skills/pixel-canvas`](../.claude/skills/pixel-canvas). Claude Code picks it up automatically when you work in this repo. To use it everywhere, copy that folder into `~/.claude/skills/`.

It needs Python 3 with numpy, scipy and Pillow. scikit-learn and opencv-python-headless are optional and improve the results. Chrome is optional, for snapshots.

The test cases are in [`evals/`](../.claude/skills/pixel-canvas/evals). The source photos aren't included; each case converts its photo from the Mac's own sample library.
