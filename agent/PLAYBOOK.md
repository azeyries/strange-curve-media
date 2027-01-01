# Strange Curve playbook (living rules, maintained by the weekly analyst)

The daily editor follows this file on top of `agent/STYLE_V2.md`. Every rule carries its evidence
tag so nobody mistakes a hunch for a result:

- `[own n=X, p=Y]` our own posts, from `data/insights/latest.json` (only "signal" rows qualify)
- `[market n=X]` patterns in breakout Shorts from `reports/market/` (what works for others in our niches)
- `[research]` published studies / platform documentation
- `[hunch]` reasoned guess, to be tested; never more than 3 hunch rules at once

Rules of the game:
1. Own data beats market data beats research beats hunches. Promote a rule only with evidence;
   demote or delete a rule when our own signal contradicts it.
2. One experiment at a time, one variable per experiment (see "Active experiment").
3. Never copy another creator's script, title wording, footage or thumbnail. Market data informs
   topics and packaging patterns only. Every fact is still verified per DAILY_EDITOR step 4.
4. Do not chase trends that would need misleading titles, unverifiable claims, real tragedies
   for shock value, or medical/financial advice. Compliance rules in DAILY_EDITOR and STYLE_V2 win.
5. Keep variety: YouTube demonetises mass-produced, template-identical content (July 2026 policy).
   No two scripts in a row with the same hook wording pattern.

## Current rules
- Retention target: average viewed >= 70% and no drop below 50% before the reveal. `[research]`
- 30-40 s, one question, answer held to the last quarter, loop ending (STYLE_V2). `[research]`
- Up to 1 of every 3 new scripts may take its topic from a market breakout (verified, original angle,
  our pillar). Mark it `"topic_source": "market:<video url>"` in the script. `[hunch]`
- Write three different first lines in the form the Active experiment assigns, each from a different formula in
  `.claude/skills/yt-script/hooks.json` (ignore its score, see `agent/VOICE.md`), then keep the one whose first three words
  already raise a question ("This glacier looks" does, "One of the" does not). Same for both arms. `[hunch]`
- About half of new scripts are timely and relatable, marked with a `timely` window (DAILY_EDITOR, "Timely and
  relatable"). Owner's choice, 28 Dec 2026, not a test result: read feature `timely` in the comparisons.
- Dated events (sky events, anniversaries with a fixed date) are one kind of timely script. They work when they happen
  3-10 days after publish and are verified on a primary source (NASA, timeanddate, IMO). `[market n=3]`
  (W52: 3 of the top 4 science breakouts were dated sky events, 398-664x views/subs.)

## Active experiment
- Name: `hook_form`
- Question: do statement hooks ("Doctors told patients the pill was fake.") beat question hooks
  ("Why do their frames still hang?")? Why: 7 of our first 8 hooks were questions, so our data
  cannot tell whether the question form works.
- Arms: `hook_form:question` and `hook_form:statement`. Alternate arms script by script (odd SC
  number = question, even = statement). Set `"experiment": "hook_form:<arm>"` in each script.
  Everything else follows the normal rules.
- Progress (W53, 28 Dec): live on YouTube: statement SC-0012, 0014, 0016, 0018; question SC-0013, 0015, 0017.
  1/5 mature per arm. Publishing outages cost about a week: earliest result is the 11 Jan 2027 run. Only tagged
  v2 videos count; v1 videos are untagged.
- Ends when each arm has 5+ different videos that are 7+ days old (`data/insights/latest.json` comparisons for
  feature `experiment`; a video posted on two platforms counts once). Then write the result here (signal or no
  difference), move the winner to "Current rules" if it is a signal, and start the next experiment from the queue.

## Running alongside (owner's choice, 24 Dec 2026)
- Narrator alternates `af_heart` / `am_michael` from one rendered Short to the next. See feature `voice` in
  the comparisons. All Shorts rendered before 24 Dec use af_heart, so judge the voice only on Shorts rendered
  since, and check that hook form, pillar and posting slot are split evenly between the voices first.
  (W53: not even yet. Of the photo Shorts since then, Michael reads 3 of 4 questions, Heart 3 of 4 statements.)
- 3D against photo. Five Shorts drawn as one 3D scene (`"renderer": "3d"`, SC-0026 to SC-0030) against the five
  photo Shorts SC-0021 to SC-0025. Same pillars in both sets (2 science, 2 mysteries, 1 money) and nearly the same
  hook forms. Voices are meant to be 2 Heart and 3 Michael in each set: check the `voice` field after rendering.
  `scripts/publishable_ids.py` posts one of each look per day. Read feature `look` in the comparisons once
  every one of the ten is 7+ days old, and compare only these ten. With 5 per side only a large difference can
  show; a small one means "no answer yet", not "no difference". Not a second script-writing experiment:
  daily scripts keep alternating `hook_form`.

## Experiment queue (analyst reorders using market data)
1. Title packaging: number in title vs no number. (W52 market: 40% of science top-10 titles have a
   number vs 20% of all science results. W53: 50% vs 20%.)
2. Timely vs evergreen: dated-event topic vs evergreen topic, same pillar (science). (W52 market: 3 of
   top 4 science breakouts were dated sky events.)
3. Length: 28-33 s vs 36-42 s.
4. Pillar-specific hook: second person ("Your brain...") vs third person story.
5. First-frame text: headline overlay vs no headline (muted viewers).

## Results log
- (analyst appends: date, experiment, n per arm, lift, p, decision)
- 2026-W52 (21 Dec): hook_form running, 0 mature posts per arm. No decision.
- 2026-W53 (28 Dec): hook_form running, 1 mature video per arm. No decision.
