// How the Leaning Tower of Pisa was saved. Units are metres.
// South is -x (the way it leans), north is +x.
import { THREE, S, ramp, lerp, clamp, back, win, rng, scene, clip, mat, flat, add, ring, arch, around, daylight, grassTex, zone, proj, tag, arrow, big, g, W, RED } from "../kit.js";
const rnd = rng(7);
daylight();

// ---------- tower ----------
const marble = mat("#efe6d3", {}, "#c9a27a"), marble2 = mat("#d9cdb6", {}, "#c9a27a"), shade = mat("#cfc0a4", {}, "#c9a27a"), dark = mat("#4a4239");
const D = new THREE.Object3D();
const tower = new THREE.Group(); scene.add(tower);
const T = new THREE.Group(); T.position.y = 3; tower.add(T); tower.position.y = -3; // pivot at foundation
(function build() {
  const baseH = 11, gal = 6;
  add(ring(3.7, 7.35, 0, 47), shade, T);
  add(ring(0, 9.8, -3, 0), mat("#a89a82", {}, "#8d7a63"), T);
  add(ring(7.3, 8.5, 0, 0.7), marble2, T); add(ring(0, 3.75, -0.9, 1.0), marble2, T);
  // ground storey: 15 blind arches on tall half columns
  const bw = (2 * Math.PI * 7.75) / 15;
  around(new THREE.CylinderGeometry(0.36, 0.4, 7.4, 12), marble, 15, 7.75, 0.7 + 3.7, T, 0.5);
  around(new THREE.BoxGeometry(1.05, 0.5, 0.95), marble2, 15, 7.75, 8.3, T, 0.5);
  around(arch(bw * 1.01, 2.1, bw - 0.8, 0.7), marble, 15, 7.7, 8.5, T);
  const loz = new THREE.BoxGeometry(0.95, 0.95, 0.12); loz.rotateZ(Math.PI / 4); around(loz, dark, 15, 7.38, 8.3, T);
  around(new THREE.BoxGeometry(2.0, 0.22, 0.12), marble2, 15, 7.4, 5.2, T); around(new THREE.BoxGeometry(2.0, 0.22, 0.12), marble2, 15, 7.4, 2.8, T);
  // six open galleries
  const w = (2 * Math.PI * 7.75) / 30;
  for (let k = 0; k < 6; k++) {
    const y = baseH + k * gal;
    add(ring(7.2, 8.35, y - 0.4, y - 0.1), marble2, T); add(ring(7.2, 8.15, y - 0.1, y + 0.18), marble, T);
    around(new THREE.CylinderGeometry(0.16, 0.18, 3.3, 10), marble, 30, 7.9, y + 0.35 + 1.65, T, 0.5);
    around(new THREE.BoxGeometry(0.46, 0.2, 0.46), marble2, 30, 7.9, y + 0.28, T, 0.5);
    around(new THREE.BoxGeometry(0.56, 0.32, 0.56), marble2, 30, 7.9, y + 3.75, T, 0.5);
    around(arch(w * 1.03, 1.7, w - 0.42, 0.42), marble, 30, 7.88, y + 3.9, T);
    add(ring(7.2, 7.9, y + 5.35, y + 5.6), marble2, T);
    if (k % 2 === 0) around(new THREE.BoxGeometry(0.8, 2.1, 0.1), dark, 5, 7.34, y + 1.4, T, k * 0.3 + 0.2);
  }
  // belfry
  const y = 47; add(ring(3.7, 8.35, y - 0.4, y), marble2, T); add(ring(7.95, 8.1, y, y + 0.9), marble, T);
  add(ring(4.9, 5.7, y, y + 0.8), marble, T);
  const bb = (2 * Math.PI * 5.5) / 12;
  around(new THREE.BoxGeometry(0.95, 4.2, 0.9), marble, 12, 5.35, y + 2.9, T, 0.5);
  around(new THREE.CylinderGeometry(0.17, 0.17, 4.2, 10), marble2, 12, 5.95, y + 2.9, T, 0.5);
  around(arch(bb * 1.02, 2.0, bb - 0.95, 0.9), marble, 12, 5.35, y + 5, T);
  add(ring(4.8, 6.25, y + 6.9, y + 7.25), marble2, T); add(ring(4.9, 6.0, y + 7.25, y + 7.9), marble, T);
  const bell = new THREE.LatheGeometry([[0, 1.7], [0.45, 1.6], [0.6, 0.8], [1, 0], [0.9, 0]].map((p) => new THREE.Vector2(...p)), 20);
  around(bell, mat("#8a6a34", { metalness: 0.5, roughness: 0.45 }), 6, 4.1, y + 2.6, T, 0.25);
  // stairs that climb inside the wall, seen only when sliced
  const st = new THREE.BoxGeometry(1.0, 0.2, 0.75), sm_ = new THREE.InstancedMesh(st, dark, 300);
  for (let i = 0; i < 300; i++) { const a = i * 0.11; D.position.set(Math.sin(a) * 3.55, 1 + i * 0.152, Math.cos(a) * 3.55); D.rotation.set(0, a, 0); D.updateMatrix(); sm_.setMatrixAt(i, D.matrix); }
  T.add(sm_);
})();
// translucent copy used for "what they feared" and "where it used to lean"
const ghostMat = new THREE.MeshBasicMaterial({ color: "#ff3b2f", transparent: true, opacity: 0.4, depthWrite: true, fog: false });
const ghost = new THREE.Group(); ghost.position.y = -3; scene.add(ghost);
{ const prof = [[0, 3], [8, 3], [8, 50], [5.9, 50.2], [5.9, 57.8], [0, 57.8]].map((p) => new THREE.Vector2(...p)); ghost.add(new THREE.Mesh(new THREE.LatheGeometry(prof, 48), ghostMat));
  for (let k = 0; k < 7; k++) { const t = new THREE.Mesh(new THREE.TorusGeometry(8.1, 0.12, 6, 60), ghostMat); t.rotation.x = Math.PI / 2; t.position.y = 14 + k * 6; ghost.add(t); } }

