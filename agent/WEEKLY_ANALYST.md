# Weekly analyst task (Claude scheduled task, Mondays)

1. `git pull`. Read the newest `reports/weekly/*.md`, `data/analytics/*.json` (last 7 days),
   `logs/publish_log.csv`, `logs/production_log.jsonl`.
2. Write `reports/weekly/<week>-analysis.md`: strongest pillar, best hooks and structures
   (quote hook lines with their numbers), where retention drops, platform comparison,
   production reliability (failed runs, QC fails, fallbacks), and 3 concrete changes.
3. Apply the changes that are safe to automate: adjust `config/strategy.json` pillar_weights
   (each pillar >= 0.2), add/remove guidance in `agent/DAILY_EDITOR.md` under a
   "Learned" heading. Do not change publishing settings or credentials.
4. After day 30: if QC pass rate >= 90%, no failed publishes for 7 days and average views are
   rising, recommend `videos_per_day: 2` in the analysis, but leave the switch to the owner.
5. Commit and push with message `analyst: <week>`.
