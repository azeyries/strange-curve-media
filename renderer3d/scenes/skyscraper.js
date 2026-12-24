// Citicorp Center, New York: the 1978 night welding. 1 unit = 4 metres.
// The church corner is front-left (-x, +z). Four stilts stand mid-side.
import { THREE, S, ramp, lerp, clamp, back, win, rng, scene, mat, flat, add, box, many, rod, person, daylight, canvasTex, glow, proj, tag, arrow, big, RED, W } from "../kit.js";
const rnd = rng(21), HW = 6, Y0 = 8.75, TIER = 7.6, TOP = Y0 + TIER * 7, NT = 6;
const L = daylight({ sunAt: [70, 95, 90], box: [-90, 90, 95, -60], fog: ["#d5e2ea", 170, 520], ground: "#8f8f94" });
const windows = (w, h, cols, rows, wall, glass, lit) => [0, 1].map((n) => canvasTex(w, h, (g) => { const q = rng(cols * 31 + rows); g.fillStyle = n ? "#000" : wall; g.fillRect(0, 0, w, h);
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const on = q() < lit; g.fillStyle = n ? (on ? ["#ffd890", "#ffe9bd", "#ffc56b"][(q() * 3) | 0] : "#05070c") : glass; g.fillRect((c + 0.14) * w / cols, (r + 0.22) * h / rows, 0.72 * w / cols, 0.52 * h / rows); } }));

// ---------- ground and city ----------
const asphalt = mat("#54565c"), walk = mat("#c5c1b8"), line = flat({ color: "#e8d98a", fog: true });
{ const a = add(new THREE.PlaneGeometry(1400, 1400), asphalt); a.rotation.x = -Math.PI / 2; box(34, 0.3, 40, 2, 0.15, 0, walk); }
for (const x of [-22, 26]) box(0.18, 0.02, 400, x, 0.05, -100, line, scene, false);
for (const z of [27, -27]) box(400, 0.02, 0.18, 0, 0.05, z, line, scene, false);
const cityMats = [["#b9a58c", "#3c4650"], ["#8f959c", "#2f3a46"], ["#c9c1b2", "#46525c"], ["#7d5f50", "#2e3238"], ["#a7b4bd", "#3b5364"]].map(([w, gl], i) => { const [m, e] = windows(256, 512, 8, 18, w, gl, 0.4); return mat("#ffffff", { map: m, emissiveMap: e, emissive: "#ffffff", emissiveIntensity: 0 }, w); });
{ const xs = [-128, -92, -56, 60, 94, 128], zs = [-52, -88, -124, -160];
  const put = (x, z, hm) => { const w = 20 + rnd() * 9, d = 18 + rnd() * 8, h = hm * (0.55 + rnd() * 0.8), b = box(w, h, d, x, h / 2, z, cityMats[(rnd() * 5) | 0]); if (rnd() < 0.5) box(w * 0.6, h * 0.25, d * 0.6, x, h * 1.12, z, b.material); };
  for (const x of xs) for (const z of [0, -40, -80, -120]) put(x + rnd() * 4, z, 22 + rnd() * 26);
  for (const z of zs) for (const x of [-20, 6, 32]) put(x + rnd() * 3, z, 24 + rnd() * 28); }
many(new THREE.BoxGeometry(1, 0.45, 2.1), mat("#f2bf2b"), [[-20, 0.4, 18], [-24, 0.4, -8], [24, 0.4, 10], [28, 0.4, -14], [-20, 0.4, 44], [24, 0.4, 40]]);
many(new THREE.BoxGeometry(2.1, 0.45, 1), mat("#c9ccd2"), [[-8, 0.4, 25], [12, 0.4, 29], [4, 0.4, 25], [-40, 0.4, 29], [44, 0.4, 25]]);
for (let i = 0; i < 26; i++) person(-13 + rnd() * 30, 0.3, 9 + rnd() * 10, ["#c8443c", "#2f6db3", "#f0c23a", "#f4f4f4", "#3b3b46", "#4b9c6a"][i % 6], scene, 0.5);
{ const tr = mat("#4f8a3f"); for (const p of [[14, 15], [17, 8], [17, -2], [20, 14]]) { rod([p[0], 0, p[1]], [p[0], 2, p[1]], 0.14, mat("#6b4a30")); const c = add(new THREE.IcosahedronGeometry(1.5, 2), tr); c.position.set(p[0], 3, p[1]); } }

