"""Resolve each shot in a script to a licensed local asset.

Sources (all $0):
  nasa     NASA Image and Video Library (images-api.nasa.gov). NASA media is generally
           not copyrighted; no NASA logo/insignia use, no implied endorsement.
  commons  Wikimedia Commons. Only licences in ALLOWED_LICENSES are accepted
           (public domain, CC0, CC BY). Share-alike (SA), NC and ND are rejected because
           they would impose terms on the whole video or forbid commercial use.
  ai       Cloudflare Workers AI, FLUX.1 [schnell] (Apache 2.0 weights, outputs usable
           commercially). Needs CF_ACCOUNT_ID + CF_API_TOKEN. Free plan: 10,000 neurons/day,
           requests fail (not billed) above that.
  pexels   Pexels API (free licence, commercial use, credit Pexels + creator). Needs PEXELS_API_KEY.
  proc     Procedural motion graphics drawn by renderer/lib/engine.js (original, no licence issue).
If a source is unavailable, the shot falls back to its `fallback` spec or to `proc`.
Every asset gets a licence record that QC checks before publishing.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .config import CACHE

UA = "StrangeCurveMedia/1.0 (https://github.com/azeyries/strange-curve-media; automated documentary pipeline)"
ALLOWED_LICENSES = re.compile(r"^(public domain|pd|pd-[\w-]+|cc0( 1\.0)?|cc by( \d\.\d)?|cc-by-\d\.\d|pexels license|apache-2\.0 model output|nasa media \(no copyright\)|original procedural)$", re.I)
ASSETS = CACHE / "assets"
USED: set[str] = set()  # NASA ids already used in this video (avoid repeats)
# NASA's library also hosts third-party images (e.g. "Image courtesy of X Lab"): those are NOT public domain.
THIRD_PARTY = re.compile(r"courtesy of (?!nasa)|©|copyright|getty|ap photo|reuters|used with permission", re.I)


def _get(url: str, headers: dict | None = None, data: bytes | None = None, timeout=60) -> bytes:
    h = {"User-Agent": UA}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h, data=data)
    for attempt in range(int(os.environ.get("SC_HTTP_RETRIES", "4"))):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # retry with backoff
            if attempt >= int(os.environ.get("SC_HTTP_RETRIES", "4")) - 1:
                raise
            print(f"[visuals] retry {attempt + 1} {url[:80]}: {e}")
            time.sleep(2 ** attempt * 5)
    raise RuntimeError("unreachable")


def _key(*parts) -> str:
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:16]


def _save(raw: bytes, ext: str, key: str) -> Path:
    ASSETS.mkdir(parents=True, exist_ok=True)
    p = ASSETS / f"{key}{ext}"
    p.write_bytes(raw)
    return p


def _normalise_image(p: Path, max_side=2400) -> Path:
    """Convert to JPEG and cap size so the renderer stays fast."""
    out = p.with_suffix(".n.jpg")
    if out.exists():
        return out
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), "-vf",
                    f"scale='min({max_side},iw)':'min({max_side},ih)':force_original_aspect_ratio=decrease",
                    "-q:v", "3", str(out)], check=True)
    return out


# ---------------- NASA ----------------
def nasa(shot: dict) -> dict:
    media = shot.get("media", "image")
    if shot.get("nasa_id"):
        nid = shot["nasa_id"]
        title = shot.get("title", nid)
    else:
        q = urllib.parse.quote(shot["q"])
        d = json.loads(_get(f"https://images-api.nasa.gov/search?q={q}&media_type={media}"))
        items = [i for i in d["collection"]["items"] if not THIRD_PARTY.search(
            " ".join(str(i["data"][0].get(k, "")) for k in ("description", "secondary_creator", "photographer", "title")))]
        if not items:
            raise LookupError(f"NASA: no usable (non third-party) results for {shot['q']}")
        fresh = [i for i in items if i["data"][0]["nasa_id"] not in USED]
        pool = fresh or items
        it = pool[min(shot.get("pick", 0), len(pool) - 1)]
        nid = it["data"][0]["nasa_id"]
        title = it["data"][0].get("title", nid)
    USED.add(nid)
    files = json.loads(_get(f"https://images-api.nasa.gov/asset/{urllib.parse.quote(nid)}"))["collection"]["items"]
    hrefs = [f["href"].replace("http://", "https://") for f in files]
    if media == "video":
        cand = [h for h in hrefs if h.endswith("~mobile.mp4")] or [h for h in hrefs if h.endswith("~small.mp4")] or [h for h in hrefs if h.endswith(".mp4")]
        ext = ".mp4"
    else:
        cand = [h for h in hrefs if "~large" in h] or [h for h in hrefs if "~orig" in h] or [h for h in hrefs if h.lower().endswith((".jpg", ".png"))]
        ext = ".jpg"
    if not cand:
        raise LookupError(f"NASA: no usable file for {nid}")
    key = _key("nasa", nid, media)
    p = ASSETS / f"{key}{ext}"
    if not p.exists():
        p = _save(_get(cand[0], timeout=180), ext, key)
    return {"path": str(_normalise_image(p) if media == "image" else p), "type": media,
            "license": "NASA media (no copyright)", "credit": f"NASA ({nid})", "title": title,
            "source_url": f"https://images.nasa.gov/details/{urllib.parse.quote(nid)}"}


# ---------------- Wikimedia Commons ----------------
def commons(shot: dict) -> dict:
    api = "https://commons.wikimedia.org/w/api.php"
    if shot.get("file"):
        params = {"action": "query", "titles": shot["file"], "prop": "imageinfo",
                  "iiprop": "url|extmetadata|size", "iiurlwidth": 1920, "format": "json"}
    else:
        params = {"action": "query", "generator": "search", "gsrsearch": shot["q"] + " filetype:bitmap",
                  "gsrnamespace": 6, "gsrlimit": 20, "prop": "imageinfo",
                  "iiprop": "url|extmetadata|size", "iiurlwidth": 1920, "format": "json"}
    d = json.loads(_get(api + "?" + urllib.parse.urlencode(params)))
    pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    for pg in pages:
        ii = (pg.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        lic = re.sub("<[^>]+>", "", meta.get("LicenseShortName", {}).get("value", "")).strip()
        if not ALLOWED_LICENSES.match(lic):
            continue
        if min(ii.get("width", 0), ii.get("height", 0)) < shot.get("min_side", 700):
            continue
        artist = re.sub("<[^>]+>", "", meta.get("Artist", {}).get("value", "unknown")).strip()
        # Wikimedia asks bots to use standard thumbnail sizes rather than originals
        url = ii.get("thumburl") or ii["url"]
        time.sleep(1.0)
        key = _key("commons", pg["title"])
        ext = ".png" if url.lower().endswith(".png") else ".jpg"
        p = ASSETS / f"{key}{ext}"
        if not p.exists():
            p = _save(_get(url, timeout=120), ext, key)
        return {"path": str(_normalise_image(p)), "type": "image", "license": lic,
                "credit": f"{artist} / Wikimedia Commons ({lic})", "title": pg["title"],
                "source_url": ii.get("descriptionurl", "")}
    raise LookupError(f"Commons: no allowed-licence image for {shot.get('file') or shot.get('q')}")


# ---------------- Cloudflare Workers AI (FLUX.1 schnell) ----------------
def ai(shot: dict, style: str) -> dict:
    acct, tok = os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_API_TOKEN")
    if not (acct and tok):
        raise LookupError("AI images disabled: CF_ACCOUNT_ID / CF_API_TOKEN not set")
    prompt = f"{shot['prompt']}. {style}"
    seed = int(_key(prompt), 16) % 2_000_000_000
    key = _key("flux", prompt, seed)
    p = ASSETS / f"{key}.jpg"
    if not p.exists():
        body = json.dumps({"prompt": prompt, "steps": 4, "seed": seed}).encode()
        r = json.loads(_get(f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/@cf/black-forest-labs/flux-1-schnell",
                            headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}, data=body, timeout=120))
        if not r.get("success"):
            raise LookupError(f"Workers AI error: {r.get('errors')}")
        import base64
        p = _save(base64.b64decode(r["result"]["image"]), ".jpg", key)
    return {"path": str(p), "type": "image", "license": "Apache-2.0 model output",
            "credit": "AI-generated (FLUX.1 schnell)", "title": shot["prompt"][:80], "source_url": "", "ai_generated": True}


# ---------------- Pexels ----------------
def pexels(shot: dict) -> dict:
    keyv = os.environ.get("PEXELS_API_KEY")
    if not keyv:
        raise LookupError("Pexels disabled: PEXELS_API_KEY not set")
    q = urllib.parse.quote(shot["q"])
    d = json.loads(_get(f"https://api.pexels.com/videos/search?query={q}&orientation=portrait&size=medium&per_page=15",
                        headers={"Authorization": keyv}))
    vids = d.get("videos", [])
    if not vids:
        raise LookupError(f"Pexels: no results for {shot['q']}")
    v = vids[min(shot.get("pick", 0), len(vids) - 1)]
    files = sorted([f for f in v["video_files"] if f.get("height", 0) >= 1280 and f.get("file_type") == "video/mp4"],
                   key=lambda f: f["height"])
    f = files[0] if files else v["video_files"][0]
    key = _key("pexels", v["id"])
    p = ASSETS / f"{key}.mp4"
    if not p.exists():
        p = _save(_get(f["link"], timeout=180), ".mp4", key)
    return {"path": str(p), "type": "video", "license": "Pexels License",
            "credit": f"{v['user']['name']} / Pexels", "title": shot["q"], "source_url": v["url"]}


def _reframe(res: dict, shot: dict) -> dict:
    """Optional reframing for space photos that are nearly all black sky (they fail the black-frame check):
    `"rotate"` degrees clockwise (90/180/270), then `"crop"` [left, top, right, bottom] as fractions, then
    `"mat"`, a light print-style border as a fraction of the width."""
    rot, box, mat = int(shot.get("rotate", 0)) % 360, shot.get("crop"), float(shot.get("mat", 0))
    if res.get("type") != "image" or not (rot or box or mat):
        return res
    from PIL import Image

    src = Path(res["path"])
    out = src.with_name(f"{src.stem}.{_key('reframe', rot, box, mat)}.jpg")
    if not out.exists():
        im = Image.open(src).convert("RGB").rotate(-rot, expand=True)
        if box:
            im = im.crop(tuple(round(f * d) for f, d in zip(box, (im.width, im.height) * 2)))
        m = round(im.width * mat)
        canvas = Image.new("RGB", (im.width + 2 * m, im.height + 2 * m), (176, 180, 186))
        canvas.paste(im, (m, m))
        canvas.save(out, quality=93)
    return {**res, "path": str(out)}


def resolve(shot: dict, style: str) -> dict:
    src = shot.get("src", "proc")
    chain = [shot] + ([shot["fallback"]] if shot.get("fallback") else [])
    for spec in chain:
        s = spec.get("src", src)
        try:
            if s == "nasa":
                return _reframe(nasa(spec), spec)
            if s == "commons":
                return _reframe(commons(spec), spec)
            if s == "ai":
                return ai(spec, style)
            if s == "pexels":
                return pexels(spec)
            if s == "proc":
                return {"type": "proc", "kind": spec.get("kind", "field"), "license": "original procedural",
                        "credit": "Strange Curve", "params": spec}
        except Exception as e:
            print(f"[visuals] {s} failed: {e}")
    proc = shot.get("proc") or {"kind": "field"}
    return {"type": "proc", "kind": proc.get("kind", "field"), "license": "original procedural",
            "credit": "Strange Curve", "params": proc, "fallback_used": True}
