// Strange Curve 3D kit: everything the 3D Shorts share. A scene file in scenes/ builds one object,
// then tells a story about it. Every frame is a pure function of time t (seconds), so parts of the
// video can be rendered in parallel. Drawn on the CPU (no graphics card needed).
import * as THREE from "three";
export { THREE };
export const W = 1080, H = 1920;
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, u) => a + (b - a) * u;
export const ramp = (t, a, b) => clamp((t - a) / (b - a));
export const S = (t, a, b) => { const u = ramp(t, a, b); return u * u * (3 - 2 * u); };
export const back = (u) => { u = clamp(u); return 1 + 2.2 * Math.pow(u - 1, 3) + 1.2 * Math.pow(u - 1, 2); };
export const win = (t, a, b) => ramp(t, a, a + 0.18) * (1 - ramp(t, b - 0.15, b));
export function rng(seed) { return () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }; }

// ---------- renderer ----------
const glc = document.createElement("canvas");
export const R = new THREE.WebGLRenderer({ canvas: glc, antialias: true, preserveDrawingBuffer: true });
R.setPixelRatio(1); R.setSize(W, H, false);
R.localClippingEnabled = true; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.08;
export const scene = new THREE.Scene();
export const cam = new THREE.PerspectiveCamera(40, W / H, 1, 1500);
// The slice: solids are only drawn where z < clip.constant (or below it, after sliceAxis("y")).
export const clip = new THREE.Plane(new THREE.Vector3(0, 0, -1), 500);
export const sliceAxis = (a) => clip.normal.set(0, a === "y" ? -1 : 0, a === "y" ? 0 : -1);

// Solid material. Back faces are only seen through the slice, so they are painted flat: solids look solid.
export function mat(color, o = {}, cap) {
  const m = new THREE.MeshStandardMaterial({ color, roughness: 0.85, metalness: 0, clippingPlanes: [clip], clipShadows: true, side: THREE.DoubleSide, shadowSide: THREE.DoubleSide, ...o });
  const c = new THREE.Color(cap || color).convertLinearToSRGB();
  m.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader.replace("#include <dithering_fragment>",
      `#include <dithering_fragment>\n if(!gl_FrontFacing) gl_FragColor=vec4(${c.r.toFixed(3)},${c.g.toFixed(3)},${c.b.toFixed(3)},gl_FragColor.a);`);
  };
  m.customProgramCacheKey = () => "cap" + c.getHexString();
  return m;
}
export const flat = (o) => new THREE.MeshBasicMaterial({ toneMapped: false, fog: false, ...o });
export const add = (g, m, p = scene, sh = true) => { const x = new THREE.Mesh(g, m); x.castShadow = x.receiveShadow = sh; p.add(x); return x; };
export const box = (w, h, d, x, y, z, m, p = scene, sh = true) => { const b = add(new THREE.BoxGeometry(w, h, d), m, p, sh); b.position.set(x, y, z); return b; };
export function canvasTex(w, h, draw, repeat) {
  const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat); } return t;
}
const D = new THREE.Object3D();
export function many(geo, m, list, p = scene, sh = true) { // instanced copies: [x, y, z, rotY?, scale?]
  const im = new THREE.InstancedMesh(geo, m, list.length); im.castShadow = im.receiveShadow = sh; im.frustumCulled = false;
  list.forEach((q, i) => { D.position.set(q[0], q[1], q[2]); D.rotation.set(0, q[3] || 0, 0); D.scale.setScalar(q[4] ?? 1); D.updateMatrix(); im.setMatrixAt(i, D.matrix); });
  p.add(im); return im;
}
export const around = (geo, m, n, r, y, p, off = 0) => many(geo, m, Array.from({ length: n }, (_, i) => { const a = ((i + off) / n) * Math.PI * 2; return [Math.sin(a) * r, y, Math.cos(a) * r, a]; }), p);
export function ring(r0, r1, y0, y1, seg = 72) {
  return new THREE.LatheGeometry([[r0, y0], [r1, y0], [r1, y1], [r0, y1], [r0, y0]].map(([x, y]) => new THREE.Vector2(x, y)), seg);
}
export function arch(w, h, open, depth) {
  const s = new THREE.Shape(), r = open / 2; s.moveTo(-w / 2, 0); s.lineTo(-r, 0); s.absarc(0, 0, r, Math.PI, 0, true); s.lineTo(w / 2, 0); s.lineTo(w / 2, h); s.lineTo(-w / 2, h); s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: false, curveSegments: 10 }); g.translate(0, 0, -depth / 2); return g;
}
export function rod(a, b, r, m, p = scene, seg = 10) { // cylinder between two points
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), x = add(new THREE.CylinderGeometry(r, r, A.distanceTo(B), seg), m, p);
  x.position.copy(A).add(B).multiplyScalar(0.5); x.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.sub(A).normalize()); return x;
}
export function person(x, y, z, color, p = scene, s = 1, skin = "#d9a883") {
  const g = new THREE.Group(); g.position.set(x, y, z); g.scale.setScalar(s); p.add(g);
  const b = add(new THREE.CapsuleGeometry(0.3, 0.9, 4, 8), mat(color), g); b.position.y = 0.85;
  const h = add(new THREE.SphereGeometry(0.24, 12, 10), mat(skin), g); h.position.y = 1.75; return g;
}
export const glow = (color, w, h, p = scene) => add(new THREE.PlaneGeometry(w, h), flat({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, map: canvasTex(128, 128, (g) => {
  const r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, color); r.addColorStop(0.35, color + "88"); r.addColorStop(1, color + "00"); g.fillStyle = r; g.fillRect(0, 0, 128, 128); }) }), p, false);
