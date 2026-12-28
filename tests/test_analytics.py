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
    views = [5000] * 3 + [60] * 3 + [60] * 3  # above MIN_REACH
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


def test_fb_photo_picks_real_photo_and_builds_caption(tmp_path):
    from pipeline.publish import fb_photo
    s = {"id": "SC-9999", "pillar": "money", "title": "t", "published": {"facebook": "123"},
         "scenes": [{"narration": "Hook line?", "headline": "SAME *MONEY*", "shots": [{"src": "ai", "prompt": "x"},
                     {"src": "commons", "file": "File:A.jpg", "illustrative": True}]},
                    {"narration": "Answer.", "reveal": True, "shots": [{"src": "nasa", "nasa_id": "PIA1"}]}],
         "sources": [{"citation": "Paper", "url": "https://doi.org/x"}],
         "platform_copy": {"facebook": {"caption": "text #money #psychology"}}}
    assert fb_photo.pick_shot(s) == {"src": "nasa", "nasa_id": "PIA1"}
    cfg = {"editorial": {"money_disclaimer": "Research, not financial advice."}}
    cap = fb_photo.caption(s, {"license": "CC BY 4.0", "title": "File:A.jpg", "credit": "Ann / Wikimedia Commons", "source_url": "u"}, cfg)
    assert "Hook line?\nAnswer." in cap and "reel/123" in cap and "Research, not financial advice." in cap
    assert '"A" by Ann (CC BY 4.0)' in cap and "#money #psychology" in cap
    from PIL import Image
    src = tmp_path / "p.jpg"
    Image.new("RGB", (800, 600), (90, 90, 90)).save(src)
    out = fb_photo.card(s, str(src), tmp_path / "c.jpg")
    assert Image.open(out).size == (1080, 1350)


def test_api_errors_are_not_zero_views():
    snap = _snap("2026-12-09", [100, 50])
    snap["post_index"].append({"video_id": "SC-0000", "platform": "facebook", "post_id": "fb0",
                               "pillar": "science", "published_at": "2026-12-01T00:00:00+00:00"})
    snap["platforms"]["facebook"] = {"fb0": {"error": "HTTP 403: read_insights permission missing"}}
    posts = weekly.collect_posts([snap], _scripts(2, lambda i: "science"), {})
    assert {p["platform"] for p in posts} == {"youtube"}


def test_late_first_reading_is_not_a_day7_score():
    def views_d7(date):
        snap = _snap("2026-12-09", [100])
        snap["post_index"] = [{"video_id": "SC-0000", "platform": "facebook", "post_id": "fb0",
                               "pillar": "science", "published_at": "2026-12-01T00:00:00+00:00"}]
        snap["date"], snap["platforms"] = date, {"facebook": {"fb0": {"fb_reels_total_plays": 40}}}
        return weekly.collect_posts([snap], _scripts(1, lambda i: "science"), {})[0]["views_d7"]
    assert views_d7("2026-12-09") == 40
    assert views_d7("2026-12-20") is None


def test_facebook_metrics_fall_back_but_permission_errors_do_not(monkeypatch):
    from pipeline.analytics import collect
    monkeypatch.setenv("META_PAGE_TOKEN", "t")
    calls = []

    def fake(error):
        def http(method, url, **k):
            calls.append(url)
            if "&metric=" in url:
                raise RuntimeError(error)
            return 200, {}, {"data": [{"name": "fb_reels_total_plays", "values": [{"value": 7}]}]}
        return http
    monkeypatch.setattr(collect, "http", fake("(#100) invalid metric"))
    assert collect.facebook([{"post_id": "1"}]) == {"1": {"fb_reels_total_plays": 7}}
    calls.clear()
    monkeypatch.setattr(collect, "http", fake("(#200) read_insights permission missing"))
    assert "error" in collect.facebook([{"post_id": "1"}])["1"] and len(calls) == 1


def _with_facebook(yt, fb):
    snap = _snap("2026-12-09", yt)
    snap["post_index"] += [{**r, "platform": "facebook", "post_id": "fb" + r["post_id"]} for r in snap["post_index"]]
    snap["platforms"]["facebook"] = {f"fbp{i}": {"fb_reels_total_plays": v} for i, v in enumerate(fb)}
    return weekly.collect_posts([snap], _scripts(len(yt), lambda i: "science"), {})


def test_cross_posting_does_not_double_the_sample():
    posts = _with_facebook([900, 100, 900, 100, 900, 100], [900, 100, 900, 100, 900, 100])
    assert len(posts) == 12 and len(weekly.mature_videos(posts)) == 6
    row = next(r for r in weekly.compare(posts) if r["feature"] == "hook_type")
    assert row["n"] == 3 and "too few" in row["verdict"]


def test_platform_without_reach_does_not_steer():
    yt = [900, 100, 900, 100]
    alone = weekly.mature_videos([p for p in _with_facebook(yt, [2, 25, 2, 25]) if p["platform"] == "youtube"])
    assert weekly.mature_videos(_with_facebook(yt, [2, 25, 2, 25])) == alone
