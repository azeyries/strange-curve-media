import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("publishable_ids", ROOT / "scripts" / "publishable_ids.py")
ids = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ids)


def s(i, status="produced", renderer=None):
    return {"id": i, "status": status, "renderer": renderer}


def test_new_videos_alternate_photo_and_3d():
    got = ids.order([s("A", "published"), s("B"), s("C"), s("D"), s("X", renderer="3d"), s("Y", renderer="3d")])
    assert got == ["A", "B", "X", "C", "Y", "D"]


def test_only_3d_left():
    assert ids.order([s("X", renderer="3d"), s("Y", renderer="3d")]) == ["X", "Y"]