// ---------- surroundings ----------
{
  const lawn = add(new THREE.RingGeometry(7.4, 700, 96, 1), mat("#ffffff", { map: grassTex() }, "#5c4630")); lawn.rotation.x = -Math.PI / 2; lawn.castShadow = false; }
const paving = mat("#d8cdb8");
{ const p = add(ring(8.2, 15, 0.02, 0.12, 80), paving); p.castShadow = false; const q = add(new THREE.BoxGeometry(8, 0.1, 160), paving); q.position.set(30, 0.05, -40); const q2 = add(new THREE.BoxGeometry(420, 0.1, 9), paving); q2.position.set(0, 0.05, -38); }
{ // simplified cathedral behind
  const g = new THREE.Group(); g.position.set(42, 0, -74); scene.add(g); const roof = mat("#a9917a");
  const gable = (w, h, rh, d, x, z, ry, y0 = 0) => { const s = new THREE.Shape(); s.moveTo(-w / 2, 0); s.lineTo(w / 2, 0); s.lineTo(w / 2, h); s.lineTo(0, h + rh); s.lineTo(-w / 2, h); s.closePath(); const e = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false }); e.translate(0, 0, -d / 2); const m = add(e, marble, g); m.position.set(x, y0, z); m.rotation.y = ry;
    const L = Math.hypot(w / 2, rh) + 0.8; for (const q of [-1, 1]) { const r = add(new THREE.BoxGeometry(L, 0.5, d + 1), roof, m); r.position.set(q * w / 4, h + rh / 2 + 0.3, 0); r.rotation.z = -q * Math.atan2(rh, w / 2); } };
  gable(32, 15, 4, 84, 0, 0, Math.PI / 2); gable(14, 26, 5, 84, 0, 0, Math.PI / 2); gable(14, 22, 5, 62, 14, 0, 0);
  const dome = add(new THREE.SphereGeometry(8, 32, 16, 0, 6.3, 0, Math.PI / 2), roof, g); dome.position.set(14, 29, 0); dome.scale.y = 1.35; const drum = add(new THREE.CylinderGeometry(8, 8, 6, 32), marble, g); drum.position.set(14, 27, 0);
  const aps = add(new THREE.CylinderGeometry(7, 7, 20, 32), marble, g); aps.position.set(-42, 10, 0);
  for (let i = 0; i < 20; i++) { const a = add(new THREE.BoxGeometry(1.4, 5, 0.2), dark, g); a.position.set(-39 + i * 4.1, 8, 16.05); }
}
{ // town and trees
  const wall = ["#e3c9a0", "#dcb98a", "#ead9bd", "#d9a97c"].map((c) => mat(c)), tile = mat("#b5633f"), tr = mat("#3f6b35"), tr2 = mat("#557f3c"), wood = mat("#6b4a30");
  for (let i = 0; i < 90; i++) { const a = Math.PI * (0.95 + rnd() * 1.1), r = 150 + rnd() * 190, w = 10 + rnd() * 14, h = 8 + rnd() * 11, d = 10 + rnd() * 10, x = Math.cos(a) * r, z = Math.sin(a) * r - 20;
    const b = add(new THREE.BoxGeometry(w, h, d), wall[i % 4], scene, false); b.position.set(x, h / 2, z); const q = new THREE.ConeGeometry(0.72, 1, 4); q.rotateY(Math.PI / 4); const t = add(q, tile, scene, false); t.scale.set(w * 1.05, 4, d * 1.05); t.position.set(x, h + 2, z); }
  for (let i = 0; i < 70; i++) { const s = 0.8 + rnd() * 0.7, left = rnd() < 0.5, x = left ? -48 - rnd() * 90 : 100 + rnd() * 80, z = -110 + rnd() * 100;
    const t = add(new THREE.CylinderGeometry(0.4, 0.5, 5 * s, 6), wood); t.position.set(x, 2.5 * s, z);
    if (i % 3) { for (let k = 0; k < 3; k++) { const c = add(new THREE.IcosahedronGeometry(3 * s, 2), k ? tr2 : tr); c.position.set(x + (rnd() - 0.5) * 3.4 * s, (6.5 + rnd() * 1.6) * s, z + (rnd() - 0.5) * 3.4 * s); } }
    else { const c = add(new THREE.ConeGeometry(1.7 * s, 13 * s, 10), tr); c.position.set(x, 8.5 * s, z); } }
}
{ // people for scale
  const cols = ["#c8443c", "#2f6db3", "#f0c23a", "#ffffff", "#3b3b46", "#4b9c6a"], skin = mat("#d9a883");
  for (let i = 0; i < 26; i++) { const a = rnd() * 6.283, r = 17 + rnd() * 24, x = Math.cos(a) * r, z = -Math.abs(Math.sin(a) * r) * 1.0 + (i % 4 ? 0 : 24); if (Math.abs(x) > 14 && x > 0 && z > -14) continue;
    const b = add(new THREE.CapsuleGeometry(0.3, 0.9, 4, 8), mat(cols[i % 6])); b.position.set(x, 0.85, z); const h = add(new THREE.SphereGeometry(0.24, 10, 8), skin); h.position.set(x, 1.75, z); }
}

