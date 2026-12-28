# Feynman pedagogy and 3Blue1Brown storytelling

Use these rules when you plan `brief.md` and design the visuals for `scene.py`.

## The 3Blue1Brown story principle

> "I couldn't do it. I couldn't reduce it to the freshman level. That means we don't really understand it."

Never dump the viewer straight into a mechanism, an equation, or a rapid list of facts. A great explainer is a story of discovery that builds the picture from base principles one brick at a time.

1. **Start in familiar ground.** Open with an everyday observation, a concrete question, or a simple object the viewer already understands. Let the viewer sit with the puzzle for a beat before introducing any technical idea.
2. **Earn every new layer.** Never introduce a concept, ratio, or visual object until the previous beat creates a concrete question that demands it. Each beat should answer the exact "wait, why?" left hanging by the beat before it.
3. **Give the story the runtime it deserves.** Videos are not capped under two minutes. A focused single idea usually takes 2 to 5 minutes, a conceptual mechanism takes 4 to 8 minutes, and a full research paper or codebase walkthrough takes 8 to 15 minutes, unless the user asks for a short clip. Take the time needed for the listener to think along with you.
4. **State the central idea in one plain sentence.** Before writing a single beat, know the one simple mechanism underneath the whole story. If it takes jargon to state, dig deeper first.
5. **Compute real numbers.** When the subject involves rates, probabilities, queues, signals, physics, or algorithms, compute the real values in Python. Never fake data by hand.

## Visual taste, restraint, and negative space

AI tends to fill empty canvas with decorative shapes, clip-art icons, cartoon people, and side-panel checklists. Fight that habit relentlessly. Great 3Blue1Brown frames feel calm, minimal, and effortless to read.

- **One focal point at a time.** Keep at least 40% of every frame as clean dark background (`BG`). Show one evolving object, or at most two objects in a direct side-by-side comparison.
- **Apply the deletion test to every shape.** Before adding any mobject, ask: "If I delete this shape, does the explanation lose a causal step?" Delete cartoon scenery, stick-figure people, decorative rings, side-panel checklists, status badges, and filler shapes.
- **Simple beats clever.** If a clean curve, a moving dot, a pair of vectors, or a simple geometric transform teaches the mechanism clearly, do not add a particle simulation or extra subplot.
- **Build progressively and fade the past.** Introduce one clean element, morph it smoothly into the next state with `Transform` or `ReplacementTransform`, and dim (`OPACITY_CONTEXT`) or fade out earlier steps rather than accumulating clutter.
- **Never speak over an empty stage.** Bring the beat's opening visual onto the screen before `self.say()` starts or on its first one to three spoken words. A bare title over an empty screen fails visual review.
- **Symbols and geometry over text boxes.** Prefer clean geometry, curves, vectors, and color-linked `MathTex` over rounded-rectangle text slides. Keep on-screen text minimal (typically one to four short anchors visible at once, never a bulleted list).
- **Fixed visual identities.** Bind one color and one screen zone to each concept for the whole video:
  - `PRIMARY` (`#58C4DD`) for the main subject or input.
  - `SECONDARY` (`#83C167`) for the result, solution, or healthy state.
  - `ACCENT` (`#F4D35E`) for the central insight, probe, or invariant.
  - `HIGHLIGHT` (`#FC6255`) for tension, bottleneck, misconception, or failure.
  - `PURPLE` (`#B189C6`) for system boundaries or structural containers.
  - `MUTED` (`#8B95A5`) and opacity `0.22` to `0.42` for axes, grids, and secondary context.

## Educated London narration craft

- Write as a calm, understated, thoughtful British narrator talking quietly to one attentive friend, with minimal theatricality.
- Keep each `self.say()` call around 10 to 20 words, with one clear thought per sentence.
- Follow every rule in `references/writing-style.md` so the spoken lines carry zero AI filler or stiff phrasing.
- Spell out symbols, acronyms, and numbers the way a human speaks them so Breeze-TTS-2 reads them cleanly and `faster-whisper` aligns every word.
- Wrap brackets around the exact one to four words where each animation should land.
- `ExplainerScene.say()` inserts a `0.45 s` pause after each spoken line, and `self.transition_to_beat("<nn>_<name>", self.header)` gives `1.9 s` of breathing room across section transitions. Add extra `self.wait(0.6)` to `self.wait(1.0)` after major reveals.

## Structuring beats for future edits

- Put each distinct story step in its own `beat_<nn>_<name>(self)` method and call `self.next_section("<nn>_<name>")` at the start of the method.
- Leave the stage clean at each act break so you can insert a deeper sub-beat later without rewriting neighboring beats or invalidating cached voice clips.
