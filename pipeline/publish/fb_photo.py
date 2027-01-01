"""Facebook Page photo posts ("story cards") made from videos whose Reel is already live.

Why: Reels reach new people; feed photos with a readable story give followers something to read,
react to and share between Reels. Each card reuses a verified script that has already been published, so no new
claims are introduced.

  python -m pipeline.publish.fb_photo            # pick the next script, build the card, post it
  python -m pipeline.publish.fb_photo --dry-run  # build the card only (build/fb_photo/*.jpg)
  python -m pipeline.publish.fb_photo --id SC-0004 --dry-run

Card: 1080x1350 (4:5 feed), the video's best real photo (NASA / Commons, never AI), the hook
headline, brand mark. Caption: hook, the story in plain text, link to the Reel, sources, credits.
At most 1 photo post per day (config publishing.fb_photo_per_day)."""
from __future__ import annotations

import argparse
import re
import sys
import textwrap
from pathlib import Path

from ..config import BUILD, ROOT, SCRIPTS, load_json, pipeline_config
from ..timely import state as timely_state
from .common import Skip, already_published, log, need
from .run import posts_today

G = "https://graph.facebook.com/v23.0"
PLATFORM = "facebook_photo"
W, H = 1080, 1350
FONT_HEAD = ROOT / "assets" / "fonts" / "Anton-Regular.ttf"
FONT_BODY = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"]
ALLOWED_SRC = ("nasa", "commons")


def candidates(pub: dict | None = None) -> list[dict]:
    """Scripts whose Facebook Reel is live and that have no photo post yet, oldest first. Normally only owner-approved
    ones; during the Facebook test also auto-published ones, with the everyday questions in `photo_first` leading."""
    pub = pub if pub is not None else pipeline_config()["publishing"]
    test = pub.get("facebook_test", {})
    on = bool(test.get("on"))
    out = []
    for p in sorted(SCRIPTS.glob("SC-*.json")):
        s = load_json(p)
        allowed = s.get("owner_approved") or (on and pub.get("auto_publish"))
        if allowed and (s.get("published") or {}).get("facebook") and not s.get("test") \
                and timely_state(s) not in ("early", "dropped") and not already_published(s["id"], PLATFORM):
            out.append(s)
    first = test.get("photo_first", []) if on else []
    return sorted(out, key=lambda s: first.index(s["id"]) if s["id"] in first else len(first))  # stable: rest stay oldest first


def pick_shot(script: dict) -> dict | None:
    scenes = script.get("scenes", [])
    order = scenes[:1] + [s for s in scenes if s.get("reveal")] + scenes[1:]
    real = [sh for sc in order for sh in sc.get("shots", []) if sh.get("src") in ALLOWED_SRC]
    return next((sh for sh in real if not sh.get("illustrative")), real[0] if real else None)


def fetch(shot: dict) -> dict:
    from .. import visuals
    return visuals.nasa(shot) if shot["src"] == "nasa" else visuals.commons(shot)


def _font(size: int, head: bool):
    from PIL import ImageFont
    paths = ([str(FONT_HEAD)] if head else []) + FONT_BODY
    for f in paths:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def headline_text(script: dict) -> str:
    h = (script.get("scenes") or [{}])[0].get("headline") or script.get("hook") or script.get("title", "")
    return h.upper()


def card(script: dict, image_path: str, out: Path) -> Path:
    from PIL import Image, ImageDraw, ImageOps
    b = load_json(ROOT / "config" / "brand.json")
    yellow, paper = b["colors"]["yellow"], b["colors"]["paper"]
    img = ImageOps.fit(Image.open(image_path).convert("RGB"), (W, H), method=Image.LANCZOS, centering=(0.5, 0.4))
    # darken the lower half so the headline always reads, whatever the photo
    shade = Image.new("L", (1, H))
    for y in range(H):
        bottom = 235 * max(0.0, (y / H - 0.42) / 0.58) ** 1.2
        top = 150 * max(0.0, 1 - y / (H * 0.16))  # keeps the brand mark readable on bright photos
        shade.putpixel((0, y), int(max(bottom, top)))
    img.paste(Image.new("RGB", (W, H), (8, 8, 12)), (0, 0), shade.resize((W, H)))
    d = ImageDraw.Draw(img)
    d.text((60, 56), "STRANGE CURVE", font=_font(46, True), fill=yellow)
    text = headline_text(script)
    plain = text.replace("*", "")
    size = 132
    while size > 64:
        f = _font(size, True)
        lines = textwrap.wrap(plain, width=max(8, int(960 / (size * 0.5))))
        if len(lines) <= 3 and all(d.textlength(l, font=f) <= 960 for l in lines):
            break
        size -= 6
    f = _font(size, True)
    lines = textwrap.wrap(plain, width=max(8, int(960 / (size * 0.5))))[:3]
    emph = {w.strip(".,!?").upper() for w in re.findall(r"\*([^*]+)\*", text) for w in w.split()}
    y = H - 150 - len(lines) * int(size * 1.08)
    for line in lines:
        x = 60
        for word in line.split():
            d.text((x, y), word, font=f, fill=yellow if word.strip(".,!?") in emph else paper)
            x += d.textlength(word + " ", font=f)
        y += int(size * 1.08)
    d.text((60, H - 112), "The full story is in the caption", font=_font(34, False), fill=paper)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=90)
    return out


