# Daily editor errors and blocks

## 2026-12-20 (run at 02:43 UTC)
- Wrote 2 of 3 Shorts (SC-0012 Mars two speeds of sound, SC-0013 Voynich manuscript). Queue now 2 of 6.
- Blocked on the third (money pillar, planned SC-0014 "IKEA effect"): Wikimedia Commons returned HTTP 429
  on most API searches and file downloads from the editor sandbox for ~40 minutes (origami searches failed
  3 of 3 retries spaced 40 s apart). Not enough curated, licensed images for 12+ distinct shots, so the
  script was not written rather than shipped with unvetted images or graphics.
- Research already verified, for the next run (no need to redo): Norton, Mochon & Ariely (2012), "The IKEA
  Effect: When Labor Leads to Love", J. Consumer Psychology 22(3), 453-460, doi:10.1016/j.jcps.2011.08.002
  (PDF: Harvard DASH handle 1/12136084). Exp 1A: N=52, builders of a plain black IKEA storage box bid
  $0.78 vs $0.48 for pre-assembled ("63% premium"). Exp 1B: N=106, builders bid $0.23 for their own
  origami frog/crane, non-builders $0.05 for the same pieces, non-builders $0.27 for experts' origami
  (abstract: "saw their amateurish creations as similar in value to experts' creations"). Exp 2 Lego: build
  $0.84 own vs $0.42 partner; build-then-unbuild no significant difference. Exp 3: incomplete assembly
  $0.59 vs complete $1.46. Commons candidates found but not yet viewed: File:Flat pack furniture.jpg,
  File:Allen keys.jpg, File:Two allen keys.jpg, File:Lego bricks.jpg, File:Lego Color Bricks.jpg,
  File:Pile of light gray LEGO bricks at a LEGO store.jpg, File:Cardboard box.jpg,
  File:Assembling furniture (3840186153).jpg (check for logos/faces before use).
- Tip: Commons is much more reliable with 40+ s between calls; NASA images API had no limits.
