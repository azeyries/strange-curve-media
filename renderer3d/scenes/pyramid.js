// The Great Pyramid and the gap found with muons. 1 unit = 1/0.3 m; +x is north. Passage positions follow the
// published survey; the gap's shape and tilt are not known, so it is drawn as a glow and labelled approximate.
import { THREE, R, S, ramp, lerp, clamp, win, rng, scene, clip, sliceAxis, mat, flat, add, box, canvasTex, many, person, glow, daylight, cutPlane, carved, proj, tag, big, RED, ACC, W, g } from "../kit.js";
const rnd = rng(77), M = 0.3, HB = 34.5, HT = 43.2, N = 48, ST = HT / N;
const L = daylight({ sunAt: [70, 95, 85], box: [-80, 80, 90, -80], sky: ["#3b86c4", "#a9cbe0", "#f3e6cd"], fog: ["#eadfc8", 230, 760], ground: "#c9a871", fill: 1.5, power: 3.1, far: 340 });

// ---------- desert ----------
const sandTex = canvasTex(1024, 1024, (q) => { q.fillStyle = "#dcbc86"; q.fillRect(0, 0, 1024, 1024); for (let i = 0; i < 9000; i++) { q.fillStyle = ["#e6c995", "#cfac74", "#d8b67e", "#c49f68"][i % 4]; q.globalAlpha = 0.4; q.beginPath(); q.ellipse(rnd() * 1024, rnd() * 1024, 2 + rnd() * 16, 1 + rnd() * 4, 0, 0, 7); q.fill(); } }, [22, 22]);
{ const s = add(new THREE.PlaneGeometry(1500, 1500), mat("#ffffff", { map: sandTex }, "#b8925c"), scene); s.rotation.x = -Math.PI / 2; }
const stoneTex = canvasTex(1024, 256, (q) => { for (let y = 0; y < 4; y++) for (let x = -1; x < 14; x++) { const v = rnd(); q.fillStyle = `hsl(${37 + v * 5},${36 + v * 12}%,${61 + v * 13}%)`; q.fillRect(x * 80 + (y % 2) * 40, y * 64, 80, 64); q.strokeStyle = "rgba(90,62,30,.45)"; q.lineWidth = 3; q.strokeRect(x * 80 + (y % 2) * 40, y * 64, 80, 64); } }, [5, 1]);
const inner = new THREE.Plane(), stone = mat("#ffffff", { map: stoneTex, clippingPlanes: [inner] }, "#cfa96d"); stoneTex.repeat.set(1, 1);
const steps = new THREE.Group(); scene.add(steps);
for (let i = 0; i < N; i++) { const w = 2 * HB * (1 - i / N), b = box(w, ST, w, 0, (i + 0.5) * ST, 0, stone, steps), u = b.geometry.attributes.uv, o = rnd(); for (let j = 0; j < u.count; j++) u.setXY(j, u.getX(j) * w / 14 + o, u.getY(j) * 0.25 + (i % 4) / 4); } // the pyramid, simplified to 48 steps
for (const [x, z, b, h] of [[-105, -120, 32, 40], [-170, -205, 17, 19]]) for (let i = 0; i < 30; i++) box(2 * b * (1 - i / 30), h / 30, 2 * b * (1 - i / 30), x, (i + 0.5) * h / 30, z, stone);
const blocks = Array.from({ length: 70 }, () => { const a = rnd() * 6.28, r = 48 + rnd() * 45; return [Math.cos(a) * r, 0.3, Math.sin(a) * r, rnd() * 3, 0.5 + rnd()]; }); many(new THREE.BoxGeometry(1.2, 0.9, 1), stone, blocks);
for (let i = 0; i < 34; i++) person(-36 + rnd() * 84, 0, 37 + rnd() * 22, ["#c8443c", "#2f6db3", "#f4f4f4", "#e3b13b", "#3b3b46"][i % 5], scene, 0.5);
for (let i = 0; i < 7; i++) { const c = new THREE.Group(), m = mat("#b98a55"); scene.add(c); c.position.set(20 + i * 3.2, 0, 52 + (i % 2)); box(1.5, 0.7, 0.6, 0, 1.4, 0, m, c); const hump = add(new THREE.SphereGeometry(0.4, 10, 8), m, c); hump.position.y = 1.9; box(0.25, 1, 0.25, 0.9, 1.9, 0, m, c); box(0.5, 0.25, 0.25, 1.05, 2.4, 0, m, c); for (const q of [-0.6, 0.6]) for (const z of [-0.2, 0.2]) box(0.14, 1.1, 0.14, q, 0.55, z, m, c); }

