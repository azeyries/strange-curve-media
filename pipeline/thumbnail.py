"""YouTube thumbnail (1280x720) for long-form videos: the video's strongest real photo plus 2-5
huge words. Long-form lives or dies on click-through, so every long video gets one.

Text: script["thumbnail_text"] (use *word* for the yellow accent), else scene 0's headline.
Photo: the first shot marked "thumb": true, else the first non-illustrative real photo."""
from __future__ import annotations

import re
import textwrap
from pathlib import Path

from .config import ROOT, load_json

TW, TH = 1280, 720


def _font(size: int, head: bool = True):
    from .publish.fb_photo import _font as f
    return f(size, head)


def pick_asset(script: dict, assets: list[list[dict]]) -> dict | None:
    flat = [(sh, a) for sc, group in zip(script["scenes"], assets) for sh, a in zip(sc.get("shots") or [], group)]
    real = [(sh, a) for sh, a in flat if a.get("type") == "image" and a.get("path") and not a.get("ai_generated")
            and not a.get("fallback_used")]
    for pred in (lambda sh: sh.get("thumb"), lambda sh: not sh.get("illustrative"), lambda sh: True):
        hit = next((a for sh, a in real if pred(sh)), None)
        if hit:
            return hit
    return None


def thumbnail(script: dict, assets: list[list[dict]], out: Path) -> Path:
    from PIL import Image, ImageDraw, ImageEnhance, ImageOps
    a = pick_asset(script, assets)
    if not a:
        raise LookupError("no real photo to build a thumbnail from")
    b = load_json(ROOT / "config" / "brand.json")
    yellow, paper = b["colors"]["yellow"], b["colors"]["paper"]
    img = ImageOps.fit(Image.open(a["path"]).convert("RGB"), (TW, TH), method=Image.LANCZOS, centering=(0.65, 0.45))
    img = ImageEnhance.Contrast(ImageEnhance.Color(img).enhance(1.2)).enhance(1.12)
    # dark wedge on the left for the words
    shade = Image.new("L", (TW, 1))
    for x in range(TW):
        shade.putpixel((x, 0), int(225 * max(0.0, 1 - x / (TW * 0.62)) ** 1.1))
    img.paste(Image.new("RGB", (TW, TH), (6, 6, 10)), (0, 0), shade.resize((TW, TH)))
    d = ImageDraw.Draw(img)
    text = (script.get("thumbnail_text") or (script["scenes"][0].get("headline") or script["title"])).upper()
    emph = {w.strip(".,!?").upper() for w in re.findall(r"\*([^*]+)\*", text) for w in w.split()}
    plain = text.replace("*", "")
    size = 180
    while size > 70:
        f = _font(size)
        lines = textwrap.wrap(plain, width=max(4, int(700 / (size * 0.48))))
        if len(lines) <= 3 and all(d.textlength(l, font=f) <= 720 for l in lines):
            break
        size -= 8
    f = _font(size)
    lines = textwrap.wrap(plain, width=max(4, int(700 / (size * 0.48))))[:3]
    lh = int(size * 1.02)
    y = (TH - lh * len(lines)) // 2
    for line in lines:
        x = 56
        for word in line.split():
            col = yellow if word.strip(".,!?") in emph else paper
            d.text((x, y), word, font=f, fill=col, stroke_width=6, stroke_fill=(0, 0, 0))
            x += d.textlength(word + " ", font=f)
        y += lh
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=88)  # YouTube limit 2 MB
    return out
