# Long-form videos (16:9, YouTube only) — format guide

Why: from 1 Feb 2027 new YouTube Partner Program entry needs 1,000 subscribers plus 8,000 watch hours
(or 20M Shorts views in 90 days), and Shorts ad revenue needs 10M Shorts views per 90 days. Watch hours
only come from long-form, and 8+ minute videos can carry mid-roll ads. One long-form video per week.

Script (`"format": "long"`, `"style": "v2"` is implied, no endcard):
- 1,250-1,500 words (about 8-9.5 min). Render takes ~8x real time on the free runner (test: 6.7 min video = 52 min),
  and the job is capped at 120 min, so stay under 10 min. Hard limits in QC: 750-1,900 words, 5-15 min.
- Topic: a deeper version of one of our best Shorts (check `data/insights/latest.json`; pick the best day-7
  or retention post that has more verified story to tell) or a themed set of 4-6 verified stories in one
  pillar ("Five fortunes found by accident"). Write new narration: never paste a Short's script in
  (YouTube treats re-used content with no added value as unmonetisable).
- Structure:
  1. Cold open (first 20-30 s): the most striking moment, then the question the video answers and why it
     matters. No greeting, no "in this video", no subscribe request.
  2. 4-6 chapters. Each scene that starts a chapter has `"chapter": "<2-5 word title>"`; the first scene
     must have one (it becomes 0:00). Each chapter ends on an open question or a turn that pulls into the next.
  3. Payoff in the last 20%: the answer, or the best current explanation, with what is still unknown.
  4. Outro under 15 s: one line pointing to a related Short or video. No endcard.
- Scenes: one per paragraph (25-45 scenes). Keep sentences short; Kokoro reads long clauses flatly.
- Same pronunciation step (DAILY_EDITOR step 8).
- Same verification and source rules as Shorts (DAILY_EDITOR step 4). 4+ sources for long-form.

Visuals:
- One shot per 6-10 s: about 60-90 shots. Real imagery first (NASA, Commons PD/CC0/CC BY, Pexels video);
  `ai` only for atmosphere (max 8, never as evidence). An image may appear at most twice. Max 6 `proc` shots.
- Moves: slow `zoom_in`/`zoom_out`/`pan_*`; `punch` only at chapter reveals. Hard cuts.
- Mark the thumbnail photo with `"thumb": true` (a striking real photo with one clear subject).
- `headline` on chapter-start scenes is fine; keep `stat` overlays for key numbers.

Packaging:
- `platform_copy.youtube.title`: <= 60 chars, curiosity without overclaiming, no "#shorts".
- `thumbnail_text`: 2-5 words, one `*accent*` word, must not repeat the title word for word.
- Description: 2-3 sentence summary, then sources. Chapters and credits are added automatically.
- Only `youtube` copy is required (long-form is not posted elsewhere).
