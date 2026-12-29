"""Timely videos post first and alternate with the backlog; windows are respected."""
import importlib.util
import json
from pathlib import Path

from pipeline import produce, timely
from pipeline.validate import validate  # noqa: F401  (import check)

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("publishable_ids", ROOT / "scripts" / "publishable_ids.py")
ids = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ids)
DAY = "2026-12-31"


def s(i, frm=None, by=None, after="keep", status="produced", **k):
    d = {"id": i, "status": status, **k}
    if frm:
        d["timely"] = {"from": frm, "by": by, "after": after}
    return d


def test_state():
    t = s("T", "2026-12-30", "2027-01-01")
    assert [timely.state(t, d) for d in ("2026-12-29", "2026-12-30", "2027-01-01", "2027-01-02")] == ["early", "now", "now", ""]
    assert timely.state(s("T", "2026-12-30", "2027-01-01", "drop"), "2027-01-02") == "dropped"
    assert timely.state(s("N"), DAY) == ""


def test_timely_then_other():
    v = [s("A"), s("B"), s("C"), s("T1", DAY, "2027-01-05"), s("T2", DAY, "2027-01-01")]
    both = {"youtube", "facebook"}
    assert ids.with_timely(v, {x["id"]: both for x in v}, DAY) == ["T2", "A", "T1", "B", "C"]


def test_alternates_on_each_platform():
    # A still needs only Facebook, so YouTube also gets B before the next timely one
    assert timely.alternate(["T1", "T2"], ["old", "A", "B", "C"],
                            {"old": set(), "A": {"facebook"}, "B": {"youtube", "facebook"}, "C": {"youtube"}}) \
        == ["T1", "old", "A", "B", "T2", "C"]


def test_window_and_already_posted():
    v = [s("A"), s("E", "2027-01-02", "2027-01-03"), s("D", "2026-12-01", "2026-12-02", "drop"),
         s("P", DAY, DAY, status="published")]
    assert ids.with_timely(v, {"A": {"youtube"}, "E": {"youtube"}, "D": {"youtube"}, "P": set()}, DAY) == ["P", "A"]


def test_renders_timely_first(monkeypatch, tmp_path):
    rows = [s("SC-1", status="approved", pillar="money"), s("SC-2", "2027-01-02", "2027-01-05", status="approved", pillar="science"),
            s("SC-3", "2026-12-30", "2027-01-01", status="approved", pillar="science"),
            s("SC-4", "2027-02-01", "2027-02-02", status="approved", pillar="science")]
    for r in rows:
        (tmp_path / f"{r['id']}.json").write_text(json.dumps(r))
    monkeypatch.setattr(produce, "SCRIPTS", tmp_path)
    monkeypatch.setattr(timely, "today_eastern", lambda: DAY)
    assert produce.pick_next().stem == "SC-3"


def test_bad_window_is_an_error():
    assert timely.errors(s("T", "2027-01-02", "2027-01-01"))
    assert timely.errors({"timely": {"from": "soon"}})
    assert not timely.errors(s("T", DAY, DAY))
