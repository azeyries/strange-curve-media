"""TikTok Content Posting API (Direct Post, FILE_UPLOAD).
Secrets: TT_CLIENT_KEY, TT_CLIENT_SECRET, TT_REFRESH_TOKEN (scope video.publish).
TikTok restricts unaudited apps to SELF_ONLY (private) posts. Until the app passes TikTok's audit,
this module posts privately and marks the row 'private_draft'; the owner switches it to public in
the TikTok app (one tap). We never try to bypass this restriction."""
from __future__ import annotations

import os
import time
from pathlib import Path

from .common import http, need

API = "https://open.tiktokapis.com/v2"


def access_token() -> str:
    ck, cs, rt = need("TT_CLIENT_KEY", "TT_CLIENT_SECRET", "TT_REFRESH_TOKEN")
    _, _, r = http("POST", f"{API}/oauth/token/", headers={"Content-Type": "application/x-www-form-urlencoded"},
                   data={"client_key": ck, "client_secret": cs, "grant_type": "refresh_token", "refresh_token": rt})
    if r.get("refresh_token") and r["refresh_token"] != rt:
        print("::warning::TikTok issued a new refresh token; update the TT_REFRESH_TOKEN secret (see docs/SETUP.md)")
    return r["access_token"]


def post(video: Path, script: dict) -> dict:
    tok = access_token()
    h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"}
    import json
    _, _, ci = http("POST", f"{API}/post/publish/creator_info/query/", headers=h, data=b"{}")
    opts = ci["data"].get("privacy_level_options", [])
    audited = os.environ.get("TT_AUDITED") == "1"
    privacy = "PUBLIC_TO_EVERYONE" if audited and "PUBLIC_TO_EVERYONE" in opts else "SELF_ONLY"
    size = video.stat().st_size
    body = {"post_info": {"title": script["platform_copy"]["tiktok"]["caption"][:2200], "privacy_level": privacy,
                          "disable_comment": False, "disable_duet": False, "disable_stitch": False,
                          "is_aigc": True},
            "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}}
    _, _, r = http("POST", f"{API}/post/publish/video/init/", headers=h, data=json.dumps(body).encode())
    pid, up = r["data"]["publish_id"], r["data"]["upload_url"]
    http("PUT", up, headers={"Content-Type": "video/mp4", "Content-Range": f"bytes 0-{size - 1}/{size}"},
         data=video.read_bytes(), timeout=900)
    for _ in range(30):
        _, _, st = http("POST", f"{API}/post/publish/status/fetch/", headers=h, data=json.dumps({"publish_id": pid}).encode())
        s = st["data"].get("status")
        if s in ("PUBLISH_COMPLETE", "FAILED"):
            break
        time.sleep(10)
    if s == "FAILED":
        raise RuntimeError(f"TikTok publish failed: {st['data'].get('fail_reason')}")
    return {"status": "published" if privacy == "PUBLIC_TO_EVERYONE" else "private_draft", "post_id": pid, "url": ""}
