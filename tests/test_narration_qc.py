import numpy as np

from pipeline.config import brand
from pipeline.narration_qc import EXPECTED_HZ, MIN_MATCH, SR, median_pitch, worst_match


def _voice(hz=198, seconds=20):
    """Speech-like test signal: a gliding harmonic tone in syllable-length bursts."""
    t = np.arange(seconds * SR) / SR
    ph = 2 * np.pi * np.cumsum(hz * (1 + 0.08 * np.sin(2 * np.pi * 0.37 * t + 0.02 * t ** 2))) / SR
    y = sum(np.sin(k * ph) / k for k in range(1, 6))
    return 0.1 * y * (np.sin(2 * np.pi * 2.3 * t) > -0.6)


def test_pitch_tells_a_doubled_voice_apart():
    for hz in EXPECTED_HZ.values():
        assert abs(median_pitch(_voice(hz)) / hz - 1) < 0.1
        assert abs(median_pitch(_voice(hz)[::2]) / (2 * hz) - 1) < 0.1


def test_match_passes_clean_mix_and_catches_faults():
    v = _voice()
    music = 0.02 * np.sin(2 * np.pi * 110 * np.arange(len(v)) / SR)
    assert worst_match(v, 2 * v + music)[0] > MIN_MATCH
    double = np.concatenate([v[::2], np.zeros(len(v) - len(v[::2]))]) + music
    assert worst_match(v, double)[0] < MIN_MATCH
    cut = v * (np.arange(len(v)) < 0.7 * len(v)) + music
    assert worst_match(v, cut)[0] < MIN_MATCH
    assert worst_match(v, v[: int(0.7 * len(v))])[0] < MIN_MATCH  # soundtrack shorter than the narration


def test_every_rotation_voice_has_an_expected_pitch():
    assert set(brand()["voice_rotation"]) <= set(EXPECTED_HZ)
