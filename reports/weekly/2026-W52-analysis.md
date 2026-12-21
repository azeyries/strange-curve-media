# Weekly analysis 2026-W52 (covers 14-20 Dec 2026, written 21 Dec)

## Summary
First week with published videos. 11 Shorts are live on YouTube and 10 Reels on Facebook (plus 1 FB photo
post). YouTube has 2,516 views in total. Nothing is 7 days old yet (the oldest are 2 days), so there are no
day-7 scores, no "signal" rows and no pillar-weight change. Everything below about our own videos is a
lead to test, not a rule.

Two things matter more than the view counts this week:
1. **Facebook numbers are not being read.** Every Reel returns `read_insights permission missing` and the
   photo post returns a `pages_read_user_content` error. The weekly report was counting those errors as
   0 views and would have pooled 10 fake zeros into the day-7 comparisons from 26 Dec. Fixed in
   `pipeline/analytics/weekly.py` (errors are now left out and listed as "not readable"). Real FB reach
   is unknown, not zero. Owner action below.
2. **Production was fully reliable** (10/10 renders passed QC); the failures were all in publishing setup
   and the expired Facebook token, now replaced.

## Own performance (YouTube; ages 0-2 days, so lead-level only)

| Video | Style | Hook | Views now | Avg watched | <50% at |
|---|---|---|---|---|---|
| SC-0009 Mpemba | v1 | "Can hot water freeze faster than cold? A schoolboy said yes." (question) | 800 (day 2) | 84% | - |
| SC-0012 Mars sound | v2 | "Mars wouldn't let a song arrive whole." (statement) | 493 (~5 h old) | n/a yet | - |
| SC-0004 D.B. Cooper | v1 | "A boy dug rotting cash out of a riverbank. Whose was it?" (question) | 371 (day 2) | 58% | 58% |
| SC-0010 Voyager | v2 | "It won't hear you until tomorrow." (you) | 240 (day 1) | n/a yet | - |
| SC-0013 Voynich | v2 | "Why can't anyone read this book?" (question) | 226 (~5 h old) | n/a yet | - |
| SC-0005 Gardner | v1 | question | 128 | 104% | - |
| SC-0002 card bids | v1 | question | 80 | 99% | - |
| SC-0006 Beale | v1 | question | 79 | 71% | - |
| SC-0007 placebo | v1 | statement | 52 | 88% | - |
| SC-0003 mugs | v1 | question | 42 | 47% | 24% |
| SC-0001 quarters | v1 | question | 5 | 101% | - |

What stands out (with caveats):
- **The 8 v1 videos all went out in one burst on 19 Dec**, so they competed with each other for the same
  test audience. Their spread (5 to 800) mostly reflects that, not quality.
- **The newest v2 posts pick up views faster than v1 did.** SC-0012 had 493 views about 5 hours after
  posting and SC-0013 had 226; no v1 video reached that in 2 days except SC-0009. Too young to act on
  (rule: never use views under 2 days old). Check again on 23 Dec.
- **Science leads on early views** (SC-0009, SC-0012, SC-0010 are 3 of the top 4); money is last
  (SC-0001/0002/0003: 5, 80, 42). This fits the market scan, where "money psychology" is a thin niche.
  The pillar weights only move from data 7+ days old, from 26 Dec.
- **Retention drop points** (both on tiny samples, SC-0003 curve is from 13 viewers):
  - SC-0003 falls from 100% to 54% between 12% and 16% of the video (about seconds 5-7). That is line 2:
    "In 1990, economists Daniel Kahneman, Jack Knetsch and Richard Thaler ran a simple experiment..."
    A year plus three names right after the hook is where people swiped.
  - SC-0004 goes below 50% at 58%, inside the 40-word hijacking backstory (46-68% of the narration).
  - Both are v1 problems that STYLE_V2 already targets (shorter, no long setup). The new editor lesson
    below makes it explicit: no names or dates in the first 20%.
- Top vs bottom hooks: the top three hooks pose a concrete physical oddity (hot water freezing, a song
  arriving broken, cash in a riverbank). The bottom three are abstract money choices (quarters vs a bill,
  ticket bids, mug prices). One lead, not a rule: money hooks may need a concrete object or a scene.

## Market (reports/market/2026-W52.md, 127 Shorts, last 14 days)
Judged from titles, lengths and stats only; I cannot watch the videos.

