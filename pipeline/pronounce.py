"""Make sure every word is said right before it is recorded.

espeak (inside Kokoro) guesses names and picks one sound for words that have two ("tonnes of leed").
Each narration word must be one of:
  - in agreement with the CMU American English dictionary (sounds and main stress),
  - in config/pronunciations.json: "say" gives the sounds to use, "ok" lists words that are
    already right; "sources" says where each name or rare word was looked up,
  - for two-sound words (lead, wind, close...): settled by the script's own "say" field, e.g.
    "say": {"tonnes of lead": "metal"}   (the phrase ends on the word; readings are in "two_sounds").
Anything else is a problem, and a script with problems is not rendered.

  python -m pipeline.pronounce SC-0046     # list problems and how each word would be said
"""
from __future__ import annotations

import re
import sys
from functools import lru_cache

from .config import ROOT, SCRIPTS, load_json
from .numbers import spell_numbers

WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
VOWELS = "aeiouɑæʌɔɛɚɪʊɜəɐᵻ"
ARPA = dict(AA="ɑ", AE="æ", AH="ʌ", AO="ɔ", AW="aʊ", AY="aɪ", B="b", CH="tʃ", D="d", DH="ð", EH="ɛ", ER="ɚ", EY="eɪ",
            F="f", G="ɡ", HH="h", IH="ɪ", IY="i", JH="dʒ", K="k", L="l", M="m", N="n", NG="ŋ", OW="oʊ", OY="ɔɪ", P="p",
            R="ɹ", S="s", SH="ʃ", T="t", TH="θ", UH="ʊ", UW="u", V="v", W="w", Y="j", Z="z", ZH="ʒ")
# differences between the two notations, or between ordinary American accents, that no listener would call wrong
SAME = [("ː", ""), ("ᵻ", "ɪ"), ("ɾ", "t"), ("ʔ", "t"), ("ɜɹ", "ɚ"), ("ɜ", "ɚ"), ("ɐ", "ʌ"), ("ə", "ʌ"), ("ɚɹ", "ɚ"), ("ɔ", "ɑ"),
        ("oɹ", "ɑɹ"), ("ʌɹ", "ɚ"), ("ʊɹɹ", "ʊɹ"), ("ʊɹ", "ɚ"), ("aɪɹ", "aɪɚ"), ("ɛɹ", "æɹ"), ("eɪɚ", "æɹ"), ("ŋk", "nk"),
        ("ʊ", "u"), ("tj", "t"), ("ɪ", "ʌ"), ("i", "ʌ"), ("jʌ", "ʌʌ"), ("ʌl", "l"), ("ʌn", "n"), ("ʌm", "m"),
        ("ss", "s"), ("ʌʌ", "ʌ")]


@lru_cache(maxsize=1)
def lexicon() -> dict:
    d = load_json(ROOT / "config" / "pronunciations.json")
    return {"say": {k.lower(): v for k, v in d["say"].items()}, "ok": {w.lower() for w in d["ok"]}, "two_sounds": d["two_sounds"],
            "no_source": {w.lower() for w in d["no_source"]}}


@lru_cache(maxsize=1)
def _espeak():
    from kokoro_onnx.tokenizer import Tokenizer
    return Tokenizer()


@lru_cache(maxsize=None)
def phonemize(text: str) -> str:
    return _espeak().phonemize(text, "en-us")


@lru_cache(maxsize=1)
def _cmu() -> dict:
    import cmudict
    return cmudict.dict()


def _fold(p: str) -> str:
    p = re.sub("[ˈˌ ]", "", p)
    p = re.sub("^ɛ(?=k|ɡz|sk|nt)", "ɪ", p)  # explain, exact, escape, entire
    for a, b in SAME:
        p = p.replace(a, b)
    return p


def _stress(p: str) -> tuple[int, int | None]:
    """(number of vowels, which one carries the main stress)"""
    p = re.sub("aɪ|aʊ", "a", p).replace("ɔɪ", "ɔ").replace("eɪ", "e").replace("oʊ", "o")
    n, hit, due = 0, None, False
    for ch in p:
        if ch == "ˈ":
            due = True
        elif ch in VOWELS:
            if due:
                hit, due = n, False
            n += 1
    return n, hit


def agrees(ipa: str, arpa: list[str]) -> bool:
    if _fold(ipa) != _fold("".join(ARPA[x.rstrip("012")] for x in arpa)):
        return False
    n, at = _stress(ipa)
    marks = [x[-1] for x in arpa if x[-1].isdigit()]
    # a syllable counted differently (fire, family) makes positions incomparable; secondary stress may lead (overnight)
    return at is None or n != len(marks) or marks[at] != "0"


def _norm(w: str) -> str:
    return w.lower().replace("’", "'")


