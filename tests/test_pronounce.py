import pytest

from pipeline.pronounce import agrees, phonemes, problems


def _script(text, **kw):
    return {"scenes": [{"narration": text}], **kw}


def test_two_sound_words_follow_the_script():
    s = "Engineers stacked six hundred tonnes of lead, then had to close."
    p = phonemes(s, {"tonnes of lead": "metal", "had to close": "shut"})
    assert "lˈɛd" in p and "klˈoʊz" in p


def test_same_word_twice_with_different_sounds():
    p = phonemes("Up close, it had to close.", {"Up close": "near", "had to close": "shut"})
    assert p.index("klˈoʊs") < p.index("klˈoʊz")


@pytest.mark.parametrize("text,ipa", [("The moon Io.", "ˈaɪoʊ"), ("Sagan's idea.", "sˈeɪɡənz"), ("NASA's rover.", "nˈæsəz"),
                                      ("Boston Celtics tickets", "sˈɛltɪks")])
def test_our_sounds_replace_the_guess(text, ipa):
    p = phonemes(text)
    assert ipa in p and len(p.split()) == len(text.split())


def test_problems_flags_unknown_wrong_and_ambiguous_words():
    assert "not in the dictionary" in problems(_script("Meet Xyloprax today."))[0]
    assert "two-sound word" in problems(_script("He had to close it."))[0]
    assert not problems(_script("He had to close it.", say={"had to close": "shut"}))
    assert "not a reading" in problems(_script("He had to close it.", say={"had to close": "loud"}))[0]
    assert not problems(_script("In 1969, it cost $20."))


def test_dictionary_comparison():
    assert agrees("ˈɛndʒɪn", ["EH1", "N", "JH", "AH0", "N"])
    assert not agrees("ˈiːoʊ", ["AY1", "OW0"])
    assert not agrees("mˈækeɪ", ["M", "AH0", "K", "EY1"])
