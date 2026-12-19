/* Strange Curve render engine.
 * Deterministic: every frame is a pure function of time t (seconds).
 * Driven by HyperFrames' `hf-seek` event. No timers, no Math.random, no network.
 * Input: window.SC_DATA (written by pipeline/compose.py).
 */
(function () {
  "use strict";
  const D = window.SC_DATA;
  // Shorts are 1080x1920. Long-form (D.W/D.H = 1920x1080) reuses the same engine; procedural
  // kinds were drawn for portrait, so in landscape they are drawn into a portrait buffer and fitted.
  const CW = D.W || 1080, CH = D.H || 1920, LAND = CW > CH;
  let W = CW, H = CH;
  const PAL = Object.assign(
    { ink: "#0e0e12", paper: "#f4f1ea", accent: "#f2c230", accent2: "#3dbe6b", cool: "#5aa9ff", dim: "#8a8a99" },
    D.palette || {}
  );

  // ---------- utilities ----------
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, u) => a + (b - a) * u;
  const ease = {
    out: (u) => 1 - Math.pow(1 - clamp(u, 0, 1), 3),
    inOut: (u) => { u = clamp(u, 0, 1); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; },
    back: (u) => { u = clamp(u, 0, 1); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); },
    expo: (u) => (u >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(u, 0, 1))),
  };
  const ramp = (t, a, b) => clamp((t - a) / (b - a), 0, 1);
  function hexA(hex, a) {
    const n = parseInt(hex.slice(1), 16);
    return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
  }

  // ---------- canvas setup ----------
  const cv = document.getElementById("cv");
  cv.width = W; cv.height = H;
  const ctx = cv.getContext("2d");
  // offscreen buffers for transitions
  const pbuf = document.createElement("canvas"); pbuf.width = 1080; pbuf.height = 1920;

  // film grain tile
  const grain = document.createElement("canvas"); grain.width = 256; grain.height = 256;
  (function () {
    const g = grain.getContext("2d"); const im = g.createImageData(256, 256); const r = mulberry32(7);
    for (let i = 0; i < im.data.length; i += 4) { const v = (r() * 255) | 0; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; }
    g.putImageData(im, 0, 0);
  })();

  // stars (shared)
  const STARS = (function () {
    const r = mulberry32(11), s = [];
    for (let i = 0; i < 420; i++) s.push({ x: r() * W, y: r() * H, z: 0.2 + r() * 0.8, tw: r() * 6.28 });
    return s;
  })();

  // images used by scenes
  const IMG = {};
  (D.images || []).forEach((src) => { const im = new Image(); im.src = src; IMG[src] = im; });

  // ---------- drawing primitives ----------
  function bg(c, colTop, colBot) {
    const g = c.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, colTop); g.addColorStop(1, colBot);
    c.fillStyle = g; c.fillRect(0, 0, W, H);
  }
  function glow(c, x, y, r, col, a) {
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, hexA(col, a)); g.addColorStop(1, hexA(col, 0));
    c.fillStyle = g; c.fillRect(x - r, y - r, 2 * r, 2 * r);
  }
  function stars(c, t, drift) {
    for (const s of STARS) {
      const x = (s.x - t * drift * s.z * 20 + W * 10) % W;
      const a = 0.35 + 0.45 * s.z * (0.6 + 0.4 * Math.sin(t * 2 + s.tw));
      c.fillStyle = `rgba(235,240,255,${a})`;
      const r = 0.6 + s.z * 1.6;
      c.fillRect(x, s.y, r, r);
    }
  }
  function particles(c, t, seed, n, col, maxR) {
    const r = mulberry32(seed);
    for (let i = 0; i < n; i++) {
      const bx = r() * W, by = r() * H, z = r(), sp = 8 + r() * 30, ph = r() * 6.28;
      const x = (bx + Math.sin(t * 0.3 + ph) * 30 * z + W) % W;
      const y = ((by - t * sp * z) % H + H) % H;
      const rad = 1 + z * maxR;
      c.fillStyle = hexA(col, 0.05 + 0.25 * (1 - Math.abs(z - 0.5) * 2));
      c.beginPath(); c.arc(x, y, rad, 0, 6.283); c.fill();
    }
  }
  function bellPath(c, cx, baseY, w, h, upto) {
    c.beginPath();
    const n = 200, m = Math.floor(n * clamp(upto, 0, 1));
    for (let i = 0; i <= m; i++) {
      const x = -3.2 + 6.4 * (i / n), y = Math.exp(-x * x / 2);
      const px = cx + (x / 3.2) * (w / 2), py = baseY - y * h;
      i ? c.lineTo(px, py) : c.moveTo(px, py);
    }
  }

  // ---------- globe ----------
  function globe(c, cx, cy, R, rotLon, tilt, lightDir) {
    // ocean
    const og = c.createRadialGradient(cx - R * 0.35, cy - R * 0.35, R * 0.1, cx, cy, R);
    og.addColorStop(0, "#1d4f8f"); og.addColorStop(1, "#071a33");
    c.fillStyle = og; c.beginPath(); c.arc(cx, cy, R, 0, 6.283); c.fill();
    // land (orthographic)
    const lam0 = rotLon * Math.PI / 180, phi0 = tilt * Math.PI / 180;
    const sp0 = Math.sin(phi0), cp0 = Math.cos(phi0);
    c.save(); c.beginPath(); c.arc(cx, cy, R, 0, 6.283); c.clip();
    c.fillStyle = "#3e7f5a";
    for (const poly of window.SC_LAND) {
      for (const ring of poly) {
        c.beginPath(); let started = false, vis = 0;
        for (let i = 0; i < ring.length; i++) {
          const lam = ring[i][0] * Math.PI / 180, phi = ring[i][1] * Math.PI / 180;
          const cosc = sp0 * Math.sin(phi) + cp0 * Math.cos(phi) * Math.cos(lam - lam0);
          let x = Math.cos(phi) * Math.sin(lam - lam0), y = cp0 * Math.sin(phi) - sp0 * Math.cos(phi) * Math.cos(lam - lam0);
          if (cosc < 0) { const k = 1 / Math.hypot(x, y) || 1; x *= k; y *= k; } else vis++;
          const px = cx + x * R, py = cy - y * R;
          if (!started) { c.moveTo(px, py); started = true; } else c.lineTo(px, py);
        }
        if (vis > 0) c.fill();
      }
    }
    // night side shading
    const lx = lightDir[0], ly = lightDir[1];
    const sg = c.createLinearGradient(cx + lx * R, cy + ly * R, cx - lx * R, cy - ly * R);
    sg.addColorStop(0, "rgba(0,0,0,0)"); sg.addColorStop(0.45, "rgba(0,0,0,0.05)"); sg.addColorStop(0.75, "rgba(2,4,12,0.78)"); sg.addColorStop(1, "rgba(2,4,12,0.92)");
    c.fillStyle = sg; c.fillRect(cx - R, cy - R, 2 * R, 2 * R);
    c.restore();
    // atmosphere
    c.save(); c.globalCompositeOperation = "lighter";
    const ag = c.createRadialGradient(cx, cy, R * 0.92, cx, cy, R * 1.12);
    ag.addColorStop(0, "rgba(90,169,255,0)"); ag.addColorStop(0.35, "rgba(90,169,255,0.35)"); ag.addColorStop(1, "rgba(90,169,255,0)");
    c.fillStyle = ag; c.beginPath(); c.arc(cx, cy, R * 1.12, 0, 6.283); c.fill();
    c.restore();
  }

  // ---------- tardigrade (stylised, original vector drawing) ----------
  function tardigrade(c, x, y, s, t, curl, col) {
    // curl: 0 = active, 1 = fully contracted "tun"
    c.save(); c.translate(x, y); c.scale(s, s);
    c.rotate(Math.sin(t * 0.7) * 0.05 * (1 - curl));
    const bodyL = lerp(260, 150, curl), bodyH = lerp(110, 120, curl);
    const legLen = lerp(48, 6, curl);
    const segs = 5;
    // legs (4 pairs)
    for (let i = 0; i < 4; i++) {
      const lx = -bodyL * 0.38 + i * bodyL * 0.26;
      const ph = t * 5 + i * 1.3;
      const sw = Math.sin(ph) * 10 * (1 - curl);
      for (const side of [1]) {
        c.strokeStyle = hexA(col, 0.9); c.lineWidth = 22; c.lineCap = "round";
        c.beginPath(); c.moveTo(lx, bodyH * 0.25); c.lineTo(lx + sw, bodyH * 0.25 + legLen); c.stroke();
        // claws
        if (curl < 0.7) {
          c.strokeStyle = hexA("#1a1a1a", 0.8 * (1 - curl)); c.lineWidth = 3;
          for (let k = -1; k <= 1; k += 2) {
            c.beginPath(); c.moveTo(lx + sw, bodyH * 0.25 + legLen + 8); c.lineTo(lx + sw + k * 9, bodyH * 0.25 + legLen + 18); c.stroke();
          }
        }
      }
    }
    // body: overlapping segment ellipses
    for (let i = segs - 1; i >= 0; i--) {
      const sx = -bodyL / 2 + (i + 0.5) * (bodyL / segs);
      const g = c.createRadialGradient(sx - 10, -bodyH * 0.25, 4, sx, 0, bodyH * 0.75);
      g.addColorStop(0, "rgba(255,250,235,0.95)"); g.addColorStop(0.55, hexA(col, 0.92)); g.addColorStop(1, hexA(col, 0.55));
      c.fillStyle = g;
      c.beginPath(); c.ellipse(sx, 0, bodyL / segs * 0.85, bodyH * 0.55, 0, 0, 6.283); c.fill();
    }
    // head + mouth + eye spot
    const hx = -bodyL / 2 - 6;
    c.fillStyle = hexA(col, 0.95);
    c.beginPath(); c.ellipse(hx, -4, bodyH * 0.38, bodyH * 0.42, 0, 0, 6.283); c.fill();
    c.fillStyle = "rgba(30,25,20,0.8)";
    c.beginPath(); c.arc(hx - bodyH * 0.2, -10, 5, 0, 6.283); c.fill();
    c.beginPath(); c.arc(hx - bodyH * 0.34, 8, 6, 0, 6.283); c.fill();
    c.restore();
  }

  // ---------- visual kinds ----------
  const V = {};
  V.orbit = function (c, p) {
    bg(c, "#02030a", "#070b1c");
    stars(c, p.T, 0.6);
    const R = p.params.radius || 560;
    const cx = W / 2 + (p.params.offsetX || 0), cy = (p.params.cy || 1520) - p.u * 40;
    if (p.params.sun) {
      glow(c, W * 0.88, 260, 520, "#fff4d6", 0.55);
      glow(c, W * 0.88, 260, 140, "#ffffff", 0.9);
      // UV rays
      c.save(); c.globalCompositeOperation = "lighter";
      const r = mulberry32(3);
      for (let i = 0; i < 26; i++) {
        const ang = 2.2 + r() * 0.9, len = 900 + r() * 700, ph = (p.T * (0.6 + r()) + r()) % 1;
        const x0 = W * 0.88, y0 = 260;
        const x1 = x0 + Math.cos(ang) * len * ph, y1 = y0 + Math.sin(ang) * len * ph;
        const g = c.createLinearGradient(x0, y0, x1, y1);
        g.addColorStop(0, "rgba(180,120,255,0)"); g.addColorStop(1, `rgba(190,140,255,${0.5 * (1 - ph)})`);
        c.strokeStyle = g; c.lineWidth = 3; c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke();
      }
      c.restore();
    }
    globe(c, cx, cy, R, (p.params.lon || 20) + p.T * 6, p.params.tilt || 25, [0.6, -0.6]);
    // orbit path + capsule
    const oy = cy - R * 0.05, orx = R * 1.35, ory = R * 0.38;
    c.save(); c.strokeStyle = hexA(PAL.paper, 0.18); c.setLineDash([6, 10]); c.lineWidth = 2;
    c.beginPath(); c.ellipse(cx, oy, orx, ory, -0.18, Math.PI, 2 * Math.PI); c.stroke(); c.restore();
    const a = Math.PI + ((p.T * 0.18 + 0.15) % 1) * Math.PI;
    const sx = cx + orx * Math.cos(a) * Math.cos(-0.18) - ory * Math.sin(a) * Math.sin(-0.18);
    const sy = oy + orx * Math.cos(a) * Math.sin(-0.18) + ory * Math.sin(a) * Math.cos(-0.18);
    for (let k = 1; k < 14; k++) {
      const ak = a - k * 0.02;
      const tx = cx + orx * Math.cos(ak) * Math.cos(-0.18) - ory * Math.sin(ak) * Math.sin(-0.18);
      const ty = oy + orx * Math.cos(ak) * Math.sin(-0.18) + ory * Math.sin(ak) * Math.cos(-0.18);
      c.fillStyle = hexA(PAL.accent, 0.5 * (1 - k / 14)); c.beginPath(); c.arc(tx, ty, 8 - k * 0.4, 0, 6.283); c.fill();
    }
    glow(c, sx, sy, 60, PAL.accent, 0.6);
    c.fillStyle = PAL.accent; c.beginPath(); c.arc(sx, sy, 11, 0, 6.283); c.fill();
  };

  V.micro = function (c, p) {
    // microscope field
    bg(c, "#06140f", "#020806");
    const cx = W / 2, cy = 980;
    glow(c, cx, cy, 900, "#2f7a5c", 0.55);
    particles(c, p.T, 21, 90, "#bfe8d0", 7);
    const curl = p.params.state === "tun" ? ease.inOut(ramp(p.t, 0.4, Math.min(2.6, p.d - 0.2))) : 0;
    const s = (p.params.scale || 1.6) * (1 + 0.05 * p.u);
    const walk = p.params.state === "tun" ? 0 : (p.u - 0.5) * 120;
    if (p.params.creature) tardigrade(c, cx + walk, cy + Math.sin(p.T * 0.9) * 12, s, p.T, curl, "#d9c9a3");
    else { // out-of-focus specimen silhouettes drifting through the field
      const r2 = mulberry32(31);
      for (let i = 0; i < 7; i++) {
        const x = (r2() * W + p.T * (10 + r2() * 20)) % (W + 300) - 150, y = 300 + r2() * 1300, rr = 60 + r2() * 160;
        glow(c, x, y, rr, "#d9f2e0", 0.10 + 0.08 * r2());
      }
    }
    if (p.params.state === "eggs") {
      const r = mulberry32(5);
      for (let i = 0; i < 9; i++) {
        const ex = cx - 260 + r() * 520, ey = cy + 260 + r() * 160, pop = ease.back(ramp(p.t, 0.3 + i * 0.12, 0.7 + i * 0.12));
        c.fillStyle = hexA("#f2e6c8", 0.85 * pop); c.beginPath(); c.ellipse(ex, ey, 20 * pop, 16 * pop, 0, 0, 6.283); c.fill();
        c.strokeStyle = hexA(PAL.accent, 0.6 * pop); c.lineWidth = 2; c.stroke();
      }
    }
    // scale bar
    if (p.params.scale_label) {
      const a = ease.out(ramp(p.t, 0.6, 1.2));
      c.strokeStyle = hexA(PAL.paper, 0.85 * a); c.lineWidth = 4;
      c.beginPath(); c.moveTo(cx - 220, 1330); c.lineTo(cx - 220 + 440 * a, 1330); c.stroke();
      c.font = "600 34px 'JetBrains Mono'"; c.fillStyle = hexA(PAL.paper, a); c.textAlign = "center";
      c.fillText(p.params.scale_label, cx, 1385);
    }
    // eyepiece vignette
    const vg = c.createRadialGradient(cx, cy, 380, cx, cy, 980);
    vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(0.7, "rgba(0,0,0,0.55)"); vg.addColorStop(1, "rgba(0,0,0,0.95)");
    c.fillStyle = vg; c.fillRect(0, 0, W, H);
  };

  V.curve = function (c, p) {
    bg(c, PAL.ink, "#060609");
    glow(c, W / 2, 1000, 900, PAL.accent, 0.08);
    // faint grid
    c.strokeStyle = "rgba(255,255,255,0.05)"; c.lineWidth = 1;
    for (let x = 0; x <= W; x += 90) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, H); c.stroke(); }
    for (let y = 0; y <= H; y += 90) { c.beginPath(); c.moveTo(0, y); c.lineTo(W, y); c.stroke(); }
    const draw = ease.inOut(ramp(p.t, 0.0, 1.2));
    c.lineWidth = 14; c.lineCap = "round"; c.strokeStyle = PAL.paper;
    bellPath(c, W / 2, 1180, 860, 420, draw); c.stroke();
    const pop = ease.back(ramp(p.t, 1.0, 1.5));
    const dx = W / 2 + 360, dy = 1180 - 420 * Math.exp(-((2.7) ** 2) / 2) - 150 + Math.sin(p.T * 2) * 10;
    glow(c, dx, dy, 120 * pop, PAL.accent, 0.6);
    c.fillStyle = PAL.accent; c.beginPath(); c.arc(dx, dy, 30 * pop, 0, 6.283); c.fill();
  };

  V.field = function (c, p) {
    // flowing contour lines (brand texture)
    bg(c, PAL.ink, "#08080c");
    glow(c, W * 0.3, H * 0.35, 800, p.params.tint || PAL.cool, 0.12);
    glow(c, W * 0.8, H * 0.7, 700, PAL.accent, 0.07);
    c.lineWidth = 2;
    for (let k = 0; k < 26; k++) {
      c.strokeStyle = `rgba(244,241,234,${0.03 + 0.05 * (k % 5 === 0)})`;
      c.beginPath();
      for (let x = -20; x <= W + 20; x += 20) {
        const y = 200 + k * 64 + Math.sin(x * 0.006 + p.T * 0.35 + k * 0.4) * 40 + Math.sin(x * 0.013 - p.T * 0.2 + k) * 18;
        x < 0 ? c.moveTo(x, y) : c.lineTo(x, y);
      }
      c.stroke();
    }
    particles(c, p.T, 9, 40, PAL.paper, 3);
  };

  V.bars = function (c, p) {
    V.field(c, p);
    const bars = p.params.bars || [];
    const max = Math.max(...bars.map((b) => b.value), 1);
    const n = bars.length, bw = Math.min(260, 760 / n), gap = (860 - n * bw) / Math.max(1, n - 1 || 1);
    const base = 1380, hMax = 640;
    c.textAlign = "center";
    bars.forEach((b, i) => {
      const x = 110 + i * (bw + gap) + (n === 1 ? (860 - bw) / 2 : 0);
      const g = ease.out(ramp(p.t, 0.3 + i * 0.35, 1.3 + i * 0.35));
      const h = (b.value / max) * hMax * g;
      const col = b.highlight ? PAL.accent : PAL.paper;
      c.fillStyle = hexA(col, b.highlight ? 0.95 : 0.75);
      c.fillRect(x, base - h, bw, h);
      c.font = "700 64px 'Oswald'"; c.fillStyle = hexA(col, g);
      c.fillText(b.display || String(b.value), x + bw / 2, base - h - 24);
      c.font = "600 34px 'JetBrains Mono'"; c.fillStyle = hexA(PAL.paper, 0.85 * g);
      c.fillText(b.label, x + bw / 2, base + 56);
    });
    c.strokeStyle = hexA(PAL.paper, 0.4); c.lineWidth = 3; c.beginPath(); c.moveTo(90, base); c.lineTo(990, base); c.stroke();
    if (p.params.note) { c.font = "500 28px 'JetBrains Mono'"; c.fillStyle = hexA(PAL.dim, 0.9); c.fillText(p.params.note, W / 2, base + 110); }
  };

  V.dots = function (c, p) {
    V.field(c, p);
    const n = p.params.n || 80, hi = p.params.highlight || 0, cols = p.params.cols || 10;
    const sz = 64, x0 = (W - cols * sz) / 2 + sz / 2, y0 = 760;
    for (let i = 0; i < n; i++) {
      const r = Math.floor(i / cols), q = i % cols;
      const a = ease.back(ramp(p.t, 0.1 + i * 0.012, 0.5 + i * 0.012));
      const isHi = i < hi && p.t > 1.2 + i * 0.01;
      c.fillStyle = isHi ? PAL.accent : hexA(PAL.paper, 0.75);
      c.beginPath(); c.arc(x0 + q * sz, y0 + r * sz, 22 * a, 0, 6.283); c.fill();
    }
  };

  V.timeline = function (c, p) {
    V.field(c, p);
    const ev = p.params.events || [];
    const y = 1000, x0 = 120, x1 = 960;
    const prog = ease.inOut(ramp(p.t, 0.1, Math.max(0.6, p.d - 0.4)));
    c.strokeStyle = hexA(PAL.paper, 0.35); c.lineWidth = 4; c.beginPath(); c.moveTo(x0, y); c.lineTo(x1, y); c.stroke();
    c.strokeStyle = PAL.accent; c.beginPath(); c.moveTo(x0, y); c.lineTo(lerp(x0, x1, prog), y); c.stroke();
    c.textAlign = "center";
    ev.forEach((e, i) => {
      const fx = ev.length === 1 ? 0.5 : i / (ev.length - 1);
      const x = lerp(x0, x1, fx), on = prog >= fx - 0.001;
      c.fillStyle = on ? PAL.accent : hexA(PAL.paper, 0.4);
      c.beginPath(); c.arc(x, y, on ? 18 : 12, 0, 6.283); c.fill();
      c.font = "700 58px 'Oswald'"; c.fillStyle = hexA(PAL.paper, on ? 1 : 0.35);
      c.fillText(e.label, x, y - 50);
      if (e.sub) { c.font = "500 28px 'JetBrains Mono'"; c.fillText(e.sub, x, y + 70); }
    });
  };

  V.map = function (c, p) {
    bg(c, "#05070d", "#0a0f1a");
    const lon = p.params.lon || 0, lat = p.params.lat || 0;
    const z0 = p.params.zoomFrom || 1.2, z1 = p.params.zoomTo || 6;
    const z = Math.exp(lerp(Math.log(z0), Math.log(z1), ease.inOut(ramp(p.t, 0.2, p.d * 0.8))));
    const k = (W / 360) * z;
    const px = (lo) => W / 2 + (lo - lon) * k, py = (la) => 980 - (la - lat) * k * 1.15;
    c.fillStyle = "#1b2a3d"; c.strokeStyle = "rgba(140,170,210,0.5)"; c.lineWidth = 1.5;
    for (const poly of window.SC_LAND) for (const ring of poly) {
      c.beginPath(); ring.forEach(([x, y], i) => (i ? c.lineTo(px(x), py(y)) : c.moveTo(px(x), py(y)))); c.closePath(); c.fill(); c.stroke();
    }
    // graticule
    c.strokeStyle = "rgba(255,255,255,0.05)";
    for (let g = -180; g <= 180; g += 10) { c.beginPath(); c.moveTo(px(g), 0); c.lineTo(px(g), H); c.stroke(); }
    for (let g = -80; g <= 80; g += 10) { c.beginPath(); c.moveTo(0, py(g)); c.lineTo(W, py(g)); c.stroke(); }
    const pulse = (p.T * 1.2) % 1;
    c.strokeStyle = hexA(PAL.accent, 1 - pulse); c.lineWidth = 4; c.beginPath(); c.arc(W / 2, 980, 20 + pulse * 90, 0, 6.283); c.stroke();
    glow(c, W / 2, 980, 80, PAL.accent, 0.5);
    c.fillStyle = PAL.accent; c.beginPath(); c.arc(W / 2, 980, 16, 0, 6.283); c.fill();
    if (p.params.place) { c.font = "700 48px 'Oswald'"; c.textAlign = "center"; c.fillStyle = PAL.paper; c.fillText(p.params.place.toUpperCase(), W / 2, 1090); }
  };

  V.paper = function (c, p) {
    V.field(c, p);
    // stylised journal page (no real journal branding)
    const a = ease.out(ramp(p.t, 0, 0.6));
    c.save(); c.translate(W / 2, 1000 + (1 - a) * 80); c.rotate(-0.04 + p.u * 0.02);
    c.fillStyle = hexA(PAL.paper, 0.96 * a); c.fillRect(-380, -500, 760, 1000);
    c.fillStyle = "rgba(20,20,26,0.85)";
    const r = mulberry32(4);
    for (let i = 0; i < 26; i++) {
      const w = 560 + r() * 120, y = -300 + i * 30;
      if (i === 0) { c.fillRect(-300, -420, 600, 26); c.fillRect(-300, -380, 420, 26); continue; }
      c.fillStyle = "rgba(20,20,26,0.25)"; c.fillRect(-300, y, i % 7 === 6 ? w * 0.5 : w, 10);
    }
    const hl = ease.inOut(ramp(p.t, 0.8, 1.8));
    c.fillStyle = hexA(PAL.accent, 0.55); c.fillRect(-306, -426, 612 * hl, 38);
    c.restore();
  };

  V.image = function (c, p) {
    bg(c, "#000", "#000");
    const im = IMG[p.params.src];
    if (im && im.complete && im.naturalWidth) {
      const s = Math.max(W / im.naturalWidth, H / im.naturalHeight) * lerp(1.08, 1.2, p.u);
      const w = im.naturalWidth * s, h = im.naturalHeight * s;
      c.drawImage(im, (W - w) / 2 + lerp(-30, 30, p.u), (H - h) / 2, w, h);
    }
    const g = c.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, "rgba(0,0,0,0.55)"); g.addColorStop(0.4, "rgba(0,0,0,0.1)"); g.addColorStop(1, "rgba(0,0,0,0.7)");
    c.fillStyle = g; c.fillRect(0, 0, W, H);
  };

  V.frame = function (c, p) {
    bg(c, "#141019", "#07060a");
    // spotlight
    c.save(); c.globalCompositeOperation = "lighter";
    const sg = c.createRadialGradient(W / 2, 980, 50, W / 2, 980, 700);
    sg.addColorStop(0, "rgba(255,230,180,0.22)"); sg.addColorStop(1, "rgba(255,230,180,0)");
    c.fillStyle = sg; c.fillRect(0, 0, W, H); c.restore();
    const fw = 560, fh = 700, x = W / 2 - fw / 2, y = 980 - fh / 2;
    c.lineWidth = 46; c.strokeStyle = "#b08a3c"; c.strokeRect(x, y, fw, fh);
    c.lineWidth = 6; c.strokeStyle = "#e3c27a"; c.strokeRect(x - 20, y - 20, fw + 40, fh + 40); c.strokeRect(x + 20, y + 20, fw - 40, fh - 40);
    c.fillStyle = "rgba(0,0,0,0.35)"; c.fillRect(x + 23, y + 23, fw - 46, fh - 46);
  };

  V.cipher = function (c, p) {
    bg(c, "#0b0a08", "#050403");
    c.font = "500 40px 'JetBrains Mono'"; c.textAlign = "center";
    const r = mulberry32(17);
    for (let col = 0; col < 9; col++) {
      const sp = 30 + r() * 40, off = r() * 2000;
      for (let row = -1; row < 22; row++) {
        const y = ((row * 96 + p.T * sp + off) % (H + 96)) - 48;
        const num = 1 + Math.floor(r() * 999);
        const hi = (row * 7 + col * 3) % 23 === 0;
        c.fillStyle = hi ? PAL.accent : "rgba(230,220,200,0.28)";
        c.fillText(String(num), 80 + col * 115, y);
      }
    }
  };

  V.split = function (c, p) {
    V.field(c, p);
    const a = ease.out(ramp(p.t, 0, 0.5));
    c.fillStyle = hexA(PAL.paper, 0.06 * a); c.fillRect(60, 520, 460, 980);
    c.fillStyle = hexA(PAL.accent, 0.1 * a); c.fillRect(560, 520, 460, 980);
    c.fillStyle = hexA(PAL.paper, 0.3); c.fillRect(538, 520, 4, 980 * a);
  };

  // ---------- shot drawing (real images / procedural) ----------
  function coverDraw(c, im, p, move, fit) {
    const iw = im.naturalWidth, ih = im.naturalHeight;
    const u = ease.inOut(p.u);
    let z = 1.0, dx = 0, dy = 0;
    switch (move) {
      case "zoom_out": z = lerp(1.22, 1.04, u); break;
      case "pan_left": z = 1.18; dx = lerp(60, -60, u); break;
      case "pan_right": z = 1.18; dx = lerp(-60, 60, u); break;
      case "pan_up": z = 1.18; dy = lerp(60, -60, u); break;
      case "punch": z = 1.04 + 0.16 * ease.expo(ramp(p.t, 0, 0.25)) + 0.04 * u; break;
      case "still": z = 1.04; break;
      default: z = lerp(1.04, 1.22, u); // zoom_in
    }
    if (p.params.shake) { const s = 1 - ramp(p.t, 0, 0.6); dx += Math.sin(p.T * 90) * 14 * s; dy += Math.cos(p.T * 77) * 14 * s; }
    if (fit) {
      // blurred cover background + fitted foreground (for diagrams / odd aspect ratios)
      const sb = Math.max(W / iw, H / ih) * 1.15;
      c.save(); c.filter = "blur(28px) brightness(0.45)";
      c.drawImage(im, (W - iw * sb) / 2, (H - ih * sb) / 2, iw * sb, ih * sb); c.restore();
      const sf = Math.min((W * 0.94) / iw, (H * (LAND ? 0.86 : 0.62)) / ih) * z;
      const fx = (W - iw * sf) / 2 + dx, fy = H / 2 - (ih * sf) / 2 + dy;
      c.save(); c.shadowColor = "rgba(0,0,0,0.6)"; c.shadowBlur = 40;
      c.drawImage(im, fx, fy, iw * sf, ih * sf); c.restore();
    } else {
      c.filter = "contrast(1.08) saturate(1.12)";
      const s = Math.max(W / iw, H / ih) * z;
      const fx = p.params.focusX == null ? 0.5 : p.params.focusX, fy = p.params.focusY == null ? 0.5 : p.params.focusY;
      const w = iw * s, h = ih * s;
      const x = clamp(W / 2 - w * fx, W - w, 0) + dx, y = clamp(H / 2 - h * fy, H - h, 0) + dy;
      c.drawImage(im, x, y, w, h);
      c.filter = "none";
    }
    // grade
    const g = c.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, "rgba(0,0,0,0.35)"); g.addColorStop(0.35, "rgba(0,0,0,0.05)"); g.addColorStop(0.7, "rgba(0,0,0,0.15)"); g.addColorStop(1, "rgba(0,0,0,0.55)");
    c.fillStyle = g; c.fillRect(0, 0, W, H);
  }

  function drawShot(c, k, T) {
    const sh = D.shots[k];
    const d = sh.end - sh.start, tl = T - sh.start;
    const p = { T, t: tl, d, u: clamp(tl / d, 0, 1), params: sh };
    if (sh.type === "video") { c.clearRect(0, 0, W, H); return; } // native <video> layer shows through
    if (sh.type === "image" && IMG[sh.src] && IMG[sh.src].naturalWidth) {
      c.fillStyle = "#000"; c.fillRect(0, 0, W, H);
      coverDraw(c, IMG[sh.src], p, sh.move, sh.fit);
      return;
    }
    const fn = V[sh.kind] || V.field;
    if (LAND) {
      // draw the portrait procedural graphic, then show it over a darkened, blurred copy of itself
      const pc = pbuf.getContext("2d");
      W = 1080; H = 1920;
      try { pc.save(); pc.clearRect(0, 0, W, H); fn(pc, p); pc.restore(); } finally { W = CW; H = CH; }
      c.fillStyle = "#000"; c.fillRect(0, 0, W, H);
      c.save(); c.filter = "blur(30px) brightness(0.4)"; c.drawImage(pbuf, 0, (H - W * 1920 / 1080) / 2, W, W * 1920 / 1080); c.restore();
      const z = 1 + 0.04 * ease.inOut(p.u), ph = H * z, pw = ph * 1080 / 1920;
      c.drawImage(pbuf, (W - pw) / 2, (H - ph) / 2, pw, ph);
      return;
    }
    c.save();
    const z = 1 + 0.06 * ease.inOut(p.u);
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2);
    fn(c, p);
    c.restore();
  }

  // ---------- DOM overlays ----------
  const ov = document.getElementById("ov");
  const capEl = document.getElementById("cap");
  const srcEl = document.getElementById("src");
  const bugEl = document.getElementById("bug");
  const discEl = document.getElementById("disc");
  const flashEl = document.getElementById("flash");
  const vids = Array.from(document.querySelectorAll("video.shotvid"));

  D.scenes.forEach((s, i) => {
    const el = document.createElement("div");
    el.className = "scene-ov"; el.id = "sov" + i;
    let html = "";
    if (s.headline) {
      html += `<div class="headline ${s.headline_pos || "top"}">` +
        s.headline.split(" ").map((w, k) => `<span class="hw" data-k="${k}">${w.replace(/\*(.+?)\*/g, "<em>$1</em>")}</span>`).join(" ") + "</div>";
    }
    if (s.stat) {
      html += `<div class="stat"><div class="stat-num">0</div><div class="stat-label">${s.stat.label || ""}</div></div>`;
    }
    if (s.chips) html += `<div class="chips">${s.chips.map((c) => `<span class="chip">${c}</span>`).join("")}</div>`;
    if (s.chapter) html += `<div class="chapter"><div class="ch-n">${s.chapter.label || ""}</div><div class="ch-t">${s.chapter.title}</div></div>`;
    if (s.endcard) html += `<div class="endcard"><div class="ec-name">STRANGE CURVE</div><div class="ec-tag">${D.tagline || ""}</div><div class="ec-handle">@strangecurve</div></div>`;
    el.innerHTML = html;
    ov.appendChild(el);
  });

  // caption groups: 1-3 words, break on punctuation / pauses
  const groups = [];
  (function () {
    let cur = [];
    const flush = () => { if (cur.length) { groups.push(cur); cur = []; } };
    D.words.forEach((w, i) => {
      const nxt = D.words[i + 1];
      cur.push(w);
      const len = cur.map((x) => x.w).join(" ").length;
      if (LAND) {
        // long-form: calm subtitle lines (up to ~7 words), break on sentence ends and real pauses
        if (/[.!?]$/.test(w.w) || cur.length >= 7 || len > 38 || (nxt && nxt.s - w.e > 0.35) || (/[,;:]$/.test(w.w) && cur.length >= 4)) flush();
      } else if (/[.,!?;:]$/.test(w.w) || cur.length >= 3 || len > 14 || (nxt && nxt.s - w.e > 0.22)) flush();
    });
    flush();
  })();
  const EMPH = new Set((D.emphasis || []).map((x) => x.toLowerCase()));
  const clean = (w) => w.toLowerCase().replace(/[^a-z0-9%$'.-]/g, "").replace(/\.$/, "");

  const idxAt = (arr, t) => { for (let i = 0; i < arr.length; i++) if (t < arr[i].end) return i; return arr.length - 1; };

  function renderAt(T) {
    const k = idxAt(D.shots, T), sh = D.shots[k];
    // background
    drawShot(ctx, k, T);
    const sinceCut = T - sh.start;
    // vignette + grain (skip over native video to keep it transparent except grade)
    const vg = LAND ? ctx.createRadialGradient(W / 2, H / 2, 640, W / 2, H / 2, 1300)
                    : ctx.createRadialGradient(W / 2, H / 2, 520, W / 2, H / 2, 1250);
    vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,0.5)");
    ctx.fillStyle = vg; ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.globalAlpha = 0.06; ctx.globalCompositeOperation = "overlay";
    const f = Math.floor(T * 30), ox = (f * 73) % 256, oy = (f * 151) % 256;
    ctx.translate(-ox, -oy); ctx.fillStyle = ctx.createPattern(grain, "repeat"); ctx.fillRect(0, 0, W + 256, H + 256);
    ctx.restore();

    // native video shots: visibility + ken burns
    vids.forEach((v) => {
      const s = +v.dataset.shot, on = s === k;
      v.style.visibility = on ? "visible" : "hidden";
      if (on) { const u = clamp(sinceCut / (sh.end - sh.start), 0, 1); v.style.transform = `scale(${lerp(1.03, 1.15, ease.inOut(u))})`; }
    });

    // cut transition: flash / punch
    const tr = sh.transition || (k === 0 ? "none" : "flash");
    let fl = 0;
    if (k > 0 && tr === "flash") fl = 0.55 * (1 - ramp(sinceCut, 0, 0.12));
    if (k > 0 && tr === "white") fl = 0.95 * (1 - ramp(sinceCut, 0, 0.2));
    flashEl.style.opacity = fl;
    if (tr === "zoom" && k > 0) {
      const a = 1 - ramp(sinceCut, 0, 0.22);
      cv.style.transform = `scale(${1 + 0.18 * a})`;
    } else cv.style.transform = "none";

    // scene overlays
    D.scenes.forEach((sc, i) => {
      const el = document.getElementById("sov" + i);
      const tl = T - sc.start, d = sc.end - sc.start;
      const visible = T >= sc.start && T < sc.end;
      el.style.display = visible ? "block" : "none";
      if (!visible) return;
      el.style.opacity = 1 - ramp(tl, d - 0.15, d);
      const hl = el.querySelector(".headline");
      if (hl) hl.style.opacity = 1 - ramp(tl, (sc.headline_hold || 2.2) - 0.2, sc.headline_hold || 2.2);
      el.querySelectorAll(".hw").forEach((w) => {
        const kk = +w.dataset.k, a = ease.back(ramp(tl, 0.0 + kk * 0.07, 0.22 + kk * 0.07));
        w.style.opacity = clamp(a * 1.2, 0, 1);
        w.style.transform = `translateY(${(1 - a) * 50}px) scale(${0.8 + 0.2 * a})`;
      });
      const sn = el.querySelector(".stat-num");
      if (sn) {
        const st = sc.stat, t0 = (st.t0 || 0), hold = st.hold || 2.8, ts = tl - t0;
        const statEl = el.querySelector(".stat");
        statEl.style.display = ts >= -0.02 && ts < hold ? "block" : "none";
        statEl.style.opacity = 1 - ramp(ts, hold - 0.2, hold);
        const a = ease.expo(ramp(ts, 0.0, 1.1)), dec = st.decimals || 0;
        sn.textContent = (st.prefix || "") + (st.value * a).toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec }) + (st.suffix || "");
        sn.style.transform = `scale(${0.6 + 0.4 * ease.back(ramp(ts, 0.0, 0.4))})`;
        el.querySelector(".stat-label").style.opacity = ramp(ts, 0.3, 0.6);
      }
      el.querySelectorAll(".chip").forEach((cEl, k2) => {
        const a = ease.out(ramp(tl, 0.3 + k2 * 0.25, 0.6 + k2 * 0.25));
        cEl.style.opacity = a; cEl.style.transform = `translateX(${(1 - a) * -40}px)`;
      });
      const ch = el.querySelector(".chapter");
      if (ch) {
        const hold = sc.chapter.hold || 3.2, a = ease.out(ramp(tl, 0.0, 0.5)) * (1 - ramp(tl, hold - 0.4, hold));
        ch.style.opacity = a; ch.style.transform = `translateX(${(1 - ease.out(ramp(tl, 0, 0.6))) * -60}px)`;
      }
      const ec = el.querySelector(".endcard");
      if (ec) { const a = ease.out(ramp(tl, 0.3, 0.9)); ec.style.opacity = a; ec.style.transform = `translateY(${(1 - a) * 40}px)`; }
    });

    // captions (hidden while a headline or end card is on screen)
    const sc = D.scenes[idxAt(D.scenes, T)];
    const capOff = sc.endcard;
    let gi = -1;
    for (let q = 0; q < groups.length; q++) {
      const g = groups[q], nx = groups[q + 1];
      const until = nx ? Math.min(nx[0].s, g[g.length - 1].e + 0.5) : g[g.length - 1].e + 0.4;
      if (T >= g[0].s - 0.03 && T < until) { gi = q; break; }
    }
    if (gi < 0 || capOff) capEl.style.opacity = 0;
    else {
      const g = groups[gi];
      if (capEl.dataset.g !== String(gi)) {
        capEl.dataset.g = gi;
        capEl.innerHTML = g.map((w, q) => `<span class="cw${EMPH.has(clean(w.w)) ? " em" : ""}" data-k="${q}">${w.w.replace(/[,;:]$/, "")}</span>`).join(" ");
      }
      capEl.style.opacity = 1;
      if (LAND) {
        capEl.style.transform = "translate(-50%,0)";
        capEl.querySelectorAll(".cw").forEach((sp) => sp.classList.add("on"));
      } else {
        const pop = ease.back(ramp(T, g[0].s - 0.03, g[0].s + 0.09));
        capEl.style.transform = `translate(-50%,-50%) scale(${0.75 + 0.25 * pop})`;
        capEl.querySelectorAll(".cw").forEach((sp, q) => sp.classList.toggle("on", T >= g[q].s - 0.02));
      }
    }

    const sl = sc.source_label || "";
    const lab = sh.label || "";
    srcEl.textContent = (sl ? "Source: " + sl : "") + (lab ? (sl ? "  ·  " : "") + lab : "");
    srcEl.style.opacity = sl || lab ? 0.85 : 0;
    discEl.style.opacity = D.disclaimer ? 0.85 : 0;
    bugEl.style.opacity = sc.endcard ? 0 : 0.9;
  }

  window.__hf = window.__hf || {};
  window.__hf.buildReady = window.__hf.buildReady || {};
  window.__hf.buildReady.fonts = document.fonts.ready;
  window.__hf.buildReady.images = Promise.all(Object.values(IMG).map((im) => (im.decode ? im.decode().catch(() => {}) : Promise.resolve())));
  window.addEventListener("hf-seek", (e) => renderAt(e.detail.time));
  window.SC_RENDER_AT = renderAt;
  renderAt(0);
})();
