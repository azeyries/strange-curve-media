# strange-curve-media

Autonomous production and publishing system for **Strange Curve**, a faceless documentary
shorts brand ("Stories that make you stop scrolling."). Pillars: mysteries & curiosities,
science & human biology, money & human behavior.

Budget: **$0/month**. Everything runs on GitHub Actions (free minutes for a private repo),
open-source software, free public-domain/licensed media APIs, and Claude scheduled tasks
that run inside the owner's existing Claude plan. No paid APIs, no GPU services, no trials.

## How the system is split

| Part | Where it runs | What it does |
|---|---|---|
| A. Editor (LLM) | Claude scheduled task (cloud), see `agent/DAILY_EDITOR.md` | research, topic choice, fact-checking, script + shot list + sources + captions, commits `content/scripts/SC-XXXX.json` |
| B. Production | GitHub Actions `produce.yml` (daily 09:17 UTC) | narration (Kokoro), visuals (NASA, Wikimedia Commons, FLUX AI stills, Pexels), procedural score + SFX, captions, HyperFrames render, FFmpeg master, QC, review issue |
| C. Publishing | GitHub Actions `publish.yml` | uploads through official APIs after approval, dedupe, publish log |
| D. Analytics | Actions `analytics.yml` daily + Claude weekly task | metrics snapshot, weekly report, strategy weights |

GitHub Actions cannot use a Claude subscription (there is no API key, and we do not use one),
so all LLM work happens in Claude scheduled tasks that write to this repo. Actions does all
deterministic work. The two communicate only through git commits.

## Pipeline (one video)

```
content/scripts/SC-XXXX.json  (status: approved)
  -> pipeline/tts.py        Kokoro-82M af_heart, per-sentence synthesis, word timings
                            (heuristic + faster-whisper alignment when available)
  -> pipeline/visuals.py    resolve each shot to a licensed asset, licence recorded
  -> pipeline/audio.py      original procedural music (per-pillar mood), whooshes/impacts,
                            voice ducking, loudness -14 LUFS / -1.5 dBTP
  -> pipeline/compose.py    HyperFrames project (renderer/template.html + lib/engine.js)
  -> pipeline/render.py     HyperFrames render (headless Chrome) -> FFmpeg H.264/AAC 1080x1920 30fps
  -> pipeline/qc.py         technical, audio, caption, rights, editorial and duplicate checks
  -> GitHub prerelease + review issue (owner adds label `approved` to publish)
```

Run locally: `pip install -r requirements.txt && (cd renderer && npm ci) && python -m pipeline.produce --id SC-0008`.

## Long-form (16:9)

`python -m pipeline.longform --id LF-0001` renders an 8-11 minute YouTube deep dive from
`content/longform/LF-XXXX.json` with the same voice, visuals, rights checks and engine (one
HyperFrames render per chapter, then a frame-exact concat), plus thumbnail, chapters, SRT and a
full description. Manual `longform` workflow only for now. See `agent/LONGFORM.md`.

## Safety rails

- Nothing publishes unless QC passes **and** the owner approved it (label), until
  `publishing.auto_publish` is switched on after `require_owner_approval_count` approvals.
- Test videos (`"notes": "... Do not publish"`) are blocked by the publisher.
- Assets: only public domain, CC0, CC BY, Pexels licence, NASA media, Apache-2.0 model output,
  or original procedural graphics. Share-alike / NC / ND are rejected automatically.
- Music is generated in-pipeline (no Content ID risk).
- Duplicate prevention: topic_key + title similarity at script time; publish log per platform.
- Cost guards: 45-minute job timeout, monthly Actions minutes cap (`scripts/budget_guard.py`),
  Cloudflare free plan blocks (does not bill) above 10k neurons/day, Pexels request cap.
- Secrets live only in GitHub Actions secrets; nothing is printed or committed.

See `docs/SETUP.md` for the owner's one-time authorizations and `docs/FINDINGS.md` for the
verified service limits behind these choices.