// ---------- church under the corner ----------
const church = new THREE.Group(); scene.add(church);
{ const s = new THREE.Shape([[-3.6, 0], [3.6, 0], [3.6, 4.2], [0.6, 6.4], [-3.6, 3.2]].map((p) => new THREE.Vector2(...p))), stone = mat("#b48d78"), ge = new THREE.ExtrudeGeometry(s, { depth: 7.4, bevelEnabled: false });
  const m = add(ge, stone, church); m.position.set(-7.8, 0.3, 3.6); box(0.7, 4.6, 0.12, -7.2, 2.9, 11.05, mat("#2f3e4c"), church); box(0.16, 2.2, 0.16, -10.2, 5.2, 10.6, mat("#e8dcc0"), church); box(1.1, 0.16, 0.16, -10.2, 5.7, 10.6, mat("#e8dcc0"), church); }

// ---------- tower ----------
const steelGrey = mat("#a9b2ba", { metalness: 0.3, roughness: 0.5 }), core = mat("#6d747d"), skins = [];
const stiltM = mat("#cfd5da", { metalness: 0.25, roughness: 0.45, emissive: "#5ee0a0", emissiveIntensity: 0 });
const MID = [[0, HW, 0], [HW, 0, Math.PI / 2], [0, -HW, Math.PI], [-HW, 0, -Math.PI / 2]]; // x, z, facing
for (const [x, z] of MID) box(1.9, Y0 + 0.4, 1.9, x * 0.86, Y0 / 2, z * 0.86, stiltM);
box(3.6, Y0, 3.6, 0, Y0 / 2, 0, mat("#7a828a")); box(3, TOP - Y0, 3, 0, (TOP + Y0) / 2, 0, core);
box(2 * HW, 0.7, 2 * HW, 0, Y0 + 0.35, 0, steelGrey);
{ const [m, e] = [0, 1].map((n) => canvasTex(512, 2048, (g) => { const q = rng(5); g.fillStyle = n ? "#000" : "#d7dce0"; g.fillRect(0, 0, 512, 2048); const R = 50; for (let r = 0; r < R; r++) { const y = (r + 0.42) * 2048 / R; if (!n) { g.fillStyle = "#4d6173"; g.fillRect(0, y, 512, 2048 / R * 0.5); g.fillStyle = "rgba(255,255,255,.25)"; g.fillRect(0, y - 4, 512, 3); } else for (let c = 0; c < 24; c++) if (q() < 0.3) { g.fillStyle = ["#ffd890", "#ffe9bd"][(q() * 2) | 0]; g.fillRect(c * 512 / 24 + 2, y, 512 / 24 - 4, 2048 / R * 0.5); } } }));
  for (const [x, z, r] of MID) { const p = add(new THREE.PlaneGeometry(2 * HW, TOP - Y0 - 0.7), mat("#ffffff", { map: m, emissiveMap: e, emissive: "#fff", emissiveIntensity: 0, transparent: true, side: THREE.FrontSide, metalness: 0.1, roughness: 0.5 })); p.position.set(x * 1.002, (TOP + Y0 + 0.7) / 2, z * 1.002); p.rotation.y = r; skins.push(p); } }
