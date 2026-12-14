# Weekly analysis 2026-W51 (covers 7-13 Dec 2026, written 14 Dec)

## Summary
No video has been published, so there are no views, retention curves or platform numbers to analyse.
`data/analytics/` is empty and `logs/publish_log.csv` does not exist. The analytics workflow ran
daily and succeeded, but had nothing to collect. Pillar weights stay at the even split.

The biggest problem this week is not performance, it is that the produced videos are mostly
procedural graphics, the style the owner rejected on 10 Dec (see "Fallbacks" below).

## Publishing status
| Video | Pillar | Rendered | Review issue | Waiting since |
|---|---|---|---|---|
| SC-0007 placebos | science | 11 Dec | #1 open, not approved | 3 days |
| SC-0004 D.B. Cooper money | mysteries | 13 Dec (re-render) | #3 open, not approved | 1 day |
| SC-0002 card vs cash bids | money | 13 Dec | #4 open, not approved | 1 day |
| SC-0005 Gardner heist | mysteries | queued (approved script) | - | - |
| SC-0008 tardigrades | science | test only, never publish as-is | - | - |

Nothing can publish until the owner labels a review issue `approved` and the publishing secrets
(YouTube / Meta) exist. Both are owner actions.

## Production reliability
- `produce` runs: 7 (4 scheduled-equivalent, 3 manual test runs). 5 succeeded, 2 failed (71%).
  - 10 Dec: failed at "Commit logs and status" (bot commit conflict). Fixed in b3c0c3f.
  - 12 Dec: SC-0004 QC fail (caption timing after whisper alignment). Fixed in 912b0cc; re-render passed 13 Dec.
- QC: 6 of 7 renders passed (86%); real (non-test) videos 3 of 4 (75%).
- Render time: average 337 s per video (range 198-641 s). Well inside the Actions budget.
- Durations 43-51 s, inside the 35-62 s window.
- `ci` and `analytics`: every run succeeded.

## Fallbacks (the real issue)
Every passed render carried the same QC warning, `visuals.fallbacks`:

| Video | Shots | Planned AI | Fell back to graphics | Planned proc | Graphics share on screen |
|---|---|---|---|---|---|
| SC-0007 | 18 | 8 | 13 | 3 | ~16/18 (89%) |
| SC-0002 | 18 | 7 | 7 | 2 | ~9/18 (50%) |
| SC-0004 | 19 | 5 | 7 | 2 | ~9/19 (47%) |

SC-0002's 7 fallbacks equal its 7 AI shots exactly, so the `ai` source (Cloudflare FLUX) is not
producing images in Actions, most likely because the CF_ACCOUNT_ID / CF_API_TOKEN secrets are not
set (none were set as of 10 Dec). SC-0007 and SC-0004 also lost some Commons shots on top of that
(Wikimedia rate limits / licence filter). SC-0005, next in the queue, plans 9 AI shots and will
come out roughly half graphics again unless something changes.

The rule "at most 2 procedural shots per video" is being met on paper and broken on screen.

## Hooks and structures
No performance data, so no ranking. For the record, the hooks in the queue:
- SC-0007 "Doctors told patients: this pill is fake. It still worked." (10 words)
- SC-0004 "A boy dug rotting cash out of a riverbank. Whose was it?" (11 words)
- SC-0002 "Why would people bid double for the exact same tickets?" (10 words)
- SC-0005 "Thirteen masterpieces vanished in one night. Why do their frames still hang?" (12 words)

## Three changes
1. **Applied (editor guidance):** while the `ai` source is not working in Actions, the editor
   plans at most 2 `ai` shots per video and gives every `ai` shot a pinned real-image
   `fallback` (Commons `file` / NASA `nasa_id`) instead of letting it drop to `proc`.
   Remove this rule once a review issue shows 0-2 fallbacks with AI shots in it.
2. **Applied (editor guidance):** pin every Commons/NASA shot (`file` / `nasa_id`) after
   curation, never a bare search query, so rate limits or licence filtering at render time
   cannot swap a real image for a graphic.
3. **Owner action (not automated):** add the free Cloudflare secrets (or tell the editor to drop
   AI shots for good), then decide on the three open review issues. Recommendation: do not
   approve SC-0007 as rendered (89% graphics); approve or reject SC-0004 and SC-0002 after
   watching them.

## Strategy changes
- `config/strategy.json` pillar weights unchanged (no data; changing them would be guessing).
- `videos_per_day` stays 1. The day-30 check is not due until about 9 Jan 2027.
