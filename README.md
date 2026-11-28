# Pixel Canvas

Interactive, procedurally generated 2D pixel-art assets, rendered in the browser on a Canvas2D pixel buffer.

## Cherry tree (`cherry.html`)

A blossoming cherry tree with hand-drawn-style leaf patches, ordered (Bayer) dithering and a baked light ramp.

- **Wind**: a travelling gust field bends the branches through a hierarchy of damped springs. A few leaf patches flutter and fall, and they grow back later.
- **Interaction**: brushing the crown shakes loose a few petals, and clicking bends the branches so they spring back.
- **Falling petals**: they sway like a pendulum, flip like wings, and settle into the grass patch.
- **Seasons**: spring blossom, then summer green, then mixed autumn reds and golds. Late autumn sheds its leaves, winter is bare with snow on the branches and ground, and the blossom opens patch by patch. Scrub the year or let it cycle.
- **Time of day**: split-toned grading (cool moonlight, warm golden hour) with a matching sky. At night there are twinkling stars and a pixel crescent moon. Scrub the hours or run the day cycle.
- **Control panel**: season, time, wind, petal behaviour (shed rate, brush sensitivity, flutter, fall speed, regrow time), tree shape (seed, crown width and height, fullness, hanging lobes, trunk lean, leaf patch size), and look (pixel size, dither, shading contrast, brightness, grass patch, skeleton, sound).
- **Export**: an 8-frame transparent PNG sprite sheet in the current season and light.

### Run

Serve the folder over HTTP and open `cherry.html`:

```bash
python3 -m http.server 8766
```

Then open http://127.0.0.1:8766/cherry.html
