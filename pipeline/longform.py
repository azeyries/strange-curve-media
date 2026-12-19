"""Long-form 16:9 YouTube videos (8-12 minute deep dives), built from the same parts as the Shorts.

Script: content/longform/LF-XXXX.json (see agent/LONGFORM.md). Chapters hold scenes in the Shorts
scene format; the first scene of every chapter after the cold open gets a chapter card.

Pipeline: Kokoro narration for the whole video -> licensed visuals -> long-form mix (ambient bed,
new voicing per chapter) -> one HyperFrames project PER CHAPTER (keeps each headless-Chrome render
short and memory-safe) -> frame-exact concat -> master H.264/AAC 1920x1080 30 fps -> QC.
Also writes: thumbnail (1280x720 JPG), YouTube chapters + full description, SRT captions.

Usage:
  python -m pipeline.longform --id LF-0001
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path

from . import audio, compose, qc, render, tts, visuals
from .config import BUILD, CONTENT, LOGS, brand, load_json, pipeline_config, save_json

LONGFORM = CONTENT / "longform"
FPS = 30
STYLE = ("cinematic documentary photograph, dramatic lighting, rich colour grade, wide 16:9 composition, "
         "highly detailed, no text, no watermark, no logos")


def lf_config() -> dict:
    return pipeline_config().get("longform", {})


def flatten(script: dict) -> tuple[list[dict], list[int]]:
    """Chapters -> flat scene list. Returns (scenes, chapter index of each scene)."""
    scenes, chap = [], []
    n_card = 0
    for ci, ch in enumerate(script["chapters"]):
        for k, sc in enumerate(ch["scenes"]):
            sc = dict(sc)
            if k == 0 and ch.get("card", ci > 0):
                n_card += 1
                sc["chapter"] = {"label": f"CHAPTER {n_card}", "title": ch["title"], "hold": ch.get("card_hold", 3.2)}
            if k == len(ch["scenes"]) - 1 and ci < len(script["chapters"]) - 1:
                sc.setdefault("gap_after", 0.9)  # breath before the next chapter card
            scenes.append(sc)
            chap.append(ci)
    return scenes, chap


def check_long(script: dict, scenes: list[dict]) -> list[dict]:
    cfg = pipeline_config()
    lc = lf_config()
    res = []
    add = lambda name, ok, detail="", level="fail": res.append({"check": name, "status": "pass" if ok else level, "detail": detail})
    text = " ".join(s["narration"] for s in scenes)
    words = len(text.split())
    add("script.length", lc.get("min_words", 1100) <= words <= lc.get("max_words", 2000), f"{words} words")
    add("script.sources_present", len(script.get("sources", [])) >= 3 and all(s.get("url") and s.get("citation") for s in script["sources"]),
        f"{len(script.get('sources', []))} sources")
    low = text.lower()
    hits = [b for b in cfg["editorial"]["banned_phrases"] if b in low]
    add("script.banned_phrases", not hits, ", ".join(hits))
    add("script.pillar", script.get("pillar") in ("science", "mysteries", "money"), script.get("pillar", ""))
    if script.get("pillar") == "money":
        add("script.no_advice", not re.search(r"\byou should (buy|sell|invest|save)\b", low), "advice phrasing check")
    add("script.chapters", len(script["chapters"]) >= 4, f"{len(script['chapters'])} chapters")
    yt = script.get("platform_copy", {}).get("youtube", {})
    add("script.youtube_title_len", 0 < len(yt.get("title", "")) <= 100, str(len(yt.get("title", ""))))
    add("script.no_shorts_tag", "#shorts" not in yt.get("title", "").lower(), "long-form must not carry #shorts")
    add("script.thumbnail", bool(script.get("thumbnail", {}).get("text")), "", level="warn")
    return res


def fmt_ts(t: float) -> str:
    t = int(t)
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def srt(words: list[dict], path: Path) -> None:
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    lines, cur, n = [], [], 0
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if re.search(r"[.!?]$", w["w"]) or len(cur) >= 8 or (nxt and nxt["s"] - w["e"] > 0.4) or not nxt:
            n += 1
            lines += [str(n), f"{ts(cur[0]['s'])} --> {ts(cur[-1]['e'] + 0.15)}", " ".join(x["w"] for x in cur), ""]
            cur = []
    path.write_text("\n".join(lines), encoding="utf-8")


def _frames(p: Path) -> int:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0",
                                   "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(p)]).decode().strip()
    return int(out.split(",")[0])


def _exact(silent: Path, n: int, out: Path) -> Path:
    """Force a chunk to exactly n frames (pad by cloning the last frame, or trim)."""
    have = _frames(silent)
    vf = f"tpad=stop_mode=clone:stop={max(0, n - have)},setsar=1,fps={FPS}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(silent), "-vf", vf, "-frames:v", str(n),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", str(out)], check=True)
    return out


def _slice(flat: dict, timing: dict, shots: list[dict], assets: list[list[dict]], s_idx: list[int], t0: float, t1: float):
    first = s_idx[0]
    sub_script = dict(flat, scenes=[flat["scenes"][i] for i in s_idx])
    scenes_t = []
    for i in s_idx:
        st = timing["scenes"][i]
        scenes_t.append({"start": round(st["start"] - t0, 3), "end": round(st["end"] - t0, 3)})
    words = [dict(w, s=round(w["s"] - t0, 3), e=round(w["e"] - t0, 3), scene=w["scene"] - first)
             for w in timing["words"] if w["scene"] in s_idx]
    sub_timing = {"duration": round(t1 - t0, 4), "scenes": scenes_t, "words": words}
    sub_shots = [dict(s, start=round(s["start"] - t0, 3), end=round(s["end"] - t0, 3), scene=s["scene"] - first)
                 for s in shots if s["scene"] in s_idx]
    sub_assets = [assets[i] for i in s_idx]
    return sub_script, sub_timing, sub_shots, sub_assets


def thumbnail(script: dict, work: Path, b: dict) -> Path | None:
    th = script.get("thumbnail") or {}
    if not th.get("text"):
        return None
    shot = th.get("shot") or script["chapters"][0]["scenes"][0]["shots"][0]
    a = visuals.resolve(shot, STYLE)
    flat = {"id": script["id"] + "-thumb", "pillar": script["pillar"], "emphasis": [],
            "scenes": [{"narration": "", "headline": th["text"], "headline_hold": 99}]}
    timing = {"duration": 2.0, "scenes": [{"start": 0, "end": 2.0}], "words": []}
    sh = {"scene": 0, "start": 0, "end": 2.0, "move": "still", "transition": "none", "fit": False, "shake": False,
          "focusX": shot.get("focusX"), "focusY": shot.get("focusY"), "label": ""}
    if a["type"] == "image":
        sh.update(type="image", src="assets/" + Path(a["path"]).name)
    else:
        sh.update(type="proc", kind=a["kind"])
    proj = compose.write_project(flat, timing, [sh], [[a]], work / "mix.wav", work / "thumb_project", b,
                                 landscape=True, body_class="thumb")
    silent = render.render_silent(proj)
    out = work / f"{script['id']}_thumbnail.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.2", "-i", str(silent), "-frames:v", "1",
                    "-vf", "scale=1280:720:flags=lanczos", "-q:v", "2", str(out)], check=True)
    return out


def produce(script_path: Path, out_root: Path = BUILD, only_chapters: int | None = None) -> dict:
    t0 = time.time()
    script = load_json(script_path)
    b = brand()
    sid = script["id"]
    work = out_root / sid
    work.mkdir(parents=True, exist_ok=True)
    if only_chapters:
        script = dict(script, chapters=script["chapters"][:only_chapters])
    scenes, chap = flatten(script)
    flat = {k: v for k, v in script.items() if k != "chapters"} | {"scenes": scenes}
    pre = check_long(script, scenes)
    if only_chapters:
        pre = [r for r in pre if r["check"] not in ("script.length", "script.chapters")]
    if any(r["status"] == "fail" for r in pre):
        raise SystemExit(f"[longform] {sid} failed editorial checks: {[r for r in pre if r['status'] == 'fail']}")
    voice = script.get("voice", b["voice"])
    print(f"[longform] {sid}: narration ({voice['id']} @ {voice['speed']}), {len(scenes)} scenes")
    timing = tts.narrate(scenes, voice["id"], voice["speed"], work / "voice.wav",
                         sentence_gap=0.3, scene_gap=0.42, lead_in=0.25, end_gap=2.0)
    # frame-align chapter boundaries so per-chapter renders concatenate exactly
    starts = [i for i in range(len(scenes)) if i == 0 or chap[i] != chap[i - 1]]
    for i in starts[1:]:
        timing["scenes"][i]["start"] = round(round(timing["scenes"][i]["start"] * FPS) / FPS, 4)
    timing["duration"] = round(math.ceil(timing["duration"] * FPS) / FPS, 4)
    save_json(work / "timing.json", timing)
    print(f"[longform] narration {timing['duration']}s ({time.time() - t0:.0f}s elapsed); resolving visuals")
    visuals.USED.clear()
    assets = [[visuals.resolve(s, STYLE) for s in (sc.get("shots") or [{"src": "proc"}])] for sc in scenes]
    save_json(work / "assets.json", assets)
    shots = compose.build_shots(flat, timing, assets)
    chapter_at = [timing["scenes"][i]["start"] for i in starts[1:]]
    seed = int(re.sub(r"\D", "", sid) or 1)
    audio.mix_long(work / "voice.wav", work / "mix.wav", timing["duration"], script["pillar"], chapter_at, seed=seed)
    print(f"[longform] mix done ({time.time() - t0:.0f}s); rendering {len(starts)} chapters")
    bounds = [0.0] + chapter_at + [timing["duration"]]
    parts = []
    for k, i0 in enumerate(starts):
        s_idx = [i for i in range(len(scenes)) if chap[i] == chap[i0]]
        a, z = bounds[k], bounds[k + 1]
        sub = _slice(flat, timing, shots, assets, s_idx, a, z)
        proj = compose.write_project(*sub, work / "mix.wav", work / f"part{k:02d}", b, landscape=True)
        tc = time.time()
        silent = render.render_silent(proj, timeout=3600)
        n = round((z - a) * FPS)
        parts.append(_exact(silent, n, work / f"part{k:02d}.mp4"))
        print(f"[longform] chapter {k}: {z - a:.1f}s rendered in {time.time() - tc:.0f}s")
    lst = work / "parts.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    final = work / f"{sid}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(work / "mix.wav"),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
                    "-shortest", str(final)], check=True)
    # QC with long-form limits
    cfg = pipeline_config()
    lc = lf_config()
    cfg["video"] = {"width": 1920, "height": 1080, "fps": FPS, "min_seconds": lc.get("min_seconds", 420),
                    "max_seconds": lc.get("max_seconds", 960), "max_mb": lc.get("max_mb", 2000)}
    results = pre + qc.check_video(final, flat, timing, assets, cfg)
    # Space footage is legitimately near-black for seconds at a time (crescents, star fields), which
    # trips the Shorts black-frame check. Long-form only fails on truly black frames (render faults).
    for r in results:
        if r["check"] == "video.no_black_segments" and r["status"] == "fail":
            bl = qc._ffmpeg_filter(final, vf="blackdetect=d=0.5:pix_th=0.02:pic_th=0.999")
            r.update(status="fail" if "black_start" in bl else "warn",
                     detail="near-black (dark imagery) only" if "black_start" not in bl else "true black frames")
    summary = qc.summarise(results)
    # extras: thumbnail, chapters, description, captions, contact sheet
    thumb = None
    try:
        thumb = thumbnail(script, work, b)
    except Exception as e:  # a missing thumbnail must not lose a 10-minute render
        print(f"[longform] thumbnail failed: {e}")
    chapters = [("0:00", script["chapters"][0].get("yt_title", "Intro"))] + [
        (fmt_ts(chapter_at[k]), script["chapters"][ci].get("yt_title", script["chapters"][ci]["title"].title()))
        for k, ci in enumerate(sorted(set(chap))[1:])]
    credits = sorted({x["credit"] for g in assets for x in g if x.get("credit") and x["type"] != "proc"})
    yt = script["platform_copy"]["youtube"]
    desc = (yt["description"].rstrip() + "\n\nChapters:\n" + "\n".join(f"{t} {n}" for t, n in chapters)
            + "\n\nImages: " + "; ".join(credits) + ".\nNarrated with an AI voice. Music: original, generated for this video.")
    (work / "youtube_description.txt").write_text(desc, encoding="utf-8")
    srt(timing["words"], work / f"{sid}.srt")
    dur = timing["duration"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(final), "-vf",
                    f"fps={24 / dur:.5f},scale=320:180,tile=6x4", "-frames:v", "1", "-q:v", "3", str(work / f"{sid}_contact.jpg")], check=True)
    report = {
        "id": sid, "format": "longform", "title": script["title"], "pillar": script["pillar"],
        "produced_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "duration": dur, "seconds_to_produce": round(time.time() - t0, 1),
        "chapters": chapters, "thumbnail": str(thumb.name) if thumb else None,
        "qc": summary, "asset_credits": credits,
        "assets": [{k: x.get(k) for k in ("type", "license", "credit", "source_url", "title")} for g in assets for x in g],
    }
    save_json(work / "report.json", report)
    LOGS.mkdir(exist_ok=True)
    with open(LOGS / "production_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({k: report[k] for k in ("id", "title", "pillar", "produced_at", "duration", "seconds_to_produce")}
                           | {"format": "longform", "qc_passed": summary["passed"], "fails": summary["fails"], "warnings": summary["warnings"]}) + "\n")
    print(json.dumps({"id": sid, "duration": dur, "qc_passed": summary["passed"],
                      "fails": [r for r in results if r["status"] == "fail"],
                      "warnings": [r for r in results if r["status"] == "warn"]}, indent=1, ensure_ascii=False))
    return report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--chapters", type=int, help="render only the first N chapters (quick preview)")
    ap.add_argument("--mark", action="store_true", help="set script status to produced on QC pass")
    a = ap.parse_args(argv)
    path = LONGFORM / f"{a.id}.json"
    rep = produce(path, only_chapters=a.chapters)
    if a.mark and not a.chapters:
        s = load_json(path)
        s["status"] = "produced" if rep["qc"]["passed"] else "qc_failed"
        s["produced_at"] = rep["produced_at"]
        save_json(path, s)
    return 0 if rep["qc"]["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