// ---------- soil section ----------
const SW = 200, SD = 74, PX = 26, siltBottom = (x) => 10 + 2.4 * Math.exp(-(x * x) / 260) + 0.35 * Math.sin(x * 0.21);
const soilC = document.createElement("canvas"); soilC.width = SW * PX; soilC.height = SD * PX;
{ const g = soilC.getContext("2d"), X = (x) => (x + SW / 2) * PX, Y = (d) => d * PX;
  const band = (top, bot, col) => { g.fillStyle = col; g.beginPath(); g.moveTo(0, Y(top(-SW / 2))); for (let x = -SW / 2; x <= SW / 2; x++) g.lineTo(X(x), Y(top(x))); for (let x = SW / 2; x >= -SW / 2; x--) g.lineTo(X(x), Y(bot(x))); g.closePath(); g.fill(); };
  const clayB = (x) => 40 + 0.8 * Math.sin(x * 0.13); band(() => 0, siltBottom, "#c69a62"); band(siltBottom, clayB, "#6f8791"); band(clayB, () => SD, "#d9b66c");
  g.lineWidth = 3;
  for (let i = 0; i < 26; i++) { const u = (i + 1) / 27; g.strokeStyle = i % 3 ? "rgba(110,72,34,.20)" : "rgba(255,232,190,.24)"; g.beginPath(); for (let x = -SW / 2; x <= SW / 2; x += 1) g.lineTo(X(x), Y(siltBottom(x) * u + 0.16 * Math.sin(x * 0.5 + i * 2))); g.stroke(); }
  for (let i = 0; i < 34; i++) { const d = i * 0.85 + 0.6; g.strokeStyle = i % 2 ? "rgba(30,50,60,.16)" : "rgba(210,232,238,.13)"; g.beginPath(); for (let x = -SW / 2; x <= SW / 2; x += 1) g.lineTo(X(x), Y(siltBottom(x) + d + 0.2 * Math.sin(x * 0.33 + i))); g.stroke(); }
  for (let i = 0; i < 9000; i++) { const x = (rnd() - 0.5) * SW, d = rnd() * SD, in_ = d < siltBottom(x) ? 0 : d < 40 ? 1 : 2, r = (in_ === 1 ? 1.2 : 1.5 + rnd() * 3.2); g.fillStyle = [["#a97c48", "#e0bd88", "#8d6438"], ["#5e7580", "#8199a2"], ["#f0d596", "#b8924b", "#fff0c4"]][in_][(rnd() * (in_ === 1 ? 2 : 3)) | 0]; g.globalAlpha = 0.65; g.beginPath(); g.ellipse(X(x), Y(d), r * 1.4, r, rnd() * 3, 0, 7); g.fill(); }
  g.globalAlpha = 1; g.fillStyle = "#5c4630"; g.fillRect(0, 0, soilC.width, Y(0.9)); g.fillStyle = "#79a646"; g.fillRect(0, 0, soilC.width, Y(0.22)); }