| Breakout | Views / subs | Len | Why it likely worked |
|---|---|---|---|
| [Meteor Shower India: Everyone Says 13 December, But the Peak Is 14](https://youtube.com/shorts/V3R849IIoC0) | 664x | 71s | Dated event + correction ("everyone says X, but") |
| [The Moon Will Break 3 Records This Christmas Eve!](https://youtube.com/shorts/9nO69XrA5Hk) | 399x | 78s | Dated event days away, number, stakes |
| [Don't Miss the December 13 Sky!](https://youtube.com/shorts/MnbCD9dyyvA) | 398x | 69s | Dated event, FOMO |
| [Is this the world's toughest animal? (waterbear)](https://youtube.com/shorts/5lo9wmP47V8) | 74x, 2.7M views | 60s | Superlative question, tardigrades (our unpublished SC-0008 topic) |
| [Gravity Changes Everything in Space!](https://youtube.com/shorts/rabtlp9en9g) | 219x | 17s | Very short, visual |
| [She Disappeared in 1991... But Her Name Was Still on the Attendance List](https://youtube.com/shorts/jsLNDKm4R9w) | 218x | - | "X, but impossible detail Y" anomaly; likely unverifiable, use the pattern only |
| [What If You Built A Snake That Eats Itself!?](https://youtube.com/shorts/A0Q3-slWOxQ) | 208x | 58s | What-if, absurd premise |
| [5 Bones That Change Everything!](https://youtube.com/shorts/cluCzS5mC-A) | 150x | 67s | Number + body |

Patterns:
- **3 of the top 4 breakouts are dated sky events** (meteor shower, Christmas Eve Moon). Timeliness is the
  strongest pattern in our science niche this week. The Christmas Eve full moon is the closest of 2026
  (Sky at Night, AccuWeather, Star Walk all report it; exact "since when" differs by source, editor must
  verify on NASA / timeanddate). The Quadrantids peak on 3-4 Jan 2027 (EarthSky).
- Science top 10: 40% of titles carry a number (20% across all science results). Supports experiment
  queue item 1.
- @zackdfilms latest uploads: 24-40 s, short noun-phrase titles + one emoji, 0.75-5.3M views/day. Our v2
  length (35 s) is in that range.
- **Money results are still junk** ("If your friend roasts you", "Power of money #mindset"). Changed one
  query (below). Real behavioural-economics Shorts are rare; that is both a gap and a warning about demand.

Topic leads added to `agent/BACKLOG.md` (3 max):
1. Christmas Eve supermoon, closest full moon of 2026 (science, time-boxed: must publish by 24 Dec or drop).
2. Quadrantid meteor shower, narrow peak 3-4 Jan 2027 (science, publish 1-2 Jan).
3. Lottery winners and bankruptcy: Hankins, Hoekstra & Skiba, REStat 2011 (money, myth-correction framing).

Not added but worth it: SC-0008 tardigrades is rendered and never published, and the topic has a 2.7M-view
breakout right now. Recommend the editor rewrite SC-0008 in v2 style (needs the owner's OK, since SC-0008 is
marked "do not publish as-is").

## Experiment status: `hook_form` (question vs statement)
- Statement arm: SC-0012 (live), SC-0014, SC-0016 (approved, in queue).
- Question arm: SC-0013 (live), SC-0015 (approved, in queue).
- 0 of 5 mature posts per arm. At 2 videos/day the arms reach 5 posts around 24-25 Dec and 5 mature posts
  around 1 Jan 2027. Earliest possible result: the 4 Jan 2027 run.
- Confound noted: SC-0010 (v2, "you" hook) is untagged; v1 posts are untagged and nearly all questions, so
  only tagged posts count.

## Production reliability (14-20 Dec)
- `produce`: 9 scheduled + 1 manual runs, all succeeded. 10 renders, **10/10 QC pass (100%)**, 1 fallback
  warning (SC-0005, 14 Dec), 0 since. Render time avg 269 s (201-400 s). v2 durations 35.5-35.9 s.
- Daily editor: 20 Dec wrote 2 of 3 scripts; the third (IKEA effect, money) was blocked by Wikimedia 429s.
  Research is saved in `logs/editor_errors.md` for the next run.
- `publish`: 19 Dec setup day had 16 YouTube errors (wrong OAuth client / secret) and 12 Facebook errors
  (page permission, then a code bug), all resolved the same morning. Then the short-lived FB Page token
  expired 18 Dec 22:00 PST: SC-0010's Reel went out a day late, SC-0013's Reel is not posted yet, and the
  20 Dec FB photo post failed. The permanent Page token set 21 Dec fixed posting (SC-0010/0012 Reels went
  out 21 Dec 02:23).
- `analytics`: 1 scheduled failure (14 Dec) and 1 manual failure (19 Dec), rest OK. Market scan ran.
- Queue: SC-0014, SC-0015, SC-0016 approved and waiting (1 day). Not backed up. QC is above 90%, so
  **keep 2 videos/day**.

## Changes made this run
1. `pipeline/analytics/weekly.py`: API errors are no longer counted as 0 views; report lists unreadable
   posts. Test added (`tests/test_analytics.py`). Regenerated `reports/weekly/2026-W52.md`.
2. `agent/DAILY_EDITOR.md` Learned: no names/dates in the first 20%; keep backstory sentences short;
   money hooks need a concrete object/scene (lead); time-boxed dated events allowed in the market slot.
3. `agent/PLAYBOOK.md`: experiment progress, a market-tagged note on dated events, queue reordered
   (number-in-title first, timely-vs-evergreen added).
4. `agent/BACKLOG.md`: 3 topic leads (above).
5. `config/market.json`: money query "why people spend money #shorts" replaced with
   "cognitive bias #shorts" (the old one returned friend-roast and mindset clips).
6. `config/strategy.json`: weights untouched (insights file present; 0 mature posts).

## Owner actions (not automated)
- **Facebook insights:** the permanent Page token works for posting but lacks `read_insights` (Reels) and
  `pages_read_user_content` (photo posts). Until a token with those permissions exists, Facebook is
  invisible to the learning loop. Regenerate the Page token with those two permissions added.
- SC-0013's Facebook Reel is not posted yet (token expiry, then the 2/day cap on 21 Dec). Check that a
  later scheduled publish picks it up; if not, a publish dispatch with `script_id=SC-0013` posts it.
- Decide whether SC-0008 (tardigrades) may be rewritten in v2 and published.
