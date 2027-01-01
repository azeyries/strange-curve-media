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
from ..proofread import blockers
from ..qc import check_script
from ..timely import state as timely_state
from . import meta, tiktok, youtube
from .common import Skip, already_published, log

PLATFORMS = {
    "youtube": lambda v, s: youtube.upload(v, s, privacy=os.environ.get("YT_PRIVACY", "public")),
    "facebook": meta.facebook_reel,
    "instagram": meta.instagram_reel,
    "tiktok": tiktok.post,
}


ATTRIBUTION = ("cc by",)  # licences whose terms require a visible credit (TASL: title, author, source, licence)


def credits_block(report: dict, short: bool = False) -> str:
    """Credit line for every asset whose licence requires attribution, built from the render report so
    it can never drift from what is actually on screen."""
    seen, out = set(), []
    for a in report.get("assets", []):
        lic = (a.get("license") or "").lower()
        if not any(lic.startswith(x) for x in ATTRIBUTION) or a.get("title") in seen:
            continue
        seen.add(a.get("title"))
        title = (a.get("title") or "").replace("File:", "").rsplit(".", 1)[0]
        author = (a.get("credit") or "").split(" / ")[0]
        out.append(f'"{title}" by {author} ({a.get("license")})' + ("" if short else f' {a.get("source_url", "")}'.rstrip()))
    return ("Image credits: " + "; ".join(out)) if out else ""


def with_credits(script: dict, report: dict) -> dict:
    """Return a copy of the script whose platform copy ends with the required image credits."""
    s = json.loads(json.dumps(script))
    # Text disclosure of the AI narrator on every platform (TikTok and Meta accept a caption note;
    # YouTube also gets containsSyntheticMedia, TikTok is_aigc). Cheap insurance against reach limits.
    ai_note = "Narrated with an AI voice."
    long_c = "\n".join(x for x in (ai_note, credits_block(report)) if x)
    short_c = " ".join(x for x in (ai_note, credits_block(report, short=True)) if x)
    pc = s["platform_copy"]
    yt = pc["youtube"]
    ch = report.get("chapters") or []
    if len(ch) >= 3 and ch[0]["t"] == 0:  # YouTube needs 3+ chapters starting at 0:00
        long_c = "Chapters:\n" + "\n".join(f"{int(c['t'] // 60)}:{int(c['t'] % 60):02d} {c['title']}" for c in ch) + "\n\n" + long_c
    yt["description"] = yt["description"][: 4900 - len(long_c) - 2] + "\n\n" + long_c
    for plat, limit in (("facebook", 5000), ("instagram", 2200), ("tiktok", 2200)):
        if plat in pc and pc[plat].get("caption") is not None:
            cap = pc[plat]["caption"]
            pc[plat]["caption"] = cap[: limit - len(short_c) - 2] + "\n\n" + short_c
    return s


def posts_today(platform: str) -> int:
    import csv
    import datetime as dt
    from .common import LOG
    if not LOG.exists():
        return 0
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    with open(LOG, newline="", encoding="utf-8") as f:
        return sum(1 for r in csv.DictReader(f) if r["platform"] == platform and r["published_at"].startswith(today)
                   and (r["status"] in ("published", "private_draft", "inbox") or r["status"].startswith("uploaded_")))


def waiting(platform: str) -> int:
    """Rendered, non-test Shorts that are not on this platform yet."""
    n = 0
    for p in SCRIPTS.glob("SC-*.json"):
        s = load_json(p)
        if (s.get("status") in ("produced", "published") and s.get("format") != "long" and not s.get("test")
                and timely_state(s) not in ("early", "dropped") and "do not publish" not in s.get("notes", "").lower() and not already_published(s["id"], platform)):
            n += 1
    return n


def daily_cap(platform: str, pub: dict, today: str | None = None) -> int:
    """Normal cap, or the higher `catch_up` cap while more than a day's worth of videos is waiting.
    `last_day` ends the catch-up even if the backlog never clears."""
    import datetime as dt
    base = pub.get("max_posts_per_day_per_platform", 2)
    c = pub.get("catch_up", {}).get(platform)
    today = today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    if c and today <= c["last_day"] and waiting(platform) > base:
        return max(base, c["posts_per_day"])
    return base


