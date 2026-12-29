"""Narration with Kokoro-82M (Apache 2.0) via kokoro-onnx, plus word timings.

Kokoro-onnx returns audio only, so word timings are derived:
  1. each sentence is synthesised separately (exact sentence boundaries),
  2. inside a sentence, internal pauses (commas, dashes) are matched to the
     longest silent gaps found in the audio,
  3. words inside each pause-free span are timed by phoneme-length weights.
Optionally refined with faster-whisper word timestamps when available (CI).
"""
from __future__ import annotations

import re
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

from .config import MODELS
from .numbers import spell_numbers
from .pronounce import phonemes

SR = 24000
MODEL_URLS = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}


def ensure_models() -> tuple[Path, Path]:
    MODELS.mkdir(parents=True, exist_ok=True)
    for name, url in MODEL_URLS.items():
        dst = MODELS / name
        if not dst.exists() or dst.stat().st_size < 1_000_000:
            print(f"[tts] downloading {name}")
            tmp = dst.with_suffix(".part")
            urllib.request.urlretrieve(url, tmp)
            tmp.replace(dst)
    return MODELS / "kokoro-v1.0.onnx", MODELS / "voices-v1.0.bin"


_kokoro = None


def engine():
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro

        m, v = ensure_models()
        _kokoro = Kokoro(str(m), str(v))
    return _kokoro


SENT_RE = re.compile(r"(?<=[.!?])\s+")


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in SENT_RE.split(text.strip()) if s.strip()]


def speakable(text: str) -> str:
    """Normalise text for TTS only (captions keep the original words)."""
    t = spell_numbers(text)  # before dashes go: 1914–1918 is a range
    t = t.replace("—", ", ").replace("–", ", ")
    t = re.sub(r"\bK\. ", "K ", t)
    return t


def _weights(words: list[str]) -> np.ndarray:
    w = []
    for x in words:
        core = re.sub(r"[^A-Za-z0-9]", "", spell_numbers(x))  # digits weigh what they take to say
        n = max(1.0, len(core) * 0.9 + sum(core.lower().count(v) for v in "aeiouy") * 0.6)
        w.append(n)
    return np.array(w, dtype=float)


