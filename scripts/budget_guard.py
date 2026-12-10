"""Refuse to run when this month's Actions usage approaches the free allowance.
Uses the GitHub API (run timings) when a token is available, else the production log."""
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

cfg = json.loads(Path("config/pipeline.json").read_text())
cap = cfg["budget"]["actions_minutes_month_cap"]
month = dt.date.today().strftime("%Y-%m")
minutes = 0.0
repo, tok = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
try:
    if not (repo and tok):
        raise RuntimeError("no token")
    page = 1
    while True:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{repo}/actions/runs?created=>={month}-01&per_page=100&page={page}",
            headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
        runs = json.load(urllib.request.urlopen(req, timeout=30)).get("workflow_runs", [])
        for r in runs:
            if r.get("run_started_at") and r.get("updated_at"):
                a = dt.datetime.fromisoformat(r["run_started_at"].replace("Z", "+00:00"))
                b = dt.datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00"))
                minutes += max(1.0, (b - a).total_seconds() / 60)  # billed per started minute (approx.)
        if len(runs) < 100:
            break
        page += 1
except Exception as e:
    print(f"budget_guard: API unavailable ({e}); using production log")
    log = Path("logs/production_log.jsonl")
    if log.exists():
        for line in log.read_text().splitlines():
            d = json.loads(line)
            if d.get("produced_at", "").startswith(month):
                minutes += d.get("seconds_to_produce", 900) / 60 + 4
print(f"budget_guard: ~{minutes:.0f} Actions minutes used in {month}; cap {cap}")
if minutes > cap:
    print("::error::Monthly Actions minutes cap reached. Pausing production to stay inside the free allowance.")
    sys.exit(1)
