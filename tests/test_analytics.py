import datetime as dt

from pipeline.analytics import market, weekly
from pipeline.analytics.features import features, hook_type


def _snap(day, views):
    idx = [{"video_id": f"SC-{i:04d}", "platform": "youtube", "post_id": f"p{i}", "pillar": "science",
            "published_at": "2026-12-01T00:00:00+00:00"} for i in range(len(views))]
    return {"date": day, "post_index": idx,
            "platforms": {"youtube": {f"p{i}": {"views": v} for i, v in enumerate(views)}}}


def _scripts(n, pillar_of):
    return {f"SC-{i:04d}": {"pillar": pillar_of(i), "hook": "Why?" if i % 2 else "It worked.",
                            "scenes": [{"narration": "word " * 90}]} for i in range(n)}


def test_hook_type():
    assert hook_type("Why do frames still hang?") == "question"
    assert hook_type("Thirteen paintings, 81 minutes") == "number"
    assert hook_type("It won't hear you until tomorrow.") == "you"
    assert hook_type("Doctors said the pill was fake.") == "statement"
    assert features({"pillar": "money", "scenes": [{"narration": "a b c"}]})["words"] == 3


def test_young_posts_never_move_weights():
    snaps = [_snap("2026-12-03", [500, 1, 1, 1, 1, 1, 1, 1])]
    posts = weekly.collect_posts(snaps, _scripts(8, lambda i: "mysteries" if i == 0 else "science"), {})
    assert all(p["score"] is None for p in posts)
    prev = {"science": 0.34, "mysteries": 0.33, "money": 0.33}
    w, why = weekly.pillar_weights(posts, prev)
    assert w == prev and "unchanged" in why


def test_weights_move_slowly_and_keep_floor():
    views = [5000] * 3 + [10] * 3 + [10] * 3
    snaps = [_snap("2026-12-09", views)]
    pil = lambda i: ("mysteries", "science", "money")[i // 3]
    posts = weekly.collect_posts(snaps, _scripts(9, pil), {})
    assert all(p["views_d7"] is not None for p in posts)
    prev = {"science": 0.34, "mysteries": 0.33, "money": 0.33}
    w, _ = weekly.pillar_weights(posts, prev)
    assert w["mysteries"] > prev["mysteries"]
    assert abs(sum(w.values()) - 1) < 0.01
    assert min(w.values()) >= 0.2 - 1e-9
    assert w["mysteries"] - prev["mysteries"] <= weekly.MAX_STEP + 0.02


def test_comparison_needs_samples():
    snaps = [_snap("2026-12-09", [100, 5, 100, 5])]
    posts = weekly.collect_posts(snaps, _scripts(4, lambda i: "science"), {})
    rows = weekly.compare(posts)
    assert rows and all("too few" in r["verdict"] for r in rows)


def test_market_scan_with_fake_api(monkeypatch):
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def fake_get(path, h, **p):
        if path == "search":
            return {"items": [{"id": {"videoId": "v1"}}, {"id": {"videoId": "v2"}}]}
        if path == "videos":
            return {"items": [
                {"id": "v1", "snippet": {"title": "Why is space silent? #shorts", "channelTitle": "A", "channelId": "c1", "publishedAt": now},
                 "statistics": {"viewCount": "100000"}, "contentDetails": {"duration": "PT41S"}},
                {"id": "v2", "snippet": {"title": "Long doc", "channelTitle": "B", "channelId": "c2", "publishedAt": now},
                 "statistics": {"viewCount": "5"}, "contentDetails": {"duration": "PT12M"}}]}
        if path == "channels" and "id" in p:
            return {"items": [{"id": "c1", "statistics": {"subscriberCount": "2000"}}]}
        return {"items": []}

    monkeypatch.setattr(market, "get", fake_get)
    cfg = {"lookback_days": 14, "region": "US", "language": "en", "max_duration_s": 90,
           "queries": {"science": ["space"]}, "watch_channels": []}
    data = market.scan({}, cfg, dt.date.today())
    assert [r["id"] for r in data["videos"]] == ["v1"]
    assert data["videos"][0]["breakout"] == 50.0
    md = market.report(data, "2026-W52")
    assert "Why is space silent" in md and "question_titles" in md


def test_english_filter():
    assert market.english({"title": "Why is space silent? 🌌"})
    assert not market.english({"title": "ఒంటరితనమే వ్యసనానికి కారణమా?"})
    assert not market.english({"title": "Daaru nahi peeta", "defaultAudioLanguage": "hi"})
    assert market.english({"title": "Moon facts", "defaultAudioLanguage": "en-US"})
