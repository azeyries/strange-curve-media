"""Facebook test (Jan 2027): Reels spaced out, everyday questions lead the photo posts, YouTube untouched."""
import datetime as dt
import json

from pipeline.publish import common, fb_photo, run

PUB = {"auto_publish": True, "facebook_test": {"on": True, "min_hours_between_reels": 4, "photo_first": ["SC-3", "SC-2"]}}
OFF = {**PUB, "facebook_test": {**PUB["facebook_test"], "on": False}}


def at(h, m=0):
    return dt.datetime(2027, 1, 2, h, m, tzinfo=dt.timezone.utc)


def test_evening_reel_waits_for_the_gap(monkeypatch, tmp_path):
    log = tmp_path / "log.csv"
    log.write_text("platform,status,published_at\nfacebook,published,2027-01-02T17:45:00+00:00\n"
                   "facebook,error,2027-01-02T23:00:00+00:00\nyoutube,published,2027-01-02T23:30:00+00:00\n")
    monkeypatch.setattr(common, "LOG", log)
    assert run.too_soon("facebook", PUB, at(17, 46))
    assert not run.too_soon("facebook", PUB, at(23, 34))
    assert not run.too_soon("youtube", PUB, at(17, 46))
    assert not run.too_soon("facebook", OFF, at(17, 46))


def test_photo_order_and_undo(monkeypatch, tmp_path):
    rows = [{"id": "SC-1", "owner_approved": True}, {"id": "SC-2"}, {"id": "SC-3"}, {"id": "SC-4"},
            {"id": "SC-5", "timely": {"from": "2020-01-01", "by": "2020-01-02", "after": "drop"}},
            {"id": "SC-6", "published": {"youtube": "y"}}]
    for r in rows:
        (tmp_path / f"{r['id']}.json").write_text(json.dumps({"published": {"facebook": "1"}, **r}))
    monkeypatch.setattr(fb_photo, "SCRIPTS", tmp_path)
    monkeypatch.setattr(fb_photo, "already_published", lambda i, _: False)
    assert [s["id"] for s in fb_photo.candidates(PUB)] == ["SC-3", "SC-2", "SC-1", "SC-4"]
    assert [s["id"] for s in fb_photo.candidates(OFF)] == ["SC-1"]


def test_photo_views_collected(monkeypatch):
    from pipeline.analytics import collect
    monkeypatch.setenv("META_PAGE_TOKEN", "t")

    def fake(method, url, **k):
        if "post_total_media_view_unique" in url:
            raise RuntimeError("nope")
        if "/insights" in url:
            return 200, {}, {"data": [{"values": [{"value": 360}]}]}
        return 200, {}, {}
    monkeypatch.setattr(collect, "http", fake)
    m = collect.facebook_photo([{"post_id": "1_2"}])["1_2"]
    assert m["views"] == 360 and "viewers" not in m and m["reactions"] == 0


def test_caption_finishes_the_looped_last_line():
    f = fb_photo.close_loop
    assert f(["Why do we?", "So,"])[-1] == "So, why do we?"
    assert f(["Saturn is losing its rings.", "We're lucky to be here while"])[-1].endswith("while Saturn is losing its rings.")
    assert f(["Why do we?", "So ask:"])[-1] == "So ask: Why do we?"
    assert f(["A.", "Done."]) == ["A.", "Done."]