// ---------- the cut face, with every known passage ----------
const strata = canvasTex(1024, 2048, (q, w, h) => { q.fillStyle = "#a9875a"; q.fillRect(0, 0, w, h); for (let i = 0; i < 240; i++) { q.strokeStyle = i % 2 ? "rgba(70,48,24,.22)" : "rgba(255,232,190,.18)"; q.lineWidth = 2 + rnd() * 8; const y = rnd() * h; q.beginPath(); q.moveTo(0, y); q.bezierCurveTo(w * 0.3, y + 30, w * 0.6, y - 30, w, y); q.stroke(); } });
const PX = 60, CWd = 72, CHt = 58, TOP = 44, X = (m) => (m * M + CWd / 2) * PX, Y = (m) => (TOP - m * M) * PX;
const masonry = (q) => { const k = rng(5); q.drawImage(strata.image, 0, 0, 1024, 14 / 90 * 2048, 0, TOP * PX, CWd * PX, 14 * PX);
  for (let i = 0; i < N; i++) { const hw = HB * (1 - i / N), y0 = (TOP - (i + 1) * ST) * PX, x0 = (CWd / 2 - hw) * PX, x1 = (CWd / 2 + hw) * PX; let x = x0; while (x < x1) { const bw = Math.min((1 + k() * 1.5) * PX, x1 - x), v = k(); q.fillStyle = `hsl(${35 + v * 6},${40 + v * 8}%,${58 + v * 11}%)`; q.fillRect(x, y0, bw + 1, ST * PX + 1); q.strokeStyle = "rgba(96,66,32,.42)"; q.lineWidth = 3; q.strokeRect(x, y0, bw, ST * PX); x += bw; } }
};
const face = carved(CWd, CHt, 0, TOP, PX, (q, w, h) => { masonry(q);
  q.globalCompositeOperation = "destination-out"; q.strokeStyle = q.fillStyle = "#000"; q.lineJoin = "miter";
  const way = (pts, m) => { q.lineWidth = m * M * PX; q.beginPath(); pts.forEach(([a, b], i) => q[i ? "lineTo" : "moveTo"](X(a), Y(b))); q.stroke(); }, room = (x, y, a, b) => q.fillRect(X(x), Y(y + b), a * M * PX, b * M * PX);
  way([[104, 17.6], [8, -29.4], [2, -29.4]], 2.2); room(-7, -31, 10, 4.5); // way in, and the chamber under the ground
  way([[77, 4.5], [41, 22.4], [2, 22.4]], 2.2); room(-3, 21, 6, 6.5); // up to the Queen's Chamber
  q.beginPath(); [[43, 21], [41.5, 30.4], [-1, 51.4], [-1, 42.6]].forEach(([a, b], i) => q[i ? "lineTo" : "moveTo"](X(a), Y(b))); q.fill(); // Grand Gallery
  way([[0, 44], [-6, 44]], 2.2); room(-11, 43, 6.5, 6); for (let i = 0; i < 4; i++) room(-10.6, 50.4 + i * 2.6, 5.7, 1.3); // King's Chamber and the gaps above it
}, { depth: 1.5, layers: 10 });
const backWall = add(new THREE.ShapeGeometry(new THREE.Shape([[-33, -13.5], [33, -13.5], [33, 0], [0, 41], [-33, 0]].map((p) => new THREE.Vector2(...p)))), flat({ map: canvasTex(8, 256, (q) => { const d = q.createLinearGradient(0, 0, 0, 256); d.addColorStop(0, "#8a5f2e"); d.addColorStop(1, "#4a3118"); q.fillStyle = d; q.fillRect(0, 0, 8, 256); }) }), scene, false); { const u = backWall.geometry.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, 0.5, (u.getY(i) + 14) / 58); } backWall.position.z = -1.52; face.add(backWall); backWall.renderOrder = -19;
const lampsIn = [[0, 24, 5], [-8, 46, 5], [20, 36, 11], [10, 31, 7], [-2, -29, 5]].map(([x, y, s]) => { const l = glow("#ffb347", s, s, face); l.position.set(x * M, y * M, -1.3); l.material.opacity = 0.55; return l; });
box(0.7, 0.32, 0.4, -9.4 * M, 43.6 * M, -0.8, flat({ color: "#6b4a3c" }), face, false); // the stone box in the King's Chamber
for (const [x, y] of [[-6.3, 43], [1.6, 21], [30, 27.2]]) person(x * M, y * M, -0.5, "#e8e2d0", face, 0.32);
const ground = [cutPlane(500, 90, 0, 0, strata), cutPlane(214, 90, -143, 0, strata), cutPlane(214, 90, 143, 0, strata), cutPlane(72, 90, 0, 0, strata)]; ground[3].position.z = -1.6;
// the plain face shown while the slice is still moving: only the steps wide enough to reach it
const reach = new THREE.Plane(new THREE.Vector3(0, -1, 0), 0), plain = add(new THREE.PlaneGeometry(CWd, CHt), flat({ map: canvasTex(CWd * 24, CHt * 24, (q) => { q.scale(0.4, 0.4); masonry(q); }), alphaTest: 0.5, clippingPlanes: [reach] }), scene, false);

