import datetime as dt
import json
import sys
from pathlib import Path

p = Path(f"content/scripts/{sys.argv[1]}.json")
d = json.loads(p.read_text())
d["owner_approved"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
