"""Which narrator a Short gets. Shorts alternate through brand.json "voice_rotation" in render order."""
from __future__ import annotations

from .config import is_long


def pick_voice(script: dict, scripts: list[dict], b: dict) -> dict:
    """Voice for this render, as {"id", "speed"}.

    Long-form, test videos and scripts with "voice_fixed": true keep the voice they ask for
    and do not shift the rotation.
    A re-render keeps the voice it already had. Otherwise take the one after the last rendered Short's."""
    own = script.get("voice") or {k: b["voice"][k] for k in ("id", "speed")}
    rot = b.get("voice_rotation") or []
    if not rot or is_long(script) or script.get("test") or script.get("voice_fixed") or script.get("produced_at"):
        return own
    done = [s for s in scripts if s.get("produced_at") and not is_long(s) and not s.get("test")
            and not s.get("voice_fixed") and s["id"] != script["id"] and s.get("voice", {}).get("id") in rot]
    last = max(done, key=lambda s: s["produced_at"])["voice"]["id"] if done else rot[-1]
    return {**own, "id": rot[(rot.index(last) + 1) % len(rot)]}
