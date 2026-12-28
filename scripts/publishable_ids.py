"""Print the ids the scheduled / 'all' publish run should try: rendered (produced or published),
not a test, and owner-approved or covered by auto_publish. publish.run applies the real gates.
New videos are ordered photo, 3D, photo, 3D... so with 2 posts a day both looks go out on the same
days and the "look" comparison (agent/PLAYBOOK.md) is fair."""
import glob
import json
from itertools import zip_longest


def order(scripts: list[dict]) -> list[str]:
    old = [s["id"] for s in scripts if s["status"] == "published"]  # first: they may still miss a platform
    new = [s for s in scripts if s["status"] == "produced"]
    photo = [s["id"] for s in new if s.get("renderer") != "3d"]
    three = [s["id"] for s in new if s.get("renderer") == "3d"]
    return old + [i for pair in zip_longest(photo, three) for i in pair if i]


def main() -> None:
    cfg = json.load(open("config/pipeline.json"))["publishing"]
    scripts = [json.load(open(p)) for p in sorted(glob.glob("content/scripts/SC-*.json"))]
    n_approved = sum(1 for s in scripts if s.get("owner_approved"))
    auto = cfg.get("auto_publish") and n_approved >= cfg.get("require_owner_approval_count", 5)
    print(" ".join(order([s for s in scripts
                          if s.get("status") in ("produced", "published") and not s.get("test")
                          and (s.get("owner_approved") or auto)])))


if __name__ == "__main__":
    main()