const soilT = new THREE.CanvasTexture(soilC); soilT.colorSpace = THREE.SRGBColorSpace; soilT.anisotropy = 8;
const soil = add(new THREE.PlaneGeometry(SW, SD), flat({ map: soilT }), scene, false); soil.position.y = -SD / 2;
// sliced foundation, moves with the tower
const cap = new THREE.Group(); T.add(cap);
const capF = add(new THREE.PlaneGeometry(1, 3.05), flat({ color: "#a18f78" }), cap, false); capF.position.y = -1.5;
const capW = [-1, 1].map((q) => { const m = add(new THREE.PlaneGeometry(1, 1.6), flat({ color: "#c9a27a" }), cap, false); m.position.y = 0.8; m.userData.q = q; return m; });
// glowing zones under each side
const zS = zone("#ff2a1f", 15, 10), zN = zone("#4dff9a", 15, 10); zS.position.set(-7.5, -7.2, 0); zN.position.set(7.8, -6.4, 0);

// ---------- lead counterweight on the north side ----------
const leadM = mat("#6d747e", { metalness: 0.35, roughness: 0.5 }, "#7f8792"), beam = add(ring(8.6, 11.8, 0.1, 1.0), mat("#b9b4a8", {}, "#9f9a8e"));
beam.geometry = new THREE.LatheGeometry([[8.6, 0.1], [11.8, 0.1], [11.8, 1], [8.6, 1], [8.6, 0.1]].map((p) => new THREE.Vector2(...p)), 36, Math.PI / 2 - 1.15, 2.3);
const leads = []; { const g = new THREE.BoxGeometry(2.7, 0.72, 1.12);
  for (let l = 0; l < 6; l++) for (let i = 0; i < 15; i++) { const a = -1.05 + (i / 14) * 2.1, m = add(g, leadM); m.position.set(Math.cos(a) * 10.2, 1.38 + l * 0.76, -Math.sin(a) * 10.2); m.rotation.y = a; m.userData = { y: m.position.y, k: l * 15 + ((i * 7) % 15) }; leads.push(m); } }

// ---------- drills ----------
const drills = new THREE.Group(); scene.add(drills);
const steel = mat("#e8b52c", { metalness: 0.2, roughness: 0.5 }), grey = mat("#6b7078", { metalness: 0.5, roughness: 0.45 });
const A0 = new THREE.Vector2(27, 2.2), A1 = new THREE.Vector2(8.6, -5.6), dir = A1.clone().sub(A0).normalize(), ang = Math.atan2(dir.y, dir.x), LEN = A0.distanceTo(A1);
for (let k = 0; k < 4; k++) { const g = new THREE.Group(); g.position.z = -1.4 - k * 4.2; drills.add(g);
  const b = add(new THREE.BoxGeometry(5, 1.3, 2.4), steel, g); b.position.set(29, 1.5, 0); const tr = add(new THREE.BoxGeometry(5.6, 0.9, 2.8), grey, g); tr.position.set(29, 0.55, 0);
  const mast = add(new THREE.BoxGeometry(9, 0.5, 0.6), steel, g); mast.position.set(27 - dir.x * 1.5, 2.6 - dir.y * 1.5, 0); mast.rotation.z = ang;
  const tube = add(new THREE.CylinderGeometry(0.28, 0.28, 9, 12), grey, g); tube.rotation.z = ang + Math.PI / 2; tube.position.set(A0.x + dir.x * 2, A0.y + dir.y * 2, 0); }
