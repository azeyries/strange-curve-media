"""Weekly performance review -> reports/weekly/YYYY-Www.md, data/insights/latest.json, config/strategy.json.

Deterministic statistics only; the weekly Claude analyst reads the output and turns it into
editor guidance (agent/PLAYBOOK.md). Built to resist small-sample noise:
- views are compared at the same age (day 2 and day 7 after posting), not lifetime totals;
- a post younger than 7 days does not move any decision;
- pillar weights are shrunk toward an even split (prior worth SHRINK_K posts), move at most
  MAX_STEP per week and never drop below FLOOR;
- a feature (hook type, length, ...) is only called a signal when both groups have >= MIN_N
  mature videos and a permutation test gives p < P_MAX;
- one video counts once, however many platforms it is on, and a platform with almost no reach
  (median day-7 views below MIN_REACH) is reported but does not steer anything.
"""
from __future__ import annotations

import datetime as dt
import math
import random
import statistics
from collections import defaultdict

from ..config import ROOT, SCRIPTS, load_json, save_json
from .features import durations, features

PILLARS = ("science", "mysteries", "money")
VIDEO_PLATFORMS = ("youtube", "facebook", "instagram", "tiktok")  # photo posts are reported separately
SHRINK_K = 5          # prior strength, in posts
MAX_STEP = 0.10       # max change of any pillar weight per week
FLOOR = 0.2           # every pillar keeps at least 20%
MIN_MATURE = 6        # mature posts needed before weights move at all
MIN_N = 5             # videos per group before a feature comparison counts
MIN_REACH = 50        # median day-7 views a platform needs before its scores mean anything
P_MAX = 0.10
AGE_SLACK = 2         # days a day-2 / day-7 reading may be late (missed snapshot) and still count
COMPARE = ("hook_type", "length_band", "title_has_number", "title_is_question", "style", "look", "voice", "timely", "experiment")


def _views(plat: str, m: dict) -> int:
    for k in ("views", "view_count", "fb_reels_total_plays", "blue_reels_play_count", "total_video_views"):
        if m.get(k) is not None:
            return int(m[k] or 0)
    return 0


def _retention(plat: str, m: dict, dur: float | None) -> float | None:
    """Average share of the video watched, in %."""
    if plat == "youtube" and m.get("avg_view_pct"):
        return float(m["avg_view_pct"])
    if plat == "facebook" and m.get("post_video_avg_time_watched") and dur:
        return round(100 * (m["post_video_avg_time_watched"] / 1000) / dur, 1)
    return None


def _drop50(plat: str, m: dict) -> str | None:
    """Where retention first falls below 50% (fraction of the video)."""
    if plat == "youtube" and m.get("retention_curve"):
        pt = next((p[0] for p in m["retention_curve"] if p[1] < 0.5), None)
        return f"{pt:.0%}" if pt is not None else ">100%"
    g = m.get("post_video_retention_graph") if plat == "facebook" else None
    if isinstance(g, dict) and g:
        n = max(int(k) for k in g)
        pt = next((int(k) for k in sorted(g, key=int) if g[k] < 0.5), None)
        return f"{pt / n:.0%}" if pt is not None else ">100%"
    return None


