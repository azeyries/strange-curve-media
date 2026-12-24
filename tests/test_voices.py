from pipeline.analytics.features import features
from pipeline.config import brand
from pipeline.voices import pick_voice

B = {"voice": {"id": "af_heart", "speed": 1.12}, "voice_rotation": ["af_heart", "am_michael"]}


def _s(i, voice="af_heart", at=None, **kw):
    return {"id": f"SC-{i:04d}", "voice": {"id": voice, "speed": 1.06}, **({"produced_at": at} if at else {}), **kw}


def test_shorts_alternate_in_render_order():
    done, used = [_s(18, at="2026-12-23T21")], []
    for k, i in enumerate((22, 20, 21, 25)):
        s = _s(i)
        s["voice"] = pick_voice(s, done, B)
        s["produced_at"] = f"2026-12-24T0{k}"
        done.append(s)
        used.append(s["voice"]["id"])
        assert s["voice"]["speed"] == 1.06
    assert used == ["am_michael", "af_heart", "am_michael", "af_heart"]


def test_long_test_and_fixed_voices_are_left_alone():
    done = [_s(1, at="2026-12-23")]
    for kw in ({"format": "long"}, {"test": True}, {"voice_fixed": True}):
        assert pick_voice(_s(2, **kw), done, B)["id"] == "af_heart"
    # and their renders do not shift the rotation
    noise = [_s(3, "am_michael", at="2026-12-24", format="long"), _s(4, "am_michael", at="2026-12-24", test=True),
             _s(6, "am_michael", at="2026-12-24", voice_fixed=True)]
    assert pick_voice(_s(5), done + noise, B)["id"] == "am_michael"


def test_rerender_keeps_its_voice():
    assert pick_voice(_s(2, "am_michael", at="2026-12-24"), [_s(1, "am_michael", at="2026-12-25")], B)["id"] == "am_michael"


def test_repo_config_and_stats_feature():
    assert brand()["voice_rotation"] == ["af_heart", "am_michael"]
    assert features(_s(1, "am_michael"))["voice"] == "am_michael"
