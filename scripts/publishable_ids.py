"""Print the ids the scheduled / 'all' publish run should try: rendered (produced or published),
not a test, and owner-approved or covered by auto_publish. publish.run applies the real gates.
New videos are ordered photo, 3D, photo, 3D... so with 2 posts a day both looks go out on the same
days and the "look" comparison (agent/PLAYBOOK.md) is fair. Timely videos inside their window go first and
alternate with the rest: timely, other, timely, other (pipeline/timely.py)."""
import glob
import json
import sys
from itertools import zip_longest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.publish.common import already_published  # noqa: E402
from pipeline.timely import alternate, state  # noqa: E402


def order(scripts: list[dict]) -> list[str]:
    old = [s["id"] for s in scripts if s["status"] == "published"]  # first: they may still miss a platform
    new = [s for s in scripts if s["status"] == "produced"]
    photo = [s["id"] for s in new if s.get("renderer") != "3d"]
    three = [s["id"] for s in new if s.get("renderer") == "3d"]
    return old + [i for pair in zip_longest(photo, three) for i in pair if i]


def with_timely(scripts: list[dict], pending: dict[str, set], today: str | None = None) -> list[str]:
    scripts = [s for s in scripts if state(s, today) not in ("early", "dropped")]
    now = sorted([s for s in scripts if state(s, today) == "now"], key=lambda s: (s["timely"]["by"], s["id"]))
    first = [s["id"] for s in now if pending.get(s["id"])]
    return alternate(first, order([s for s in scripts if s["id"] not in first]), pending)


def main() -> None:
    cfg = json.load(open("config/pipeline.json"))["publishing"]
    scripts = [json.load(open(p)) for p in sorted(glob.glob("content/scripts/SC-*.json"))]
    n_approved = sum(1 for s in scripts if s.get("owner_approved"))
    auto = cfg.get("auto_publish") and n_approved >= cfg.get("require_owner_approval_count", 5)
    ready = [s for s in scripts if s.get("status") in ("produced", "published") and not s.get("test")
             and (s.get("owner_approved") or auto)]
    # Instagram and TikTok have no keys, so they never take a slot
    pending = {s["id"]: {p for p in (("youtube",) if s.get("format") == "long" else ("youtube", "facebook"))
                         if not already_published(s["id"], p)} for s in ready}
    print(" ".join(with_timely(ready, pending)))


if __name__ == "__main__":
    main()
