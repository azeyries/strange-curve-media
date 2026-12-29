"""Timely videos: scripts tied to a date or a moment people are living through right now.

A script opts in with  "timely": {"from": "2026-12-30", "by": "2027-01-01", "after": "keep"}
  from   first day it may post (US Eastern date)
  by     last day it goes ahead of the backlog
  after  what happens once `by` has passed: "keep" = it still makes sense, posts like any other video;
         "drop" = it would look late, so it is never rendered or posted
Standard library only: the publish workflow installs no packages."""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

RENDER_AHEAD_DAYS = 10


def today_eastern() -> str:
    return dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()


def state(script: dict, today: str | None = None) -> str:
    """"" (normal video), "early" (hold), "now" (goes ahead of the backlog) or "dropped"."""
    t = script.get("timely")
    if not t:
        return ""
    today = today or today_eastern()
    if today < t["from"]:
        return "early"
    if today <= t["by"]:
        return "now"
    return "dropped" if t.get("after") == "drop" else ""


def render_first(script: dict, today: str | None = None) -> bool:
    """Render ahead of the queue if its window is open or opens soon."""
    today = today or today_eastern()
    s = state(script, today)
    if s == "early":
        return (dt.date.fromisoformat(script["timely"]["from"]) - dt.date.fromisoformat(today)).days <= RENDER_AHEAD_DAYS
    return s == "now"


def errors(script: dict) -> list[str]:
    t = script.get("timely")
    if t is None:
        return []
    try:
        ok = dt.date.fromisoformat(t["from"]) <= dt.date.fromisoformat(t["by"])
    except (KeyError, TypeError, ValueError):
        return ["timely needs from and by dates (YYYY-MM-DD)"]
    errs = [] if ok else ["timely: from is after by"]
    if t.get("after") not in ("keep", "drop"):
        errs.append('timely: after must be "keep" or "drop"')
    return errs


def alternate(timely: list[str], others: list[str], pending: dict[str, set]) -> list[str]:
    """Timely, other, timely, other... (owner, 28 Dec 2026), kept true on every platform: between two timely
    videos, each platform that still has another video waiting gets one. `pending` maps id -> platforms it is
    not on yet; videos waiting nowhere take no slot."""
    out, rest = [], list(others)
    for i, tid in enumerate(timely):
        out.append(tid)
        if i == len(timely) - 1:
            break
        need = set().union(*(pending.get(o, set()) for o in rest)) if rest else set()
        while need:
            o = rest.pop(0)
            out.append(o)
            need -= pending.get(o, set())
    return out + rest
