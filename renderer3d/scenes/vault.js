// The New York Fed gold vault: a room with no door, only a turning steel cylinder. Units are metres.
// Side view: the ground is sliced at z = 0. Plan view: everything above head height is sliced away.
import { THREE, S, ramp, lerp, clamp, back, win, rng, scene, clip, sliceAxis, mat, flat, add, box, many, rod, person, daylight, canvasTex, cutPlane, glow, proj, tag, arrow, big, RED, W, g } from "../kit.js";
const rnd = rng(33), FY = -24.4, RH = 3.6, X0 = -24, X1 = 9, CX = 13, CR = 2.1, CH = 2.75, AX0 = 17, AX1 = 27, ZB = -13;
const L = daylight({ sunAt: [-60, 90, 80], box: [-70, 70, 70, -50], fog: ["#d5e2ea", 150, 480], ground: "#b9a98c", fill: 1.7 });
const low = new THREE.Plane(), drum = new THREE.Plane(); // the door block is cut lower than the room, so the tunnel floor shows
const under = new THREE.Group(), street = new THREE.Group(), world3 = new THREE.Group(); scene.add(under, street, world3);

// ---------- street level ----------
{ const a = add(new THREE.PlaneGeometry(1200, 1200), mat("#5a5c62", {}, "#4a4c50"), street); a.rotation.x = -Math.PI / 2; box(74, 0.3, 44, 2, 0.15, -14, mat("#c5c1b8"), street); }
const facade = (seed, wall, glass, c, r) => canvasTex(512, 512, (q) => { const k = rng(seed); q.fillStyle = wall; q.fillRect(0, 0, 512, 512); for (let y = 0; y < 512; y += 32) { q.fillStyle = `rgba(0,0,0,${0.08 + k() * 0.06})`; q.fillRect(0, y, 512, 3); for (let x = (y / 32) % 2 ? 0 : 32; x < 512; x += 64) q.fillRect(x, y, 3, 32); }
  for (let i = 0; i < c; i++) for (let j = 0; j < r; j++) { q.fillStyle = glass; q.fillRect((i + 0.28) * 512 / c, (j + 0.24) * 512 / r, 0.44 * 512 / c, 0.56 * 512 / r); } });
{ const st = mat("#ffffff", { map: facade(3, "#c9b795", "#39424c", 9, 6) }, "#a8977a"), tr = mat("#ab9a7b"), b = box(56, 46, 28, 2, 23.3, -15, st, street); // the bank: a stone palace
  box(59, 1.6, 31, 2, 46.6, -15, tr, street); box(58, 1.0, 30, 2, 10, -15, tr, street); box(48, 7, 22, 2, 50, -15, st, street);
  for (let i = 0; i < 7; i++) { const x = -20 + i * 7.3; box(3.4, 6, 0.3, x, 3.6, -0.9, mat("#2d3138"), street); const h = add(new THREE.CylinderGeometry(1.7, 1.7, 0.3, 24), mat("#2d3138"), street); h.rotation.x = Math.PI / 2; h.position.set(x, 6.6, -0.9); }
  const cols = [["#a7b4bd", "#3b5364"], ["#b9a58c", "#3c4650"], ["#8f959c", "#2f3a46"]]; for (let i = 0; i < 16; i++) { const x = -150 + i * 20 + rnd() * 5, z = -70 - rnd() * 70, h = 40 + rnd() * 90; const m = mat("#ffffff", { map: facade(9 + i, ...cols[i % 3], 7, 14) }, cols[i % 3][0]); box(16 + rnd() * 6, h, 18, x, h / 2, z, m, street); }
  for (const [x, h] of [[-48, 62], [54, 74]]) box(26, h, 28, x, h / 2, -16, mat("#ffffff", { map: facade(50 + x, "#9aa3aa", "#34424f", 7, 12) }, "#8a939a"), street);
  many(new THREE.BoxGeometry(4.4, 1.5, 2), mat("#f2bf2b"), [[-22, 1, 12], [16, 1, 16], [38, 1, 12]], street); for (let i = 0; i < 14; i++) person(-26 + rnd() * 56, 0.3, 1 + rnd() * 6, ["#c8443c", "#2f6db3", "#f4f4f4", "#3b3b46"][i % 4], street); }

