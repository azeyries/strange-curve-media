"""Turn a script + narration timings + resolved assets into a HyperFrames project."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .config import RENDERER


def build_shots(script: dict, timing: dict, assets: list[list[dict]]) -> list[dict]:
    shots = []
    scenes = script["scenes"]
    for si, sc in enumerate(scenes):
        st = timing["scenes"][si]
        start = 0.0 if si == 0 else st["start"]
        end = timing["duration"] if si == len(scenes) - 1 else timing["scenes"][si + 1]["start"]
        specs = sc.get("shots") or [{"src": "proc", "kind": "field"}]
        weights = [s.get("w", 1.0) for s in specs]
        tot = sum(weights)
        t = start
        for k, (spec, res) in enumerate(zip(specs, assets[si])):
            d = (end - start) * weights[k] / tot
            shot = {"scene": si, "start": round(t, 3), "end": round(t + d, 3),
                    "move": spec.get("move", "zoom_in" if k % 2 == 0 else "zoom_out"),
                    "transition": spec.get("transition", "none" if (si == 0 and k == 0 or script.get("style") == "v2")
                                            else ("zoom" if k == 0 else "flash")),
                    "fit": spec.get("fit", False), "shake": spec.get("shake", False),
                    "focusX": spec.get("focusX"), "focusY": spec.get("focusY"),
                    "label": spec.get("label") or ("Illustrative imagery" if spec.get("illustrative") else "")}
            if res["type"] == "image":
                shot.update(type="image", src="assets/" + Path(res["path"]).name)
            elif res["type"] == "video":
                shot.update(type="video", src="assets/" + Path(res["path"]).name, media_start=spec.get("media_start", 0))
            else:
                p = dict(res.get("params", {}))
                p.pop("src", None)
                for k2, v in p.items():
                    if k2 not in shot or shot[k2] is None:
                        shot[k2] = v
                shot.update(type="proc", kind=res["kind"])
            shots.append(shot)
            t += d
    return shots


def write_project(script: dict, timing: dict, shots: list[dict], assets: list[list[dict]],
                  mix_wav: Path, out_dir: Path, brand: dict, landscape: bool = False, body_class: str = "") -> Path:
    """landscape=True renders 1920x1080 with renderer/template_landscape.html (long-form)."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "assets").mkdir(parents=True)
    shutil.copytree(RENDERER / "lib", out_dir / "lib")
    for f in ("hyperframes.json", "meta.json"):
        shutil.copy(RENDERER / f, out_dir / f)
    for group in assets:
        for a in group:
            if a.get("path"):
                dst = out_dir / "assets" / Path(a["path"]).name
                if not dst.exists():
                    shutil.copy(a["path"], dst)
    scenes = []
    for si, sc in enumerate(script["scenes"]):
        st = timing["scenes"][si]
        start = 0.0 if si == 0 else st["start"]
        end = timing["duration"] if si == len(script["scenes"]) - 1 else timing["scenes"][si + 1]["start"]
        stat = dict(sc["stat"]) if sc.get("stat") else None
        if stat and stat.get("at_word"):
            target = stat["at_word"].lower()
            hits = [w for w in timing["words"] if w["scene"] == si and w["w"].lower().strip(".,!?;:") == target]
            if hits:
                stat["t0"] = round(hits[0]["s"] - start - 0.05, 3)
        scenes.append({k: sc.get(k) for k in ("headline", "headline_pos", "headline_hold", "stat", "chips", "source_label", "endcard", "chapter") if sc.get(k) is not None}
                      | ({"stat": stat} if stat else {}) | {"start": round(start, 3), "end": round(end, 3)})
    pillar = script["pillar"]
    accent = brand["pillars"][pillar]["accent"]
    data = {
        "id": script["id"], "W": 1920 if landscape else 1080, "H": 1080 if landscape else 1920,
        "tagline": brand["tagline"], "palette": {"accent": accent},
        "scenes": scenes, "shots": shots, "words": timing["words"],
        "emphasis": script.get("emphasis", []),
        "disclaimer": pillar == "money",
        "images": sorted({s["src"] for s in shots if s["type"] == "image"}),
    }
    (out_dir / "data.js").write_text("window.SC_DATA=" + json.dumps(data) + ";\n", encoding="utf-8")
    dur = f"{timing['duration']:.3f}"
    vids = "\n".join(
        f'      <video id="v{k}" class="clip shotvid" data-shot="{k}" src="{s["src"]}" data-start="{s["start"]}" '
        f'data-duration="{s["end"] - s["start"]:.3f}" data-media-start="{s.get("media_start", 0)}" muted playsinline></video>'
        for k, s in enumerate(shots) if s["type"] == "video")
    html = (RENDERER / ("template_landscape.html" if landscape else "template.html")).read_text(encoding="utf-8")
    html = html.replace("__BODYCLASS__", body_class).replace("__DURATION__", dur).replace("__ACCENT__", accent).replace("__VIDEOS__", vids).replace("__AUDIO__", "")
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    return out_dir
