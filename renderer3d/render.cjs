// Draw a 3D Short. <work> holds timing.json and scene.json (written by pipeline/render3d.py).
//   node render.cjs <work> stills 1.2,5,9        -> <work>/stills/*.jpg
//   node render.cjs <work> video <part> <parts>  -> <work>/parts/<part>.mp4 (one slice of the timeline)
const http = require("http"), fs = require("fs"), path = require("path"), { spawn } = require("child_process");
let chromium; try { ({ chromium } = require("playwright-core")); } catch { ({ chromium } = require("playwright")); }
const [workArg, mode, a, b] = process.argv.slice(2), dir = __dirname, work = path.resolve(workArg);
const MIME = { ".js": "text/javascript", ".html": "text/html", ".woff2": "font/woff2" };
const chrome = [process.env.SC_CHROME, "/opt/pw-browsers/chromium", "/usr/bin/google-chrome", "/usr/bin/chromium"].find((p) => p && fs.existsSync(p));
(async () => {
  const srv = http.createServer((q, r) => { const p = path.join(dir, path.normalize(q.url.split("?")[0])); fs.readFile(p, (e, d) => { r.writeHead(e ? 404 : 200, { "content-type": MIME[path.extname(p)] || "application/octet-stream" }); r.end(d); }); }).listen(0, "127.0.0.1");
  await new Promise((r) => srv.once("listening", r));
  const br = await chromium.launch({ executablePath: chrome, args: ["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] }), pg = await br.newPage();
  pg.on("console", (m) => /error|warn/i.test(m.type()) && !/GL Driver Message|favicon|404/.test(m.text()) && console.log(m.text().slice(0, 600)));
  await pg.goto(`http://127.0.0.1:${srv.address().port}/index.html`); await pg.waitForFunction("window.ready", null, { timeout: 60000 });
  const load = (f) => JSON.parse(fs.readFileSync(path.join(work, f))), tm = load("timing.json"), meta = load("scene.json");
  await pg.evaluate(([s, t, m]) => begin(s, t, m), [meta.scene, tm, meta]);
  const shot = async (t) => Buffer.from((await pg.evaluate((t) => frame(t), t)).split(",")[1], "base64");
  if (mode === "stills") { const o = path.join(work, "stills"); fs.rmSync(o, { recursive: true, force: true }); fs.mkdirSync(o); const s = Date.now(); for (const t of a.split(",")) fs.writeFileSync(`${o}/${(+t).toFixed(2).padStart(5, "0")}.jpg`, await shot(+t)); console.log(((Date.now() - s) / a.split(",").length).toFixed(0), "ms per still"); }
  else { const o = path.join(work, "parts"); fs.mkdirSync(o, { recursive: true }); const N = Math.round(tm.duration * 30), f0 = Math.round(N * a / b), f1 = Math.round(N * (+a + 1) / b);
    const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-threads", "1", "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p", `${o}/${a}.mp4`], { stdio: ["pipe", "inherit", "inherit"] });
    const s = Date.now(); for (let f = f0; f < f1; f++) if (!ff.stdin.write(await shot(f / 30))) await new Promise((r) => ff.stdin.once("drain", r));
    ff.stdin.end(); const code = await new Promise((r) => ff.on("close", r)); if (code) throw new Error("ffmpeg failed"); console.log(`part ${a}: ${f1 - f0} frames in ${((Date.now() - s) / 1000).toFixed(0)} s`); }
  await br.close(); srv.close();
})().catch((e) => { console.error(String(e).slice(0, 1500)); process.exit(1); });
