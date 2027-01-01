# 3D Shorts

One subject, built as a 3D model, explained in one continuous scene. three.js drawn on the CPU in headless
Chromium, so it runs on a normal GitHub runner for $0.

- `kit.js`: renderer, light, sky, the "slice" (cut anything open and it looks solid), carved rock, people, labels, captions, camera.
- `ocean.js`: deep water. Visible light beams with real shadows in them, glow, bloom, drifting specks. Used by `scenes/deepsea.js`.
- `scenes/<name>.js`: one subject. Builds the model, then exports `tell({ at, s, E })`:
  `at(scene, word, nth)` is when a word is spoken, `s[i]` when scene i starts, `E` the end. It returns `shots`
  (camera keys `[time, position, look-at, fov]`; each array is one take, a new array is a cut), `world(t)` and `overlay(t)`.
- Every frame depends only on `t`, so the video renders in parallel parts and always comes out the same.

A script uses it with `"style": "3d"`, `"renderer": "3d"`, `"scene3d": "<name>"` and `"source_label"`.
Everything else (narration, sound, quality checks, publishing) is the normal pipeline: `python -m pipeline.produce --id SC-0027`.

To look at single frames after a first run: `node renderer3d/render.cjs build/SC-0027 stills 1.5,8,20`.

Rules of thumb
- Start in the middle of the action and end on the same frame, so the Short loops.
- Label anything that is a guess or not to scale. Check facts before modelling.
- Two solids sharing a face flicker: leave a gap of a few centimetres.
- `deepsea.js` also has a 10,000-fish flock (replayed from its start, so every part agrees), a squid posed by formulas, and a light-through-jelly shader.
- Big textured surfaces: keep `anisotropy` at 1 and split them into slices. That cut a frame by about a third.
- Hide what the cut face covers. Hidden solids still cost render time.