const bore = new THREE.Group(); scene.add(bore); // the drill you see inside the slice
const casing = add(new THREE.PlaneGeometry(1, 0.95), flat({ color: "#3a3f47" }), bore, false), inner = add(new THREE.PlaneGeometry(1, 0.66), flat({ color: "#20242a" }), bore, false);
const flights = []; for (let i = 0; i < 34; i++) { const m = add(new THREE.PlaneGeometry(0.16, 0.8), flat({ color: "#d5dae0" }), bore, false); flights.push(m); }
const crumbs = []; for (let i = 0; i < 40; i++) { const m = add(new THREE.CircleGeometry(0.14 + rnd() * 0.13, 7), flat({ color: ["#d8a868", "#b98447", "#e6c08a"][i % 3] }), bore, false); m.userData.o = rnd(); m.userData.j = (rnd() - 0.5) * 0.4; crumbs.push(m); }
const heap = add(new THREE.ConeGeometry(3.4, 2.4, 24), mat("#b98a52")); heap.position.set(35, 0, -3);
const holes = [0, 1, 2, 3].map((i) => { const m = add(new THREE.CircleGeometry(1, 28), flat({ color: "#2a1d12" }), scene, false); m.userData = { x: 8.4 - i * 1.55, y: -5.55 - i * 0.62 }; return m; });

