"""Render the HyperFrames project and mux the final master (H.264/AAC, 1080x1920, 30 fps)."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .config import RENDERER


def hyperframes_bin() -> list[str]:
    local = RENDERER / "node_modules" / ".bin" / "hyperframes"
    return [str(local)] if local.exists() else ["npx", "--yes", "hyperframes@0.10.30"]


def render_silent(project: Path, timeout=1800) -> Path:
    """HyperFrames render of a project to project/silent.mp4 (no audio)."""
    silent = project / "silent.mp4"
    env = dict(os.environ, HYPERFRAMES_TELEMETRY="0", DO_NOT_TRACK="1", HYPERFRAMES_SKIP_SKILLS="1")
    cmd = hyperframes_bin() + ["render", "-o", str(silent), "--fps", "30", "-q", "delivery", "--quiet"]
    print("[render]", " ".join(cmd))
    r = subprocess.run(cmd, cwd=project, env=env, timeout=timeout, capture_output=True, text=True)
    print(r.stdout[-2000:])
    if r.returncode != 0 or not silent.exists():
        print(r.stderr[-4000:])
        raise RuntimeError("HyperFrames render failed")
    return silent


def render(project: Path, mix_wav: Path, out_mp4: Path, timeout=1800, size=(1080, 1920)) -> Path:
    silent = render_silent(project, timeout)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(silent), "-i", str(mix_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-r", "30",
        "-vf", f"scale={size[0]}:{size[1]}:flags=lanczos,setsar=1",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", "-shortest", str(out_mp4)], check=True)
    return out_mp4


def frames(video: Path, out_dir: Path, times: list[float]) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for t in times:
        p = out_dir / f"f_{t:06.2f}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-q:v", "3", str(p)], check=True)
        paths.append(p)
    return paths


def contact_sheet(video: Path, out_jpg: Path, n=12) -> Path:
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)]).decode())
    fps = n / dur
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf",
                    f"fps={fps:.4f},scale=270:480,tile=6x{(n + 5) // 6}", "-frames:v", "1", "-q:v", "3", str(out_jpg)], check=True)
    return out_jpg
