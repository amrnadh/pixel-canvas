# Pixel Canvas

Interactive, procedurally generated 2D pixel-art assets, rendered in the browser on a Canvas2D pixel buffer.

## Cherry tree (`cherry.html`)

A blossoming cherry tree with hand-drawn-style leaf patches, ordered (Bayer) dithering and a baked light ramp.

- **Wind**: a travelling gust field bends the branches through a hierarchy of damped springs. A few leaf patches flutter and fall, and they grow back later.
- **Interaction**: brushing the crown shakes loose a few petals, and clicking bends the branches so they spring back.
- **Falling petals**: they sway like a pendulum, flip like wings, and settle into the grass patch.
- **Export**: an 8-frame transparent PNG sprite sheet.

### Run

Serve the folder over HTTP and open `cherry.html`:

```bash
python3 -m http.server 8766
```

Then open http://127.0.0.1:8766/cherry.html
