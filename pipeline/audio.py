"""Original procedural music bed + sound design + final mix. No licensed audio is used,
so there is no copyright or Content ID risk from music."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000

MOODS = {
    # pillar mood: bpm, chord roots (semitones from A2=110Hz), chord qualities, brightness
    "science": {"bpm": 96, "roots": [5, 0, 9, 7], "q": ["maj7", "maj7", "m7", "add9"], "bright": 0.9},
    "mysteries": {"bpm": 84, "roots": [0, 8, 3, 10], "q": ["m", "maj", "maj", "maj"], "bright": 0.55},
    "money": {"bpm": 104, "roots": [0, 5, 8, 7], "q": ["m7", "m7", "maj7", "7"], "bright": 0.75},
}
QUAL = {"maj": [0, 4, 7], "m": [0, 3, 7], "maj7": [0, 4, 7, 11], "m7": [0, 3, 7, 10], "7": [0, 4, 7, 10], "add9": [0, 4, 7, 14]}


def _rng(seed: int):
    return np.random.default_rng(seed)


def _env(n, a, r):
    e = np.ones(n)
    na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def music(duration: float, pillar: str, seed: int = 1) -> np.ndarray:
    m = MOODS.get(pillar, MOODS["science"])
    n = int(duration * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    beat = 60 / m["bpm"]
    bar = beat * 4
    chord_len = bar * 2
    rng = _rng(seed)
    # pad
    for ci in range(int(duration / chord_len) + 1):
        root = m["roots"][ci % len(m["roots"])]
        ivs = QUAL[m["q"][ci % len(m["q"])]]
        s0, s1 = int(ci * chord_len * SR), min(n, int((ci + 1) * chord_len * SR + 0.6 * SR))
        if s0 >= n:
            break
        tt = t[s0:s1] - t[s0]
        seg = np.zeros((s1 - s0, 2))
        for iv in ivs:
            f = 220 * 2 ** ((root + iv) / 12)
            for ch, det in ((0, -0.12), (1, 0.12)):
                tone = np.zeros_like(tt)
                for h in range(1, 7):
                    tone += np.sin(2 * np.pi * f * h * (1 + det / 100) * tt + h) / (h ** (2.2 - m["bright"]))
                seg[:, ch] += tone
        seg *= _env(len(tt), 1.2, 1.0)[:, None] * 0.05
        out[s0:s1] += seg
        # sub bass
        fb = 55 * 2 ** (root / 12)
        out[s0:s1] += (np.sin(2 * np.pi * fb * tt) * _env(len(tt), 0.3, 0.8) * 0.10)[:, None]
    # pulse: soft kick on beats + ticks on 8ths, with sidechain on pad
    sc = np.ones(n)
    kick_len = int(0.25 * SR)
    kt = np.arange(kick_len) / SR
    kick = np.sin(2 * np.pi * (45 + 90 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 14) * 0.5
    tick_len = int(0.05 * SR)
    tick = rng.standard_normal(tick_len) * np.exp(-np.arange(tick_len) / SR * 120) * 0.05
    tick = tick - np.convolve(tick, np.ones(8) / 8, mode="same")  # crude highpass
    intro = 2 * bar  # pulse enters after intro
    b = 0
    while b * beat < duration:
        s = int(b * beat * SR)
        if b * beat >= intro * 0.5:
            e = min(n, s + kick_len)
            out[s:e] += kick[: e - s, None]
            dip = 1 - 0.55 * np.exp(-np.arange(e - s) / SR * 9)
            sc[s:e] = np.minimum(sc[s:e], dip)
        for half in (0, 0.5):
            s2 = int((b + half) * beat * SR)
            if s2 + tick_len < n and b * beat >= intro:
                out[s2:s2 + tick_len, 0] += tick * (0.8 if half else 0.5)
                out[s2:s2 + tick_len, 1] += tick * (0.5 if half else 0.8)
        b += 1
    out *= sc[:, None] ** 0.8
    out *= _env(n, 0.05, 1.5)[:, None]
    return out


def whoosh(seed=0, length=0.45) -> np.ndarray:
    rng = _rng(seed)
    nn = int(length * SR)
    x = rng.standard_normal(nn)
    env = np.sin(np.linspace(0, np.pi, nn)) ** 2
    # sweep a moving-average filter to fake a band sweep
    y = np.zeros(nn)
    win = np.linspace(40, 4, nn).astype(int)
    cs = np.concatenate([[0], np.cumsum(x)])
    for i in range(nn):
        w = win[i]
        a = max(0, i - w)
        y[i] = (cs[i + 1] - cs[a]) / (i + 1 - a)
    y = y / (np.abs(y).max() + 1e-9) * env * 0.35
    pan = np.linspace(-0.6, 0.6, nn)
    return np.stack([y * (1 - pan) / 1.6, y * (1 + pan) / 1.6], axis=1)


def impact(length=1.4) -> np.ndarray:
    nn = int(length * SR)
    tt = np.arange(nn) / SR
    boom = np.sin(2 * np.pi * (38 + 70 * np.exp(-tt * 9)) * tt) * np.exp(-tt * 3.2)
    noise = _rng(5).standard_normal(nn) * np.exp(-tt * 18) * 0.15
    y = (boom * 0.8 + noise) * 0.7
    return np.stack([y, y], axis=1)


def pop(length=0.12) -> np.ndarray:
    nn = int(length * SR)
    tt = np.arange(nn) / SR
    y = np.sin(2 * np.pi * (900 - 500 * tt / length) * tt) * np.exp(-tt * 45) * 0.25
    return np.stack([y, y], axis=1)


def _place(bus, clip, at):
    s = int(at * SR)
    if s >= len(bus) or s < 0:
        return
    e = min(len(bus), s + len(clip))
    bus[s:e] += clip[: e - s]


def mix(voice_wav: Path, out_wav: Path, duration: float, pillar: str, cuts: list[float],
        stats: list[float], seed: int = 1, music_db=-17.0, duck_db=-11.0) -> dict:
    v, sr = sf.read(voice_wav, dtype="float32")
    if v.ndim > 1:
        v = v.mean(axis=1)
    # resample voice 24k -> 48k
    if sr != SR:
        idx = np.arange(int(len(v) * SR / sr)) * sr / SR
        v = np.interp(idx, np.arange(len(v)), v)
    n = int(duration * SR)
    voice = np.zeros(n)
    voice[: min(n, len(v))] = v[:n]
    mus = music(duration, pillar, seed)
    # ducking envelope from voice RMS (attack 30ms, release 300ms)
    hop = 480
    rms = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, mode="same"))
    talking = (rms > 0.01).astype(float)
    env = np.zeros_like(talking)
    a_up, a_dn = np.exp(-1 / (0.03 * SR)), np.exp(-1 / (0.3 * SR))
    acc = 0.0
    step = 64
    for i in range(0, n, step):
        tgt = talking[i]
        coef = a_up ** step if tgt > acc else a_dn ** step
        acc = tgt + (acc - tgt) * coef
        env[i:i + step] = acc
    gain = 10 ** ((music_db + duck_db * env) / 20)
    bus = mus * gain[:, None]
    sfx = np.zeros((n, 2))
    _place(sfx, impact(), 0.0)
    for k, c in enumerate(cuts):
        _place(sfx, whoosh(seed + k), max(0, c - 0.22))
    for s in stats:
        _place(sfx, pop(), s)
    bus += sfx * 0.55
    bus += np.stack([voice, voice], axis=1) * 0.95
    raw = out_wav.with_suffix(".raw.wav")
    sf.write(raw, np.clip(bus, -1, 1).astype(np.float32), SR)
    # loudness normalise to -14 LUFS, true peak -1.5 dBTP (platform targets)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                    "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), str(out_wav)], check=True)
    raw.unlink(missing_ok=True)
    return {"music": f"procedural ({pillar})", "sfx": len(cuts) + len(stats) + 1}
