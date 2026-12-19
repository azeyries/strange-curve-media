from pipeline.config import CONTENT, load_json
from pipeline.longform import check_long, flatten


def test_longform_scripts_flatten_and_pass_editorial_checks():
    for p in (CONTENT / "longform").glob("LF-*.json"):
        s = load_json(p)
        scenes, chap = flatten(s)
        assert len(scenes) == len(chap) == sum(len(c["scenes"]) for c in s["chapters"])
        cards = [sc["chapter"]["title"] for sc in scenes if sc.get("chapter")]
        assert cards == [c["title"] for c in s["chapters"][1:]], p.name  # cold open has no card
        fails = [r for r in check_long(s, scenes) if r["status"] == "fail"]
        assert fails == [], (p.name, fails)