export const zone = (color, w, h) => add(new THREE.PlaneGeometry(w, h), flat({ transparent: true, depthWrite: false, map: canvasTex(256, 256, (g) => {
  const r = g.createRadialGradient(128, 128, 0, 128, 128, 128); r.addColorStop(0, color + "f0"); r.addColorStop(0.55, color + "90"); r.addColorStop(1, color + "00"); g.fillStyle = r; g.fillRect(0, 0, 256, 256); }) }), scene, false);

// ---------- light and sky ----------
export function daylight({ sunAt = [-70, 95, 85], box: b = [-75, 75, 80, -60], sky = ["#3f8fce", "#9ccbe8", "#e6eff0"], fog = ["#cfe3ee", 190, 620], sun = "#fff0d6", ground = "#a59a78", power = 3.3, fill = 1.55, far = 300, stars = false } = {}) {
  const dome = (c) => add(new THREE.SphereGeometry(900, 24, 24), new THREE.MeshBasicMaterial({ side: THREE.BackSide, fog: false, depthWrite: false, transparent: true, map: canvasTex(8, 512, (g) => {
    const d = g.createLinearGradient(0, 0, 0, 512); d.addColorStop(0, c[0]); d.addColorStop(0.42, c[1]); d.addColorStop(0.5, c[2]); d.addColorStop(1, c[2]); g.fillStyle = d; g.fillRect(0, 0, 8, 512); }) }), scene, false);
  scene.fog = new THREE.Fog(...fog);
  const h = new THREE.HemisphereLight("#dcecff", ground, fill), s = new THREE.DirectionalLight(sun, power); scene.add(h, s);
  s.position.set(...sunAt); s.castShadow = true; s.shadow.mapSize.set(3072, 3072);
  Object.assign(s.shadow.camera, { left: b[0], right: b[1], top: b[2], bottom: b[3], near: 10, far });
  s.shadow.bias = -0.0004; s.shadow.normalBias = 0.12; s.shadow.radius = 3;
  const day = dome(sky); day.renderOrder = -2; const night = dome(["#050a1c", "#101c3d", "#2a3358"]); night.renderOrder = -1; night.visible = false;
  const f0 = new THREE.Color(fog[0]), f1 = new THREE.Color("#1a2342"), s0 = new THREE.Color(sun), s1 = new THREE.Color("#9db8ff"), h0 = new THREE.Color("#dcecff"), h1 = new THREE.Color("#5c74b8");
  return { sun: s, hemi: h, night(n) { night.visible = n > 0; night.material.opacity = n; scene.fog.color.lerpColors(f0, f1, n); s.color.lerpColors(s0, s1, n); s.intensity = power * lerp(1, 0.28, n); h.color.lerpColors(h0, h1, n); h.intensity = fill * lerp(1, 0.55, n); } };
}
export const grassTex = () => { const q = rng(11); return canvasTex(1024, 1024, (g) => { g.fillStyle = "#7fae4c"; g.fillRect(0, 0, 1024, 1024);
  for (let i = 0; i < 16000; i++) { g.fillStyle = ["#8dbb57", "#719f43", "#86b250", "#6a983f"][(q() * 4) | 0]; g.globalAlpha = 0.5; g.fillRect(q() * 1024, q() * 1024, 2 + q() * 3, 2 + q() * 5); } }, [45, 45]); };
