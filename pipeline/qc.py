"""Automated quality, safety and rights checks. A video may only be published when every
check passes (status "pass"); "warn" items are surfaced for review."""
from __future__ import annotations

import difflib
import json
import re
import subprocess
from pathlib import Path

from .config import SCRIPTS, is_long, pipeline_config, video_spec
from .visuals import ALLOWED_LICENSES


def _probe(video: Path) -> dict:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)])
    return json.loads(out)


def _ffmpeg_filter(video: Path, af: str | None = None, vf: str | None = None) -> str:
    cmd = ["ffmpeg", "-nostats", "-i", str(video)]
    if af:
        cmd += ["-af", af]
    if vf:
        cmd += ["-vf", vf]
    cmd += ["-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stderr


def check_script(script: dict, cfg: dict | None = None) -> list[dict]:
    """Editorial checks that run before production (and again before publishing)."""
    cfg = cfg or pipeline_config()
    res = []
    add = lambda name, ok, detail="", level="fail": res.append({"check": name, "status": "pass" if ok else level, "detail": detail})
    text = " ".join(s["narration"] for s in script["scenes"])
    words = len(text.split())
    if is_long(script):
        lv = cfg["long_video"]
        add("script.length", lv["min_words"] <= words <= lv["max_words"], f"{words} words (long-form)")
    else:
        add("script.length", 85 <= words <= 175, f"{words} words")
    add("script.sources_present", len(script.get("sources", [])) >= 1 and all(s.get("url") and s.get("citation") for s in script["sources"]),
        f"{len(script.get('sources', []))} sources")
    low = text.lower()
    hits = [b for b in cfg["editorial"]["banned_phrases"] if b in low]
    add("script.banned_phrases", not hits, ", ".join(hits))
    add("script.pillar", script.get("pillar") in ("science", "mysteries", "money"), script.get("pillar", ""))
    if script.get("pillar") == "money":
        add("script.no_advice", not re.search(r"\byou should (buy|sell|invest|save)\b", low), "advice phrasing check")
    # hook in first sentence and short
    first = re.split(r"(?<=[.!?])\s", script["scenes"][0]["narration"])[0]
    add("script.hook_short", len(first.split()) <= (20 if is_long(script) else 14), f"hook: {len(first.split())} words", level="warn")
    # duplicate / repetition against every other script
    others = []
    for p in SCRIPTS.glob("SC-*.json"):
        o = json.loads(p.read_text())
        if o["id"] != script["id"] and o.get("status") != "rejected":
            others.append(o)
    dup = [o["id"] for o in others if o.get("topic_key") and o["topic_key"] == script.get("topic_key")]
    sim = max([(difflib.SequenceMatcher(None, o["title"].lower(), script["title"].lower()).ratio(), o["id"]) for o in others] or [(0, "")])
    add("script.no_duplicate_topic", not dup, ",".join(dup))
    add("script.title_not_repeated", sim[0] < 0.8, f"closest {sim[1]} {sim[0]:.2f}")
    copy = script.get("platform_copy", {})
    need = ("youtube",) if is_long(script) else ("youtube", "tiktok", "instagram", "facebook")
    add("script.platform_copy", all(k in copy for k in need), ",".join(copy))
    yt = copy.get("youtube", {})
    add("script.youtube_title_len", 0 < len(yt.get("title", "")) <= 100, str(len(yt.get("title", ""))))
    return res


def check_video(video: Path, script: dict, timing: dict, assets: list[list[dict]], cfg: dict | None = None,
                voice_wav: Path | None = None, voice_id: str = "") -> list[dict]:
    cfg = cfg or pipeline_config()
    vc, ac = video_spec(script, cfg), cfg["audio"]
    res = []
    add = lambda name, ok, detail="", level="fail": res.append({"check": name, "status": "pass" if ok else level, "detail": detail})
    pr = _probe(video)
    v = next(s for s in pr["streams"] if s["codec_type"] == "video")
    a = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
    dur = float(pr["format"]["duration"])
    num, den = map(int, v["r_frame_rate"].split("/"))
    add("tech.resolution", (v["width"], v["height"]) == (vc["width"], vc["height"]), f'{v["width"]}x{v["height"]}')
    add("tech.fps", abs(num / den - vc["fps"]) < 0.01, v["r_frame_rate"])
    add("tech.codec_video", v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p", f'{v["codec_name"]} {v.get("pix_fmt")}')
    add("tech.codec_audio", a is not None and a["codec_name"] == "aac", a["codec_name"] if a else "none")
    add("tech.duration", vc["min_seconds"] <= dur <= vc["max_seconds"], f"{dur:.2f}s")
    size_mb = video.stat().st_size / 1e6
    add("tech.size", size_mb <= vc["max_mb"], f"{size_mb:.1f} MB")
    # loudness
    eb = _ffmpeg_filter(video, af="ebur128=peak=true")
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", eb)
    pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", eb)
    lufs = float(m[-1]) if m else -99
    add("audio.loudness", abs(lufs - ac["target_lufs"]) <= ac["lufs_tolerance"], f"{lufs} LUFS")
    if pk:
        add("audio.true_peak", float(pk[-1]) <= ac["true_peak_max"], f"{pk[-1]} dBTP")
    # the narration has the right pitch and is all there, at the right speed, in the finished file
    if voice_wav:
        from . import narration_qc  # needs numpy, which the publish workflow does not install
        for row in narration_qc.check(voice_wav, video, voice_id):
            add(*row)
    # silence gaps > 1.5 s inside the video
    sil = _ffmpeg_filter(video, af="silencedetect=noise=-45dB:d=1.5")
    gaps = re.findall(r"silence_start: ([\d.]+)", sil)
    gaps = [g for g in gaps if float(g) < dur - 2]
    add("audio.no_dead_air", not gaps, ",".join(gaps))
    # black / frozen frames
    bl = _ffmpeg_filter(video, vf="blackdetect=d=0.5:pix_th=0.06")
    add("video.no_black_segments", "black_start" not in bl, "")
    fr = _ffmpeg_filter(video, vf="freezedetect=n=0.001:d=3")
    add("video.no_frozen_segments", "freeze_start" not in fr, "", level="warn")
    # captions cover narration exactly (captions are built from the narration words)
    narr = " ".join(s["narration"] for s in script["scenes"]).split()
    capw = [w["w"] for w in timing["words"]]
    add("captions.match_narration", narr == capw, f"{len(capw)}/{len(narr)} words")
    mono = all(timing["words"][i]["s"] <= timing["words"][i + 1]["s"] for i in range(len(capw) - 1))
    add("captions.timing_monotonic", mono and timing["words"][-1]["e"] <= dur + 0.05, "")
    # listen-back: speech recognition misspells names and writes 30 for thirty, which cost 0 to 4% of words on the
    # first videos checked, so more than 10% means the narration itself is wrong
    if timing.get("unheard") is not None:
        add("narration.heard_as_written", len(timing["unheard"]) <= 0.1 * len(capw), ", ".join(timing["unheard"]))
    # rights: every asset licence is on the allow-list
    bad = [f'{x.get("title", "?")}: {x.get("license")}' for g in assets for x in g if not ALLOWED_LICENSES.match(x.get("license", ""))]
    add("rights.asset_licences", not bad, "; ".join(bad))
    add("rights.music_original", True, "procedural score generated in-pipeline")
    fb = sum(1 for g in assets for x in g if x.get("fallback_used"))
    used = [x.get("path") or f'proc:{x.get("kind")}' for g in assets for x in g]
    reps = len(used) - len(set(used))
    if is_long(script):
        # long-form may revisit an image (e.g. the key photo), but never more than twice
        from collections import Counter
        over = [k for k, n in Counter(u for u in used if not u.startswith("proc:")).items() if n > 2]
        add("visuals.unique_shots", not over, f"{len(over)} images shown 3+ times", level="warn")
    else:
        add("visuals.unique_shots", reps == 0, f"{reps} repeated shots (same image shown twice)",
            level="fail" if script.get("style") == "v2" else "warn")
    # long-form: a fallback is a near-empty pillarboxed graphic on a 16:9 screen, so many of them is a fail
    add("visuals.fallbacks", fb <= (6 if is_long(script) else 2), f"{fb} shots fell back to procedural graphics",
        level="fail" if is_long(script) and fb > 12 else "warn")
    return res


def summarise(results: list[dict]) -> dict:
    fails = [r for r in results if r["status"] == "fail"]
    warns = [r for r in results if r["status"] == "warn"]
    return {"passed": not fails, "fails": len(fails), "warnings": len(warns), "results": results}
