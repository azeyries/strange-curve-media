"""Last proofread before a video goes public (owner, 29 Dec 2026).

Everything a viewer can read or hear is read by the editor, then signed. The signature is a fingerprint of
that text: change one letter afterwards and pipeline/publish/run.py refuses to post until it is read again.
It also refuses a video that was recorded from older text than the script now holds.

  python -m pipeline.proofread SC-0046             # show all public text and what looks wrong
  python -m pipeline.proofread SC-0046 --sign      # after reading it: sign (refused while something is wrong)
  python -m pipeline.proofread --unsigned          # unposted videos that nobody has signed

Imports only the standard library at load time, because the publish workflow installs nothing.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys

from .config import SCRIPTS, load_json, save_json
from .numbers import spell_numbers

BRITISH = {"metre": "meter", "metres": "meters", "centimetre": "centimeter", "centimetres": "centimeters", "kilometres": "kilometers",
           "colour": "color", "colours": "colors", "fibre": "fiber", "fibres": "fibers", "modelled": "modeled", "tonnes": "tons",
           "grey": "gray", "favour": "favor", "neighbour": "neighbor", "neighbours": "neighbors", "centre": "center", "theatre": "theater"}


def on_video(s: dict) -> list[tuple[str, str]]:
    """What is spoken or burned into the picture: changing it needs a new render."""
    out = [("disclaimer source", s.get("source_label") or "")]
    for i, sc in enumerate(s["scenes"]):
        st = sc.get("stat") or {}
        out += [(f"scene {i} narration", sc.get("narration") or ""), (f"scene {i} headline", sc.get("headline") or ""),
                (f"scene {i} number", f'{st.get("prefix", "")}{st.get("value", "")}{st.get("suffix", "")} {st.get("label", "")}' if st else ""),
                (f"scene {i} chips", json.dumps(sc["chips"], ensure_ascii=False) if sc.get("chips") else "")]
        out += [(f"scene {i} photo label", sh.get("label") or "") for sh in sc.get("shots", [])]
    out.append(("say", json.dumps(s["say"], ensure_ascii=False, sort_keys=True) if s.get("say") else ""))
    return [(k, v) for k, v in out if v]


def in_post(s: dict) -> list[tuple[str, str]]:
    """Titles, descriptions and captions around the video."""
    out = [("title", s.get("title", "")), ("thumbnail", s.get("thumbnail_text") or "")]
    out += [("chapter", sc["chapter"]) for sc in s["scenes"] if sc.get("chapter")]
    out += [(f"{p} {k}", v) for p, c in s.get("platform_copy", {}).items() for k, v in c.items() if isinstance(v, str)]
    return [(k, v) for k, v in out if v]


def _print(rows: list) -> str:
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()[:16]


def video_print(s: dict) -> str:
    return _print(on_video(s))


def full_print(s: dict) -> str:
    return _print(on_video(s) + in_post(s))


def signed(s: dict) -> bool:
    return s.get("proofread", {}).get("text") == full_print(s)


def blockers(s: dict, report: dict) -> list[str]:
    """Why this video may not be posted yet."""
    out = []
    if not signed(s):
        out.append("text not proofread since it last changed (python -m pipeline.proofread)")
    if report.get("text") and report["text"] != video_print(s):
        out.append("the video was recorded from older text, render it again")
    return out


def mistakes(s: dict) -> list[str]:
    out = []
    for where, text in on_video(s) + in_post(s):
        if where == "say":
            continue
        t = re.sub(r"https?://\S+|doi:\S+|#\w+", "", text)
        for m in re.finditer(r"\b([A-Za-z]+) \1\b", t):
            if m[1].lower() not in ("had", "that"):
                out.append(f'{where}: "{m[0]}" repeats a word')
        if re.search(r"[^\s.]  +\S| [,;!?]|\bTODO\b|\bTBD\b|\?\?|\bXXX\b", t):
            out.append(f"{where}: stray spacing, punctuation or placeholder")
        if t.count("(") != t.count(")"):
            out.append(f"{where}: bracket not closed")
        if where != "disclaimer source" and "narration" not in where and "description" not in where:
            continue
        for w in re.findall(r"[A-Za-z]+", t):
            if w.lower() in BRITISH:
                out.append(f'{where}: British spelling "{w}", use "{BRITISH[w.lower()]}"')
    return out


def loose_numbers(s: dict) -> list[str]:
    """Numbers on screen or in the post that neither the narration nor a source mentions."""
    norm = lambda x: re.sub(r"[-,]", " ", spell_numbers(x)).lower()
    known = norm(" ".join(sc.get("narration") or "" for sc in s["scenes"]) + " " + json.dumps(s.get("sources", []), ensure_ascii=False))
    out = []
    for where, text in on_video(s) + in_post(s):
        if where == "say" or "narration" in where:
            continue
        for n in re.findall(r"(?<![\w.])\d[\d,]*(?:\.\d+)?", re.sub(r"https?://\S+|doi:\S+|arXiv:\S+", "", text.split("\n\nSource")[0])):
            n = n.rstrip(",")
            if norm(n).strip() not in known and n.replace(",", "") not in known.replace(",", ""):
                out.append(f"{where}: {n}")
    return sorted(set(out))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--sign", action="store_true")
    ap.add_argument("--unsigned", action="store_true")
    a = ap.parse_args(argv)
    if a.unsigned:
        from .publish.common import already_published
        for p in sorted(SCRIPTS.glob("SC-*.json")):
            s = load_json(p)
            need = ["youtube"] if s.get("format") == "long" else ["youtube", "facebook"]
            if s["status"] in ("approved", "produced", "published") and not s.get("test") and not signed(s) and not all(already_published(s["id"], x) for x in need):
                print(s["id"], s["title"])
        return 0
    bad = 0
    for i in a.ids:
        p = SCRIPTS / f"{i}.json"
        s = load_json(p)
        wrong = mistakes(s)
        if not a.sign:
            print(f"== {i}")
            for where, text in on_video(s) + in_post(s):
                print(f"[{where}] {text}")
            for x in loose_numbers(s):
                print(f"CHECK number not in narration or sources: {x}")
        for x in wrong:
            print(f"{i} FIX {x}")
        if wrong:
            bad += 1
        elif a.sign:
            mark = {"text": full_print(s), "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
            s.pop("proofread", None)
            new = {}
            for k, v in s.items():  # kept away from the end of the file, where the render and publish jobs write
                if k == "scenes":
                    new["proofread"] = mark
                new[k] = v
            save_json(p, new)
            print(f"{i} signed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
