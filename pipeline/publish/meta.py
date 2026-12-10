"""Facebook Page Reels + Instagram Reels via the Graph API.
Secrets: META_PAGE_ID, META_PAGE_TOKEN (long-lived Page token), IG_USER_ID.
App: a Meta app owned by the owner, Business type, used only for the owner's own Page/IG account
(Standard Access; App Review not required for a business you own or manage).
Upload uses rupload.facebook.com so the video does not have to be publicly hosted."""
from __future__ import annotations

import json
import time
from pathlib import Path

from .common import http, need

G = "https://graph.facebook.com/v23.0"


def facebook_reel(video: Path, script: dict) -> dict:
    page, tok = need("META_PAGE_ID", "META_PAGE_TOKEN")
    _, _, r = http("POST", f"{G}/{page}/video_reels", data={"upload_phase": "start", "access_token": tok})
    vid, upl = r["video_id"], r["upload_url"]
    http("POST", upl, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(video.stat().st_size)},
         data=video.read_bytes(), timeout=900)
    cap = script["platform_copy"]["facebook"]["caption"]
    http("POST", f"{G}/{page}/video_reels", data={"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                                                  "description": cap, "access_token": tok})
    return {"status": "published", "post_id": vid, "url": f"https://www.facebook.com/reel/{vid}"}


def instagram_reel(video: Path, script: dict) -> dict:
    ig, tok = need("IG_USER_ID", "META_PAGE_TOKEN")
    cap = script["platform_copy"]["instagram"]["caption"]
    _, _, r = http("POST", f"{G}/{ig}/media", data={"media_type": "REELS", "upload_type": "resumable", "caption": cap,
                                                    "share_to_feed": "true", "access_token": tok})
    cid, uri = r["id"], r["uri"]
    http("POST", uri, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(video.stat().st_size)},
         data=video.read_bytes(), timeout=900)
    for _ in range(30):  # poll container status up to ~10 min
        _, _, st = http("GET", f"{G}/{cid}?fields=status_code,status&access_token={tok}")
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"IG container {st}")
        time.sleep(20)
    _, _, pub = http("POST", f"{G}/{ig}/media_publish", data={"creation_id": cid, "access_token": tok})
    mid = pub["id"]
    _, _, info = http("GET", f"{G}/{mid}?fields=permalink&access_token={tok}")
    return {"status": "published", "post_id": mid, "url": info.get("permalink", "")}
