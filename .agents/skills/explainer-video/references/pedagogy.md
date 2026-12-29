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

## Teach a change through one example

For a paper or technical improvement, let the viewer run the original method once before asking them to reason about a shortcut.

1. Give the viewer a specific input and a goal. Follow the input until the viewer can say what comes out. A hypothetical example is fine when you label it. Never present an illustrative answer as a measured model output.
2. Show what the original method buys and what it costs. If it repeats a step, show what information changes on the second pass. Let the viewer identify the wait, error or expense before naming the new method.
3. Run the same example with the authors' change. Point to what stayed fixed, what changed and why the outcome follows. For a shortcut, show who needed the old result and where the replacement comes from. Distinguish an exact guarantee from a measured approximation.
4. Interpret the evidence. Explain what a score measures and which direction is better before giving it. Compare like with like, name the unit and say how large the difference is in everyday terms. Put precision on screen when reading it aloud would interrupt the explanation. State what the test leaves open.
5. Answer the opening question aloud. Read the spoken lines together. When the subject changes, give the reason the next step matters. Replace a chain of short disconnected statements with a cause and its consequence.

For example, suppose the supplied sentence ends in "The sky is blue". Keep "blue" visible as the answer the model must score. A model that puts more probability on "blue" gets a smaller penalty for that word. Now an average loss has a meaning. The sentence illustrates the test. It says nothing about the model's measured probabilities.

## Visual taste, restraint, and negative space

AI tends to fill empty canvas with decorative shapes, clip-art icons, cartoon people, and side-panel checklists. Fight that habit relentlessly. Great 3Blue1Brown frames feel calm, minimal, and effortless to read.

- **One focal point at a time.** Keep at least 40% of every frame as clean dark background (`BG`). Show one evolving object, or at most two objects in a direct side-by-side comparison.
- **Apply the deletion test to every shape.** Before adding any mobject, ask: "If I delete this shape, does the explanation lose a causal step?" Delete cartoon scenery, stick-figure people, decorative rings, side-panel checklists, status badges, and filler shapes.
- **Simple beats clever.** If a clean curve, a moving dot, a pair of vectors, or a simple geometric transform teaches the mechanism clearly, do not add a particle simulation or extra subplot.
- **Keep the example recognisable.** Say what each row, column and arrow represents when it appears. Show the direction of one transfer before drawing the rest. Keep the input and necessary labels visible while the mechanism changes. Introduce a symbol beside its concrete referent before substituting it. Dim secondary context with `OPACITY_CONTEXT` and remove it once the comparison is complete.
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