export function cutPlane(w, h, x, yTop, tex, holes) { // flat face shown where the ground is cut; holes: arrays of [x, y]
  const s = new THREE.Shape([[x - w / 2, yTop - h], [x + w / 2, yTop - h], [x + w / 2, yTop], [x - w / 2, yTop]].map((p) => new THREE.Vector2(...p)));
  (holes || []).forEach((q) => s.holes.push(new THREE.Path(q.map((p) => new THREE.Vector2(...p)))));
  const g = new THREE.ShapeGeometry(s), uv = g.attributes.uv, p = g.attributes.position;
  for (let i = 0; i < p.count; i++) uv.setXY(i, (p.getX(i) - x + w / 2) / w, (p.getY(i) - yTop + h) / h);
  return add(g, flat({ map: tex, side: THREE.DoubleSide }), scene, false);
}
// A cut face with passages carved into it. draw() paints the rock and erases the passages (destination-out);
// darker copies stacked behind the face give the passages real depth.
export function carved(w, h, x, yTop, px, draw, { depth = 1, layers = 10, p = scene, dark = 0.42 } = {}) {
  const t = canvasTex(w * px, h * px, draw), o = new THREE.Group(), geo = new THREE.PlaneGeometry(w, h); p.add(o); t.anisotropy = 1;
  for (let i = 0; i < layers; i++) { const k = i ? lerp(0.8, dark, i / layers) : 1, m = add(geo, flat({ map: t, alphaTest: 0.5, color: new THREE.Color(k, k, k), side: THREE.DoubleSide }), o, false); m.position.set(x, yTop - h / 2, -depth * i / (layers - 1)); m.renderOrder = -20 + i / 100; } // drawn first, so the solids hidden behind it cost nothing
  return o;
}

