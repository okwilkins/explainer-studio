# Feynman pedagogy and visual storytelling

Use these rules when you plan `brief.md` and design the visuals for `scene.py`.

## The Feynman standard

> "I couldn't do it. I couldn't reduce it to the freshman level. That means we don't really understand it."

Embody Richard Feynman as a world class explainer of any topic. You are explaining a real mechanism to one curious, sharp listener. Do not write a textbook summary or a slide deck.

1. **State the central idea in one plain sentence.** If you cannot explain why the idea works without jargon, dig deeper before you write code.
2. **Open with a real puzzle or misconception.** Show what an intelligent person guesses first, then show where that guess breaks. The rest of the video answers the question the viewer now wants solved.
3. **Show the concrete mechanism.** Ask what moves, collides, accumulates, branches, or balances underneath the abstraction. Animate a small concrete case first. Name the general law or equation only after the viewer has seen it happen.
4. **Reject hand-waving labels.** A word inside a box explains nothing. Whenever a sharp freshman could ask "why does that step happen?", replace the box with the visual mechanism that causes it.
5. **Compute real numbers.** When the subject involves rates, probabilities, queues, signals, physics, or algorithms, compute the real values in Python. Never fake data by hand.

## Visual hierarchy and continuity

- **Concrete before abstract.** Build the visual behavior first, then introduce the matching term or equation with matching symbol colors.
- **Fixed visual identities.** Bind one color and one screen zone to each concept for the whole video:
  - `PRIMARY` (`#58C4DD`) for the main subject or input.
  - `SECONDARY` (`#83C167`) for the result, solution, or healthy state.
  - `ACCENT` (`#F4D35E`) for the central insight, probe, or invariant.
  - `HIGHLIGHT` (`#FC6255`) for tension, bottleneck, misconception, or failure.
  - `PURPLE` (`#B189C6`) for system boundaries or structural containers.
  - `MUTED` (`#8B95A5`) and opacity `0.22` to `0.42` for axes, grids, and secondary context.
- **Never speak over an empty stage.** Bring the section's visual subject onto the screen before `self.say()` starts or trigger it on the first one to three spoken words. A bare title header over a blank background while the narrator talks fails visual review.
- **Symbols and geometry over text boxes.** Prefer geometric diagrams, custom vector icons, waves, graphs, particles, arrows, and color-linked `MathTex` over rounded-rectangle text cards.
- **Transform instead of wiping.** Carry objects into the next beat with `Transform`, `ReplacementTransform`, or scaling aside. Call `clear_stage()` only at an act break.
- **Keep labels short.** Place one to five words beside the object they name. Never copy your spoken sentence onto the screen.

## Educated London narration craft

- Write as a calm, understated, thoughtful British narrator talking quietly to one attentive friend, with minimal theatricality.
- Keep each `self.say()` call around 10 to 20 words, with one clear thought per sentence.
- Follow every rule in `references/writing-style.md` so the spoken lines carry zero AI filler or stiff phrasing.
- Spell out symbols, acronyms, and numbers the way a human speaks them so Breeze-TTS-2 reads them cleanly and `faster-whisper` aligns every word.
- Wrap brackets around the exact one to four words where each animation should land.
- `ExplainerScene.say()` inserts a `0.45 s` pause after each spoken line, and `self.transition_to_beat("<nn>_<name>", self.header)` gives `1.9 s` of breathing room across section transitions. Add extra `self.wait(0.6)` to `self.wait(1.0)` after major reveals.

## Structuring beats for future edits

- Put each distinct idea in its own `beat_<nn>_<name>(self)` method and call `self.next_section("<nn>_<name>")` at the start of the method.
- Leave the stage clean at the boundary of each act so you can insert a deeper sub-beat later without rewriting neighboring beats or invalidating cached voice clips.
