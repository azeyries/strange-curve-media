"""Weekly performance review -> reports/weekly/YYYY-Www.md and config/strategy.json.
Deterministic statistics here; the weekly Claude task reads this report and adjusts topics."""
from __future__ import annotations

import datetime as dt
import json
from collections import defaultdict

from ..config import ROOT, SCRIPTS, load_json, save_json


def main():
    files = sorted((ROOT / "data" / "analytics").glob("*.json"))
    if not files:
        print("no analytics yet")
        return
    snap = load_json(files[-1])
    scripts = {p.stem: load_json(p) for p in SCRIPTS.glob("SC-*.json")}
    by_post = {(r["platform"], r["post_id"]): r for r in snap.get("post_index", [])}
    rows = []
    for plat, data in snap["platforms"].items():
        if not isinstance(data, dict):
            continue
        for pid, m in data.items():
            if not isinstance(m, dict) or (plat, pid) not in by_post:
                continue
            r = by_post[(plat, pid)]
            views = m.get("views") or m.get("view_count") or m.get("total_video_views") or 0
            rows.append({"platform": plat, "id": r["video_id"], "pillar": r["pillar"], "views": int(views or 0),
                         "avg_pct": m.get("avg_view_pct"), "likes": m.get("likes") or m.get("like_count") or 0,
                         "shares": m.get("shares") or m.get("share_count") or 0, "curve": m.get("retention_curve")})
    pillar = defaultdict(lambda: {"views": 0, "n": 0})
    for r in rows:
        pillar[r["pillar"]]["views"] += r["views"]
        pillar[r["pillar"]]["n"] += 1
    ranked = sorted(rows, key=lambda r: r["views"], reverse=True)
    wk = dt.date.today().isocalendar()
    lines = [f"# Weekly review {wk.year}-W{wk.week:02d}", "", f"Snapshot: {snap['date']}", "", "## Pillars (avg views per post)"]
    for p, v in sorted(pillar.items(), key=lambda kv: -kv[1]["views"] / max(1, kv[1]["n"])):
        lines.append(f"- {p}: {v['views'] / max(1, v['n']):.0f} avg over {v['n']} posts")
    lines += ["", "## Top posts"]
    for r in ranked[:5]:
        s = scripts.get(r["id"], {})
        lines.append(f"- {r['id']} [{r['platform']}] {r['views']} views, avg viewed {r['avg_pct']}% | hook: {s.get('hook', '')}")
    lines += ["", "## Drop-off (YouTube audience retention)"]
    for r in rows:
        if r["curve"]:
            drop = next((pt[0] for pt in r["curve"] if pt[1] < 0.5), None)
            lines.append(f"- {r['id']}: retention falls below 50% at {drop if drop is not None else '>100'} of the video")
    lines += ["", "## Platform comparison"]
    plat = defaultdict(int)
    for r in rows:
        plat[r["platform"]] += r["views"]
    lines += [f"- {k}: {v} views" for k, v in plat.items()]
    out = ROOT / "reports" / "weekly" / f"{wk.year}-W{wk.week:02d}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    # strategy weights: tilt rotation toward stronger pillars, never below 20% each
    tot = sum(v["views"] / max(1, v["n"]) for v in pillar.values()) or 1
    weights = {p: max(0.2, (pillar[p]["views"] / max(1, pillar[p]["n"])) / tot) if p in pillar else 0.33 for p in ("science", "mysteries", "money")}
    s = sum(weights.values())
    save_json(ROOT / "config" / "strategy.json", {"updated": snap["date"], "pillar_weights": {k: round(v / s, 3) for k, v in weights.items()},
                                                   "note": "Written by pipeline.analytics.weekly; read by the daily editor task."})
    print(out)


if __name__ == "__main__":
    main()