def known(word: str) -> str | None:
    """Sounds from the "say" list; "Sagan's" follows from "Sagan"."""
    say, w = lexicon()["say"], _norm(word)
    if w in say:
        return say[w]
    if w.endswith("'s") and w[:-2] in say:
        b = say[w[:-2]]
        return b + ("ᵻz" if re.search("[szʃʒ]$", b) else "s" if re.search("[ptkfθ]$", b) else "z")
    return None


def _targets(text: str, say: dict) -> list[tuple[int, int, str, list[str]]]:
    """(start, end, sounds, what espeak may have said instead) for each word whose sounds we set."""
    two, out = lexicon()["two_sounds"], []
    settled = {}
    for phrase, reading in say.items():
        for m in re.finditer(rf"(?<!\w){re.escape(spell_numbers(phrase))}(?!\w)", text, re.I):
            last = list(WORD.finditer(m[0]))[-1]
            settled[m.start() + last.start()] = reading
    for m in WORD.finditer(text):
        w = _norm(m[0])
        if w in two and m.start() in settled:
            out.append((m.start(), m.end(), two[w][settled[m.start()]], [*two[w].values(), phonemize(m[0])]))
        elif known(m[0]):
            out.append((m.start(), m.end(), known(m[0]), [phonemize(m[0])]))
    return out


def phonemes(text: str, say: dict | None = None) -> str:
    """Sounds for one (already number-free) sentence, with our corrections put in."""
    out, targets = phonemize(text), _targets(text, say or {})
    by_word: dict[str, list] = {}
    for t in targets:
        by_word.setdefault(_norm(text[t[0]:t[1]]), []).append(t)
    for w, ts in by_word.items():
        alts = "|".join(sorted({re.escape(a) for t in ts for a in t[3]}, key=len, reverse=True))
        hits = list(re.finditer(rf"(?<!\w)(?:{alts})(?!\w)", out))
        if len(hits) != len(ts) or len(ts) != sum(_norm(x) == w for x in WORD.findall(text)):
            return _pieces(text, targets)
        for h, t in reversed(list(zip(hits, ts))):
            out = out[: h.start()] + t[2] + out[h.end():]
    return out


def _pieces(text: str, targets: list) -> str:
    """espeak ran words together, so say the parts around each corrected word separately."""
    def between(chunk: str) -> str:
        if not chunk.strip():
            return chunk
        return (" " if chunk[0].isspace() else "") + phonemize(chunk) + (" " if chunk[-1].isspace() else "")

    out, at = "", 0
    for s, e, ipa, _ in targets:
        out += between(text[at:s]) + ipa
        at = e
    return out + between(text[at:])


def problems(script: dict) -> list[str]:
    from .tts import speakable, split_sentences

    lex, out, seen = lexicon(), [], set()
    say = script.get("say", {})
    for phrase, reading in say.items():
        w = _norm(WORD.findall(phrase)[-1])
        if reading not in lex["two_sounds"].get(w, {}):
            out.append(f'"say": "{phrase}" -> "{reading}" is not a reading of "{w}" in config/pronunciations.json')
    if out:
        return out
    for sc in script.get("scenes", []):
        for sent in map(speakable, split_sentences(sc["narration"])):
            done = {t[0] for t in _targets(sent, say)}
            for m in WORD.finditer(sent):
                w = _norm(m[0])
                if script.get("status") == "approved" and re.sub("'s$", "", w) in lex["no_source"]:
                    out.append(f'"{m[0]}": no source for how this name is said; find one or write around the name')
                if m.start() in done or w in lex["ok"]:
                    continue
                if w in lex["two_sounds"]:
                    before = " ".join(sent[: m.end()].split()[-3:])
                    out.append(f'"{before}": two-sound word, add "say" to the script with one of {list(lex["two_sounds"][w])}')
                elif w not in seen:
                    seen.add(w)
                    base = w[:-2] if w.endswith("'s") else w
                    ipa, dict_ = phonemize(m[0]), _cmu().get(w)
                    if not dict_ and base in _cmu():  # possessives follow their noun
                        dict_, ipa = _cmu()[base], phonemize(m[0][:-2])
                    if not dict_:
                        out.append(f'"{m[0]}" would be said {ipa}: not in the dictionary, check it')
                    elif not any(agrees(ipa, a) for a in dict_):
                        out.append(f'"{m[0]}" would be said {ipa}: dictionary has {" ".join(dict_[0])}')
    return out


def main() -> int:
    ids = sys.argv[1:] or [p.stem for p in sorted(SCRIPTS.glob("SC-*.json"))]
    bad = 0
    for i in ids:
        for p in problems(load_json(SCRIPTS / f"{i}.json")):
            bad += 1
            print(f"{i}: {p}")
    print(f"checked {len(ids)} scripts, {bad} words to settle")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
