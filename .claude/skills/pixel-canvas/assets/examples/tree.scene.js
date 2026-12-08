/* =====================================================================
   Example procedural scene for the Pixel Canvas engine: a seeded tree.
   Build:  python3 scripts/build.py --scene assets/examples/tree.scene.js --out tree.html
   Copy this file as the starting point for organic subjects (trees, shrubs, flowers,
   grass, seaweed, coral, hair, fire...). It shows the core techniques:
     1. a skeleton of short segments with damped springs (wind bends thin parts most)
     2. volume as a shell of "blobs", each split into leaf-patch cells: blocky,
        hand-placed clusters instead of per-pixel noise
     3. per-cell lighting (lobe normal + crown-level shading + ambient occlusion),
        resolved inside a cell with an ordered dither
     4. themes (seasons) that recolour ramps and drop / regrow cells
     5. pieces that come loose (E.emit) and regrow
   ===================================================================== */
window.SCENE = (() => {
  const hexes = s => s.split(" ").map(h => "#" + h);
  let E, st, nodes = [], blobs = [], grass = [], crown = null, rootX = 0;
  const FOLIAGE = [1, 1, .92, 0];                  // per theme: how much of the crown is present
  const scene = {
    title: "Tree",
    hint: "<b>Brush</b> the leaves to knock a few loose · <b>click</b> to shake the tree",
    themeLabel: "Season",
    ramps: {
      leaf: hexes("29432a 34552f 416835 4f7b3a 628f42 7aa64e 97bd5f bcd682"),   // 8 tones, dark -> light
      bark: hexes("23121a 3a1f26 57312f 704541"),
      grass: hexes("36502c 456333 56783b 6a8d45 82a352 9fbb67"),
      soil: hexes("4e3b2e 64493a"),
    },
    themes: [
      { name: "Spring", color: "#e9a7bc", ramps: { leaf: hexes("9a5571 b06b85 c3839a d49cad e2b5c0 edcbd1 f6dfdf fcf2ee"), grass: hexes("4b5733 5d6b3c 728248 8b9858 a6b26e bfc887") } },
      { name: "Summer", color: "#6f9846" },
      { name: "Autumn", color: "#d0782e", ramps: { leaf: hexes("5a1f22 782624 963127 b0412b c65934 d77744 e49a5b efc086"), grass: hexes("5a5130 6e6437 857942 9c8e50 b4a464 c9b97c") } },
      { name: "Winter", color: "#c8d2e4", ramps: { leaf: hexes("4a3426 5b4131 6d503c 7f6049 927259 a5856b b89a80 cbb097"), grass: hexes("4d4a3c 5d5a49 6f6b57 827d68 97916c aca692") } },
    ],
    swatch: "leaf",
    defaults: { seed: 7, crownK: 1, lean: 0, lightA: 60, lightE: .6, relight: 1, dither: 1 },
    size: () => ({ w: 140, h: 132 }),             // design units; E.S converts units -> art pixels
    panel: [{ sec: "Shape", note: "regrows", items: [
      { t: "seed", label: "New tree" },
      { t: "range", key: "crownK", label: "Crown size", min: .75, max: 1.3, step: .01, rebuild: true },
      { t: "range", key: "lean", label: "Lean", min: -.3, max: .3, step: .01, rebuild: true, fmt: v => (+v).toFixed(2) },
    ] }, { sec: "Falling leaves", items: [
      { t: "range", key: "fallRate", label: "Shed in the wind", min: 0, max: 3, step: .05 },
      { t: "range", key: "brushK", label: "Brush sensitivity", min: 0, max: 3, step: .05 },
      { t: "range", key: "regrow", label: "Regrow after", min: 3, max: 90, step: 1, fmt: v => Math.round(v) + " s" },
    ] }],

    build(e) {
      E = e; st = E.st;
      const S = E.S, rnd = E.mulberry32(st.seed);
      nodes = []; blobs = [];
      const mk = (x, y, z, parent, thick, level) => ({ x, y, z, parent, thick, level, kids: [], vx: 0, vy: 0, off: 0, vel: 0, A: 0, c: 1, s: 0, wx: x, wy: y, flex: 0, k: 0, damp: 0 });
      // one branch = a smooth curve of short segments
      const branch = (from, ang, len, t0, t1, bend, level, zDir) => {
        const segs = Math.max(2, Math.round(len / (3.6 * S))), ids = [];
        let a = ang, p = nodes[from], x = p.x, y = p.y, z = p.z;
        for (let k = 1; k <= segs; k++) {
          a = E.clamp(a + bend / segs, -1.45, 1.45);
          const sl = len / segs; x += Math.sin(a) * sl; y -= Math.cos(a) * sl; z += zDir * sl;
          nodes.push(mk(x, y, z, ids.length ? ids[ids.length - 1] : from, E.lerp(t0, t1, k / segs), level));
          ids.push(nodes.length - 1);
        }
        return { ids, endA: a, len };
      };
      rootX = E.cx;
      nodes.push(mk(rootX, E.groundY, 0, -1, 7 * S, 0));
      const trunk = branch(0, st.lean, 34 * S, 6.4 * S, 4.2 * S, (rnd() - .5) * .5, 0, 0);
      const top = trunk.ids[trunk.ids.length - 1];
      const sub = (br, depth) => {
        for (const f of depth === 1 ? [.45, .75, 1] : [.6, 1]) {
          const at = br.ids[Math.max(0, Math.round(br.ids.length * f) - 1)], kids = f === 1 ? 2 : 1;
          for (let c = 0; c < kids; c++) {
            const side = kids === 2 ? (c ? 1 : -1) : (rnd() < .5 ? -1 : 1);
            const s2 = branch(at, br.endA + side * (.4 + rnd() * .45), br.len * (.5 + rnd() * .22), Math.max(1, nodes[at].thick * .7), 1, (rnd() - .5) * .7, depth + 1, (rnd() - .5) * .9);
            if (depth < 2) sub(s2, depth + 1);
          }
        }
      };
      for (const [a, len, t] of [[-.9, 32, 2.8], [-.15, 36, 3.1], [.75, 33, 2.7]]) sub(branch(top, a + (rnd() - .5) * .15, len * S * st.crownK, t * S, 1.1 * S, -a * .5, 1, (rnd() - .5) * .3), 1);
      for (let i = 1; i < nodes.length; i++) nodes[nodes[i].parent].kids.push(i);
      for (const n of nodes) {
        if (n.parent >= 0) { const p = nodes[n.parent]; n.vx = n.x - p.x; n.vy = n.y - p.y; }
        n.flex = .03 / Math.pow(Math.max(1, n.thick), .95);       // thin twigs bend most
        n.k = 24 + rnd() * 16; n.damp = 3.4 + rnd();
      }
      // crown envelope around the branch tips; blobs fill only its visible shell
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
      for (const n of nodes) if (n.level >= 1) { x0 = Math.min(x0, n.x); x1 = Math.max(x1, n.x); y0 = Math.min(y0, n.y); y1 = Math.max(y1, n.y); }
      const C = { cx: (x0 + x1) / 2, cy: (y0 + y1) / 2 - 4 * S, rx: (x1 - x0) / 2 + 9 * S, ry: (y1 - y0) / 2 + 8 * S, rz: 26 * S, ph: rnd() * 6.28 };
      const env = (x, y, z) => { const u = (x - C.cx) / C.rx, v = (y - C.cy) / C.ry, w = z / C.rz, th = Math.atan2(v, u); return Math.hypot(u, v, w) / (1 + .06 * Math.sin(3 * th + C.ph) + .04 * Math.sin(5 * th + 2 * C.ph)); };
      const attach = nodes.map((n, i) => i).filter(i => nodes[i].level >= 1);
      const sp = 7.4 * S;
      for (let z = -C.rz; z <= C.rz; z += sp) for (let y = C.cy - C.ry; y <= C.cy + C.ry; y += sp * .86) for (let x = C.cx - C.rx; x <= C.cx + C.rx; x += sp) {
        const px = x + (rnd() - .5) * sp * .8, py = y + (rnd() - .5) * sp * .7, pz = z + (rnd() - .5) * sp * .8, e = env(px, py, pz);
        if (e > .92 || e < .58) continue;                                   // only the shell is visible
        if (Math.abs(px - rootX) < 10 * S && py > C.cy + C.ry * .3 && pz > -8 * S) continue;   // open underside shows the fork
        let best = attach[0], bd = 1e9;
        for (const i of attach) { const n = nodes[i], d = (n.x - px) ** 2 + (n.y - py) ** 2; if (d < bd) { bd = d; best = i; } }
        blobs.push(makeBlob(best, px, py, pz, (7 + rnd() * 3) * S, rnd));
      }
      crown = C;
      // branches inside the crown sit behind the leaf surface
      for (const n of nodes) if (n.level >= 2) n.z = Math.min(n.z, -4 * S);
      buildGrass(rnd);
      E.box = { x: Math.floor(C.cx - C.rx - 6 * S), y: Math.floor(C.cy - C.ry - 4 * S), w: Math.ceil(C.rx * 2 + 12 * S), h: Math.ceil(E.groundY + 8 * S - (C.cy - C.ry - 4 * S)) };
    },

    update(e, dt) {
      const aw = Math.abs(E.wind), t = E.time;
      for (const n of nodes) {
        const sway = Math.sin(t * .9 - n.x * .035) * .0022 * (.4 + aw * 2);
        n.vel += ((E.windAt(n.x) * n.flex * st.motion + sway - n.off) * n.k - n.vel * n.damp) * dt;
        n.off += n.vel * dt;
      }
      for (const n of nodes) {                                            // forward kinematics down the hierarchy
        if (n.parent < 0) { n.wx = n.x; n.wy = n.y; n.A = 0; n.c = 1; n.s = 0; continue; }
        const p = nodes[n.parent]; n.A = p.A + n.off; n.c = Math.cos(n.A); n.s = Math.sin(n.A);
        n.wx = p.wx + n.vx * n.c - n.vy * n.s; n.wy = p.wy + n.vx * n.s + n.vy * n.c;
      }
      for (const b of blobs) {
        const n = nodes[b.node];
        b.vx += (-b.dx * 34 - b.vx * 10) * dt; b.vy += (-b.dy * 34 - b.vy * 10) * dt; b.dx += b.vx * dt; b.dy += b.vy * dt; b.rust *= Math.exp(-dt * 3);
        const sw = Math.sin(t * (1 + aw * .8) - b.x * .045) * (.15 + aw * .7) * E.S;
        const tx = n.wx + b.ox * n.c - b.oy * n.s + b.dx + sw, ty = n.wy + b.ox * n.s + b.oy * n.c + b.dy;
        if (b.sx === undefined || Math.abs(tx - b.sx) > .72) b.sx = Math.round(tx);   // snap with hysteresis: no pixel shimmer
        if (b.sy === undefined || Math.abs(ty - b.sy) > .72) b.sy = Math.round(ty);
        for (const C of b.cells) if (C.gone > 0) { C.gone -= dt; if (C.gone <= 0) { C.gone = 0; C.grow = 0; E.removed = Math.max(0, E.removed - C.pix.length); } }
        for (const C of b.cells) if (C.grow < 1) C.grow = Math.min(1, C.grow + dt * 1.5);
      }
      // ambient shedding: more in gusts, a lot when the season drops the leaves
      const fol = foliage(), rate = (.2 + aw * aw * 4 + E.gust * 1.5) * st.fallRate + (scene._lastFol !== undefined ? Math.max(0, scene._lastFol - fol) / dt * 120 : 0);
      scene._lastFol = fol;
      let k = Math.floor(Math.min(40, rate) * dt + Math.random());
      for (let i = 0; i < 30 && k > 0; i++) { const b = blobs[(Math.random() * blobs.length) | 0], C = b && b.cells[(Math.random() * b.cells.length) | 0]; if (C && C.ins && visible(C) && dropCell(b, C, E.wind * 6, -Math.random() * 2, false)) k--; }
    },

    draw(e) {
      const L = E.L, dith = st.dither, sk = st.shadeK, br = st.bright, rel = st.relight;
      drawGrass();
      E.groundShadow(rootX + 2 * E.S, E.groundY + 1, crown.rx * .55, 2.2 * E.S, .18);
      for (let i = 1; i < nodes.length; i++) limb(nodes[nodes[i].parent], nodes[i]);
      const nLeaf = E.rampLen("leaf"), tI = (E.time * (4 + Math.abs(E.wind) * 14)) | 0, a1 = .02 + Math.abs(E.wind) * .3;
      for (let bi = 0; bi < blobs.length; bi++) {
        const b = blobs[bi];
        // per-cell light from the current light direction (so the Light panel relights the crown)
        for (const C of b.cells) if (C.ins) {
          const lam = Math.max(0, (C.n[0] * L[0] + C.n[1] * L[1] + C.n[2] * L[2] + .3) / 1.3);
          const cl = Math.max(0, (C.cn[0] * L[0] + C.cn[1] * L[1] + C.cn[2] * L[2] + .5) / 1.5);   // crown-level: the far side is in shade
          C.v = E.clamp((.22 * C.ao + .95 * lam * (.35 + .65 * cl) * (.55 + .45 * C.ao) * rel + (1 - rel) * .55 - .12) / .78, 0, 1) * 7.6 + C.off * 1.3 + .2;
        }
        for (const p of b.px) {
          const C = b.cells[p.c]; if (!C.ins || !visible(C) || C.gone > 0) continue;
          if (C.grow < 1 && C.ph / 255 * .8 > C.grow) continue;
          const X = b.sx + p.dx, Y = b.sy + p.dy, z = b.z + p.nz * b.r;
          let v = C.v * sk + br + 3.8 * (1 - sk) + p.dv + E.bayer(X, Y) * .9 * dith + E.SIN[(C.ph + tI) & 255] * a1 + b.rust * .25;
          const q = v < 0 ? 0 : v > nLeaf - 1 ? nLeaf - 1 : v | 0;
          E.zpx(X, Y, z, E.c("leaf", q), (bi << 16) | p.c);
        }
      }
    },

    brush(e, dt) {
      const m = E.mouse, sp = Math.hypot(m.vx, m.vy) * E.PX / 3, hits = [];
      for (let oy = -4; oy <= 4; oy += 2) for (let ox = -4; ox <= 4; ox += 2) {
        const X = (m.x + ox) | 0, Y = (m.y + oy) | 0; if (X < 0 || Y < 0 || X >= E.W || Y >= E.H) continue;
        const o = E.own[Y * E.W + X]; if (o >= 0) hits.push(o);
      }
      if (!hits.length) return;
      for (const o of hits) { const b = blobs[o >> 16]; b.vx += E.clamp(m.vx, -60, 60) * .012; b.rust = Math.min(.5, b.rust + .04 + sp * .0004); }
      scene._bud = Math.min(2, (scene._bud || 0) + E.clamp((sp - 15) * .012, 0, 3) * st.brushK * dt);
      if (scene._bud >= 1) { scene._bud--; const o = hits[(Math.random() * hits.length) | 0], b = blobs[o >> 16]; dropCell(b, b.cells[o & 65535], E.clamp(m.vx, -60, 60) * .1, -Math.random() * 3, true); }
    },
    click(e, x, y) {
      if (!crown || Math.abs(x - crown.cx) > crown.rx + 6 || y < crown.cy - crown.ry - 6 || y > E.groundY + 2) return;
      const side = x < rootX ? -1 : 1;
      for (const n of nodes) n.vel += side * (.35 + Math.exp(-((n.wx - x) ** 2 + (n.wy - y) ** 2) / (900 * E.S * E.S)) * .8) * n.flex * 9;
      let c = 0;
      for (let i = 0; i < 200 && c < 6; i++) { const b = blobs[(Math.random() * blobs.length) | 0], C = b.cells[(Math.random() * b.cells.length) | 0]; if (C.ins && visible(C) && Math.hypot(b.x - x, b.y - y) < 20 * E.S && dropCell(b, C, side * (2 + Math.random() * 5) * E.S, -Math.random() * 4, true)) c++; }
      E.rustle(c + 6);
    },
    regrow() { for (const b of blobs) for (const C of b.cells) if (C.gone > 0) { C.gone = 0; C.grow = -Math.random() * .5; } },
  };

  /* ---------- leaf-patch blobs ---------- */
  function makeBlob(node, x, y, z, r, rnd) {
    const n = nodes[node], b = { node, x, y, z, r, ox: x - n.x, oy: y - n.y, dx: 0, dy: 0, vx: 0, vy: 0, rust: 0, cells: [], px: [] };
    const gx = 3.6 * E.S, gy = 2.7 * E.S, half = Math.ceil(r * 1.2) + 1;
    // jittered, slightly wide grid of cells -> blocky clusters like hand-placed pixel art
    for (let sy = -half - gy, row = 0; sy <= half + gy; sy += gy, row++) for (let sx = -half - gx; sx <= half + gx; sx += gx) {
      const cx = sx + (row & 1 ? gx / 2 : 0) + (rnd() - .5) * gx * .85, cy = sy + (rnd() - .5) * gy * .8;
      const d = Math.hypot(cx, cy * 1.1) / r;
      let ins = d < 1 - .3 * E.vnoise(cx * .28 / E.S + x, cy * .28 / E.S + y, 11);
      if (!ins && d < 1.2 && rnd() < .2) ins = true;                // loose bits on the rim
      // lobe normal at the cell, and the crown-level normal (for self-shading of the far side)
      const nx = cx / r * .75, ny = cy / r * .75, nz = Math.sqrt(Math.max(.05, 1 - nx * nx - ny * ny)), nl = Math.hypot(nx, ny, nz);
      const wx = x + cx, wy = y + cy;
      b.cells.push({ cx, cy, ins, n: [nx / nl, ny / nl, nz / nl], cn: [0, 0, 1], ao: 1, off: rnd() - .5, ph: (rnd() * 255) | 0, rr: E.hash2(Math.round(wx * 7), Math.round(wy * 7), 77), gone: 0, grow: 1, pix: [], v: 4, wx, wy, z });
    }
    for (let j = -half; j <= half; j++) for (let i = -half; i <= half; i++) {
      const d = Math.hypot(i, j * 1.1) / r; if (d > 1.32) continue;
      let best = -1, bd = 1e9;
      b.cells.forEach((C, ci) => { const ex = (i - C.cx) / 1.18, ey = j - C.cy, dd = ex * ex + ey * ey; if (dd < bd) { bd = dd; best = ci; } });
      const C = b.cells[best]; if (!C.ins) continue;
      // inside a cell, the lobe's light gradient becomes a small offset that the ordered dither resolves
      const L0 = [-.5, -.7, .5], g = (i * L0[0] + j * L0[1]) / r, gc = (C.cx * L0[0] + C.cy * L0[1]) / r;
      b.px.push({ dx: i, dy: j, c: best, nz: Math.sqrt(Math.max(.04, 1 - Math.min(1, d) ** 2)), dv: (g - gc) * 1.6 });
      C.pix.push(b.px.length - 1);
    }
    return b;
  }
  // after all blobs exist we know the crown, so set crown-level normals and occlusion
  const _build = scene.build;
  scene.build = e => {
    _build(e);
    const C = crown;
    for (const b of blobs) for (const c of b.cells) {
      const ux = (c.wx - C.cx) / C.rx, uy = (c.wy - C.cy) / C.ry, uz = (b.z - 0) / C.rz, l = Math.hypot(ux, uy, uz) || 1;
      c.cn = [ux / l, uy / l, uz / l];
      c.ao = .5 + .5 * Math.pow(E.clamp(l, 0, 1), 1.3) - .28 * E.clamp(uy, 0, 1);
    }
  };
  function themeFrac() { const T = 4, t = ((st.theme % T) + T) % T, i = Math.floor(t); return [i, t - i]; }
  function foliage() { const [i, f] = themeFrac(); return E.lerp(FOLIAGE[i], FOLIAGE[(i + 1) % 4], E.smooth(f)); }
  const visible = C => C.rr < foliage();
  function dropCell(b, C, vx, vy, counted) {
    if (!C || C.gone > 0 || !C.ins) return 0;
    const pix = [], nLeaf = E.rampLen("leaf"), q = E.clamp((C.v | 0) - 1, 1, nLeaf - 2);
    for (const k of C.pix) { const p = b.px[k]; pix.push([b.sx + p.dx, b.sy + p.dy, E.ci("leaf", q + (p.dv > .3 ? 1 : 0))]); }
    if (!pix.length) return 0;
    C.gone = st.regrow * (.6 + Math.random() * .8); if (counted) E.removed += pix.length;
    E.emit(0, 0, pix, { kind: "flutter", vx, vy });
    return pix.length;
  }

  /* ---------- bark: banded cylinders, lit side from the light direction ---------- */
  function limb(a, n) {
    const L = E.L, x0 = a.wx, y0 = a.wy, dx = n.wx - x0, dy = n.wy - y0, len = Math.hypot(dx, dy) || 1;
    const nx = -dy / len, ny = dx / len, steps = Math.ceil(len * 1.8) + 1, side = Math.sign(nx * L[0] + ny * L[1]) || 1;
    for (let s = 0; s <= steps; s++) {
      const u = s / steps, x = x0 + dx * u, y = y0 + dy * u, z = E.lerp(a.z, n.z, u), th = E.lerp(a.thick, n.thick, u);
      if (th < 1.5) { E.zpx(x, y, z, E.c("bark", 1)); continue; }              // twigs: crisp 1px lines
      const r = th / 2, ri = Math.ceil(r);
      for (let oy = -ri; oy <= ri; oy++) for (let ox = -ri; ox <= ri; ox++) {
        if (ox * ox + oy * oy > r * r + .2 || (n.level === 0 && y + oy > E.groundY)) continue;
        const o = E.clamp((ox * nx + oy * ny) / r, -1, 1), lit = o * side;
        const t = th >= 3.2 ? (lit < -.45 ? 0 : lit < -.02 ? 1 : lit < .76 ? 2 : 3) : (lit < -.2 ? 0 : lit < .5 ? 1 : 2);
        E.zpx(x + ox, y + oy, z + Math.sqrt(1 - o * o) * r, E.c("bark", t));
      }
    }
  }

  /* ---------- grass patch ---------- */
  function buildGrass(rnd) {
    grass = [];
    const pw = crown.rx * .75, ph = 4.6 * E.S, pcx = rootX + 1.5 * E.S, pcy = E.groundY + 1.2 * E.S;
    for (let y = Math.floor(pcy - ph * 1.3); y <= pcy + ph * 1.3; y++) for (let x = Math.floor(pcx - pw * 1.2); x <= pcx + pw * 1.2; x++) {
      const u = (x - pcx) / pw, v = (y - pcy) / ph, d = (u * u + v * v) / (1 + (E.vnoise(x * .22, y * .5, 71) - .5) * .3); if (d > 1) continue;
      if (v > .35 && d > .72) { grass.push({ x, y, r: "soil", t: v > .7 ? 0 : 1 }); continue; }
      const l = .62 - u * .14 - v * .1 - .12 * (1 - Math.min(1, d));
      grass.push({ x, y, r: "grass", l, n: E.vnoise(x * .4, y * .8, 72) - .5 });
    }
    for (let i = 0; i < 46 * E.S; i++) {                       // tufts along the back edge
      const x = Math.round(pcx + (rnd() * 2 - 1) * pw * .9), y0 = Math.round(pcy - ph * Math.sqrt(Math.max(0, 1 - ((x - pcx) / pw) ** 2)) * (.6 + rnd() * .5));
      const h = 1 + Math.floor(rnd() * 2.5 * E.S), t = 2 + Math.floor(rnd() * 3);
      for (let k = 0; k < h; k++) grass.push({ x: x + (k === h - 1 && rnd() < .4 ? (rnd() < .5 ? -1 : 1) : 0), y: y0 - k, r: "grass", tuft: t });
    }
  }
  function drawGrass() {
    const lx = E.L[0];
    for (const g of grass) {
      if (g.r === "soil") { E.px(g.x, g.y, E.c("soil", g.t)); continue; }
      const t = g.tuft !== undefined ? g.tuft : E.clamp(Math.floor((g.l - lx * .08) * 5 + E.bayer(g.x, g.y) * .9 * st.dither + g.n * .8), 0, 5);
      E.px(g.x, g.y, E.c("grass", t));
    }
  }
  return scene;
})();
