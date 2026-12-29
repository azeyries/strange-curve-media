"""Describe each script with a small, fixed set of features that we can later compare against
performance. Deterministic and cheap: no model calls."""
from __future__ import annotations

import json
import re

from ..config import LOGS

QUESTION_WORDS = ("why", "how", "what", "who", "where", "when", "does", "do", "is", "can", "would")


def hook_type(hook: str) -> str:
    h = hook.strip().lower()
    if h.endswith("?") or h.split(" ")[0] in QUESTION_WORDS:
        return "question"
    if re.search(r"\d", h):
        return "number"
    if re.search(r"\b(you|your)\b", h):
        return "you"
    return "statement"


def durations() -> dict:
    """Last produced duration per script id, from logs/production_log.jsonl."""
    out = {}
    p = LOGS / "production_log.jsonl"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("qc_passed") and r.get("duration"):
                out[r["id"]] = float(r["duration"])
    return out


def features(script: dict, duration: float | None = None) -> dict:
    scenes = script.get("scenes", [])
    words = sum(len(s.get("narration", "").split()) for s in scenes)
    hook = script.get("hook") or (scenes[0].get("narration", "") if scenes else "")
    title = script.get("platform_copy", {}).get("youtube", {}).get("title", script.get("title", ""))
    title = title.replace("#shorts", "").strip()
    return {
        "pillar": script.get("pillar"),
        "format": script.get("format", "short"),
        "style": script.get("style", "v1"),
        "voice": (script.get("voice") or {}).get("id"),
        "look": "3d" if script.get("renderer") == "3d" else "photo",
        "hook": hook,
        "hook_type": hook_type(hook),
        "hook_words": len(hook.split()),
        "words": words,
        "length_band": "short<=40s" if (duration or words / 2.6) <= 40 else "long>40s",
        "duration_s": duration,
        "scenes": len(scenes),
        "shots": sum(len(s.get("shots", [])) for s in scenes),
        "title": title,
        "title_has_number": bool(re.search(r"\d", title)),
        "title_is_question": title.endswith("?"),
        "timely": bool(script.get("timely")),
        "experiment": script.get("experiment"),
    }