def collect_posts(snaps: list[dict], scripts: dict, durs: dict) -> list[dict]:
    index = {}
    for s in snaps:
        for r in s.get("post_index", []):
            index.setdefault((r["platform"], r["post_id"]), r)
    series = defaultdict(list)  # (plat, pid) -> [(date, metrics)]
    for s in snaps:
        d = dt.date.fromisoformat(s["date"])
        for plat, data in s.get("platforms", {}).items():
            if isinstance(data, dict) and plat in VIDEO_PLATFORMS:
                for pid, m in data.items():
                    # an API error is "no reading", not 0 views (e.g. FB read_insights missing)
                    if isinstance(m, dict) and "error" not in m and (plat, pid) in index:
                        series[(plat, pid)].append((d, m))
    posts = []
    for (plat, pid), pts in series.items():
        r = index[(plat, pid)]
        pub = dt.date.fromisoformat(r["published_at"][:10])
        pts.sort(key=lambda x: x[0])
        def at(age):
            # Only a reading close to that age counts: after an outage, a day-20 total is not a day-7 score.
            return next((_views(plat, m) for d, m in pts if age <= (d - pub).days <= age + AGE_SLACK), None)
        last_d, last = pts[-1]
        dur = durs.get(r["video_id"])
        posts.append({
            "platform": plat, "post_id": pid, "id": r["video_id"], "published": pub.isoformat(),
            "age_days": (last_d - pub).days, "views_d2": at(2), "views_d7": at(7), "views_now": _views(plat, last),
            "retention_pct": _retention(plat, last, dur), "drop50": _drop50(plat, last),
            "likes": last.get("likes") or last.get("like_count") or 0,
            "shares": last.get("shares") or last.get("share_count") or 0,
            "subs_gained": last.get("subs_gained"),
            "features": features(scripts.get(r["video_id"], {}), dur),
        })
    # long-form is judged separately (different audience surface); keep it out of the Shorts comparisons
    posts = [p for p in posts if p["features"]["format"] != "long"] + [
        dict(p, platform=p["platform"] + "_long") for p in posts if p["features"]["format"] == "long"]
    # score = log views at day 7, centred per platform so YouTube and Facebook can be pooled
    mature = [p for p in posts if p["views_d7"] is not None]
    by_plat = defaultdict(list)
    for p in mature:
        by_plat[p["platform"]].append(math.log1p(p["views_d7"]))
    centre = {k: sum(v) / len(v) for k, v in by_plat.items()}
    for p in posts:
        p["score"] = round(math.log1p(p["views_d7"]) - centre[p["platform"]], 3) if p["views_d7"] is not None else None
    return posts


def perm_test(a: list[float], b: list[float], n: int = 2000) -> float:
    obs = abs(sum(a) / len(a) - sum(b) / len(b))
    pool, k, rng, hits = a + b, len(a), random.Random(7), 0
    for _ in range(n):
        rng.shuffle(pool)
        if abs(sum(pool[:k]) / k - sum(pool[k:]) / (len(pool) - k)) >= obs - 1e-12:
            hits += 1
    return (hits + 1) / (n + 1)


def _median_d7(posts: list[dict]) -> dict[str, float]:
    by_plat = defaultdict(list)
    for p in posts:
        if p["views_d7"] is not None:
            by_plat[p["platform"]].append(p["views_d7"])
    return {k: statistics.median(v) for k, v in by_plat.items()}


def mature_videos(posts: list[dict]) -> list[dict]:
    """One row per mature Short: its score and retention averaged over the platforms with real reach."""
    reach = _median_d7(posts)
    by_id = defaultdict(list)
    for p in posts:
        if p["score"] is not None and not p["platform"].endswith("_long") and reach[p["platform"]] >= MIN_REACH:
            by_id[p["id"]].append(p)
    out = []
    for vid, g in by_id.items():
        rets = [p["retention_pct"] for p in g if p["retention_pct"] is not None]
        out.append({"id": vid, "features": g[0]["features"], "score": sum(p["score"] for p in g) / len(g),
                    "retention_pct": sum(rets) / len(rets) if rets else None})
    return out


