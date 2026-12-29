# Weekly analyst task (Claude scheduled task, Mondays 07:13 UTC)

Goal: make the automation learn what our audience watches, without overreacting to noise.
The deterministic numbers are already computed before you start (analytics workflow, Mondays):
- `reports/weekly/<week>.md` and `data/insights/latest.json`: our posts compared at the same age
  (day 2 / day 7), retention, drop-off point, feature comparisons with sample sizes and p-values,
  updated pillar weights (shrunk, rate-limited, floor 20%; already written to `config/strategy.json`).
- `reports/market/<week>.md` and `data/market/*.json`: Shorts in our niches from the last 14 days,
  fastest by views/day and breakouts (views far above channel size), title patterns per pillar.

Each run:
1. `git pull`. Read the files above, the previous `reports/weekly/*-analysis.md`,
   `agent/PLAYBOOK.md`, `logs/publish_log.csv`, `logs/production_log.jsonl`.
   If the Monday reports are missing, run `python -m pipeline.analytics.weekly` yourself (the market
   scan needs YouTube secrets and only runs in Actions; skip it and say so).
2. Our own performance: which posts lead at day 7 and on retention, where viewers drop (map the
   drop-off % to the scene it falls in, using the script's word timings / narration), what the top
   and bottom hooks have in common. Quote hook lines with numbers. Only treat a comparison as real
   when the insights file says "signal". Everything else is a lead to test, not a rule.
3. Market: from the market report, pick the 5-10 most useful breakouts in our pillars. For each,
   note topic, title pattern, length and why it likely worked (curiosity gap, stakes, number,
   "you" framing, novelty). Use web search for context on recurring topics. You cannot watch
   videos; judge from titles, lengths, stats and public descriptions, and say so where it matters.
   List up to 5 topic leads in our pillars that we have not covered and that can be verified.
4. Write `reports/weekly/<week>-analysis.md`: summary, own performance, market, experiment status,
   production reliability (failed runs, QC fails, fallbacks), and the changes you are making.
5. Apply changes (safe to automate):
   - `agent/PLAYBOOK.md`: update rules with evidence tags, the active experiment's progress, the
     results log, and the experiment queue. Close an experiment only per its end condition.
   - Topic leads: append them as unchecked items to `agent/BACKLOG.md` with the market URL that
     inspired each (the editor converts backlog items first). Max 3 per week.
     At least one lead must be timely: something viewers will live through in the next 3-14 days. Give its dates.
   - `config/market.json`: you may refine queries/watch_channels (<= 12 queries total).
   - Do not hand-edit `config/strategy.json` pillar weights unless the insights file is missing;
     the script already applies the guarded update.
   - Do not change publishing settings, credentials, STYLE_V2 compliance rules or the validator.
6. Guardrails against overfitting: with fewer than 5 mature posts per group, change nothing in
   "Current rules" because of own data. One viral post is an outlier, not a pattern (the report
   flags 5x-median posts). Never act on views younger than 2 days.
7. Output is 2 videos/day since 19 Dec 2026 (owner). If QC pass rate drops below 90% or the approval queue
   backs up for 5+ days, recommend going back to 1/day in the analysis, but leave the switch to the owner.
8. Commit and push with message `analyst: <week>`.
