"""Weekly market scan: which Shorts in our niches are breaking out right now, and what do their
titles, lengths and channels have in common. -> data/market/YYYY-MM-DD.json, reports/market/YYYY-Www.md

Official YouTube Data API only (read-only scope already granted to our OAuth app). We look at
public metadata and stats; we never download other creators' videos or copy their scripts.
"Breakout" = views far above what the channel's size predicts (views / subscribers), which points
at topic and packaging rather than an already-big audience."""
from __future__ import annotations

import datetime as dt
import json
import re
import statistics
import unicodedata
import urllib.parse
from collections import Counter

from ..config import CONFIG, ROOT, load_json, save_json
from ..publish.common import Skip, http

API = "https://www.googleapis.com/youtube/v3"
STOP = set("the a an of to in and is it for on you your this that with was are be how why what who i my me we our "
           "at by from as or not do does did can will just its it's than so if they them their he she his her".split())


def iso_seconds(d: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return 0
    dd, h, mi, s = (int(x or 0) for x in m.groups())
    return dd * 86400 + h * 3600 + mi * 60 + s


def title_words(t: str) -> list[str]:
    t = re.sub(r"#\w+", " ", t.lower())
    return [w for w in re.findall(r"[a-z][a-z']+", t) if w not in STOP and len(w) > 2]


def english(sn: dict) -> bool:
    """Our audience is English-speaking: drop videos tagged with another language or titled in a non-Latin script."""
    lang = (sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "en").lower()
    if not lang.startswith("en") or re.search(r"hindi|telugu|tamil|urdu|bangla", sn.get("title", ""), re.I):
        return False
    letters = [c for c in sn.get("title", "") if c.isalpha()]
    latin = sum(1 for c in letters if "LATIN" in unicodedata.name(c, ""))
    return not letters or latin / len(letters) >= 0.9


def get(path: str, h: dict, **params) -> dict:
    return http("GET", f"{API}/{path}?" + urllib.parse.urlencode(params), headers=h)[2]


def scan(h: dict, cfg: dict, today: dt.date) -> dict:
    after = (today - dt.timedelta(days=cfg["lookback_days"])).isoformat() + "T00:00:00Z"
    hits: dict[str, set] = {}
    for pillar, qs in cfg["queries"].items():
        for q in qs:
            d = get("search", h, part="id", type="video", videoDuration="short", order="viewCount", maxResults=25,
                    publishedAfter=after, regionCode=cfg["region"], relevanceLanguage=cfg["language"], q=q)
            for it in d.get("items", []):
                hits.setdefault(it["id"]["videoId"], set()).add(pillar)
    watch = {}
    for handle in cfg.get("watch_channels", []):
        try:
            c = get("channels", h, part="contentDetails", forHandle=handle).get("items", [])
            if c:
                up = c[0]["contentDetails"]["relatedPlaylists"]["uploads"]
                for it in get("playlistItems", h, part="contentDetails", playlistId=up, maxResults=10).get("items", []):
                    watch[it["contentDetails"]["videoId"]] = handle
        except Exception as e:  # one bad handle must not kill the scan
            print("watch channel failed", handle, str(e)[:120])
    ids = list(hits) + [v for v in watch if v not in hits]
    vids = []
    for i in range(0, len(ids), 50):
        vids += get("videos", h, part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).get("items", [])
    ch_ids = list({v["snippet"]["channelId"] for v in vids})
    subs = {}
    for i in range(0, len(ch_ids), 50):
        for c in get("channels", h, part="statistics", id=",".join(ch_ids[i:i + 50])).get("items", []):
            st = c.get("statistics", {})
            subs[c["id"]] = None if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0))
    rows = []
    now = dt.datetime.now(dt.timezone.utc)
    for v in vids:
        sn, st = v["snippet"], v.get("statistics", {})
        secs = iso_seconds(v.get("contentDetails", {}).get("duration", ""))
        if not secs or secs > cfg["max_duration_s"] or not english(sn):
            continue
        pub = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
        age = max((now - pub).total_seconds() / 86400, 0.5)
        views = int(st.get("viewCount", 0))
        s = subs.get(sn["channelId"])
        rows.append({"id": v["id"], "url": f"https://youtube.com/shorts/{v['id']}", "title": sn["title"],
                     "channel": sn["channelTitle"], "channel_id": sn["channelId"], "subs": s,
                     "pillars": sorted(hits.get(v["id"], [])), "watch": watch.get(v["id"]),
                     "published": sn["publishedAt"], "age_days": round(age, 1), "duration_s": secs, "views": views,
                     "views_per_day": round(views / age), "likes": int(st.get("likeCount", 0)),
                     "comments": int(st.get("commentCount", 0)),
                     "breakout": round(views / max(s or 0, 1000), 2) if s is not None else None})
    return {"date": today.isoformat(), "lookback_days": cfg["lookback_days"], "videos": rows}