def _silences(y: np.ndarray, min_len=0.07, thresh_db=-38.0) -> list[tuple[float, float]]:
    hop = int(0.01 * SR)
    frames = len(y) // hop
    if frames == 0:
        return []
    e = np.array([np.sqrt(np.mean(y[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(frames)])
    db = 20 * np.log10(e / (np.max(e) + 1e-9))
    quiet = db < thresh_db
    out, start = [], None
    for i, q in enumerate(quiet):
        if q and start is None:
            start = i
        if (not q or i == frames - 1) and start is not None:
            end = i
            if (end - start) * 0.01 >= min_len:
                out.append((start * 0.01, end * 0.01))
            start = None
    return out


def _trim(y: np.ndarray, thresh=0.01) -> np.ndarray:
    idx = np.where(np.abs(y) > thresh)[0]
    if len(idx) == 0:
        return y
    a = max(0, idx[0] - int(0.02 * SR))
    b = min(len(y), idx[-1] + int(0.06 * SR))
    return y[a:b]


def synth_sentence(text: str, voice: str, speed: float, say: dict | None = None) -> tuple[np.ndarray, list[dict]]:
    y, sr = engine().create(phonemes(speakable(text), say), voice=voice, speed=speed, is_phonemes=True)
    assert sr == SR
    y = _trim(np.asarray(y, dtype=np.float32))
    dur = len(y) / SR
    words = text.split()
    # internal pause points: words ending with , ; : or followed by a dash
    pause_after = [i for i, w in enumerate(words[:-1]) if re.search(r"[,;:—–]$", w)]
    sil = [s for s in _silences(y) if 0.15 < s[0] < dur - 0.15]
    sil = sorted(sorted(sil, key=lambda s: s[1] - s[0], reverse=True)[: len(pause_after)])
    anchors = []  # (word_index_after_which_pause, t_start, t_end)
    if len(sil) == len(pause_after):
        anchors = [(pause_after[i], sil[i][0], sil[i][1]) for i in range(len(sil))]
    # spans between anchors
    spans, w0, t0 = [], 0, 0.0
    for wi, ps, pe in anchors:
        spans.append((w0, wi + 1, t0, ps))
        w0, t0 = wi + 1, pe
    spans.append((w0, len(words), t0, dur))
    timed = []
    for a, b, ta, tb in spans:
        ws = words[a:b]
        if not ws:
            continue
        wt = _weights(ws)
        edges = ta + np.concatenate([[0], np.cumsum(wt)]) / wt.sum() * (tb - ta)
        for k, w in enumerate(ws):
            timed.append({"w": w, "s": float(edges[k]), "e": float(edges[k + 1])})
    return y, timed


def narrate(scenes: list[dict], voice: str, speed: float, out_wav: Path,
            sentence_gap=0.28, scene_gap=0.34, lead_in=0.12, end_gap=0.6,
            say: dict | None = None) -> dict:
    """Synthesise all scenes; returns timings for scenes and words."""
    chunks, words, scene_t = [], [], []
    t = lead_in
    chunks.append(np.zeros(int(lead_in * SR), dtype=np.float32))
    for si, sc in enumerate(scenes):
        start = t
        sents = split_sentences(sc["narration"])
        for k, s in enumerate(sents):
            y, timed = synth_sentence(s, voice, speed, say)
            for w in timed:
                words.append({"w": w["w"], "s": round(t + w["s"], 3), "e": round(t + w["e"], 3), "scene": si})
            chunks.append(y)
            t += len(y) / SR
            gap = sentence_gap if k < len(sents) - 1 else (scene_gap if si < len(scenes) - 1 else end_gap)
            chunks.append(np.zeros(int(gap * SR), dtype=np.float32))
            t += gap
        scene_t.append({"start": round(start, 3), "end": round(t, 3)})
    audio = np.concatenate(chunks)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out_wav, audio, SR)
    unheard = refine_with_whisper(out_wav, words)
    return {"duration": round(len(audio) / SR, 3), "scenes": scene_t, "words": words, "unheard": unheard}


def refine_with_whisper(wav: Path, words: list[dict]) -> list[str] | None:
    """If faster-whisper is installed, snap word times to its timestamps.
    Returns the words it did not hear as written (None if it could not listen)."""
    import os
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except Exception as e:
        print(f"[tts] faster-whisper unavailable ({e}); using heuristic timings")
        return None
    import difflib

    try:
        model = WhisperModel("base.en", device="cpu", compute_type="int8")
        import subprocess, tempfile
        tmp = Path(tempfile.mkdtemp()) / "a16k.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-ar", "16000", "-ac", "1", str(tmp)], check=True)
        segs, _ = model.transcribe(str(tmp), word_timestamps=True, language="en")
        hw = [w for s in segs for w in (s.words or [])]
    except Exception as e:  # network or model problems: keep heuristic timings
        print(f"[tts] whisper refinement skipped: {e}")
        return None
    norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
    a = [norm(w["w"]) for w in words]
    b = [norm(w.word) for w in hw]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    n = 0
    matched: set[int] = set()
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            ww, hh = words[blk.a + k], hw[blk.b + k]
            ww["s"], ww["e"] = round(hh.start, 3), round(hh.end, 3)
            matched.add(blk.a + k)
            n += 1
    _repair(words, matched)
    unheard = [w["w"] for i, w in enumerate(words) if i not in matched]
    print(f"[tts] whisper aligned {n}/{len(words)} words; not heard as written: {unheard}")
    return unheard


def _repair(words: list[dict], matched: set[int]) -> None:
    """Unmatched words keep heuristic times that can clash with whisper-aligned neighbours.
    Re-time every run of unmatched words evenly between the surrounding aligned words,
    then force strictly non-decreasing starts and end >= start."""
    n = len(words)
    i = 0
    while i < n:
        if i in matched:
            i += 1
            continue
        j = i
        while j < n and j not in matched:
            j += 1
        lo = words[i - 1]["e"] if i > 0 else words[i]["s"]
        hi = words[j]["s"] if j < n else max(words[j - 1]["e"], lo + 0.2 * (j - i))
        step = max(0.05, (hi - lo) / (j - i))
        for k in range(i, j):
            words[k]["s"] = round(lo + (k - i) * step, 3)
            words[k]["e"] = round(lo + (k - i + 1) * step, 3)
        i = j
    for k in range(1, n):
        if words[k]["s"] < words[k - 1]["s"]:
            words[k]["s"] = words[k - 1]["s"]
        if words[k]["e"] < words[k]["s"]:
            words[k]["e"] = words[k]["s"] + 0.05