// ---------- detectors: film and counters inside, telescopes outside ----------
const detM = flat({ color: "#2fd6ff" }), det = new THREE.Group(); scene.add(det); box(1.1, 0.14, 0.7, -0.1, 21 * M + 0.12, -0.5, detM, det, false); box(0.3, 0.5, 0.5, 0.5, 21 * M + 0.3, -0.7, detM, det, false);
const outD = [0, 1].map((i) => { const o = new THREE.Group(); scene.add(o); o.position.set(39 + i * 3.4, 0, -1.5); box(2.2, 1.5, 1.8, 0, 0.75, 0, mat("#f4f6f8"), o); const p = box(1.8, 1.8, 0.2, -0.3, 2.2, 0, flat({ color: "#2fd6ff" }), o, false); p.rotation.set(0, Math.PI / 2, 0.55); return o; });

// ---------- the gap ----------
const A = [38 * M, 46.5 * M], B = [10 * M, 60.5 * M], MID = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], TILT = Math.atan2(B[1] - A[1], B[0] - A[0]) + Math.PI;
const gap = new THREE.Group(); scene.add(gap); gap.position.set(...MID, 0.12); gap.rotation.z = TILT;
const LEN = Math.hypot(B[0] - A[0], B[1] - A[1]), soft = add(new THREE.PlaneGeometry(LEN + 1.6, 3.4), flat({ transparent: true, depthWrite: false, map: canvasTex(512, 160, (q, w, h) => { q.filter = "blur(14px)"; q.fillStyle = "#0d1f33"; q.beginPath(); q.roundRect(50, 38, w - 100, h - 76, 42); q.fill(); q.filter = "blur(5px)"; q.strokeStyle = "#62e6ff"; q.lineWidth = 9; q.stroke(); }) }), gap, false);
const halo = glow("#3fdcff", LEN * 1.7, 9, gap); halo.position.z = 0.1;

