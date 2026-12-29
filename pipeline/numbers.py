"""Spell out numbers for the narrator, the way an American narrator would say them.

Kokoro's phonemiser reads raw digits badly: 1969 -> "nineteen hundred sixty nine",
2026 -> "two thousand twenty six", 13,000 -> "thirteen, zero zero zero", $20 -> "dollar twenty",
3.8 -> "three. eight", World War II -> "World War roman two".
Captions never pass through here; they keep the digits.
"""
from __future__ import annotations

import re

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
        "fifteen sixteen seventeen eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
SCALES = [(10**12, "trillion"), (10**9, "billion"), (10**6, "million"), (1000, "thousand"), (100, "hundred")]
IRREGULAR = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth",
             "nine": "ninth", "twelve": "twelfth"}


def cardinal(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (f"-{ONES[n % 10]}" if n % 10 else "")
    for size, name in SCALES:
        if n >= size:
            rest = n % size
            return f"{cardinal(n // size)} {name}" + (f" {cardinal(rest)}" if rest else "")
    raise AssertionError(n)


def ordinal(n: int) -> str:
    head, sep, last = re.fullmatch(r"(?:(.*)([ -]))?(\w+)", cardinal(n)).groups()
    last = IRREGULAR.get(last) or (last[:-1] + "ieth" if last.endswith("y") else last + "th")
    return f"{head}{sep}{last}" if head else last


def year(n: int) -> str:
    hi, lo = divmod(n, 100)
    if n % 1000 < 10:  # 1000, 2000 to 2009
        return cardinal(n)
    if lo == 0:
        return f"{cardinal(hi)} hundred"
    return f"{cardinal(hi)} {'oh ' if lo < 10 else ''}{cardinal(lo)}"


def _plural(words: str) -> str:
    return words[:-1] + "ies" if words.endswith("y") else words + ("es" if words.endswith("x") else "s")


def _num(s: str) -> str:
    """A plain quantity: 13,000 / 3.8 / 470 / 007."""
    whole, _, frac = s.replace(",", "").partition(".")
    if len(whole) > 15 or (len(whole) > 1 and whole[0] == "0"):
        out = " ".join(ONES[int(c)] for c in whole)
    else:
        out = cardinal(int(whole or 0))
    return out + (" point " + " ".join(ONES[int(c)] for c in frac) if frac else "")


N = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
# not inside a bigger number or a code such as M3 or B-52
START, END = r"(?<![\w.,])", r"(?![\w]|[.,]\d)"
YEAR = r"(?:1\d{3}|20\d{2})"
SCALE = r"(?:thousand|million|billion|trillion)"
MONEY = {"$": ("dollar", "dollars", "cent", "cents"), "£": ("pound", "pounds", "penny", "pence"),
         "€": ("euro", "euros", "cent", "cents")}
UNITS = {"km/h": "kilometers an hour", "mph": "miles an hour", "km": "kilometers", "cm": "centimeters",
         "mm": "millimeters", "kg": "kilograms", "lbs": "pounds", "lb": "pounds", "ft": "feet",
         "Hz": "hertz", "kHz": "kilohertz", "MHz": "megahertz", "°C": "degrees Celsius",
         "°F": "degrees Fahrenheit", "°": "degrees"}
# a bare 1000-2099 is a year unless one of these follows ("1500 people")
COUNTED = (r"(?:people|men|women|children|soldiers|workers|passengers|miles?|met(?:er|re)s?|feet|foot|yards?|inch(?:es)?|"
           r"kilomet(?:er|re)s?|centimet(?:er|re)s?|tons?|tonnes?|pounds?|kilograms?|kilos?|grams?|degrees?|watts?|"
           r"volts?|hertz|years?|days?|hours?|minutes?|seconds?|weeks?|months?|dollars?|euros?|cents?|percent|times|"
           r"bars?|barrels?|pages?|islands?|ships?|trees?|stars?|galaxies|bones|species|calories|light-years?|"
           r"photos?|images?|rocks?|coins?|gallons?|lit(?:er|re)s?|acres?|copies|steps|thousand|million|billion|trillion)")
FRACTIONS = {"1/2": "one half", "1/3": "one third", "2/3": "two thirds", "1/4": "one quarter",
             "3/4": "three quarters", "24/7": "twenty-four seven", "9/11": "nine eleven"}
# single letters (I, V, X) are left alone: usually a word or a name
ROMAN = dict(zip("II III IV VI VII VIII IX XI XII XIII XIV XV XVI XVII XVIII XIX XX".split(),
                 [2, 3, 4, 6, 7, 8, 9, *range(11, 21)]))
RULERS = (r"(?:Henry|Louis|Elizabeth|Charles|George|Edward|Richard|James|William|Philip|Napoleon|Ramesses|Ramses|Rameses|"
          r"Amenhotep|Thutmose|Cleopatra|Ptolemy|Seti|Mentuhotep|Catherine|Peter|Nicholas|Alexander|Ivan|Frederick|"
          r"Wilhelm|Mary|Pius|Benedict|John Paul|Paul|Innocent|Clement|Leo|Gregory|Urban|Francis|Ferdinand|Rudolf|"
          r"Leopold|Christian|Gustav|Darius|Xerxes|Mehmed|Murad|Selim)")


def _money(m: re.Match) -> str:
    one, many, cent, cents = MONEY[m["cur"]]
    amount, scale, noun = m["n"], m["scale"], m["noun"]
    if noun:  # a $20 bill -> a twenty dollar bill
        return f"{_num(amount)}{' ' + scale if scale else ''} {one} {noun}"
    if not scale and re.search(r"\.\d\d$", amount):
        whole, c = amount.replace(",", "").split(".")
        w, c = int(whole), int(c)
        parts = [f"{cardinal(w)} {one if w == 1 else many}"] if w or not c else []
        parts += [f"{cardinal(c)} {cent if c == 1 else cents}"] if c else []
        return " and ".join(parts)
    return f"{_num(amount)} " + (f"{scale} {many}" if scale else one if amount == "1" else many)


def _clock(m: re.Match) -> str:
    h, mi, ap = int(m["h"]), int(m["m"]), m["ap"]
    out = cardinal(h)
    if mi:
        out += f" {'oh ' if mi < 10 else ''}{cardinal(mi)}"
    elif not ap:
        out += " o'clock" if 1 <= h <= 12 else " hundred"
    return out + (f" {ap[0].upper()} M" if ap else "")


def _range(m: re.Match) -> str:
    a, b = m["a"], m["b"]
    if re.fullmatch(YEAR, a) and re.fullmatch(YEAR + r"|\d\d", b):
        return f"{year(int(a))} to {year(int(b)) if len(b) == 4 else cardinal(int(b))}"
    return f"{_num(a)} to {_num(b)}"


def _unit(m: re.Match) -> str:
    name = UNITS[m["u"]]
    if m["n"] == "1":
        name = {"feet": "foot"}.get(name) or re.sub(r"^(\w+?)s\b", r"\1", name)
    return f"{_num(m['n'])} {name}"


_DOT = r"(?P<ap>[ap]\.?m\b\.?|[AP]\.?M\b\.?)"
_cur = "[" + "".join(MONEY) + "]"
_units = "|".join(re.escape(u) for u in sorted(UNITS, key=len, reverse=True))
RULES = [(re.compile(p), f) for p, f in [
    (rf"(?P<cur>{_cur})(?P<n>{N})(?:[ -](?P<scale>{SCALE})\b)?(?:[ -](?P<noun>bills?|notes?|coins?)\b)?", _money),
    (START + "(" + "|".join(FRACTIONS) + r")(?![\w/])", lambda m: FRACTIONS[m[1]]),
    (rf"{START}(?P<h>\d{{1,2}}):(?P<m>\d\d)(?![\d:])(?:\s?{_DOT})?", _clock),
    (rf"{START}(?P<h>\d{{1,2}})(?P<m>)\s?{_DOT}", lambda m: f"{cardinal(int(m['h']))} {m['ap'][0].upper()} M"),
    (rf"{START}(?P<a>{N})\s?[-–—]\s?(?P<b>{N}){END}", _range),
    (rf"{START}(?P<y>{YEAR})['’]?s\b", lambda m: _plural(year(int(m["y"])))),
    (r"(?<!\w)['’]?([2-9]0)s\b", lambda m: _plural(cardinal(int(m[1])))),
    (rf"{START}([\d,]+)(?:st|nd|rd|th)\b", lambda m: ordinal(int(m[1].replace(",", "")))),
    (rf"(?<![\w.,])(?P<n>{N})\s?(?P<u>{_units})(?!\w)", _unit),
    (rf"{START}({N})\s?%", lambda m: f"{_num(m[1])} percent"),
    (rf"{START}({YEAR}){END}(?![ -]{COUNTED}\b)", lambda m: year(int(m[1]))),
    (rf"{START}({N}){END}", lambda m: _num(m[1])),
    (rf"\b({RULERS}) ({'|'.join(sorted(ROMAN, key=len, reverse=True))})\b", lambda m: f"{m[1]} the {ordinal(ROMAN[m[2]])}"),
    (rf"(?<=[A-Za-z] )({'|'.join(sorted(ROMAN, key=len, reverse=True))})\b", lambda m: cardinal(ROMAN[m[1]])),
]]


def spell_numbers(text: str) -> str:
    t = re.sub(r"(?<![\w-])[-−](?=\d)", "minus ", text)
    for rx, f in RULES:
        t = rx.sub(f, t)
    return t