// ---------- story timing (seconds) ----------
export function tell({ at, s, E }) {
  const K = { s, E, fear: at(1, "experts"), fall: at(1, "fall"), slice: s[2], stands: at(2, "it", 1), silt: at(2, "silt"), clay: at(2, "clay"), south: at(2, "south"), sank: at(2, "sank"), lead: at(3, "stacked"), helped: at(3, "helped"), barely: at(3, "barely"), touch: s[4], so: at(4, "so"), went: at(4, "went"), drill: s[5], pulled: at(5, "pulled"), closed: at(5, "ground"), eased: at(5, "tower"), half: s[6], but: at(6, "safe") - 0.05, end: s[7] };
  // [time, camera xyz, look-at xyz, fov]
  const home = [[-46, 13, 92], [-1.5, 19, 0], 40];
  const shots = [
    [[0, ...home], [1.0, [-34, 9, 92], [-0.5, 13, 0], 40], [K.s[1], [4, 0, 74], [2, -2.5, 0], 40]],
    [[K.s[1], [74, 52, 88], [-1, 19, 0], 40], [K.fear, [52, 34, 100], [-6, 17, 0], 42], [K.slice, [14, 21, 112], [-7, 17, 0], 42],
      [K.stands, [-3, 14, 84], [-1, 15, 0], 42], [K.clay, [-3, -5, 80], [-1, -14, 0], 42], [K.sank + 0.35, [-13, -1, 52], [-5, -5, 0], 42],
      [K.lead + 0.5, [30, 13, 52], [7, 1.2, 0], 42], [K.barely, [22, 10, 60], [5, 1.5, 0], 42],
      [K.touch + 0.8, [-10, 0, 50], [-5.5, -6.5, 0], 42], [K.so, [-8, 0, 50], [-4.5, -6.5, 0], 42], [K.drill - 0.05, [13, 1, 52], [11, -5, 0], 42],
      [K.pulled, [13, 0, 46], [11.5, -5.5, 0], 42], [K.closed, [8, -2, 34], [7, -6.2, 0], 42], [K.eased, [6, 0, 42], [4.5, -4, 0], 42], [K.half, [4, 16, 92], [0, 14, 0], 42]],
    [[K.half, [-8, 55, 50], [-7.6, 51.2, 0], 25], [K.but, [-8, 55, 46], [-7.9, 51.6, 0], 25]],
    [[K.but, [60, 30, 84], [0, 19, 0], 40], [K.end, [4, 16, 100], [-1, 19, 0], 40], [E, ...home]],
  ];
  return { shots, world: (t) => world(t, K), overlay: (t) => overlay(t, K) };
}
const rad = Math.PI / 180;
function world(t, K) {
  // lean angle: 5.5 before, one arc-minute from the lead, 5.0 after the soil came out
  let lean = 5.5; if (t < K.s[1]) lean = 5.0; else lean = 5.5 - 0.017 * S(t, K.helped, K.barely + 0.4) - 0.12 * S(t, K.eased - 0.5, K.half) - 0.363 * S(t, K.half + 0.1, K.half + 1.0);
  tower.rotation.z = lean * rad;
  let c = 500; const hook = t < K.s[1];
  if (hook) c = t < 0.75 ? 500 : lerp(72, 0, S(t, 0.75, 1.75)); else if (t < K.half) c = t < K.slice ? 500 : lerp(72, 0, S(t, K.slice, K.stands - 0.1));
  clip.constant = c; const cut = c < 100; soil.visible = cut; soil.position.z = c - 0.03; cap.visible = c < 9.7;
  if (cap.visible) { const ch = (r) => Math.sqrt(Math.max(0, r * r - c * c)); capF.scale.x = 2 * ch(9.8); cap.position.z = c + 0.03;
    const o = ch(8.5), n = ch(3.7); capW.forEach((m) => { m.visible = o > 0.1; m.scale.x = Math.max(0.01, o - n); m.position.x = m.userData.q * (o + n) / 2; m.position.z = 0.01; }); }
  // ghost
  const f = S(t, K.fear + 0.15, K.fall + 0.35); ghost.visible = t > K.fear + 0.1 && t < K.slice;
  { ghost.rotation.z = (5.5 + 34 * f * f) * rad; ghostMat.opacity = 0.5 * ramp(t, K.fear + 0.1, K.fear + 0.4) * (1 - ramp(t, K.slice - 0.2, K.slice)); }
  // lead
  const leadOn = t >= K.lead - 0.3 && t < K.half; beam.visible = leadOn || (hook && t > 0.7); leads.forEach((m) => { const t0 = K.lead - 0.15 + m.userData.k * 0.019, u = ramp(t, t0, t0 + 0.38); m.visible = (hook && t > 0.7) || (leadOn && u > 0); m.position.y = m.userData.y + (hook ? 0 : 16 * (1 - u * u)); });
  // zones
  zS.visible = t > K.touch && t < K.drill; zS.material.opacity = S(t, K.touch, K.touch + 0.5) * (1 - S(t, K.went, K.went + 0.5)) * (0.78 + 0.22 * Math.sin(t * 9)); zS.position.z = 0.02;
  zN.visible = t > K.so && t < K.eased; zN.material.opacity = S(t, K.went, K.went + 0.5) * (1 - S(t, K.pulled, K.pulled + 0.6)) * 0.85; zN.position.z = 0.02;
  // drilling
  const dOn = (hook && t > 0.7) || (t > K.went && t < K.half); drills.visible = dOn; heap.visible = dOn; bore.visible = dOn && c < 1;
  const push = hook ? 1 : S(t, K.drill - 0.5, K.pulled - 0.15), ret = hook ? 0 : S(t, K.closed, K.eased + 0.2) , L = Math.max(0.05, (LEN + 0.2) * push * (1 - 0.75 * ret));
  const mid = (d, z) => [A0.x + dir.x * d, A0.y + dir.y * d, z]; const vis0 = 2.4 / Math.abs(dir.y) * 0.95;
  for (const [m, z] of [[casing, 0.06], [inner, 0.07]]) { m.scale.x = L; m.rotation.z = ang; m.position.set(...mid(L / 2, z)); }
  flights.forEach((m, i) => { const d = ((i * 0.6 - t * 3.2) % 20.4 + 20.4) % 20.4; m.visible = d < L; m.rotation.z = ang + 0.5; m.position.set(...mid(d, 0.08)); });
  const pull = hook ? 1 : S(t, K.pulled - 0.2, K.pulled + 0.3) * (1 - S(t, K.closed, K.closed + 0.5));
  crumbs.forEach((m) => { const d = L * (1 - ((t * 0.55 + m.userData.o) % 1)); m.visible = pull > 0.05; m.scale.setScalar(pull * 1.35); const p = mid(d, 0.09); m.position.set(p[0] - dir.y * m.userData.j, p[1] + dir.x * m.userData.j, p[2]); });
  heap.scale.setScalar(hook ? 1 : 0.15 + 0.85 * S(t, K.pulled, K.closed + 0.5)); heap.position.y = 1.2 * heap.scale.y;
  holes.forEach((m, i) => { const o = hook ? 1 : back(ramp(t, K.pulled + i * 0.42, K.pulled + 0.45 + i * 0.42)), sh = hook ? 0 : S(t, K.closed + 0.1 + i * 0.1, K.eased + 0.7 + i * 0.08), sc = o * (1 - sh); m.visible = c < 1 && (hook ? i < 2 : t > K.pulled + i * 0.42) && sc > 0.02; m.scale.set(1.15 * o * (1 - 0.35 * sh), Math.max(0.02, 0.62 * sc), 1); m.position.set(m.userData.x, m.userData.y, 0.05); });
}