const floors = many(new THREE.BoxGeometry(2 * HW - 0.3, 0.07, 2 * HW - 0.3), mat("#aeb6bd", { transparent: true, opacity: 0.55 }), Array.from({ length: 28 }, (_, i) => [0, Y0 + 1.9 * (i + 1), 0]), scene, false);
{ const s = new THREE.Shape([[-HW, 0], [HW, 0], [HW, 2.2], [-HW + 2.0, 11.2], [-HW, 11.2]].map((p) => new THREE.Vector2(...p))), c = add(new THREE.ExtrudeGeometry(s, { depth: 2 * HW, bevelEnabled: false }), mat("#dfe4e8", { metalness: 0.15, roughness: 0.5 })); c.position.set(0, TOP, -HW); }
// chevrons: V shapes that bring the load to the middle of each side
const brace = [], joints = [];
for (let f = 0; f < 4; f++) { const [x, z, r] = MID[f], gr = new THREE.Group(); gr.position.set(x * 0.94, 0, z * 0.94); gr.rotation.y = r; scene.add(gr);
  const mast = mat("#e2703a", { metalness: 0.2, roughness: 0.5, emissive: "#ff5a1f", emissiveIntensity: 0 }); box(0.75, NT * TIER + 0.6, 0.45, 0, Y0 + NT * TIER / 2 + 0.3, 0, mast, gr); brace.push({ m: mast, f, k: -1 });
  for (let k = 0; k < NT; k++) { const y = Y0 + 0.5 + k * TIER, m = mat("#e2703a", { metalness: 0.2, roughness: 0.5, emissive: "#ff5a1f", emissiveIntensity: 0 });
    rod([0, y, 0], [HW - 0.3, y + TIER, 0], 0.3, m, gr); rod([0, y, 0], [-HW + 0.3, y + TIER, 0], 0.3, m, gr); brace.push({ m, f, k }); joints.push([f, 0, y], [f, HW - 0.55, y + TIER - 0.3], [f, -HW + 0.55, y + TIER - 0.3], [f, HW / 2, y + TIER / 2], [f, -HW / 2, y + TIER / 2]); } }
const J = (f, u, y, out = 0.42) => { const [x, z, r] = MID[f]; return [x * 0.94 + Math.cos(r) * u + Math.sin(r) * out, y, z * 0.94 - Math.sin(r) * u + Math.cos(r) * out, r]; };
const plates = joints.map(([f, u, y], i) => { const p = box(1.0, 1.0, 0.16, ...J(f, u, y).slice(0, 3), mat("#59636d", { metalness: 0.4, roughness: 0.45, emissive: "#ff7a1a", emissiveIntensity: 0 })); p.rotation.y = MID[f][2]; p.userData.o = (i * 37 % joints.length) / joints.length; p.visible = false; return p; });
const sparks = joints.map(([f, u, y], i) => { const s = glow("#ffd9a0", 5, 5); const q = J(f, u, y, 0.75); s.position.set(q[0], q[1], q[2]); s.rotation.y = q[3]; s.userData = { q: rnd(), f }; s.visible = false; return s; });
// moving pulses that show the load running down to a stilt
const pulses = Array.from({ length: 36 }, (_, i) => { const p = add(new THREE.SphereGeometry(0.34, 12, 10), flat({ color: "#ffe28a" }), scene, false); p.userData = { o: (i % 12) / 12, side: i % 2 ? 1 : -1, f: [0, 1, 0][i % 3], k: i % NT }; return p; });

// ---------- the joint, close up, standing in front of the third brace ----------
const jy = Y0 + 0.5 + 2 * TIER, det = new THREE.Group(); det.position.set(0, jy + 0.35, HW * 0.94 + 0.55); scene.add(det);
const plate = box(2.7, 1.5, 0.12, 0, 0, 0, mat("#8a949e", { metalness: 0.4, roughness: 0.4 }), det), bolts = [];
for (let i = 0; i < 14; i++) { const b = add(new THREE.CylinderGeometry(0.11, 0.11, 0.16, 6), mat("#33383f", { metalness: 0.5, roughness: 0.4 }), det); b.rotation.x = Math.PI / 2; b.position.set(-1.08 + (i % 7) * 0.36, i < 7 ? 0.38 : -0.38, 0.12); bolts.push(b); }
const seam = [[0, 0.75, 2.7, 0.1], [0, -0.75, 2.7, 0.1], [1.35, 0, 0.1, 1.5], [-1.35, 0, 0.1, 1.5]].map(([x, y, w, h]) => box(w, h, 0.16, x, y, 0.03, flat({ color: "#ffb347", transparent: true }), det, false));
// wind streaks blowing at the front-right corner
const wind = Array.from({ length: 34 }, (_, i) => { const m = add(new THREE.PlaneGeometry(9, 0.16), flat({ color: "#ffffff", transparent: true, side: THREE.DoubleSide }), scene, false); m.rotation.y = Math.PI / 4; m.userData = { y: 14 + rnd() * 44, w: (rnd() - 0.5) * 20, o: rnd() }; return m; });