// ---------- section: street, fill, bedrock ----------
const SW = 150, SD = 60, PX = 28, tex = canvasTex(SW * PX, SD * PX, (q, w, h) => { const k = rng(8), Y = (d) => d * PX, top = (x) => 14 + 1.6 * Math.sin(x * 0.002) + 0.7 * Math.sin(x * 0.009);
  q.fillStyle = "#a98459"; q.fillRect(0, 0, w, h); q.fillStyle = "#6d7079"; q.beginPath(); q.moveTo(0, h); for (let x = 0; x <= w; x += 20) q.lineTo(x, Y(top(x))); q.lineTo(w, h); q.fill();
  for (let i = 0; i < 260; i++) { const x = k() * w, y = Y(16 + k() * 44), l = 200 + k() * 600; q.strokeStyle = ["rgba(255,255,255,.10)", "rgba(30,32,40,.20)", "rgba(210,190,170,.10)"][i % 3]; q.lineWidth = 3 + k() * 12; q.beginPath(); q.moveTo(x, y); q.quadraticCurveTo(x + l / 2, y - 60 * k() - 20, x + l, y - l * 0.18); q.stroke(); }
  for (let i = 0; i < 5000; i++) { const x = k() * w, y = Y(1 + k() * 12); q.fillStyle = ["#8f6c45", "#c4a077", "#7d5c3a"][i % 3]; q.globalAlpha = 0.6; q.beginPath(); q.ellipse(x, y, 3 + k() * 7, 2 + k() * 4, k() * 3, 0, 7); q.fill(); } for (let i = 0; i < 5000; i++) { q.fillStyle = i % 2 ? "#dfe3ee" : "#3f424b"; q.globalAlpha = 0.35; q.fillRect(k() * w, Y(16 + k() * 44), 3, 3); } q.globalAlpha = 1;
  q.fillStyle = "#4a4c50"; q.fillRect(0, 0, w, Y(0.8)); q.fillStyle = "#8c8a84"; q.fillRect(0, Y(0.8), w, Y(0.5)); });
const levels = [[-5, "a"], [-9.6], [-14.2], [-18.6]].map(([y]) => [[-25, y], [29, y], [29, y + 3.7], [-25, y + 3.7]]);
const vaultHole = [[X0, FY], [AX1, FY], [AX1, FY + RH], [X0, FY + RH]];
const solid = cutPlane(SW, SD, 2, 0, tex), holed = cutPlane(SW, SD, 2, 0, tex, [...levels, vaultHole]); under.add(solid, holed);
const rimM = flat({ color: "#d9d4c8" }); for (const h of [...levels, vaultHole]) { const [a, , c] = h; for (const [w, hh, x, y] of [[c[0] - a[0] + 1, 0.4, (a[0] + c[0]) / 2, a[1] - 0.2], [c[0] - a[0] + 1, 0.4, (a[0] + c[0]) / 2, c[1] + 0.2], [0.5, c[1] - a[1], a[0] - 0.25, (a[1] + c[1]) / 2], [0.5, c[1] - a[1], c[0] + 0.25, (a[1] + c[1]) / 2]]) { const r = box(w, hh, 0.06, x, y, 0.02, rimM, under, false); r.userData.rim = 1; } }
// basement floors above the vault
const lit = (c, e, i = 0.35) => mat(c, { emissive: e, emissiveIntensity: i });
for (const h of levels) { const y = h[0][1]; box(54, 0.1, 13, 2, y + 0.05, -6.5, lit("#b8b2a4", "#6b6558"), under); box(54, 3.7, 0.2, 2, y + 1.85, ZB, lit("#ded8c8", "#8b8472"), under); for (let i = 0; i < 9; i++) { box(0.7, 3.7, 0.7, -21 + i * 5.8, y + 1.85, -3, lit("#cfc8b6", "#7a7362"), under); if (rnd() < 0.8) box(2 + rnd() * 1.6, 1.1, 1.4, -19 + i * 5.8, y + 0.6, -5.5, mat(["#7a5a3c", "#4d5a68", "#8a8f96"][i % 3]), under); } }