// ---------- muons, drawn over the picture ----------
const surf = (x) => HT * (1 - Math.abs(x) / HB), mu = Array.from({ length: 330 }, () => { const x = -46 + rnd() * 100, a = (rnd() - 0.5) * 0.5; return { x, a, o: rnd(), v: 0.8 + rnd() * 0.5, d: 3 + Math.pow(rnd(), 1.6) * 34, thru: rnd() < 0.1 }; });
function muons(t, a, near) { if (a <= 0) return; g.save(); g.lineCap = "round"; for (const m of mu) { const cyc = 1.7 / m.v, u = ((t / cyc + m.o) % 1), y = 62 - u * 78, px = (yy) => m.x + m.a * (30 - yy) * 0.5; let hit = -99; for (let yy = 44; yy > 0; yy -= 1) if (yy < surf(px(yy))) { hit = yy; break; }
  const stop = m.thru || hit < 0 ? -14 : hit - m.d, len = near ? 2.2 : 3.6, y1 = Math.max(y, stop), y0 = Math.max(y + len, stop); if (y0 <= y1) { const f = (stop - y) / 5; if (stop > -10 && f < 1) { const p = proj(px(stop), stop, 0.2); g.globalAlpha = a * (1 - f); g.fillStyle = "#ffb03a"; g.beginPath(); g.arc(p[0], p[1], 5 + 9 * f, 0, 7); g.fill(); } continue; }
  const p = proj(px(y1), y1, 0.2), q = proj(px(y0), y0, 0.2); g.globalAlpha = a * 0.35; g.strokeStyle = "#5fe9ff"; g.lineWidth = 12; g.beginPath(); g.moveTo(...p); g.lineTo(...q); g.stroke(); g.globalAlpha = a; g.strokeStyle = "#eafcff"; g.lineWidth = 4; g.stroke(); } g.restore(); }
// the count: each dot is one direction; brighter means more particles arrived
const GX = 26, GY = 11, noise = Array.from({ length: GX * GY }, () => [rnd(), rnd()]);
function count(t, a, fill, hot) { if (a <= 0) return; const cw = 34, x0 = W / 2 - GX * cw / 2, y0 = 385; g.save(); g.globalAlpha = a * 0.9; g.fillStyle = "#0b1826"; g.beginPath(); g.roundRect(x0 - 30, y0 - 84, GX * cw + 60, GY * cw + 114, 24); g.fill(); g.globalAlpha = a; g.fillStyle = "#cfeffa"; g.font = "600 40px Oswald"; g.textAlign = "left"; g.fillText("PARTICLES COUNTED", x0, y0 - 28);
  for (let i = 0; i < GX * GY; i++) { const cx = i % GX, cy = (i / GX) | 0, dx = (cx - 15.5) / 3.6, dy = (cy - 4.5 + (cx - 15.5) * 0.28) / 1.5, h = Math.exp(-(dx * dx + dy * dy)), base = 0.16 + 0.26 * (cy / GY) + 0.16 * noise[i][0], v = clamp(fill * 1.35 - noise[i][1] * 0.35) * (base + hot * h * 0.95); g.fillStyle = `rgb(${lerp(30, 255, clamp(v * 1.5 - 0.55))},${lerp(60, 232, clamp(v * 1.15))},${lerp(90, 255, clamp(v * 2)) - 150 * clamp(v * 1.5 - 0.7)})`; g.beginPath(); g.arc(x0 + cx * cw + cw / 2, y0 + cy * cw + cw / 2, 5 + 10 * clamp(v), 0, 7); g.fill(); } g.restore(); }