def compare(posts: list[dict]) -> list[dict]:
    out = []
    mature = mature_videos(posts)
    for feat in COMPARE:
        groups = defaultdict(list)
        for p in mature:
            v = p["features"].get(feat)
            if v is not None:
                groups[str(v)].append(p)
        for val, g in groups.items():
            rest = [p for p in mature if str(p["features"].get(feat)) != val and p["features"].get(feat) is not None]
            row = {"feature": feat, "value": val, "n": len(g), "n_rest": len(rest),
                   "mean_score": round(sum(p["score"] for p in g) / len(g), 3)}
            rets = [p["retention_pct"] for p in g if p["retention_pct"] is not None]
            row["mean_retention_pct"] = round(sum(rets) / len(rets), 1) if rets else None
            if len(g) >= MIN_N and len(rest) >= MIN_N:
                d = row["mean_score"] - sum(p["score"] for p in rest) / len(rest)
                row["lift_vs_rest"] = f"{math.expm1(d):+.0%} views"
                row["p"] = round(perm_test([p["score"] for p in g], [p["score"] for p in rest]), 3)
                row["verdict"] = "signal" if row["p"] < P_MAX else "no clear difference"
            else:
                row["verdict"] = f"too few videos (need {MIN_N} each side)"
            out.append(row)
    return out


def pillar_weights(posts: list[dict], prev: dict) -> tuple[dict, str]:
    mature = mature_videos(posts)
    if len(mature) < MIN_MATURE:
        return prev, f"unchanged: {len(mature)} videos are 7+ days old, need {MIN_MATURE}"
    raw = {}
    for pl in PILLARS:
        s = [p["score"] for p in mature if p["features"]["pillar"] == pl]
        shrunk = sum(s) / (len(s) + SHRINK_K)  # shrink toward 0 (= average post)
        raw[pl] = math.exp(shrunk)
    tot = sum(raw.values())
    # every pillar keeps FLOOR; only the remainder is shared by performance. Then move only part of
    # the way: a convex mix of two valid splits keeps the sum at 1 and the floor intact.
    target = {k: FLOOR + (1 - len(PILLARS) * FLOOR) * v / tot for k, v in raw.items()}
    prev = {k: prev.get(k, 1 / 3) for k in PILLARS}
    gap = max(abs(target[k] - prev[k]) for k in PILLARS)
    a = min(1.0, MAX_STEP / gap) if gap else 0.0
    new = {k: prev[k] + a * (target[k] - prev[k]) for k in PILLARS}
    s = sum(new.values())
    return {k: round(v / s, 3) for k, v in new.items()}, f"shrunk toward even (k={SHRINK_K}), step <= {MAX_STEP}, floor {FLOOR}"