// ---------- the vault ----------
const V = new THREE.Group(); scene.add(V); const conc = lit("#cbc7bd", "#6a665c", 0.4), wallC = "#a9a69c";
box(AX1 - X0, 0.4, 26, (X0 + AX1) / 2, FY - 0.2, 0, lit("#a7a69f", "#55544e", 0.4), V); // floor
const wall = (w, d, x, z, h = RH) => box(w, h, d, x, FY + 0.03 + h / 2, z, mat("#d2cec3", { emissive: "#6a665c", emissiveIntensity: 0.4 }, wallC), V);
wall(AX1 - X0 + 2, 0.8, (X0 + AX1) / 2, ZB - 0.4); wall(0.8, 26, X0 - 0.4, 0); wall(0.8, 26, AX1 + 0.4, 0); const frontWall = wall(AX1 - X0 + 2, 0.8, (X0 + AX1) / 2, 13.4);
// frame around the cylinder: a thick block with a round hole and a passage on each side
const FD = 4.6; const frameShape = () => { const w = (AX0 - X1) / 2, s = new THREE.Shape([[-w, -FD], [w, -FD], [w, FD], [-w, FD]].map((p) => new THREE.Vector2(...p))), p = new THREE.Path(), a = Math.asin(0.62 / (CR + 0.06)); p.moveTo(w - 0.001, -0.62);
  p.absarc(0, 0, CR + 0.06, -a, -Math.PI + a, true); p.lineTo(-w + 0.001, -0.62); p.lineTo(-w + 0.001, 0.62); p.absarc(0, 0, CR + 0.06, Math.PI - a, a, true); p.lineTo(w - 0.001, 0.62); p.closePath(); s.holes.push(p); return s; };
const frameM = mat("#8d9299", { metalness: 0.2, roughness: 0.6, emissive: "#3c4046", emissiveIntensity: 0.4, clippingPlanes: [low] }, "#59616b"); { const f = add(new THREE.ExtrudeGeometry(frameShape(), { depth: CH, bevelEnabled: false, curveSegments: 40 }), frameM, V); f.rotation.x = -Math.PI / 2; f.position.set(CX, FY + 0.03, 0); box(AX0 - X1, RH - CH, FD * 2, CX, FY + (RH + CH) / 2, 0, frameM, V); }
const pathM = mat("#f3b63a", { emissive: "#a86a10", emissiveIntensity: 0.5 }); box((AX0 - X1) / 2 - CR - 0.06, 0.02, 1.2, X1 + ((AX0 - X1) / 2 - CR) / 2, FY + 0.05, 0, pathM, V); box((AX0 - X1) / 2 - CR - 0.06, 0.02, 1.2, AX0 - ((AX0 - X1) / 2 - CR) / 2, FY + 0.05, 0, pathM, V); box(5, 0.02, 1.2, X1 - 2.5, FY + 0.05, 0, pathM, V); box(6, 0.02, 1.2, AX0 + 3, FY + 0.05, 0, pathM, V);
// the cylinder: a steel drum with a straight tunnel through it
const cyl = new THREE.Group(); V.add(cyl); cyl.position.set(CX, FY, 0); const steel = mat("#dfe4ea", { metalness: 0.55, roughness: 0.32, emissive: "#6f7780", emissiveIntensity: 0.35, clippingPlanes: [drum] }, "#c3d2e2");
for (const q of [0, Math.PI]) { const a = Math.asin(0.58 / CR), s = new THREE.Shape(); s.moveTo(CR * Math.cos(a), CR * Math.sin(a)); s.absarc(0, 0, CR, a, Math.PI - a, false); s.closePath(); const m = add(new THREE.ExtrudeGeometry(s, { depth: CH - 0.08, bevelEnabled: false, curveSegments: 40 }), steel, cyl); m.rotation.x = -Math.PI / 2; m.rotation.z = q; m.position.y = 0.075; }
{ const top = add(new THREE.CylinderGeometry(CR, CR, 0.55, 48), steel, cyl); top.position.y = CH - 0.3; const fl = add(new THREE.CylinderGeometry(CR, CR, 0.06, 48), mat("#8b939c", { metalness: 0.4 }), cyl); fl.position.y = 0.03; box(2 * CR - 0.1, 0.02, 1.12, 0, 0.075, 0, pathM, cyl); }
// gold: caged compartments along the back, full of bars
const gold = mat("#ffc02e", { metalness: 0.55, roughness: 0.28, emissive: "#c77c00", emissiveIntensity: 0.55 }, "#e8a51e"), cage = mat("#3f454d", { metalness: 0.4, roughness: 0.5 }), bars = [[], []], rails = [[], []], NC = 10, CW = (X1 - 1 - X0) / NC;
const barG = new THREE.CylinderGeometry(0.15, 0.2, 0.62, 4, 1); barG.rotateY(Math.PI / 4); barG.rotateX(Math.PI / 2); barG.scale(1.05, 0.75, 1);
const rows = [ZB + 1.7, -5.2, 5.4, 11.2]; const fronts = [];
rows.forEach((z, r) => { for (let c = 0; c < NC; c++) { const x = X0 + 0.5 + c * CW, hmax = 5 + ((rnd() * 9) | 0); for (let y = 0; y < hmax; y++) for (let i = 0; i < 8; i++) for (let d = 0; d < (r === 1 ? 3 : 2); d++) if (y < hmax - 2 || rnd() < 0.8) bars[r > 1 ? 1 : 0].push([x + 0.35 + i * 0.32, FY + 0.12 + y * 0.225, z - d * 0.68 + (r > 1 ? 0.7 : 0)]);
  fronts.push([x + CW / 2, z + (r > 1 ? -0.4 : 0.75), r]); for (let i = 0; i <= 6; i++) rails[r > 1 ? 1 : 0].push([x + i * CW / 6, FY + 1.4, z + (r > 1 ? -0.4 : 0.75)]); } });
