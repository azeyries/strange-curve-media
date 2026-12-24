"""Catches narration faults nobody would hear before auto-publish: wrong pitch, wrong speed, or a voice
that cuts out early (test video LF-0001 played at double speed and went silent halfway, yet passed QC)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

SR = 8000  # plenty for pitch and waveform matching
# Median pitch of each narrator in Hz, measured Dec 2026. Add a line when a voice joins the rotation.
EXPECTED_HZ = {"af_heart": 198, "am_michael": 116}
PITCH_TOL = 0.2
MIN_MATCH = 0.6
WINDOW_S = 4.0
MAX_LAG_S = 0.1


def load(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(float)


def median_pitch(y: np.ndarray, lo=65, hi=500, max_s=60) -> float | None:
    """Median pitch over voiced 50 ms frames (normalised autocorrelation)."""
    y = y[: max_s * SR]
    n, out = int(0.05 * SR), []
    gate = 0.3 * np.sqrt(np.mean(y ** 2)) if len(y) else 0
    a, b = SR // hi, SR // lo
    win = np.hanning(n)
    wac = np.fft.irfft(np.abs(np.fft.rfft(win, 2 * n)) ** 2)[: b + 1]
    for s in range(0, len(y) - n, n):
        x = y[s:s + n]
        if np.sqrt(np.mean(x ** 2)) <= gate:
            continue
        ac = np.fft.irfft(np.abs(np.fft.rfft((x - x.mean()) * win, 2 * n)) ** 2)[: b + 1]
        r = ac / ac[0] * wac[0] / wac
        seg = r[a:b + 1]
        if seg.max() < 0.6:
            continue
        # first strong peak, so a multiple of the true period is not picked
        k = next(i for i in range(len(seg)) if seg[i] >= 0.85 * seg.max()
                 and (i == 0 or seg[i] >= seg[i - 1]) and (i == len(seg) - 1 or seg[i] >= seg[i + 1]))
        out.append(SR / (a + k))
    return float(np.median(out)) if len(out) >= 10 else None


def worst_match(voice: np.ndarray, final: np.ndarray) -> tuple[float, float]:
    """Lowest waveform correlation between the narration and the finished soundtrack, and where (s).
    Every window with speech must line up; a wrong speed or a missing voice drops it to about 0."""
    w, lag = int(WINDOW_S * SR), int(MAX_LAG_S * SR)
    level = np.sqrt(np.mean(voice ** 2))
    worst = (1.0, 0.0)
    starts = list(range(0, max(1, len(voice) - w), w)) + [max(0, len(voice) - w)]
    for s in starts:
        v = voice[s:s + w]
        if np.sqrt(np.mean(v ** 2)) < 0.3 * level:
            continue
        f = np.zeros(len(v) + 2 * lag)
        a, b = max(0, s - lag), min(len(final), s + len(v) + lag)
        if b > a:
            f[a - (s - lag): a - (s - lag) + b - a] = final[a:b]
        n = len(f) + len(v)
        cc = np.fft.irfft(np.fft.rfft(f, n) * np.conj(np.fft.rfft(v, n)), n)[: 2 * lag + 1]
        e = np.concatenate([[0], np.cumsum(f ** 2)])
        energy = e[len(v): len(v) + 2 * lag + 1] - e[: 2 * lag + 1]
        r = float(np.max(cc / np.sqrt(np.maximum(energy, 1e-9) * np.sum(v ** 2))))
        if r < worst[0]:
            worst = (r, s / SR)
    return worst


def check(voice_wav: Path, video: Path, voice_id: str) -> list[tuple[str, bool, str]]:
    """(check, ok, detail) rows for qc.check_video."""
    voice, final = load(voice_wav), load(video)
    if not len(voice) or not np.any(voice):
        return [("audio.voice_present", False, "narration is silent")]
    rows = []
    hz, want = median_pitch(voice), EXPECTED_HZ.get(voice_id)
    ok = bool(hz and want and abs(hz / want - 1) <= PITCH_TOL)
    rows.append(("audio.voice_pitch", ok, f"{hz and round(hz)} Hz, expected {want or 'a value in narration_qc.EXPECTED_HZ'} for {voice_id}"))
    r, at = worst_match(voice, final)
    rows.append(("audio.voice_intact", r >= MIN_MATCH,
                 f"lowest match with the narration {r:.2f} at {at:.0f}s (needs {MIN_MATCH}); low means wrong speed or a voice that cuts out"))
    return rows
