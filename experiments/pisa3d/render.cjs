// node render.cjs stills 1.2,5,9     -> stills/*.jpg
// node render.cjs video <part> <parts> -> parts/<part>.mp4 (30 fps, one slice of the timeline)
const { chromium } = require("playwright"), http = require("http"), fs = require("fs"), path = require("path"), { spawn } = require("child_process");
const [mode, a, b] = process.argv.slice(2), dir = __dirname, MIME = { ".js": "text/javascript", ".html": "text/html", ".woff2": "font/woff2" };
(async () => {
  const srv = http.createServer((q, r) => { const p = path.join(dir, q.url.split("?")[0]); fs.readFile(p, (e, d) => { r.writeHead(e ? 404 : 200, { "content-type": MIME[path.extname(p)] || "application/octet-stream" }); r.end(d); }); }).listen(0);
  const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] }), pg = await br.newPage();
  pg.on("console", (m) => /error|warn/i.test(m.type()) && console.log(m.text().slice(0, 400))); pg.on("pageerror", (e) => console.log("ERR", e.message));
  await pg.goto(`http://localhost:${srv.address().port}/index.html`); await pg.waitForFunction("window.ready", null, { timeout: 60000 });
  const tm = JSON.parse(fs.readFileSync(path.join(dir, "timing.json"))); await pg.evaluate((t) => init(t), tm);
  const shot = async (t) => Buffer.from((await pg.evaluate((t) => frame(t), t)).split(",")[1], "base64");
  if (mode === "stills") { fs.mkdirSync("stills", { recursive: true }); for (const t of a.split(",")) { const s = Date.now(); fs.writeFileSync(`stills/${(+t).toFixed(2).padStart(5, "0")}.jpg`, await shot(+t)); console.log(t, Date.now() - s, "ms"); } }
  else { fs.mkdirSync("parts", { recursive: true }); const N = Math.round(tm.duration * 30), f0 = Math.round(N * a / b), f1 = Math.round(N * (+a + 1) / b);
    const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-threads", "1", "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p", `parts/${a}.mp4`], { stdio: ["pipe", "inherit", "inherit"] });
    const s = Date.now(); for (let f = f0; f < f1; f++) if (!ff.stdin.write(await shot(f / 30))) await new Promise((r) => ff.stdin.once("drain", r));
    ff.stdin.end(); await new Promise((r) => ff.on("close", r)); console.log(`part ${a}: ${f1 - f0} frames in ${((Date.now() - s) / 1000).toFixed(0)} s`); }
  await br.close(); srv.close();
})();