export function tell({ at, s, E }) {
  const K = { stilts: at(1, "stilts"), corners: at(1, "corners"), church: at(1, "church"), braces: at(2, "braces"), down: at(2, "down"), weld: at(3, "weld"), bolts: at(3, "bolts"), wind: at(4, "wind"), load: at(4, "load"), pct: at(4, "160"), weld2: at(5, "welders"), seal: at(5, "sealing"), pub: at(6, "public"), later: at(6, "later"), less: at(6, "less") };
  const home = [[26, 30, 54], [0, 27, 0], 40];
  const shots = [
    [[0, ...home], [s[1], [15, 27, 40], [0, 25, 0], 40]],
    [[s[1], [74, 14, 104], [0, 35, 0], 46], [s[1] + 1.7, [62, 9, 86], [0, 31, 0], 46], [K.stilts, [34, 3.5, 44], [0, 9, 0], 44], [K.corners, [14, 3.4, 42], [-0.5, 6.2, 0], 44], [K.church + 0.5, [-22, 4.2, 38], [-3, 5.4, 0], 44], [s[2], [-6, 14, 74], [0, 23, 0], 44], [K.down, [22, 25, 72], [0, 25, 0], 44], [s[3], [10, 25, 38], [0, 24.6, 0], 42]],
    [[s[3], [3.2, jy + 2.4, 17.6], [0, jy - 0.35, 6], 40], [s[4], [-1.6, jy + 1.2, 15.2], [0, jy - 0.35, 6], 40]],
    [[s[4], [58, 58, 70], [0, 22, 0], 40], [K.load, [50, 42, 62], [0, 22, 0], 40], [s[5], [40, 34, 52], [0, 22, 0], 40]],
    [[s[5], [9, 17, 27], [1, 19.5, 5], 40], [K.seal, [13, 25, 29], [1, 26, 5], 40], [s[6], [30, 33, 62], [0, 26, 0], 40]],
    [[s[6], [-50, 22, 70], [0, 27, 0], 42], [K.later, [-20, 26, 84], [0, 27, 0], 42], [s[7], [14, 29, 72], [0, 27, 0], 41], [E, ...home]],
  ];
  function world(t) {
    const hook = t < s[1], nightT = hook ? 1 : t < s[5] ? 0 : t < s[6] ? 1 : S(t, K.less, s[7] + 0.8); L.night(nightT);
    cityMats.forEach((m) => (m.emissiveIntensity = nightT * 0.9));
    const x = hook ? 0.8 : t < s[2] ? 0 : t < s[5] ? S(t, s[2], K.braces + 0.5) : t < s[6] ? 0.93 : lerp(1 - S(t, s[6], s[6] + 1.2), 0.8, S(t, K.less, s[7] + 0.8));
    skins.forEach((p) => { p.material.opacity = 1 - 0.9 * x; p.material.emissiveIntensity = nightT * lerp(0.9, 0.35, x); p.material.depthWrite = x < 0.3; p.castShadow = x < 0.5; }); floors.visible = x > 0.02;
    const pulse = 0.5 + 0.5 * Math.sin(t * 9), windOn = t >= s[4] && t < s[5];
    brace.forEach(({ m, f, k }) => { const flow = t >= s[2] && t < s[3] ? S(t, K.braces + (NT - k) * 0.12, K.braces + 0.4 + (NT - k) * 0.12) * 0.5 : 0, hot = windOn && f < 2 ? S(t, K.load - 0.2, K.pct) * (0.7 + 0.5 * pulse) : 0;
      m.color.set(hot > 0.1 ? "#ff3b2f" : "#e2703a"); m.emissive.set(hot > 0.1 ? "#ff1a10" : "#ff5a1f"); m.emissiveIntensity = Math.max(flow, hot, nightT * 0.35 * x); });
    stiltM.emissiveIntensity = t >= K.stilts - 0.1 && t < s[2] ? 0.55 * win(t, K.stilts, s[2]) * (0.7 + 0.3 * pulse) : 0;
    pulses.forEach((p) => { const { o, side, f, k } = p.userData, on = t > K.down - 0.6 && t < s[3]; p.visible = on; if (!on) return; const u = (t * 0.55 + o) % 1, y0 = Y0 + 0.5 + k * TIER; let q;
      if (u < 0.45) { const v = u / 0.45; q = J(f, side * lerp(HW - 0.3, 0, v), lerp(y0 + TIER, y0, v), 0.5); } else q = J(f, 0, lerp(y0, 2, (u - 0.45) / 0.55), 0.5); p.position.set(q[0], q[1], q[2]); });
    // joint detail: the welded plan, then the bolts that were used
    det.visible = t >= s[3] && t < s[4]; const w = S(t, s[3] + 0.3, K.weld + 0.3) * (1 - S(t, K.bolts - 0.7, K.bolts - 0.3)); seam.forEach((m) => { m.material.opacity = w; m.visible = w > 0.01; });
    bolts.forEach((b, i) => { const u = ramp(t, K.bolts - 0.45 + i * 0.045, K.bolts - 0.2 + i * 0.045); b.visible = u > 0; b.position.z = 0.12 + 2.2 * (1 - u) * (1 - u); });
    wind.forEach((m) => { m.visible = windOn; const u = (t * 0.9 + m.userData.o) % 1, d = lerp(64, 11, u); m.position.set(d * 0.707 + m.userData.w * 0.707, m.userData.y, d * 0.707 - m.userData.w * 0.707); m.material.opacity = 0.75 * Math.sin(Math.PI * u); });
    // night shift
    const done = hook ? 0.35 : t < s[5] ? 0 : t < s[6] ? S(t, K.seal - 0.8, s[6] - 0.6) : 1;
    plates.forEach((p) => { p.visible = (hook || t >= s[5]) && p.userData.o < done && !(t >= s[6] && x < 0.05); p.material.emissiveIntensity = t < s[6] ? clamp(1.6 - (done - p.userData.o) * 9) * 1.2 : 0; });
    const nw = hook ? 1 : t >= s[5] && t < s[6] ? 1 : S(t, s[7], s[7] + 0.8) * (t >= s[7] ? 1 : 0), fr = Math.floor(t * 15);
    sparks.forEach((p, i) => { const h = Math.abs(Math.sin(i * 12.9898 + fr * 78.233) * 43758.5453) % 1, act = ((Math.floor(t * 0.8 + p.userData.q * 7) * 13 + i * 7) % 5) < 2; p.visible = nw > 0.05 && act && p.userData.f < 2; p.scale.setScalar(0.35 + h * 1.0); p.material.opacity = nw * (0.45 + 0.55 * h); });
  }
  function overlay(t) {
    big("1977", "NEW YORK CITY", 420, win(t, s[1] + 0.2, K.stilts - 0.1));
    let p = proj(0, 5, HW * 0.86); tag("STILT", p[0], p[1], win(t, K.stilts, K.church - 0.1), { bg: "acc" }); p = proj(HW * 0.86, 5, 0); tag("STILT", p[0], p[1] - 90, win(t, K.stilts + 0.15, K.church - 0.4), { bg: "acc" });
    p = proj(-7.6, 5.4, 8); tag("THE CHURCH'S CORNER", p[0], 480, win(t, K.church - 0.2, s[2]), { to: p, size: 50 });
    tag("V-SHAPED BRACES", W / 2, 400, win(t, K.braces, K.down), { size: 58 }); p = proj(0, 3, HW); tag("WIND LOAD GOES DOWN", W / 2, 400, win(t, K.down, s[3]), { size: 54, bg: "acc" });
    tag("THE PLAN: WELDS", W / 2, 420, win(t, s[3] + 0.3, K.bolts - 0.6), { size: 62, bg: "#ffb347" }); tag("WHAT GOT BUILT: BOLTS", W / 2, 420, win(t, K.bolts - 0.5, s[4]), { size: 62 });
    tag("WIND ON THE CORNER", W / 2, 400, win(t, K.wind, K.load), { size: 58 }); big("+160%", "LOAD ON SOME BOLTS", 420, win(t, K.load + 0.2, s[5]));
    tag("SUMMER 1978 · 8 PM TO 4 AM", W / 2, 400, win(t, s[5] + 0.1, K.seal), { size: 54, bg: "#ffb347" }); big("200+", "JOINTS COVERED IN STEEL", 420, win(t, K.seal + 0.1, s[6]));
    big("1995", "THE STORY COMES OUT", 420, win(t, K.pub, K.later)); tag("LATER STUDY: LESS RISKY THAN FEARED", W / 2, 420, win(t, K.later + 0.2, s[7]), { size: 50 });
  }
  return { shots, world, overlay };
}
