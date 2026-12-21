"""Print the ids the scheduled / 'all' publish run should try: rendered (produced or published),
not a test, and owner-approved or covered by auto_publish. publish.run applies the real gates."""
import glob
import json

cfg = json.load(open("config/pipeline.json"))["publishing"]
scripts = [json.load(open(p)) for p in sorted(glob.glob("content/scripts/SC-*.json"))]
n_approved = sum(1 for s in scripts if s.get("owner_approved"))
auto = cfg.get("auto_publish") and n_approved >= cfg.get("require_owner_approval_count", 5)
ids = [s["id"] for s in scripts
       if s.get("status") in ("produced", "published") and not s.get("test")
       and (s.get("owner_approved") or auto)]
print(" ".join(ids))
