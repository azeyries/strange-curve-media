import re

import pytest

from pipeline.config import SCRIPTS, load_json
from pipeline.numbers import spell_numbers
from pipeline.tts import _weights, speakable

CASES = {
    "In 1969, it": "In nineteen sixty-nine, it",
    "in 1907.": "in nineteen oh seven.",
    "in 1900,": "in nineteen hundred,",
    "in 2000 and 2009": "in two thousand and two thousand nine",
    "in 2010, then 2026.": "in twenty ten, then twenty twenty-six.",
    "between 1404 and 1438.": "between fourteen oh four and fourteen thirty-eight.",
    "in 1066": "in ten sixty-six",
    "the 1630s, the 1900s": "the sixteen thirties, the nineteen hundreds",
    "into the 2030s.": "into the twenty thirties.",
    "the '60s": "the sixties",
    "from 1914-1918": "from nineteen fourteen to nineteen eighteen",
    "1914–18": "nineteen fourteen to eighteen",
    "March 18th, 1990.": "March eighteenth, nineteen ninety.",
    "the 1st, 2nd, 3rd, 12th, 20th, 21st and 100th": "the first, second, third, twelfth, twentieth, twenty-first and one hundredth",
    "13,000 events": "thirteen thousand events",
    "about 507,000 gold bars": "about five hundred seven thousand gold bars",
    "1,700 barrels": "one thousand seven hundred barrels",
    "1500 people": "one thousand five hundred people",
    "2000 miles": "two thousand miles",
    "1,234,567": "one million two hundred thirty-four thousand five hundred sixty-seven",
    "28.": "twenty-eight.",
    "3.8 centimeters": "three point eight centimeters",
    "16.1 billion miles.": "sixteen point one billion miles.",
    "0.05 seconds": "zero point zero five seconds",
    "a 140-year-old hoax": "a one hundred forty-year-old hoax",
    "a 90-ton door": "a ninety-ton door",
    "5-10 minutes": "five to ten minutes",
    "$1, $20, $1,500": "one dollar, twenty dollars, one thousand five hundred dollars",
    "$2.5 billion": "two point five billion dollars",
    "$1.50 or $0.99": "one dollar and fifty cents or ninety-nine cents",
    "a $20 bill": "a twenty dollar bill",
    "35% of": "thirty-five percent of",
    "until 4 a.m., sealing": "until four A M, sealing",
    "9:30 and 2:05 pm": "nine thirty and two oh five P M",
    "at 6:00": "at six o'clock",
    "24/7": "twenty-four seven",
    "50 km at 60 mph": "fifty kilometers at sixty miles an hour",
    "1 km": "one kilometer",
    "-60°C": "minus sixty degrees Celsius",
    "World War II": "World War two",
    "Henry VIII and Louis XIV": "Henry the eighth and Louis the fourteenth",
    "Voyager 1": "Voyager one",
    "Apollo 11's 1969 mirror": "Apollo eleven's nineteen sixty-nine mirror",
    # left for the phonemiser, which already says these right
    "FOTON-M3 and 3D": "FOTON-M3 and 3D",
    "no numbers, I promise": "no numbers, I promise",
}



@pytest.mark.parametrize("raw", CASES)
def test_spoken_form(raw):
    assert spell_numbers(raw) == CASES[raw]


def test_no_raw_number_reaches_the_narrator_from_any_script():
    for p in SCRIPTS.glob("SC-*.json"):
        for sc in load_json(p)["scenes"]:
            left = [w for w in speakable(sc["narration"]).split() if re.search(r"(?<![A-Za-z])\d", w)]
            assert not left, (p.name, left)


def test_caption_weight_follows_what_is_said():
    w = _weights(["1977", "28", "a"])
    assert w[0] > w[1] > w[2]