def patterns(rows: list[dict]) -> dict:
    if not rows:
        return {}
    t = [re.sub(r"#\w+", "", r["title"]).strip() for r in rows]
    share = lambda f: f"{sum(1 for x in t if f(x)) / len(t):.0%}"
    return {"n": len(rows),
            "median_duration_s": statistics.median(r["duration_s"] for r in rows),
            "median_title_words": statistics.median(len(x.split()) for x in t),
            "question_titles": share(lambda x: "?" in x),
            "number_titles": share(lambda x: bool(re.search(r"\d", x))),
            "you_titles": share(lambda x: bool(re.search(r"\byour?\b", x.lower()))),
            "top_words": Counter(w for r in rows for w in set(title_words(r["title"]))).most_common(15)}


def report(data: dict, week: str) -> str:
    rows = [r for r in data["videos"] if not r["watch"] or r["pillars"]]
    L = [f"# Market scan {week}", "", f"YouTube Shorts <= 90 s published in the last {data['lookback_days']} days, "
         f"found by niche searches (top 25 by views per query). {len(rows)} videos. Snapshot {data['date']}.",
         "Use this for topics and packaging patterns. Never copy a script, title or footage.", ""]
    L += ["## Fastest (views per day)", "", "| Views/day | Views | Len | Subs | Pillar | Title | Channel |", "|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -r["views_per_day"])[:25]:
        L.append(f"| {r['views_per_day']:,} | {r['views']:,} | {r['duration_s']}s | {r['subs'] if r['subs'] is not None else 'hidden'} | "
                 f"{'/'.join(r['pillars'])} | [{r['title'].replace('|', '/')}]({r['url']}) | {r['channel'].replace('|', '/')} |")
    L += ["", "## Breakouts (views far above channel size: topic/packaging won, not audience size)", "",
          "| Views/subs | Views | Subs | Title | Channel |", "|---|---|---|---|---|"]
    for r in sorted([r for r in rows if r["breakout"]], key=lambda r: -r["breakout"])[:15]:
        L.append(f"| {r['breakout']}x | {r['views']:,} | {r['subs']:,} | [{r['title'].replace('|', '/')}]({r['url']}) | {r['channel'].replace('|', '/')} |")
    L += ["", "## Patterns by pillar (top 10 by views/day vs everything found)", ""]
    for pl in sorted({p for r in rows for p in r["pillars"]}):
        sub = sorted([r for r in rows if pl in r["pillars"]], key=lambda r: -r["views_per_day"])
        L.append(f"- **{pl}** top 10: {json.dumps(patterns(sub[:10]))}")
        L.append(f"- **{pl}** all {len(sub)}: {json.dumps(patterns(sub))}")
    ch = Counter(r["channel"] for r in rows)
    L += ["", "## Channels that keep showing up", ""] + [f"- {c}: {n} videos" for c, n in ch.most_common(10) if n > 1]
    w = [r for r in data["videos"] if r["watch"]]
    if w:
        L += ["", "## Watched channels, latest uploads", ""] + [
            f"- {r['watch']}: [{r['title']}]({r['url']}) {r['views']:,} views, {r['views_per_day']:,}/day, {r['duration_s']}s" for r in w]
    return "\n".join(L) + "\n"


def main():
    from ..publish.youtube import access_token
    cfg = load_json(CONFIG / "market.json")
    today = dt.date.today()
    try:
        h = {"Authorization": f"Bearer {access_token()}"}
    except Skip as e:
        print("market scan skipped:", e)
        return
    data = scan(h, cfg, today)
    save_json(ROOT / "data" / "market" / f"{today.isoformat()}.json", data)
    wk = today.isocalendar()
    week = f"{wk.year}-W{wk.week:02d}"
    out = ROOT / "reports" / "market" / f"{week}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report(data, week))
    print(out, len(data["videos"]), "videos")


if __name__ == "__main__":
    main()