function overlay(t, K) {
  let p;
  // labels
  big("5.5°", "OFF VERTICAL IN 1990", 420, win(t, K.s[1] + 0.35, K.fear));
  tag("WHAT THEY FEARED", W / 2, 400, win(t, K.fear + 0.3, K.slice), { bg: RED, size: 56 });
  const a1 = win(t, K.silt, K.sank + 0.1); p = proj(16, -6, 0); tag("SOFT SILT", p[0] , p[1], a1, { size: 54, bg: "#fff3dc" });
  p = proj(16, -24, 0); tag("SOFT CLAY", p[0], Math.min(p[1], 1060), win(t, K.clay, K.sank - 0.1), { size: 54, bg: "#dcecf2" });
  const a2 = win(t, K.south, K.s[3]); p = proj(-9, -3.6, 0); arrow(p[0], p[1] + 20, 110 + 80 * S(t, K.south, K.sank + 0.3), a2, "#ff4b3e"); p = proj(-9, 7, 6); tag("SOUTH SIDE", p[0], 520, a2, { bg: "#ff4b3e", size: 50 });
  tag("NORTH: THE HIGH SIDE", 660, 440, win(t, K.lead - 0.1, K.helped), { size: 50 });
  big("0.02°", "ABOUT ALL THE LEAD WON BACK", 420, win(t, K.helped + 0.1, K.touch));
  p = proj(-7.5, -7.2, 0); tag("DON'T TOUCH", p[0], 470, win(t, K.touch + 0.35, K.went), { bg: RED, size: 58, to: p });
  p = proj(7.8, -6.4, 0); tag("DIG HERE", p[0], 470, win(t, K.went + 0.25, K.pulled), { bg: "acc", size: 58, to: p });
  p = proj(14, -2.9, 0); tag("SOIL OUT", p[0], 470, win(t, K.pulled + 0.1, K.closed), { size: 54, to: p });
  p = proj(6.5, -6.3, 0); tag("GROUND SETTLES", p[0], 470, win(t, K.closed + 0.1, K.eased + 0.2), { size: 54, to: p });
  if (t >= K.half && t < K.but) { const e = (l, x, y) => { const a = l * rad, yy = y + 3; return proj(x * Math.cos(a) - yy * Math.sin(a), x * Math.sin(a) + yy * Math.cos(a) - 3, 0); }, now = tower.rotation.z / rad;
    for (const [x, y0, y1] of [[-6.25, 47.6, 54.9], [-8.35, 38, 46.8]]) { const q = [e(5.5, x, y0), e(5.5, x, y1), e(now, x, y1), e(now, x, y0)]; g.fillStyle = "rgba(255,59,47,.55)"; g.beginPath(); q.forEach((v, i) => g[i ? "lineTo" : "moveTo"](...v)); g.fill(); g.strokeStyle = "#ff3b2f"; g.lineWidth = 8; g.lineCap = "round"; g.beginPath(); g.moveTo(...q[0]); g.lineTo(...q[1]); g.stroke(); }
    const q = e(5.5, -6.25, 50); tag("OLD EDGE", 170, 640, win(t, K.half + 0.1, K.but), { bg: RED, size: 50, to: q }); } big("0.5°", "STRAIGHTER", 420, win(t, K.half + 0.1, K.but));
  big("200+ YEARS", "ENGINEERS' ESTIMATE", 420, win(t, K.but + 0.1, K.end));
}
