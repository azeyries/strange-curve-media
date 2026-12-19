# Style v2: "one question, held answer, loop" (proposed Dec 2026, not yet the default)

Opt in per script with `"style": "v2"`. Test render: content/experiments/SC-0010-v2.json.
The daily editor keeps writing v1 until the owner approves the switch; then DAILY_EDITOR.md step 5-6
should point here.

Script
- 85-100 words, 30-40 s, voice speed 1.05-1.08.
- Line 1 (<= 8 words) only makes sense if you keep watching ("It won't hear you until tomorrow.").
  Put the plain fact in the scene-0 `headline` for muted viewers.
- Setup, then a "but" turn at ~40%, payoff in the last 25%. Mark the payoff scene `"reveal": true`
  (gets the only riser + hit in the mix). Never give the answer in the first half.
- Last line leads back into line 1 so the replay feels continuous. No endcard, no "follow" line.
- Same sourcing, verification and money-pillar rules as v1.

Visuals
- 12-15 shots, every shot a different image (QC fails v2 on any repeat). Detail crops of one
  high-res image need their own pinned file, so plan distinct pictures.
- Roughly one change every 2.5-3.5 s; hard cuts (no flash). Use `punch` on the hook and reveal only.
- Real imagery first (NASA ids, Commons files, pinned). Max 1 `proc` shot.

Sound (automatic for v2)
- Ambient chord bed, no drums, rolled off above 1.5 kHz, ducked under the voice.
- No per-cut whooshes or stat pops; one riser + soft hit on the reveal line.