def main():
    files = sorted((ROOT / "data" / "analytics").glob("*.json"))
    if not files:
        print("no analytics yet")
        return
    snaps = [load_json(f) for f in files]
    scripts = {p.stem: load_json(p) for p in SCRIPTS.glob("SC-*.json")}
    posts = collect_posts(snaps, scripts, durations())
    comps = compare(posts)
    strat_path = ROOT / "config" / "strategy.json"
    strat = load_json(strat_path) if strat_path.exists() else {}
    weights, how = pillar_weights(posts, strat.get("pillar_weights", {k: 1 / 3 for k in PILLARS}))
    wk = dt.date.today().isocalendar()
    week = f"{wk.year}-W{wk.week:02d}"
    mature = [p for p in posts if p["score"] is not None]
    med = _median_d7(posts)
    for p in posts:  # against its own platform: YouTube and Facebook differ by an order of magnitude
        p["outlier"] = bool(p["views_d7"] and p["views_d7"] >= 5 * max(med[p["platform"]], 1))
    low = {k: v for k, v in med.items() if v < MIN_REACH and not k.endswith("_long")}
    save_json(ROOT / "data" / "insights" / "latest.json", {
        "week": week, "snapshot": snaps[-1]["date"], "posts": posts, "comparisons": comps,
        "pillar_weights": weights, "weights_rule": how,
        "rules": {"shrink_k": SHRINK_K, "max_step": MAX_STEP, "floor": FLOOR, "min_mature": MIN_MATURE, "min_n": MIN_N, "p_max": P_MAX}})

    L = [f"# Weekly review {week}", "", f"Snapshot {snaps[-1]['date']}. {len(posts)} posts tracked, {len(mature)} are 7+ days old.",
         "Views are compared at day 7 (day 2 shown for young posts). Lifetime totals are not used for decisions.", "",
         "## Posts (best day-7 score first)", "", "| Video | Platform | Pillar | Voice | Hook type | Day 2 | Day 7 | Now | Avg watched | <50% at | Note |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for p in sorted(posts, key=lambda p: (p["score"] is None, -(p["score"] or 0), -(p["views_now"]))):
        f = p["features"]
        note = "outlier (5x median), do not copy blindly" if p["outlier"] else ("too young" if p["score"] is None else "")
        ret = f"{p['retention_pct']}%" if p["retention_pct"] is not None else "-"
        L.append(f"| {p['id']} | {p['platform']} | {f['pillar']} | {f['voice'] or '-'} | {f['hook_type']} | {p['views_d2'] if p['views_d2'] is not None else '-'} | "
                 f"{p['views_d7'] if p['views_d7'] is not None else '-'} | {p['views_now']} | {ret} | {p['drop50'] or '-'} | {note} |")
    L += ["", "## Hooks (for the analyst to judge wording)", ""]
    seen = set()
    for p in sorted(posts, key=lambda p: -(p["views_now"])):
        if p["id"] not in seen:
            seen.add(p["id"])
            L.append(f"- {p['id']} ({p['views_now']} views now): \"{p['features']['hook']}\"")
    L += ["", "## What separates winners (feature comparisons)", "",
          f"A row is only a **signal** when both sides have {MIN_N}+ mature videos and p < {P_MAX}. Each video counts once.", "",
          "| Feature | Value | n | Mean score | Avg watched | Lift vs rest | p | Verdict |", "|---|---|---|---|---|---|---|---|"]
    for c in comps:
        L.append(f"| {c['feature']} | {c['value']} | {c['n']} | {c['mean_score']} | {c['mean_retention_pct'] if c['mean_retention_pct'] is not None else '-'} | "
                 f"{c.get('lift_vs_rest', '-')} | {c.get('p', '-')} | {c['verdict']} |")
    if low:
        L += ["", f"Left out of comparisons and weights (median day-7 views below {MIN_REACH}): "
              + ", ".join(f"{k} (median {v:g})" for k, v in low.items())]
    plat = defaultdict(lambda: [0, 0])
    for p in posts:
        plat[p["platform"]][0] += p["views_now"]
        plat[p["platform"]][1] += 1
    L += ["", "## Platforms", ""] + [f"- {k}: {v[0]} views over {v[1]} posts" for k, v in plat.items()]
    photos = snaps[-1].get("platforms", {}).get("facebook_photo", {})
    if isinstance(photos, dict) and photos and "skipped" not in photos:
        vid = {r["post_id"]: r["video_id"] for r in snaps[-1].get("post_index", [])}
        L += ["", "## Facebook photo posts (not used for weights)", ""] + [
            (f"- {vid.get(k, k)}: not readable ({m['error'][:80]})" if "error" in m else
             f"- {vid.get(k, k)}: {m.get('views', '?')} views by {m.get('viewers', '?')} people, {m.get('reactions', 0)} reactions, {m.get('comments', 0)} comments, {m.get('shares', 0)} shares")
            for k, m in photos.items() if isinstance(m, dict)]
    unread = sorted({(plat, pid) for plat, data in snaps[-1].get("platforms", {}).items() if isinstance(data, dict)
                     for pid, m in data.items() if isinstance(m, dict) and "error" in m})
    if unread:
        L += ["", f"Not readable in the latest snapshot (left out, not counted as 0): {len(unread)} posts on "
              + ", ".join(sorted({p for p, _ in unread}))]
    L += ["", "## Pillar weights", "", f"{weights} ({how})"]
    out = ROOT / "reports" / "weekly" / f"{week}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n")
    strat.update({"updated": snaps[-1]["date"], "pillar_weights": weights, "weights_rule": how,
                  "note": "Written by pipeline.analytics.weekly; read by the daily editor task."})
    save_json(strat_path, strat)
    print(out)


if __name__ == "__main__":
    main()
