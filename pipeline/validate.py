"""Validate every script file (schema + editorial checks). Used by CI and by the daily
Claude editor task before it commits a new script."""
from __future__ import annotations

import sys

from .config import ROOT, SCRIPTS, load_json
from .pronounce import problems as unsure_words
from .proofread import mistakes, signed
from .qc import check_script
from .timely import errors as timely_errors

REQUIRED = ["id", "status", "pillar", "topic_key", "title", "scenes", "sources", "platform_copy"]
STATUSES = {"draft", "approved", "produced", "published", "rejected", "qc_failed"}
SRC = {"nasa", "commons", "ai", "pexels", "proc"}


def validate(d: dict) -> list[str]:
    errs = [f"missing {k}" for k in REQUIRED if k not in d]
    if errs:
        return errs
    if d["status"] not in STATUSES:
        errs.append(f"bad status {d['status']}")
    if d.get("format") not in (None, "short", "long"):
        errs.append(f"bad format {d.get('format')}")
    errs += timely_errors(d)
    if d.get("renderer") == "3d":
        if not (ROOT / "renderer3d" / "scenes" / f"{d.get('scene3d')}.js").exists():
            errs.append(f"no 3D scene file for scene3d={d.get('scene3d')}")
        if not d.get("source_label"):
            errs.append("3D scripts need a source_label (shown on screen)")
    if d.get("style") in ("v2", "3d") or d.get("format") == "long":
        if d["scenes"] and d["scenes"][-1].get("endcard"):
            errs.append("v2 and long-form scripts end on narration, not an endcard")
    elif not d["scenes"] or not d["scenes"][-1].get("endcard"):
        errs.append("last scene must be the endcard")
    for i, sc in enumerate(d["scenes"]):
        if not sc.get("narration"):
            errs.append(f"scene {i} has no narration")
        for sh in sc.get("shots", []):
            if sh.get("src", "proc") not in SRC:
                errs.append(f"scene {i}: unknown shot src {sh.get('src')}")
            if sh.get("src") == "ai" and not sh.get("prompt"):
                errs.append(f"scene {i}: ai shot needs prompt")
    if not any("no narration" in e for e in errs):
        errs += unsure_words(d)
    if d["status"] == "approved" and not errs:
        errs += mistakes(d) or ([] if signed(d) else ["not proofread: python -m pipeline.proofread, read it, then --sign"])
    if d["status"] in ("approved", "produced", "published"):
        errs += [f"{r['check']}: {r['detail']}" for r in check_script(d) if r["status"] == "fail"]
    return errs


def main() -> int:
    bad = 0
    for p in sorted(SCRIPTS.glob("SC-*.json")):
        e = validate(load_json(p))
        if e:
            bad += 1
            print(f"{p.name}: " + "; ".join(e))
    print(f"validated scripts, {bad} with errors")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
