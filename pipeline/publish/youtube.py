"""YouTube Data API v3 resumable upload (videos.insert) using an OAuth refresh token.
Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (scope youtube.upload + youtube.readonly).
Note: Google's documented policy has been that uploads from unverified API projects created
after 28 Jul 2020 are locked to private until the project passes a YouTube API compliance audit.
We therefore request the target privacy and then read back what YouTube actually applied."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .common import http, need


def access_token() -> str:
    cid, sec, rt = need("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
    _, _, tok = http("POST", "https://oauth2.googleapis.com/token",
                     data={"client_id": cid, "client_secret": sec, "refresh_token": rt, "grant_type": "refresh_token"})
    return tok["access_token"]


def upload(video: Path, script: dict, privacy: str = "public") -> dict:
    tok = access_token()
    yt = script["platform_copy"]["youtube"]
    meta = {
        "snippet": {"title": yt["title"][:100], "description": yt["description"][:4900], "tags": yt.get("tags", [])[:30],
                    "categoryId": "27" if script["pillar"] == "science" else "22"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }
    size = video.stat().st_size
    _, hdrs, _ = http("POST", "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)},
                      data=json.dumps(meta).encode())
    loc = hdrs.get("Location") or hdrs.get("location")
    _, _, res = http("PUT", loc, headers={"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4"},
                     data=video.read_bytes(), timeout=900)
    vid = res["id"]
    applied = res.get("status", {}).get("privacyStatus", privacy)
    note = "" if applied == privacy else f"YouTube applied '{applied}'"
    thumb = video.with_name(video.stem + "_thumb.jpg")
    if script.get("format") == "long" and thumb.exists():
        # custom thumbnails need a phone-verified channel; a refusal must not fail the upload
        try:
            http("POST", f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "image/jpeg"}, data=thumb.read_bytes(), retries=2)
        except Exception as e:
            note = (note + "; " if note else "") + f"thumbnail not set: {str(e)[:120]}"
    url = f"https://youtube.com/watch?v={vid}" if script.get("format") == "long" else f"https://youtube.com/shorts/{vid}"
    return {"status": "published" if applied == "public" else f"uploaded_{applied}", "post_id": vid, "url": url, "note": note}
