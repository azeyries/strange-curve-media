"""Read-only Facebook Page health check: Page state, follower counts, and each Reel's processing, rights and audience state.
Posts nothing and changes nothing. Never prints the token or request URLs.

  META_PAGE_ID=... META_PAGE_TOKEN=... python scripts/fb_diagnose.py"""
from __future__ import annotations

import csv
import json
import os
import urllib.error
import urllib.parse
import urllib.request

G = "https://graph.facebook.com/v23.0"
PAGE, TOK = os.environ["META_PAGE_ID"], os.environ["META_PAGE_TOKEN"]


def get(path: str, **q):
    try:
        with urllib.request.urlopen(f"{G}/{path}?" + urllib.parse.urlencode({**q, "access_token": TOK}), timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return {"error": json.loads(e.read())["error"].get("message", "")[:160]}
        except Exception:
            return {"error": f"HTTP {e.code}"}


# One field per call, because one unknown field fails a whole request.
for f in ("name", "username", "followers_count", "fan_count", "is_published", "verification_status", "category", "about",
          "website", "country_page_likes", "restrictions", "has_transitioned_to_new_page_experience", "can_post",
          "instagram_business_account", "picture{is_silhouette}", "cover{source}"):
    r = get(PAGE, fields=f)
    r.pop("id", None)
    if f.startswith("cover"):
        r = {"has_cover": "cover" in r}
    print("PAGE", f, json.dumps(r))
for m in ("page_follows", "page_daily_follows_unique", "page_views_total", "page_post_engagements", "page_impressions_unique",
          "page_media_view", "page_total_media_view_unique", "page_video_views"):
    for period in ("day", "days_28"):
        r = get(f"{PAGE}/insights", metric=m, period=period)
        print("INSIGHT", m, period, [v["value"] for d in r.get("data", []) for v in d.get("values", [])] or r.get("error", "empty"))

rows = [r for r in csv.DictReader(open("logs/publish_log.csv", encoding="utf-8")) if r["platform"] == "facebook" and r["status"] == "published"]
for i, r in enumerate(rows):
    out = {}
    for f in ("status", "published", "privacy", "length", "content_tags", "is_crosspostable_video") if i in (0, len(rows) - 1) else ("status", "published", "privacy"):
        d = get(r["post_id"], fields=f)
        out[f] = d.get(f, d.get("error"))
    print("REEL", r["video_id"], json.dumps(out))
last = rows[-5]["post_id"]
for m in ("post_impressions_unique", "post_total_media_view_unique", "post_media_view", "blue_reels_play_count", "fb_reels_total_plays"):
    print("REEL INSIGHT", rows[-5]["video_id"], m, json.dumps(get(f"{last}/video_insights", metric=m))[:400])
