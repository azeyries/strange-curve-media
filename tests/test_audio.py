import numpy as np
import soundfile as sf

from pipeline.audio import SR, _load_voice


def test_voice_resample_keeps_pitch_and_adds_no_fizz(tmp_path):
    sr = 24000
    t = np.arange(sr) / sr
    x = 0.3 * np.sin(2 * np.pi * 200 * t) + 0.1 * np.sin(2 * np.pi * 9000 * t)
    sf.write(tmp_path / "v.wav", x, sr, subtype="FLOAT")
    y = _load_voice(tmp_path / "v.wav")
    assert len(y) == SR
    assert abs(np.abs(y).max() - np.abs(x).max()) < 0.01
    p = np.abs(np.fft.rfft(y)) ** 2
    f = np.fft.rfftfreq(len(y), 1 / SR)
    assert f[p.argmax()] == 200
    assert p[f > 12100].sum() / p.sum() < 1e-6
