"""Publish one produced video to every configured platform, with gates, dedupe and logging.

  python -m pipeline.publish.run --id SC-0010 --video build/SC-0010/SC-0010.mp4 --report build/SC-0010/report.json

Gates (all must pass): QC report passed; script status approved/produced; owner approval
(either the GitHub issue label 'approved' -> APPROVED=1, or auto_publish=true after the
required number of owner-approved videos); not a test video; not already posted on that platform."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from ..config import SCRIPTS, load_json, pipeline_config, save_json
from ..qc import check_script
from . import meta, tiktok, youtube
from .common import Skip, already_published, log

PLATFORMS = {
    "youtube": lambda v, s: youtube.upload(v, s, privacy=os.environ.get("YT_PRIVACY", "public")),
    "facebook": meta.facebook_reel,
    "instagram": meta.instagram_reel,
    "tiktok": tiktok.post,
}


def gates(script: dict, report: dict, cfg: dict) -> list[str]:
    problems = []
    if not report["qc"]["passed"]:
        problems.append("QC failed")
    if script.get("notes", "").lower().find("do not publish") >= 0 or script.get("test"):
        problems.append("marked as test / do-not-publish")
    # "published" is allowed so a platform whose keys are added later can still get the video;
    # per-platform dedupe in already_published() prevents double posts.
    if script.get("status") not in ("approved", "produced", "published"):
        problems.append(f"script status is {script.get('status')}")
    ed = [r for r in check_script(script, cfg) if r["status"] == "fail" and r["check"] != "script.no_duplicate_topic"]
    if ed:
        problems.append("editorial checks failed: " + ", ".join(r["check"] for r in ed))
    # Approval is either this run's label event or a label recorded earlier (owner_approved), so a
    # video approved before upload keys existed can be re-run later via workflow_dispatch.
    approved_by_owner = os.environ.get("APPROVED") == "1" or bool(script.get("owner_approved"))
    n_approved = sum(1 for p in SCRIPTS.glob("SC-*.json") if load_json(p).get("owner_approved"))
    auto = cfg["publishing"]["auto_publish"] and n_approved >= cfg["publishing"]["require_owner_approval_count"]
    if not (approved_by_owner or auto):
        problems.append("no owner approval and auto-publish not enabled")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    cfg = pipeline_config()
    sp = SCRIPTS / f"{a.id}.json"
    script, report = load_json(sp), load_json(Path(a.report))
    bad = gates(script, report, cfg)
    if bad:
        print("[publish] BLOCKED:", "; ".join(bad))
        return 3
    video = Path(a.video)
    results = {}
    for plat in cfg["publishing"]["platforms"]:
        if already_published(a.id, plat):
            print(f"[publish] {plat}: already posted, skipping (duplicate prevention)")
            continue
        if a.dry_run:
            print(f"[publish] {plat}: dry run OK")
            continue
        try:
            r = PLATFORMS[plat](video, script)
            log(a.id, script["title"], script["pillar"], plat, r["status"], r.get("post_id", ""), r.get("url", ""), r.get("note", ""))
            results[plat] = r
            print(f"[publish] {plat}: {r['status']} {r.get('url', '')}")
        except Skip as e:
            log(a.id, script["title"], script["pillar"], plat, "skipped", error=str(e))
            print(f"[publish] {plat}: skipped ({e})")
        except Exception as e:  # keep going on other platforms
            log(a.id, script["title"], script["pillar"], plat, "error", error=str(e), retries=3)
            print(f"::error::[publish] {plat} failed: {str(e)[:300]}")
    if results:
        script["status"] = "published"
        script.setdefault("published", {}).update({k: v.get("post_id") for k, v in results.items()})
        save_json(sp, script)
    return 0


if __name__ == "__main__":
    sys.exit(main())
