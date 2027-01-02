"""Produce one video end to end: script -> narration -> visuals -> mix -> render -> QC.

Usage:
  python -m pipeline.produce --id SC-0008
  python -m pipeline.produce --next          # next approved script in rotation order
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
from pathlib import Path

from . import audio, compose, pronounce, proofread, qc, render, render3d, timely, tts, visuals
from .config import BUILD, LOGS, SCRIPTS, brand, is_long, load_json, pipeline_config, save_json, video_spec
from .voices import pick_voice

STYLE = ("cinematic documentary photograph, dramatic lighting, shallow depth of field, rich colour grade, "
         "vertical composition, highly detailed, no text, no watermark, no logos")
STYLE_LONG = STYLE.replace("vertical composition", "wide 16:9 composition")


MAX_TRIES = 2  # a render that fails its checks is tried once more by itself, then waits for the daily editor


def can_render(script: dict) -> bool:
    """In the queue: approved, or failed its checks fewer than MAX_TRIES times."""
    return script.get("status") == "approved" or (script.get("status") == "qc_failed" and script.get("qc_fails", 1) < MAX_TRIES)


def mark(script: dict, passed: bool) -> None:
    script["status"] = "produced" if passed else "qc_failed"
    fails = script.pop("qc_fails", 0)
    if not passed:
        script["qc_fails"] = fails + 1


def pick_next(long: bool = False) -> Path | None:
    cfg = pipeline_config()
    rot = cfg["editorial"]["rotation"]
    done = [load_json(p) for p in SCRIPTS.glob("SC-*.json")]
    produced = sorted([d for d in done if d.get("status") in ("produced", "published")], key=lambda d: d.get("produced_at", ""))
    last = produced[-1]["pillar"] if produced else rot[-1]
    order = rot[rot.index(last) + 1:] + rot[: rot.index(last) + 1]
    ready = [d for d in done if can_render(d) and not d.get("test") and is_long(d) == long
             and timely.state(d) != "dropped"]
    for d in list(ready):  # one unchecked word must not stall the whole queue: render the next script instead
        unsure = pronounce.problems(d)
        if unsure:
            ready.remove(d)
            print(f"::warning::[produce] {d['id']} skipped, words to settle: {unsure}")
    if long:  # long-form: oldest approved first, no pillar rotation
        return SCRIPTS / f"{sorted(ready, key=lambda d: d['id'])[0]['id']}.json" if ready else None
    soon = sorted([d for d in ready if timely.render_first(d)], key=lambda d: (d["timely"]["by"], d["id"]))
    if soon:  # dated videos cannot wait for their pillar's turn
        return SCRIPTS / f"{soon[0]['id']}.json"
    for pillar in order:
        cands = sorted([d for d in ready if d["pillar"] == pillar], key=lambda d: d["id"])
        if cands:
            return SCRIPTS / f"{cands[0]['id']}.json"
    return None


def produce(script_path: Path, out_root: Path = BUILD) -> dict:
    t0 = time.time()
    script = load_json(script_path)
    b = brand()
    sid = script["id"]
    work = out_root / sid
    work.mkdir(parents=True, exist_ok=True)
    pre = qc.check_script(script)
    if any(r["status"] == "fail" for r in pre):
        raise SystemExit(f"[produce] {sid} failed editorial checks: {[r for r in pre if r['status'] == 'fail']}")
    unsure = pronounce.problems(script)
    if unsure:
        raise SystemExit(f"[produce] {sid}: settle these words first (pipeline/pronounce.py): {unsure}")
    voice = pick_voice(script, [load_json(p) for p in SCRIPTS.glob("SC-*.json")], b)
    print(f"[produce] {sid}: narration ({voice['id']} @ {voice['speed']})")
    long = is_long(script)
    spec = video_spec(script)
    is3d = script.get("renderer") == "3d"  # one 3D scene instead of photos (renderer3d/)
    v2 = script.get("style") in ("v2", "3d") or long
    # v2: tighter pauses and a short tail so the last line runs straight back into the hook (loop)
    gaps = (dict(sentence_gap=0.3, scene_gap=0.5, lead_in=0.3, end_gap=1.5) if long
            else dict(sentence_gap=0.2, scene_gap=0.24, lead_in=0.05, end_gap=0.35) if v2 else {})
    timing = tts.narrate(script["scenes"], voice["id"], voice["speed"], work / "voice.wav", say=script.get("say"), **gaps)
    save_json(work / "timing.json", timing)
    print(f"[produce] narration {timing['duration']}s; resolving visuals")
    assets = [[] for _ in script["scenes"]] if is3d else [[visuals.resolve(s, STYLE_LONG if long else STYLE) for s in (sc.get("shots") or [{"src": "proc"}])] for sc in script["scenes"]]
    save_json(work / "assets.json", assets)
    shots = [] if is3d else compose.build_shots(script, timing, assets)
    cuts = [s["start"] for s in shots[1:]]
    stats = []
    for i, sc in enumerate(script["scenes"]):
        if sc.get("stat"):
            tgt = str(sc["stat"].get("at_word", "")).lower()
            hit = [w["s"] for w in timing["words"] if w["scene"] == i and w["w"].lower().strip(".,!?;:") == tgt]
            stats.append(hit[0] if hit else timing["scenes"][i]["start"] + 0.15)
    seed = int(re.sub(r"\D", "", sid) or 1)
    if v2:
        reveal_at = None
        for i, sc in enumerate(script["scenes"]):
            if sc.get("reveal"):
                hit = [w["s"] for w in timing["words"] if w["scene"] == i]
                reveal_at = hit[0] if hit else timing["scenes"][i]["start"]
        audio.mix_v2(work / "voice.wav", work / "mix.wav", timing["duration"], script["pillar"], reveal_at, seed=seed)
    else:
        audio.mix(work / "voice.wav", work / "mix.wav", timing["duration"], script["pillar"], cuts, stats, seed=seed)
    audio.fit_encoded_peak(work / "mix.wav", pipeline_config()["audio"]["true_peak_max"])
    final = work / f"{sid}.mp4"
    if is3d:
        render3d.render(script, b, work, work / "mix.wav", final)
    else:
        proj = compose.write_project(script, timing, shots, assets, work / "mix.wav", work / "project", b)
        render.render(proj, work / "mix.wav", final, timeout=6000 if long else 1800, size=(spec["width"], spec["height"]))
    results = pre + qc.check_video(final, script, timing, assets, voice_wav=work / "voice.wav", voice_id=voice["id"])
    summary = qc.summarise(results)
    render.contact_sheet(final, work / f"{sid}_contact.jpg", n=24 if long else 12, landscape=long)
    if long:
        from .thumbnail import thumbnail
        try:
            thumbnail(script, assets, work / f"{sid}_thumb.jpg")
        except Exception as e:  # a missing thumbnail must not lose a finished render
            print(f"::warning::[produce] thumbnail failed: {e}")
    credits = sorted({a["credit"] for g in assets for a in g if a.get("credit") and a["type"] != "proc"})
    report = {
        "id": sid, "title": script["title"], "pillar": script["pillar"], "voice": voice,
        "produced_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "duration": timing["duration"], "seconds_to_produce": round(time.time() - t0, 1),
        "text": proofread.video_print(script), "qc": summary, "asset_credits": credits,
        "chapters": [{"t": round(0.0 if i == 0 else timing["scenes"][i]["start"], 1), "title": sc["chapter"]}
                     for i, sc in enumerate(script["scenes"]) if sc.get("chapter")],
        "assets": [{k: a.get(k) for k in ("type", "license", "credit", "source_url", "title")} for g in assets for a in g],
    }
    save_json(work / "report.json", report)
    LOGS.mkdir(exist_ok=True)
    with open(LOGS / "production_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({k: report[k] for k in ("id", "title", "pillar", "produced_at", "duration", "seconds_to_produce")}
                           | {"voice": voice["id"], "qc_passed": summary["passed"], "fails": summary["fails"], "warnings": summary["warnings"]}) + "\n")
    print(json.dumps({"id": sid, "qc_passed": summary["passed"], "fails": [r for r in results if r["status"] == "fail"],
                      "warnings": [r for r in results if r["status"] == "warn"]}, indent=1, ensure_ascii=False))
    return report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--id")
    ap.add_argument("--next", action="store_true")
    ap.add_argument("--mark", action="store_true", help="set script status to produced on QC pass")
    ap.add_argument("--long", action="store_true", help="with --next: pick the next long-form script")
    a = ap.parse_args(argv)
    path = SCRIPTS / f"{a.id}.json" if a.id else pick_next(long=a.long)
    if not path or not path.exists():
        print("[produce] nothing to produce: queue empty")
        return 0
    rep = produce(path)
    if a.mark:
        s = load_json(path)
        mark(s, rep["qc"]["passed"])
        s["produced_at"] = rep["produced_at"]
        s["voice"] = rep["voice"]  # what was actually used; the stats and the rotation read this
        save_json(path, s)
    return 0 if rep["qc"]["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
