"""The catch-up cap raises one platform's daily limit only while a backlog is waiting."""
from pipeline.publish import run

PUB = {"max_posts_per_day_per_platform": 2,
       "catch_up": {"youtube": {"posts_per_day": 3, "last_day": "2027-01-17"}}}


def cap(monkeypatch, n, platform="youtube", today="2026-12-29", pub=PUB):
    monkeypatch.setattr(run, "waiting", lambda _: n)
    return run.daily_cap(platform, pub, today)


def test_raised_while_backlog_waits(monkeypatch):
    assert cap(monkeypatch, 14) == 3
    assert cap(monkeypatch, 3) == 3


def test_back_to_normal_once_cleared(monkeypatch):
    assert cap(monkeypatch, 2) == 2


def test_other_platforms_unchanged(monkeypatch):
    assert cap(monkeypatch, 14, platform="facebook") == 2


def test_stops_after_last_day_or_without_config(monkeypatch):
    assert cap(monkeypatch, 14, today="2027-01-17") == 3
    assert cap(monkeypatch, 14, today="2027-01-18") == 2
    assert cap(monkeypatch, 14, pub={"max_posts_per_day_per_platform": 2}) == 2


def test_waiting_skips_tests_long_form_and_posted(monkeypatch, tmp_path):
    import json
    rows = [{"id": "SC-1", "status": "produced"}, {"id": "SC-2", "status": "published"},
            {"id": "SC-3", "status": "approved"}, {"id": "SC-4", "status": "produced", "test": True},
            {"id": "SC-5", "status": "produced", "format": "long"},
            {"id": "SC-6", "status": "produced", "notes": "Do not publish"}]
    for r in rows:
        (tmp_path / f"{r['id']}.json").write_text(json.dumps(r))
    monkeypatch.setattr(run, "SCRIPTS", tmp_path)
    monkeypatch.setattr(run, "already_published", lambda i, _: i == "SC-2")
    assert run.waiting("youtube") == 1
