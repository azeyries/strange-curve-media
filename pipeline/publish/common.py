from __future__ import annotations

import csv
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from ..config import LOGS

LOG = LOGS / "publish_log.csv"
FIELDS = ["video_id", "topic", "pillar", "published_at", "platform", "post_id", "url", "status", "error", "retries"]


class Skip(Exception):
    """Platform not configured / not authorised: not an error, just skipped."""


def need(*names: str) -> list[str]:
    vals = [os.environ.get(n, "") for n in names]
    missing = [n for n, v in zip(names, vals) if not v]
    if missing:
        raise Skip("missing secrets: " + ", ".join(missing))
    return vals


def http(method: str, url: str, headers: dict | None = None, data: bytes | dict | None = None, timeout=300, retries=3):
    if isinstance(data, dict):
        data = urllib.parse.urlencode(data).encode()
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(url, method=method, headers=headers or {}, data=data)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                ctype = r.headers.get("Content-Type", "")
                ctype = ctype.replace("javascript", "json")
                return r.status, dict(r.headers), (json.loads(body) if "json" in ctype and body else body)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:800]
            last = RuntimeError(f"HTTP {e.code}: {body}")
            if e.code < 500 and e.code != 429:
                raise last
        except Exception as e:  # network
            last = e
        time.sleep(5 * 2 ** attempt)
    raise last  # type: ignore[misc]


def already_published(video_id: str, platform: str) -> dict | None:
    if not LOG.exists():
        return None
    with open(LOG, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["video_id"] == video_id and row["platform"] == platform and (row["status"] in ("published", "private_draft", "inbox") or row["status"].startswith("uploaded_")):
                return row
    return None


def log(video_id: str, topic: str, pillar: str, platform: str, status: str, post_id="", url="", error="", retries=0):
    LOGS.mkdir(exist_ok=True)
    new = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({"video_id": video_id, "topic": topic, "pillar": pillar,
                    "published_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                    "platform": platform, "post_id": post_id, "url": url, "status": status,
                    "error": (error or "")[:300].replace("\n", " "), "retries": retries})