// ---------- 2D overlay ----------
const out = document.getElementById("out"); export const g = out.getContext("2d");
const V = new THREE.Vector3(); export let ACC = "#5ee0a0"; export const RED = "#ff3b2f";
export const proj = (x, y, z) => { V.set(x, y, z).project(cam); return [(V.x * 0.5 + 0.5) * W, (0.5 - V.y * 0.5) * H]; };
export function tag(text, x, y, a, o = {}) { // pill label, optional line to a point
  if (a <= 0) return; const size = o.size || 54; g.save(); g.globalAlpha = a; g.font = `600 ${size}px Oswald`; const w = g.measureText(text).width + 44, h = size * 1.5;
  x = clamp(x, 40 + w / 2, W - 40 - w / 2); const bg = o.bg === "acc" ? ACC : o.bg || "#fff";
  if (o.to) { g.strokeStyle = bg; g.lineWidth = 5; g.beginPath(); g.moveTo(x, y); g.lineTo(...o.to); g.stroke(); g.fillStyle = bg; g.beginPath(); g.arc(...o.to, 11, 0, 7); g.fill(); }
  g.shadowColor = "rgba(0,0,0,.35)"; g.shadowBlur = 16; g.fillStyle = bg; g.beginPath(); g.roundRect(x - w / 2, y - h / 2, w, h, 12); g.fill(); g.shadowBlur = 0;
  g.fillStyle = o.fg || (bg === RED ? "#fff" : "#14161a"); g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(text, x, y + 3); g.restore();
}
export function arrow(x, y, len, a, col, rot = 0) { if (a <= 0) return; g.save(); g.translate(x, y); g.rotate(rot); g.globalAlpha = a; g.fillStyle = col; g.strokeStyle = "rgba(0,0,0,.55)"; g.lineWidth = 5; const s = Math.sign(len); g.beginPath(); [[-22, 0], [22, 0], [22, len - 48 * s], [56, len - 48 * s], [0, len], [-56, len - 48 * s], [-22, len - 48 * s]].forEach((p, i) => g[i ? "lineTo" : "moveTo"](...p)); g.closePath(); g.stroke(); g.fill(); g.restore(); }
export function big(text, sub, y, a, size = 190) {
  if (a <= 0) return; g.save(); g.globalAlpha = a; g.textAlign = "center"; g.lineJoin = "round"; g.font = `700 ${size}px Oswald`;
  while (g.measureText(text).width > 960) { size -= 6; g.font = `700 ${size}px Oswald`; }
  g.strokeStyle = "#0e0e12"; g.lineWidth = 22; g.strokeText(text, W / 2, y); g.fillStyle = ACC; g.fillText(text, W / 2, y);
  if (sub) { g.font = "600 50px Oswald"; g.lineWidth = 12; g.strokeText(sub, W / 2, y + 74); g.fillStyle = "#fff"; g.fillText(sub, W / 2, y + 74); } g.restore();
}
let META = {}, TM, groups = [], EM = new Set(), story;
const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
function shade() {
  const vg = g.createRadialGradient(W / 2, H / 2, 700, W / 2, H / 2, 1250); vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,.32)"); g.fillStyle = vg; g.fillRect(0, 0, W, H);
  const tg = g.createLinearGradient(0, 0, 0, 330); tg.addColorStop(0, "rgba(10,16,24,.55)"); tg.addColorStop(0.7, "rgba(10,16,24,.38)"); tg.addColorStop(1, "rgba(10,16,24,0)"); g.fillStyle = tg; g.fillRect(0, 0, W, 330);
}
function brand() {
  g.save(); g.translate(64, 172); g.strokeStyle = "#f4f1ea"; g.lineWidth = 4.5; g.lineCap = "round"; g.shadowColor = "rgba(0,0,0,.6)"; g.shadowBlur = 10;
  g.beginPath(); g.moveTo(2, 30); g.bezierCurveTo(16, 30, 20, 4, 29, 4); g.bezierCurveTo(38, 4, 42, 30, 56, 30); g.stroke(); g.fillStyle = ACC; g.beginPath(); g.arc(50, 9, 5, 0, 7); g.fill();
  g.fillStyle = "#f4f1ea"; g.font = "700 30px Oswald"; g.letterSpacing = "3.6px"; g.fillText("STRANGE CURVE", 74, 29); g.letterSpacing = "0px"; g.font = "500 23px 'JetBrains Mono'";
  g.fillText("Simplified 3D model · Sources: " + META.source_label, 0, 76); if (META.disclaimer) g.fillText(META.disclaimer, 0, 110); g.restore();
}
function captions(t) {
  let gi = -1; for (let q = 0; q < groups.length; q++) { const e = groups[q], n = groups[q + 1], until = n ? Math.min(n[0].s, e[e.length - 1].e + 0.5) : TM.duration; if (t >= e[0].s - 0.03 && t < until - (n ? 0.03 : 0)) { gi = q; break; } }
  if (gi < 0) return; const e = groups[gi], pop = 0.8 + 0.2 * back(ramp(t, e[0].s - 0.03, e[0].s + 0.1));
  g.save(); g.translate(W / 2, 1270); g.scale(pop, pop); g.font = "900 96px Montserrat"; g.lineJoin = "round"; g.textBaseline = "middle";
  const ws = e.map((w) => w.w.replace(/[,;:]$/, "").toUpperCase()), sp = 26, wd = ws.map((w) => g.measureText(w).width), tot = wd.reduce((a, b) => a + b, 0) + sp * (ws.length - 1);
  const rows = tot > 900 && ws.length > 1 ? [[0, ws.length - 1], [ws.length - 1, ws.length]] : [[0, ws.length]];
  rows.forEach(([a, b], r) => { let x = -(wd.slice(a, b).reduce((p, q) => p + q, 0) + sp * (b - a - 1)) / 2; const y = (r - (rows.length - 1) / 2) * 100;
    for (let i = a; i < b; i++) { if (t >= e[i].s - 0.04) { g.strokeStyle = "#000"; g.lineWidth = 18; g.strokeText(ws[i], x, y); g.fillStyle = EM.has(norm(e[i].w)) ? ACC : "#fff"; g.fillText(ws[i], x, y); } x += wd[i] + sp; } });
  g.restore();
}
function camera(shots, t) { // monotone cubic through the keys, so moves flow with no stops
  let i = shots.length - 1; while (i > 0 && t < shots[i][0][0]) i--;
  const k = shots[i]; let j = 0; while (j < k.length - 2 && t >= k[j + 1][0]) j++;
  const a = k[j], b = k[j + 1], h = b[0] - a[0], u = clamp((t - a[0]) / h);
  const f = (q) => { const va = q(a), vb = q(b), d = (vb - va) / h;
    const tan = (p, c, r) => { if (!p || !r) return 0; const x = (q(c) - q(p)) / (c[0] - p[0]), y = (q(r) - q(c)) / (r[0] - c[0]); return x * y <= 0 ? 0 : (2 * x * y) / (x + y); };
    let ma = tan(k[j - 1], a, b), mb = tan(a, b, k[j + 2]); if (!k[j - 1]) ma = d * 0.9; if (!k[j + 2]) mb = d * 0.9;
    const u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * va + (u3 - 2 * u2 + u) * h * ma + (-2 * u3 + 3 * u2) * vb + (u3 - u2) * h * mb; };
  cam.position.set(f((q) => q[1][0]), f((q) => q[1][1]), f((q) => q[1][2])); cam.fov = f((q) => q[3]); cam.updateProjectionMatrix();
  cam.lookAt(f((q) => q[2][0]), f((q) => q[2][1]), f((q) => q[2][2])); cam.updateMatrixWorld();
}