LOWER_MID_SENTENCE = {"Why", "How", "What", "Where", "These", "This", "They", "Fresh", "One", "Nearly"}


def close_loop(lines: list[str]) -> list[str]:
    """Shorts end mid-sentence so the replay runs into line 1. In text that reads as a cut-off post, so finish the
    last sentence with line 1."""
    if len(lines) < 2 or lines[-1][-1] in ".!?":
        return lines
    first = lines[0]
    if lines[-1][-1] != ":" and first.split()[0] in LOWER_MID_SENTENCE:
        first = first[0].lower() + first[1:]
    return lines[:-1] + [f"{lines[-1]} {first}"]


def caption(script: dict, asset: dict, cfg: dict) -> str:
    lines = [s["narration"].strip() for s in script.get("scenes", []) if s.get("narration", "").strip()]
    story = "\n".join(close_loop(lines))
    fb = script.get("platform_copy", {}).get("facebook", {}).get("caption", "")
    tags = " ".join(dict.fromkeys(re.findall(r"#\w+", fb)))
    reel = (script.get("published") or {}).get("facebook")
    parts = [story]
    if reel:
        parts.append(f"Watch it in under a minute: https://www.facebook.com/reel/{reel}")
    src = "; ".join(f"{s['citation']} {s.get('url', '')}".strip() for s in script.get("sources", [])[:3])
    if src:
        parts.append("Sources: " + src)
    if script.get("pillar") == "money":
        parts.append(cfg["editorial"]["money_disclaimer"])
    lic = (asset.get("license") or "").lower()
    if lic.startswith("cc by"):
        t = (asset.get("title") or "").replace("File:", "").rsplit(".", 1)[0]
        parts.append(f'Photo: "{t}" by {asset.get("credit", "").split(" / ")[0]} ({asset.get("license")}) {asset.get("source_url", "")}'.strip())
    else:
        parts.append(f"Photo: {asset.get('credit', '')}")
    if tags:
        parts.append(tags)
    return "\n\n".join(parts)[:5000]


def post(image: Path, text: str) -> dict:
    import requests
    page, tok = need("META_PAGE_ID", "META_PAGE_TOKEN")
    with open(image, "rb") as fh:
        r = requests.post(f"{G}/{page}/photos", data={"caption": text, "published": "true", "access_token": tok},
                          files={"source": (image.name, fh, "image/jpeg")}, timeout=300)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:500]}")
    d = r.json()
    pid = d.get("post_id") or d["id"]
    return {"status": "published", "post_id": pid, "url": f"https://www.facebook.com/{pid}"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--id")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    cfg = pipeline_config()
    cap = cfg["publishing"].get("fb_photo_per_day", 1)
    if not a.dry_run and posts_today(PLATFORM) >= cap:
        print(f"[fb_photo] daily cap of {cap} reached")
        return 0
    pool = [load_json(SCRIPTS / f"{a.id}.json")] if a.id else candidates()
    failed = 0
    for s in pool:
        shot = pick_shot(s)
        if not shot:
            print(f"[fb_photo] {s['id']}: no real photo in the script, skipping")
            continue
        try:
            asset = fetch(shot)
        except Exception as e:
            print(f"::warning::[fb_photo] {s['id']}: image fetch failed ({str(e)[:150]}), trying next")
            failed += 1
            continue
        img = card(s, asset["path"], BUILD / "fb_photo" / f"{s['id']}.jpg")
        text = caption(s, asset, cfg)
        (BUILD / "fb_photo" / f"{s['id']}.txt").write_text(text, encoding="utf-8")
        print(f"[fb_photo] {s['id']}: card {img}")
        if a.dry_run:
            print(text)
            return 0
        try:
            r = post(img, text)
            log(s["id"], s["title"], s["pillar"], PLATFORM, r["status"], r["post_id"], r["url"])
            print(f"[fb_photo] posted {r['url']}")
        except Skip as e:
            print(f"[fb_photo] skipped ({e})")
        except Exception as e:
            log(s["id"], s["title"], s["pillar"], PLATFORM, "error", error=str(e))
            print(f"::error::[fb_photo] {str(e)[:300]}")
            return 1
        return 0
    if failed:
        print(f"::error::[fb_photo] nothing posted: {failed} candidate(s) failed to fetch their photo")
        return 1
    print("[fb_photo] nothing to post (needs an owner-approved script whose Facebook Reel is live)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
