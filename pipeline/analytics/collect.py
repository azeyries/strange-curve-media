"""Daily metrics snapshot from each platform's official API -> data/analytics/YYYY-MM-DD.json.
Platforms without credentials are skipped. No scraping, no engagement manipulation."""
from __future__ import annotations

import csv
import datetime as dt
import json
import os

from ..config import LOGS, ROOT, save_json
from ..publish.common import Skip, http, need

G = "https://graph.facebook.com/v23.0"


def posts() -> list[dict]:
    p = LOGS / "publish_log.csv"
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["status"] in ("published", "private_draft") and r["post_id"]]


def youtube(rows):
    from ..publish.youtube import access_token
    tok = access_token()
    h = {"Authorization": f"Bearer {tok}"}
    ids = [r["post_id"] for r in rows]
    out = {}
    for i in range(0, len(ids), 50):
        _, _, d = http("GET", "https://www.googleapis.com/youtube/v3/videos?part=statistics&id=" + ",".join(ids[i:i + 50]), headers=h)
        for it in d.get("items", []):
            s = it["statistics"]
            out[it["id"]] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)), "comments": int(s.get("commentCount", 0))}
    # retention (needs yt-analytics.readonly scope; skipped if not granted)
    end = dt.date.today().isoformat()
    for vid in ids:
        try:
            _, _, a = http("GET", "https://youtubeanalytics.googleapis.com/v2/reports?ids=channel==MINE&startDate=2026-01-01"
                           f"&endDate={end}&metrics=averageViewDuration,averageViewPercentage,subscribersGained,shares&filters=video=={vid}", headers=h)
            if a.get("rows"):
                avd, avp, subs, shares = a["rows"][0]
                out.setdefault(vid, {}).update(avg_view_s=avd, avg_view_pct=avp, subs_gained=subs, shares=shares)
            _, _, c = http("GET", "https://youtubeanalytics.googleapis.com/v2/reports?ids=channel==MINE&startDate=2026-01-01"
                           f"&endDate={end}&metrics=audienceWatchRatio&dimensions=elapsedVideoTimeRatio&filters=video=={vid}", headers=h)
            out.setdefault(vid, {})["retention_curve"] = c.get("rows", [])
        except Exception as e:
            out.setdefault(vid, {})["analytics_error"] = str(e)[:200]
    return out


def instagram(rows):
    (tok,) = need("META_PAGE_TOKEN")
    out = {}
    for r in rows:
        try:
            _, _, d = http("GET", f"{G}/{r['post_id']}/insights?metric=views,reach,likes,comments,shares,saved,ig_reels_avg_watch_time,ig_reels_video_view_total_time&access_token={tok}")
            out[r["post_id"]] = {m["name"]: m["values"][0]["value"] for m in d.get("data", [])}
        except Exception as e:
            out[r["post_id"]] = {"error": str(e)[:200]}
    return out


FB_REEL_METRICS = ("fb_reels_total_plays,blue_reels_play_count,fb_reels_replay_count,post_impressions_unique,"
                   "post_video_avg_time_watched,post_video_view_time,post_video_retention_graph,"
                   "post_video_likes_by_reaction_type,post_video_social_actions")


def facebook(rows):
    (tok,) = need("META_PAGE_TOKEN")
    out = {}
    for r in rows:
        url = f"{G}/{r['post_id']}/video_insights?access_token={tok}"
        try:
            try:  # name the Reels metrics, so the report's play counts and watch time are sure to be in the reply
                _, _, d = http("GET", f"{url}&metric={FB_REEL_METRICS}")
            except Exception as e:
                if "permission" in str(e).lower():
                    raise
                _, _, d = http("GET", url)  # Meta retires metric names; one bad name fails the whole request
            if not d.get("data"):
                raise ValueError("Facebook returned no insights for this reel")
            out[r["post_id"]] = {m["name"]: m["values"][0]["value"] for m in d.get("data", [])}
        except Exception as e:
            out[r["post_id"]] = {"error": str(e)[:200]}
    return out


def facebook_photo(rows):
    """Feed photo posts: reactions, comments, shares, plus views and people reached (views need read_insights)."""
    (tok,) = need("META_PAGE_TOKEN")
    out = {}
    for r in rows:
        try:
            _, _, d = http("GET", f"{G}/{r['post_id']}?fields=reactions.summary(total_count).limit(0),"
                                  f"comments.summary(total_count).limit(0),shares&access_token={tok}")
            out[r["post_id"]] = {"reactions": d.get("reactions", {}).get("summary", {}).get("total_count", 0),
                                 "comments": d.get("comments", {}).get("summary", {}).get("total_count", 0),
                                 "shares": d.get("shares", {}).get("count", 0)}
            for key, metric in (("views", "post_media_view"), ("viewers", "post_total_media_view_unique")):
                try:  # a missing number is left out, never stored as 0
                    _, _, v = http("GET", f"{G}/{r['post_id']}/insights?metric={metric}&access_token={tok}")
                    out[r["post_id"]][key] = v["data"][0]["values"][0]["value"]
                except Exception as e:
                    out[r["post_id"]][f"{key}_error"] = str(e)[:120]
        except Exception as e:
            out[r["post_id"]] = {"error": str(e)[:200]}
    return out


def tiktok(rows):
    from ..publish.tiktok import access_token
    tok = access_token()
    _, _, d = http("POST", "https://open.tiktokapis.com/v2/video/list/?fields=id,title,view_count,like_count,comment_count,share_count,create_time",
                   headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}, data=b'{"max_count": 20}')
    return {v["id"]: v for v in d.get("data", {}).get("videos", [])}


def main():
    rows = posts()
    snap = {"date": dt.date.today().isoformat(), "platforms": {}}
    for name, fn in (("youtube", youtube), ("instagram", instagram), ("facebook", facebook), ("facebook_photo", facebook_photo), ("tiktok", tiktok)):
        sub = [r for r in rows if r["platform"] == name]
        try:
            snap["platforms"][name] = fn(sub) if (sub or name == "tiktok") else {}
        except Skip as e:
            snap["platforms"][name] = {"skipped": str(e)}
        except Exception as e:
            snap["platforms"][name] = {"error": str(e)[:300]}
    snap["post_index"] = rows
    save_json(ROOT / "data" / "analytics" / f"{snap['date']}.json", snap)
    print(json.dumps({k: (len(v) if isinstance(v, dict) else v) for k, v in snap["platforms"].items()}))


if __name__ == "__main__":
    main()