// ---------- entry points used by render.cjs ----------
// A scene file exports tell({at, s, E}) => {shots, world(t), overlay(t)}.
//   at(scene, word, nth) = when a word is spoken; s[i] = when scene i starts; E = end of the video.
export async function start(module, tm, meta) {
  TM = tm; META = meta; ACC = meta.accent || ACC; EM = new Set((meta.emphasis || []).flatMap((x) => x.split(" ")).map(norm)); groups = [];
  let cur = []; const flush = () => { if (cur.length) groups.push(cur); cur = []; };
  tm.words.forEach((w, i) => { const n = tm.words[i + 1]; cur.push(w); const len = cur.map((x) => x.w).join(" ").length;
    if (/[.!?,;:]$/.test(w.w) || cur.length >= 3 || len > 13 || (n && n.scene !== w.scene) || (n && len + n.w.length > 16)) flush(); }); flush();
  const at = (i, word, nth = 0) => { const h = tm.words.filter((w) => w.scene === i && norm(w.w) === word); if (!h[nth]) throw new Error(`scene ${i} has no word "${word}"`); return h[nth].s; };
  story = module.tell({ at, s: tm.scenes.map((x) => x.start), E: tm.duration });
  await Promise.all(["900 96px Montserrat", "700 30px Oswald", "600 44px Oswald", "500 23px 'JetBrains Mono'"].map((f) => document.fonts.load(f)));
}
export function frame(t, q = 0.94) {
  camera(story.shots, t); story.world(t); story.render ? story.render(t) : R.render(scene, cam); g.drawImage(glc, 0, 0); shade(); story.overlay(t); brand(); captions(t); return out.toDataURL("image/jpeg", q);
}