export function tell({ at, s, E }) {
  const K = { king: at(1, "kings"), queen: at(1, "queens"), gal: at(1, "gallery"), drill: at(2, "drilling"), mu: at(3, "muons"), rock: at(3, "rock"), stops: at(3, "stops"), ins: at(4, "inside"), out: at(4, "outside"), cnt: at(4, "counted"), many: at(5, "many"), one: at(5, "one"), above: at(5, "above"), hid: at(5, "hidden"), m30: at(5, "30"), three: at(6, "three"), but: at(6, "but"), nob: at(6, "nobody", 1), yrs: at(7, "4500") };
  const home = [[3, 19.5, 38], [6.6, 14.6, 0], 40];
  const shots = [
    [[0, ...home], [s[1], [2, 19, 48], [5.2, 13.2, 0], 40], [K.gal, [6, 17, 56], [3.6, 11.5, 0], 40], [s[2], [8, 17, 60], [3.4, 11.5, 0], 40]],
    [[s[2], [95, 9, 150], [2, 20, 0], 40], [s[3], [78, 14, 158], [2, 21, 0], 40], [K.mu, [40, 26, 170], [2, 24, 0], 40], [K.rock, [12, 28, 160], [1, 23, 0], 40], [s[4], [4, 22, 118], [1, 18, 0], 40]],
    [[s[4], [2.6, 8.6, 15], [0.3, 7.6, 0], 40], [K.out - 0.35, [2, 8.6, 13.4], [0.2, 7.5, 0], 40], [K.out + 0.55, [42, 5, 24], [40.5, 4.4, 0], 40], [K.cnt, [41, 7, 34], [38, 6, 0], 40], [s[5], [22, 14, 78], [14, 13, 0], 40]],
    [[s[5], [10, 16, 74], [5, 14.6, 0], 40], [K.above, [5, 17, 56], [6, 15.4, 0], 40], [K.hid + 0.2, [9, 18.5, 33], [7, 16.6, 0], 40], [s[6], [10, 19, 31], [7.2, 16.8, 0], 40], [K.but, [2, 21, 34], [6.8, 16.2, 0], 40], [s[7], [-1, 24, 40], [6.4, 15.2, 0], 40], [E, ...home]],
  ];
  let was;
  function world(t) {
    sliceAxis("z"); const c = t < s[2] ? 0 : t < s[3] ? 500 : t < s[4] ? lerp(37, 0, S(t, K.mu + 0.5, K.rock)) : 0; clip.constant = t >= s[3] && t < K.mu + 0.4 ? 500 : c;
    const cut = clip.constant < 0.4; face.visible = cut; steps.visible = !cut || (t > K.out - 0.35 && t < K.above); // behind the cut face the steps cost time and are never seen
    plain.visible = !cut && c < HB; plain.position.set(0, TOP - CHt / 2, c + 0.02); reach.constant = HT * (1 - c / HB); ground[0].visible = !cut && c < 60; ground[0].position.z = c - 0.03; for (const m of ground.slice(1)) m.visible = cut; inner.copy(clip); if (cut) inner.constant = -1.55;
    if (cut !== was) R.shadowMap.needsUpdate = true; R.shadowMap.autoUpdate = !cut; was = cut; // nothing that casts a shadow moves once it is cut det.visible = cut && t >= s[4];
    outD.forEach((o) => { o.visible = t >= s[4] - 0.6 && t < s[6]; });
    L.night(0.8 * S(t, s[3], K.mu + 0.4) * (1 - S(t, K.above, K.hid)));
    const a = t < s[1] ? 1 - S(t, s[1] - 0.45, s[1]) : S(t, K.hid - 0.35, K.hid + 0.25); gap.visible = a > 0.01; soft.material.opacity = a; halo.material.opacity = a * (0.5 + 0.22 * Math.cos((t < s[1] ? t : t - E) * 4.2));
    detM.color.set("#2fd6ff").multiplyScalar(0.85 + 0.15 * Math.sin(t * 9)); lampsIn.forEach((l) => (l.material.opacity = 0.5));
  }
  function overlay(t) {
    const near = t >= s[4], P = (x, y) => proj(x * M, y * M, 0);
    muons(t, S(t, K.mu - 0.3, K.mu + 0.3) * (1 - S(t, K.above + 0.3, K.hid)), near);
    const q = t < s[1] ? 1 - S(t, s[1] - 0.4, s[1]) : S(t, K.nob - 0.3, K.nob); if (q > 0) { const p = proj(MID[0], MID[1], 0.2); g.save(); g.globalAlpha = q; g.font = "700 150px Oswald"; g.textAlign = "center"; g.textBaseline = "middle"; g.lineJoin = "round"; g.strokeStyle = "#07131f"; g.lineWidth = 20; g.strokeText("?", ...p); g.fillStyle = "#fff"; g.fillText("?", ...p); g.restore(); }
    tag("KING'S CHAMBER", 330, 480, win(t, K.king, s[2]), { to: P(-8, 46) }); tag("QUEEN'S CHAMBER", 330, 1080, win(t, K.queen, s[2]), { to: P(0, 24) }); tag("GRAND GALLERY", 760, 580, win(t, K.gal - 0.35, s[2]), { to: P(21, 36), bg: "acc" });
    tag("NO DRILLING", W / 2, 430, win(t, K.drill - 0.2, s[3]), { size: 72, bg: RED });
    big("MUONS", "PARTICLES FROM THE SKY", 470, win(t, K.mu, K.rock)); tag("ROCK STOPS MANY OF THEM", W / 2, 440, win(t, K.rock + 0.1, s[4]), { size: 58, bg: "#ffb03a" });
    tag("DETECTORS INSIDE", W / 2, 440, win(t, K.ins, K.out - 0.25), { size: 62, bg: "#2fd6ff", to: P(0.3, 22.4) }); tag("AND OUTSIDE", W / 2, 440, win(t, K.out + 0.1, K.cnt), { size: 62, bg: "#2fd6ff", to: proj(39, 2.4, -1) });
    count(t, win(t, K.cnt + 0.05, K.hid - 0.1), S(t, K.cnt, s[5] + 0.4), S(t, K.many, K.one + 0.2)); tag("TOO MANY HERE", W / 2 + 80, 850, win(t, K.one, K.hid - 0.15), { size: 54, bg: "#ffe14d", to: [W / 2 + 85, 590] });
    tag("HIDDEN GAP", W / 2, 420, win(t, K.hid, K.m30 - 0.05), { size: 76, bg: "acc" }); big("30+ METRES", "LONG · SHAPE IS APPROXIMATE", 470, win(t, K.m30, s[6]));
    const d = win(t, K.m30, s[6]); if (d > 0) { const n = [-Math.sin(TILT) * 2.1, Math.cos(TILT) * 2.1], u = S(t, K.m30, K.m30 + 0.5), a = proj(A[0] - n[0], A[1] - n[1], 0.1), b = proj(lerp(A[0], B[0], u) - n[0], lerp(A[1], B[1], u) - n[1], 0.1); g.save(); g.globalAlpha = d; g.strokeStyle = "#fff"; g.lineWidth = 8; g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); for (const p of [a, b]) { g.beginPath(); g.moveTo(p[0] - 12, p[1] - 26); g.lineTo(p[0] + 12, p[1] + 26); g.stroke(); } g.restore(); }
    big("3 METHODS", "SAME ANSWER", 470, win(t, K.three, K.but - 0.05)); tag("NOBODY HAS BEEN INSIDE", W / 2, 430, win(t, K.but + 0.1, K.nob), { size: 62 }); tag("NOBODY KNOWS WHAT IT'S FOR", W / 2, 430, win(t, K.nob, s[7]), { size: 58, bg: "acc" });
    big("4,500 YEARS", "", 490, win(t, K.yrs - 0.1, E - 0.45));
  }
  return { shots, world, overlay };
}
