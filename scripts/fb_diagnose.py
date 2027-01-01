"""Read-only Facebook Page health check: Page state, follower counts, and each Reel's processing, rights and audience state.
Posts nothing and changes nothing. Never prints the token or request URLs.

  META_PAGE_ID=... META_PAGE_TOKEN=... python scripts/fb_diagnose.py"""
from __future__ import annotations

import csv
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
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


def val(r):
    return r["error"] if "error" in r else [[v.get("end_time", "")[:10], v.get("value")] for d in r.get("data", []) for v in d.get("values", [])]


def page_fields():
    # One field per call, because one unknown field fails a whole request.
    out = {}
    for f in ("followers_count", "is_published", "can_post", "verification_status", "category"):
        r = get(PAGE, fields=f)
        out[f] = r.get(f, r.get("error"))
    return "PAGE " + json.dumps(out)


def series(metric, breakdown=None):
    q = {"metric": metric, "period": "day", "since": int(time.time()) - 21 * 86400, "until": int(time.time())}
    if breakdown:
        q["breakdown"] = breakdown
    return f"DAILY {metric} {breakdown or ''} {json.dumps(val(get(f'{PAGE}/insights', **q)))}"


def post_views(r):
    pid = r["post_id"] if "_" in r["post_id"] else f"{PAGE}_{r['post_id']}"
    out = [val(get(f"{pid}/insights", metric=m)) for m in ("post_media_view", "post_total_media_view_unique")]
    return f"POST {r['video_id']} {r['platform']} {r['published_at'][:10]} views/viewers {json.dumps(out)}"


def reel_state(r):
    d = get(r["post_id"], fields="status,published,privacy")
    st = d.get("status", {})
    ok = (st.get("video_status") == "ready" and d.get("published") and d.get("privacy", {}).get("value") == "EVERYONE"
          and not st.get("copyright_check_status", {}).get("matches_found"))
    return f"REEL {r['video_id']} " + ("ok: public, processed, no copyright match" if ok else json.dumps(d))


rows = [r for r in csv.DictReader(open("logs/publish_log.csv", encoding="utf-8"))
        if r["platform"].startswith("facebook") and r["status"] == "published"]
jobs = [(page_fields,), (lambda: "STATUS " + json.dumps(get(f"{PAGE}/page_status")),)]
jobs += [(series, m) for m in ("page_media_view", "page_total_media_view_unique", "page_video_views", "page_views_total", "page_daily_follows_unique")]
jobs += [(series, "page_media_view", b) for b in ("is_from_followers", "is_from_ads")]
jobs += [(post_views, r) for r in rows] + [(reel_state, r) for r in rows if r["platform"] == "facebook"]
with ThreadPoolExecutor(5) as ex:
    for line in ex.map(lambda j: j[0](*j[1:]), jobs):
        print(line)
