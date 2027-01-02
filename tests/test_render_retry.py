"""A failed render is retried once and never lost; the encoded sound stays under the peak limit."""
import shutil

import numpy as np
import pytest
import soundfile as sf

from pipeline import audio, produce


def test_failed_render_is_retried_once_then_waits():
    s = {"status": "approved"}
    produce.mark(s, False)
    assert s == {"status": "qc_failed", "qc_fails": 1} and produce.can_render(s)
    produce.mark(s, False)
    assert s["qc_fails"] == 2 and not produce.can_render(s)
    s["status"] = "approved"  # the editor fixed it
    assert produce.can_render(s)
    produce.mark(s, True)
    assert s == {"status": "produced"}
    assert produce.can_render({"status": "qc_failed"})  # failed before tries were counted
    assert not produce.can_render({"status": "published"})


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_encoded_peak_is_brought_under_the_limit(tmp_path):
    rng = np.random.default_rng(1)
    x = np.clip(rng.standard_normal((48000 * 2, 2)), -1, 1) * 10 ** (-1.5 / 20)  # clipped noise overshoots in AAC
    f = tmp_path / "mix.wav"
    sf.write(f, x, 48000)
    trial = tmp_path / "before.m4a"
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), *audio.AAC, str(trial)], check=True)
    assert audio.true_peak(trial) > -1.0
    assert audio.fit_encoded_peak(f, -1.0) <= -1.0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["before.m4a", "mix.wav"]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_good_mix_is_left_alone(tmp_path):
    t = np.arange(48000) / 48000
    f = tmp_path / "mix.wav"
    sf.write(f, 0.3 * np.sin(2 * np.pi * 220 * t), 48000)
    before = f.read_bytes()
    audio.fit_encoded_peak(f, -1.0)
    assert f.read_bytes() == before
