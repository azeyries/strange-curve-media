"""Paths and shared configuration."""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
SCRIPTS = CONTENT / "scripts"
CONFIG = ROOT / "config"
LOGS = ROOT / "logs"
RENDERER = ROOT / "renderer"
CACHE = Path(os.environ.get("SC_CACHE", ROOT / ".cache"))
BUILD = Path(os.environ.get("SC_BUILD", ROOT / "build"))
MODELS = CACHE / "models"


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    tmp.replace(path)


def pipeline_config() -> dict:
    return load_json(CONFIG / "pipeline.json")


def brand() -> dict:
    return load_json(CONFIG / "brand.json")


def is_long(script: dict) -> bool:
    """Long-form (16:9, 5-15 min, YouTube only) vs the default vertical Short."""
    return script.get("format") == "long"


def video_spec(script: dict, cfg: dict | None = None) -> dict:
    cfg = cfg or pipeline_config()
    return cfg["long_video"] if is_long(script) else cfg["video"]
