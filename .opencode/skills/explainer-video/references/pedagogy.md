# 3Blue1Brown pedagogy and visual rules

Use these rules while writing `brief.md` and `scene.py`.

## Before writing code

1. **State the misconception.** Write down what a smart viewer first guesses and why it breaks. Show that intuition or edge case early so the real explanation answers a felt question.
2. **Invent a visual mechanism.** Choose a geometric object, transformation, or real Python computation that makes the core invariant visible. Never turn a summary into bulleted slides that `FadeIn` and `FadeOut`.
3. **Compute real numbers.** When animating gradients, waves, matrices, probability, or algorithms, compute the real values in Python. Never fake trajectories or numbers by hand.

## Visual hierarchy and continuity

- **Geometry before algebra.** Build the visual behavior first, then introduce the matching formula with matching symbol colors.
- **Fixed identities.** Assign one color and one screen zone to each concept and keep both unchanged across the video.
  - `PRIMARY` (`#58C4DD`) for the main object or input.
  - `SECONDARY` (`#83C167`) for the transformed result or target.
  - `ACCENT` (`#F4D35E`) for the key insight, highlight, or moving probe.
  - `HIGHLIGHT` (`#FC6255`) for error, tension, or counterexample.
  - `MUTED` (`#8B95A5`) and opacity `0.22` to `0.42` for axes, grids, and secondary context.
- **Transform rather than reset.** Carry objects into the next beat with `Transform`, `ReplacementTransform`, or scaling to a corner. Use `clear_stage()` only at a genuine act break.
- **Keep labels short.** Put 1 to 5 words next to the object they name. Never print the spoken sentence on screen.

## Writing scripts for Breeze-TTS-2

- Write short, direct sentences meant for the ear, around 10 to 20 words per `self.say()` call.
- Spell out math notation the way a human speaks it. Write `"d sub k"`, `"square root of d"`, `"x squared"`, `"e to the i pi"`, and `"two x"` rather than raw symbols.
- Keep punctuation natural with commas and periods so Breeze paces clauses cleanly.
- Put brackets around the exact 1 to 4 words where an animation should land.
- End key reveals with `self.wait(0.8)` to `self.wait(1.5)` so the viewer has time to read the visual before the next sentence begins.