def too_soon(platform: str, pub: dict, now: "dt.datetime | None" = None) -> bool:
    """Facebook test (1 to 15 Jan 2027): hold a Reel until `min_hours_between_reels` after the last one, so one goes
    out midday and one in the evening. Facebook only; `"on": false` in config restores the old behavior."""
    import csv
    import datetime as dt
    from .common import LOG
    t = pub.get("facebook_test", {})
    if platform != "facebook" or not t.get("on") or not LOG.exists():
        return False
    with open(LOG, newline="", encoding="utf-8") as f:
        last = max((r["published_at"] for r in csv.DictReader(f) if r["platform"] == platform and r["status"] == "published"),
                   default="")
    now = now or dt.datetime.now(dt.timezone.utc)
    return bool(last) and now - dt.datetime.fromisoformat(last) < dt.timedelta(hours=t["min_hours_between_reels"])


def gates(script: dict, report: dict, cfg: dict) -> list[str]:
    problems = []
    if not report["qc"]["passed"]:
        problems.append("QC failed")
    if script.get("notes", "").lower().find("do not publish") >= 0 or script.get("test"):
        problems.append("marked as test / do-not-publish")
    ts = timely_state(script)
    if ts in ("early", "dropped"):
        problems.append(f"timely window {script['timely']['from']} to {script['timely']['by']}: {ts}")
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
    live = ["youtube"] if script.get("format") == "long" else ["youtube", "facebook"] + [
        p for p, key in (("instagram", "IG_USER_ID"), ("tiktok", "TT_CLIENT_KEY")) if os.environ.get(key)]
    stop = [] if all(already_published(a.id, p) for p in live) else blockers(script, report)
    if stop:
        print(f"::error::[publish] {a.id} BLOCKED: " + "; ".join(stop))
        return 3
    video = Path(a.video)
    post_script = with_credits(script, report)
    results = {}
    failed: list[str] = []
    # long-form is YouTube only (ad revenue path); Shorts go everywhere
    platforms = ["youtube"] if script.get("format") == "long" else cfg["publishing"]["platforms"]
    for plat in platforms:
        if already_published(a.id, plat):
            print(f"[publish] {plat}: already posted, skipping (duplicate prevention)")
            continue
        cap = daily_cap(plat, cfg["publishing"])
        if posts_today(plat) >= cap and script.get("format") != "long":
            print(f"[publish] {plat}: daily cap of {cap} reached, leaving it for the next run (avoids spam-like bursts)")
            continue
        if too_soon(plat, cfg["publishing"]):
            print(f"[publish] {plat}: last Reel was under {cfg['publishing']['facebook_test']['min_hours_between_reels']} "
                  "hours ago, leaving it for the next run")
            continue
        if a.dry_run:
            print(f"[publish] {plat}: dry run OK")
            continue
        try:
            r = PLATFORMS[plat](video, post_script)
            log(a.id, script["title"], script["pillar"], plat, r["status"], r.get("post_id", ""), r.get("url", ""), r.get("note", ""))
            results[plat] = r
            print(f"[publish] {plat}: {r['status']} {r.get('url', '')}")
        except Skip as e:
            log(a.id, script["title"], script["pillar"], plat, "skipped", error=str(e))
            print(f"[publish] {plat}: skipped ({e})")
        except Exception as e:  # keep going on other platforms
            log(a.id, script["title"], script["pillar"], plat, "error", error=str(e), retries=3)
            print(f"::error::[publish] {plat} failed: {str(e)[:300]}")
            if plat in ("facebook", "instagram") and '"code":190' in str(e):
                print("::error::Meta token expired or invalid. Replace the META_PAGE_TOKEN secret (steps in scripts/check_meta_token.py).")
            failed.append(plat)
    if results:
        script["status"] = "published"
        script.setdefault("published", {}).update({k: v.get("post_id") for k, v in results.items()})
        save_json(sp, script)
    # A failed upload must turn the workflow red (successes above are already saved and deduped, so a re-run
    # only retries what failed). Before this, an expired token left the run green and posts silently missing.
    return 4 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
