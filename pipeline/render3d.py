"""Render a 3D Short: one three.js scene from renderer3d/scenes/, drawn on the CPU in headless Chromium.
Used when a script has "renderer": "3d" and "scene3d": "<scene file name>"."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .config import ROOT, save_json

DIR = ROOT / "renderer3d"


def write_meta(script: dict, brand: dict, work: Path) -> None:
    pillar = script["pillar"]
    save_json(work / "scene.json", {
        "scene": script["scene3d"], "accent": brand["pillars"][pillar]["accent"], "emphasis": script.get("emphasis", []),
        "source_label": script["source_label"], "disclaimer": "Research, not financial advice." if pillar == "money" else ""})


def render(script: dict, brand: dict, work: Path, mix_wav: Path, out_mp4: Path, timeout=5400) -> Path:
    write_meta(script, brand, work)
    n = max(1, min(4, os.cpu_count() or 1))
    procs = [subprocess.Popen(["node", str(DIR / "render.cjs"), str(work), "video", str(i), str(n)]) for i in range(n)]
    try:
        codes = [p.wait(timeout=timeout) for p in procs]
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
    if any(codes):
        raise RuntimeError(f"3D render failed (exit codes {codes})")
    parts = work / "parts.txt"
    parts.write_text("".join(f"file 'parts/{i}.mp4'\n" for i in range(n)))
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(parts), "-i", str(mix_wav),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "12M", "-bufsize", "24M",
        "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "-shortest", str(out_mp4)], check=True)
    return out_mp4