const nearRows = new THREE.Group(); V.add(nearRows); for (const n of [0, 1]) { const p = n ? nearRows : V; many(barG, gold, bars[n], p); many(new THREE.CylinderGeometry(0.025, 0.025, 2.8, 5), cage, rails[n], p); }
for (const [x, z, r] of fronts) { box(CW, 0.08, 0.08, x, FY + 2.8, z, cage, r > 1 ? nearRows : V); box(CW, 0.08, 0.08, x, FY + 1.4, z, cage, r > 1 ? nearRows : V); }
for (const n of [0, 1]) many(new THREE.BoxGeometry(0.34, 0.4, 0.16), mat("#d6483b", { emissive: "#7a1d14", emissiveIntensity: 0.5 }), fronts.filter((q) => (q[2] > 1) == n).map(([x, z, r]) => [x, FY + 1.4, z + (r > 1 ? -0.12 : 0.12)]), n ? nearRows : V);
// heap of bars for the first and last frame
const hero = new THREE.Group(); V.add(hero); many(barG, gold, (() => { const o = []; for (let y = 0; y < 5; y++) for (let i = 0; i < 9 - y * 2; i++) for (let d = 0; d < 4; d++) o.push([4.4 + (i - 4 + y) * 0.36, FY + 0.12 + y * 0.225, 2.6 - d * 0.68]); return o; })(), hero);
box(3.8, 0.1, 3.1, 4.4, FY, 1.6, mat("#5a4632"), hero); const guard = person(20.5, FY, 0, "#2b3f5e", V), guard2 = person(6.6, FY, -1.8, "#2b3f5e", V), rodM = mat("#e25b3a", { metalness: 0.3, emissive: "#8a1f0a", emissiveIntensity: 0.5 });
for (let i = 0; i < 5; i++) { const l = glow("#fff2cf", 7, 7, V); l.position.set(X0 + 4 + i * 7, FY + RH - 0.5, -8); l.material.opacity = 0.1; }
const pins = [0, 1, 2, 3].map((i) => { const m = add(new THREE.CylinderGeometry(0.09, 0.09, 1.3, 10), rodM, V); m.rotation.x = Math.PI / 2; m.userData.a = i; return m; });
// plan-view caps where walls and rock are cut at head height
const PY = FY + 2.0, planRock = (() => { const s = new THREE.Shape([[-60, -40], [60, -40], [60, 40], [-60, 40]].map((p) => new THREE.Vector2(...p))); s.holes.push(new THREE.Path([[X0 - 0.8, -13.8], [AX1 + 0.8, -13.8], [AX1 + 0.8, 13.8], [X0 - 0.8, 13.8]].map((p) => new THREE.Vector2(...p)))); const t = tex.clone(); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(0.012, 0.022); t.offset.set(0.2, 0.05); t.needsUpdate = true; const m = add(new THREE.ShapeGeometry(s), flat({ map: t, side: THREE.DoubleSide }), V, false); m.rotation.x = -Math.PI / 2; m.position.y = PY; return m; })();
for (const q of [-1, 1]) { const w = AX0 - X1, d = 13.8 - FD, t = planRock.material.map.clone(); t.repeat.set(0.1, 0.2); t.offset.set(0.3, 0.1 + q * 0.05); t.needsUpdate = true; const m = add(new THREE.PlaneGeometry(w, d), flat({ map: t }), planRock, false); m.position.set(CX, -q * (FD + d / 2), 0.001); box(w, RH, d, CX, FY + RH / 2, q * (FD + d / 2), mat("#6d7079", {}, "#5c5f68"), V); }
box(AX1 - X0, 0.3, 26, (X0 + AX1) / 2, FY + RH + 0.15, 0, lit("#b9b5aa", "#5d5a52", 0.4), V, false);
const lamps = new THREE.Group(); V.add(lamps); for (let i = 0; i < 9; i++) box(1.8, 0.08, 0.35, X0 + 3 + i * 3.6, FY + RH - 0.05, -2.6, flat({ color: "#fff6df" }), lamps, false);

