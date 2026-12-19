# Long-form 16:9 videos (YouTube, plus Facebook if it fits)

Status (19 Dec 2026): renderer built, first test render LF-0001 (Voyager 1, ~9 min) waiting for the
owner's review. Nothing is scheduled and nothing publishes until the owner approves the format.

## Why long-form

From 1 Feb 2027 the YouTube Partner Program needs 1,000 subscribers plus either 8,000 public
watch hours in 12 months or 20M Shorts views in 90 days. Shorts views do not count as watch hours.
At our current Shorts reach, 20M views in 90 days is not a realistic plan; watch hours are.

Rough math: 8,000 h = 480,000 minutes. A 9-minute video at ~35-40% average view duration earns
about 3.5 minutes per view, so we need roughly 135-140K long-form views in 12 months: about
2,600 views per video at one video a week. That is hard for a new channel, but it compounds
(search and suggested traffic keep old videos earning), unlike Shorts. Long-form also pays a much
higher RPM once monetised, and videos of 8 minutes or more can carry mid-roll ads.

## Format

- 8-11 minutes (1,100-2,000 words; Kokoro af_heart at speed 1.0 is about 175 words per minute
  plus pauses). 16:9, 1920x1080, 30 fps.
- A deep dive with a fresh script. Topics may reuse a verified Short (the Short becomes the
  trailer), but never stitch Shorts together: vertical clips in a 16:9 frame plus re-used narration
  is what YouTube's reused / inauthentic content rules (July 2026 update) target.
- Structure: cold open (the most surprising present-day fact, ~45 s, no chapter card) ->
  "to understand why, go back to..." -> 6-9 chapters, each a mini-story with its own turn ->
  return to the cold-open moment and resolve it. Open loops across chapters ("Remember that
  number") keep people watching.
- Each chapter's first scene gets a chapter card automatically. YouTube chapters (description
  timestamps) are generated from the real narration timings.
- Visuals: one change every 4-7 s, real imagery first (NASA ids, Commons files, pinned and viewed).
  Label anything that is not what the narration describes (other spacecraft, artist's concepts,
  later missions). A few deliberate callbacks to earlier images are fine; no other repeats.
- Captions: calm subtitle lines at the bottom (not the Shorts word-pop). SRT is also written for
  upload as YouTube captions.
- Sound: the v2 ambient bed, lower (-24 dB), a new chord voicing per chapter, one soft hit per
  chapter card. No risers, no per-cut SFX.
- Thumbnail: 1280x720 from `thumbnail.text` (use `*WORD*` for accent colour, per word) over one
  image. Custom thumbnails need a phone-verified YouTube channel.

## Script file

`content/longform/LF-XXXX.json`: like a Short, but `chapters: [{title, yt_title, scenes: [...]}]`
instead of `scenes`; scenes use the Shorts scene format (narration, shots, headline, stat, chips,
source_label). `platform_copy` needs `youtube` (no #shorts) and `facebook`. At least 3 sources.
Same verification and money-pillar rules as the Shorts (DAILY_EDITOR.md step 4).

## Run

- Local: `python -m pipeline.longform --id LF-0001` (`--chapters 2` for a quick preview).
- Cloud: Actions -> longform -> Run workflow. Output: draft prerelease `longform-<id>` with the MP4,
  thumbnail, SRT, YouTube description (with chapters + image credits + AI-voice note) and contact
  sheet. Render time: about 4-5x the video length (40-50 min for 9 minutes); job cap 150 min.
- Budget: one long-form a week costs about 250-300 Actions minutes a month on top of the Shorts
  (2 a day, about 400-450 minutes). The free plan allows 2,000.

## Not done yet (waits for the owner's OK on the test render)

1. Cadence: proposed 1 per week (`longform.per_week`), written by the weekly editor run.
2. Publishing: YouTube upload as a normal video (not a Short) with chapters, thumbnail and SRT
   captions; Facebook as a regular video post. Same approval label flow as the Shorts.
3. Each long-form gets a Short that teases it, linked with YouTube's related-video field.
