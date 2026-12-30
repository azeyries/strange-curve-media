import copy

from pipeline import proofread as P

S = {"title": "A title", "scenes": [{"narration": "It fell in 1908.", "headline": "BOOM"}], "sources": [],
     "platform_copy": {"youtube": {"title": "A title #shorts", "description": "It fell in 1908."}}}


def _signed(s):
    s = copy.deepcopy(s)
    s["proofread"] = {"text": P.full_print(s)}
    return s


def test_only_unchanged_signed_text_may_post():
    assert P.blockers(S, {})
    s = _signed(S)
    assert not P.blockers(s, {"text": P.video_print(s)})
    s["platform_copy"]["youtube"]["title"] = "A titel #shorts"
    assert "not proofread" in P.blockers(s, {})[0]


def test_video_recorded_from_older_text_is_blocked():
    old = P.video_print(S)
    s = copy.deepcopy(S)
    s["scenes"][0]["narration"] = "It fell in 1909."
    assert "older text" in P.blockers(_signed(s), {"text": old})[0]


def test_mistakes():
    s = copy.deepcopy(S)
    s["scenes"][0]["narration"] = "It was the the end, 30 metres down (really."
    found = " ".join(P.mistakes(s))
    assert "the the" in found and "meters" in found and "bracket" in found
    assert not P.mistakes(S)


def test_loose_numbers():
    s = copy.deepcopy(S)
    s["scenes"][0]["headline"] = "BOOM, 1909"
    assert P.loose_numbers(s) == ["scene 0 headline: 1909"]
    assert not P.loose_numbers(S)