export function tell({ at, s, E }) {
  const K = { eighty: at(1, "80"), rock: at(1, "solid"), bars: at(2, "507000"), bank: at(2, "bank"), comp: at(3, "122"), other: at(3, "other"), door: at(4, "door"), isnt: at(4, "isnt"), way: at(4, "way"), cut: at(5, "cut"), ton: at(5, "90ton"), lock: at(5, "lock"), turns: at(5, "turns"), faces: at(5, "faces"), drops: at(6, "drops"), seals: at(6, "seals"), clocks: at(6, "clocks") };
  const home = [[0.5, FY + 13.5, 13.5], [8.6, FY - 0.6, -0.4], 44];
  const shots = [
    [[0, ...home], [s[1], [6, FY + 12, 11.5], [10.8, FY - 0.6, 0], 44]],
    [[s[1], [34, 34, 112], [2, 16, 0], 42], [K.eighty, [18, 8, 96], [2, 2, 0], 42], [K.rock + 0.3, [6, -10, 84], [2, -15, 0], 42], [s[2], [2, -16, 62], [0, -21, 0], 42]],
    [[s[2], [-2, FY + 5, 34], [-6, FY - 1, 0], 42], [K.bank, [-14, FY + 2.1, 4.6], [-10, FY + 1.2, -6], 50], [s[3], [-15, FY + 1.9, 1.6], [-7, FY + 1.25, -6], 52], [K.other, [-8, FY + 1.9, 0.2], [1, FY + 1.3, -6], 54], [s[4], [-1, FY + 1.9, -0.4], [9, FY + 1.3, -6], 54]],
    [[s[4], [-7, FY + 21, 25], [2, FY, -1.5], 44], [K.way, [8, FY + 16, 12], [11.6, FY, 0.4], 38], [K.ton, [12.4, FY + 15.5, 8], [12.9, FY + 0.6, 0.6], 34], [K.faces, [13.6, FY + 15.5, 7], [13, FY + 0.6, 0.6], 33], [K.seals, [14, FY + 14, 8.5], [13, FY + 0.6, 0.6], 34], [s[7], [10, FY + 14, 11], [11.6, FY, 0.2], 38], [E, ...home]],
  ];
  function world(t) {
    const plan = t < s[1] || t >= s[4]; sliceAxis(plan ? "y" : "z");
    if (plan) clip.constant = PY; else clip.constant = t < K.eighty - 0.6 ? 500 : lerp(46, 0, S(t, K.eighty - 0.6, K.rock - 0.2));
    if (t >= s[2] && t < s[4]) clip.constant = lerp(0, 12.5, S(t, K.bars, K.bank + 0.2));
    low.copy(clip); drum.copy(clip); if (plan) { low.constant = FY + 1.0; }
    const c = clip.constant, inside = t >= K.bank - 0.4 && t < s[4]; street.visible = !plan && t < s[2]; planRock.visible = plan; under.visible = !plan && c < 60 && !inside; frontWall.visible = plan;
    solid.visible = c >= 13; holed.visible = c < 13; under.children.forEach((m) => { if (m.userData.rim) m.visible = c < 13; }); [solid, holed].forEach((m) => (m.position.z = c - 0.03)); under.children.forEach((m) => { if (m.userData.rim) m.position.z = c + 0.02; });
    V.visible = plan || c < 14; hero.visible = nearRows.visible = plan; lamps.visible = !plan;
    // open for the whole first part; locks near the end; swings open again for the loop
    const turn = S(t, K.turns - 0.35, K.faces + 0.1) - S(t, s[7] - 0.1, E - 0.25), drop = S(t, K.drops, K.seals) * (1 - S(t, s[7] - 0.4, s[7]));
    cyl.rotation.y = turn * Math.PI / 2; cyl.position.y = FY - 0.04 * drop; if (plan) drum.constant = FY + 1.0 - 0.3 * drop;
    guard.position.x = t < K.way ? 20.5 : lerp(20.5, 6.8, S(t, K.way, K.lock)); guard.visible = plan; guard2.visible = plan; if (t >= s[7]) guard.position.x = 20.5;
    guard.children.forEach((m) => (m.material.clippingPlanes = [])); guard2.children.forEach((m) => (m.material.clippingPlanes = []));
    const pin = S(t, K.seals + 0.2, K.clocks) * (1 - S(t, s[7] - 0.5, s[7] - 0.1)); pins.forEach((m) => { const a = Math.PI / 4 + m.userData.a * Math.PI / 2, r = CR + 0.7 + 0.9 * (1 - pin); m.visible = plan && pin > 0.01; m.position.set(CX + Math.cos(a) * r, low.constant + 0.12, Math.sin(a) * r); m.rotation.set(Math.PI / 2, 0, Math.PI / 2 - a, "ZYX"); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(Math.cos(a), 0, Math.sin(a))); });
    gold.emissiveIntensity = 0.5 + 0.25 * win(t, K.bars, s[3]) * (0.5 + 0.5 * Math.sin(t * 6));
  }
  function overlay(t) {
    let p; big("80 FT", "BELOW THE STREET", 470, win(t, K.eighty, s[2] - 0.05)); p = proj(-18, -32, 0); tag("SOLID BEDROCK", W / 2, 1030, win(t, K.rock, s[2]), { size: 54 });
    big("507,000", "GOLD BARS (2024 COUNT)", 470, win(t, K.bars, K.bank + 0.2)); tag("THE BANK OWNS NONE OF IT", W / 2, 420, win(t, K.bank + 0.3, s[3]), { size: 56 });
    big("122", "LOCKED COMPARTMENTS", 470, win(t, K.comp, K.other - 0.2)); tag("MOSTLY OTHER COUNTRIES' GOLD", W / 2, 420, win(t, K.other - 0.1, s[4]), { size: 54, bg: "acc" });
    p = proj(-8, FY + 1.5, 0); tag("GOLD", p[0], p[1], win(t, s[4] + 0.1, K.way), { bg: "#ffc02e" }); big("NO DOOR", "", 490, win(t, K.isnt, K.way)); p = proj(CX, FY + 0.9, 0); tag("THE ONLY WAY IN", W / 2, 420, win(t, K.way + 0.1, K.cut), { to: p, size: 58, bg: "acc" });
    big("90 TONS", "ONE STEEL CYLINDER", 470, win(t, K.ton, K.turns - 0.4)); tag("IT TURNS 90°", W / 2, 420, win(t, K.turns - 0.3, K.faces + 0.1), { size: 62, bg: "acc" }); tag("TUNNEL BLOCKED", W / 2, 420, win(t, K.faces + 0.2, K.drops), { size: 62, bg: RED });
    big("3/8 INCH", "DROP, THEN AIRTIGHT", 470, win(t, K.drops, K.clocks - 0.1)); tag("LOCKED UNTIL THE NEXT BUSINESS DAY", W / 2, 420, win(t, K.clocks, s[7]), { size: 50 });
    if (t > K.turns - 0.4 && t < K.faces + 0.1) { const q = proj(CX, FY + 1.1, 0), r = Math.abs(proj(CX + CR - 0.4, FY + 1.1, 0)[0] - q[0]); g.save(); g.globalAlpha = win(t, K.turns - 0.4, K.faces + 0.1); g.strokeStyle = "#14161a"; g.lineWidth = 16; g.lineCap = "round"; g.translate(...q); g.scale(1, 0.82); for (const o of [0, Math.PI]) { const a = o + 0.35 - 1.35 * ramp(t, K.turns - 0.4, K.faces); g.beginPath(); g.arc(0, 0, r, a, a + 0.8); g.stroke(); g.save(); g.rotate(a); g.fillStyle = "#14161a"; g.beginPath(); g.moveTo(r - 30, 6); g.lineTo(r + 30, 6); g.lineTo(r, -38); g.fill(); g.restore(); } g.restore(); }
  }
  return { shots, world, overlay };
}
