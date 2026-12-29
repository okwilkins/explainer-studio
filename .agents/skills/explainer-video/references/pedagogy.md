# Feynman pedagogy and 3Blue1Brown storytelling

Use these rules when you plan `brief.md` and design the visuals for `scene.py`.

## The 3Blue1Brown story principle

> "I couldn't do it. I couldn't reduce it to the freshman level. That means we don't really understand it."

Never dump the viewer straight into a mechanism, an equation, or a rapid list of facts. A great explainer is a story of discovery that builds the picture from base principles one brick at a time.

1. **Start in familiar ground.** Open with an everyday observation, a concrete question, or a simple object the viewer already understands. Let the viewer sit with the puzzle for a beat before introducing any technical idea.
2. **Earn every new layer.** Let the viewer try a plausible answer. Show where it falls short. Demonstrate the missing step before naming it. When the question changes, say what the previous answer leaves unresolved. Keep the same person making the decision or make the handover explicit.
3. **Give the story the runtime it deserves.** Videos are not capped under two minutes. A focused single idea usually takes 2 to 5 minutes, a conceptual mechanism takes 4 to 8 minutes, and a full research paper or codebase walkthrough takes 8 to 15 minutes, unless the user asks for a short clip. Take the time needed for the listener to think along with you.
4. **State the central idea in one plain sentence.** Before writing a single beat, know the one simple mechanism underneath the whole story. If it takes jargon to state, dig deeper first.
5. **Compute real numbers.** When the subject involves rates, probabilities, queues, signals, physics, or algorithms, compute the real values in Python. Never fake data by hand.

## Plan at three scales

**Whole film.** Before introducing an improvement, teach the underlying idea well enough that the opening could stand alone. Check what the viewer can explain:

- **What is it?** Show one familiar input and the operation that makes this method different. Name it once the viewer can recognise it.
- **Why use it?** Compare it with a plausible alternative under the same constraint. Let the viewer see what it buys and what it costs.
- **How does it work?** Trace one example. Show what changes, what stays fixed and why the change matters. Give the viewer a chance to work out the next step.

Then show the limitation, the proposed change, how it addresses that limitation, the evidence and what follows in practice. Repeat the three questions for any unfamiliar prerequisite. Use these questions to plan the story. Let a puzzle introduce the need early. Skip headings in the film and stop when the viewer can answer the opening question. If time runs short, cut secondary claims first.

**One concept.** Begin one level below the term you want to teach. Observe something familiar, try a plausible solution and show where it falls short. Change one thing. Let the viewer infer the consequence and then explain what generalises. State where a toy example stops matching the real system.

**One animation.** Write the spoken cue and the visible operation together. Keep the evidence on screen, allow time for a prediction, then reveal the result. Carry the relevant object into the next shot so the viewer can follow the reasoning.

For example, a machine doubles three to give six. Ask how to reach twelve with one machine. Hold on six and the empty input. Move six back into that input before showing twelve. The operation stayed fixed and the input changed. The drawing explains reuse. It cannot establish that a trained model improves when it repeats a calculation.

## Work back from what the viewer should be able to do

For each key conclusion, ask, "Could a different answer still fit everything the viewer has seen and heard so far?" Name one plausible alternative. Find the smallest observation that distinguishes the answers. If the viewer needs a rule to interpret that observation, show how to use the rule first. State any assumptions. Pause long enough to make the comparison before giving the answer.

For example, a process stops when a running total reaches one. The total is 0.77. A gauge shows room for 0.23. Will the next step stop the process? A score of 0.10 would leave the total at 0.87. A score of 0.30 would take it to 1.07. Show the incoming score before filling the gauge. The remaining room alone cannot settle the question.

Keep this test tied to the opening promise. A viewer learning to use a tool should be able to choose a next action and explain why. A viewer learning about uncertain evidence should be able to say which claims it supports and what remains unknown. Allow several supported answers. Test one new case during review. The film itself can tell a continuous story without a quiz.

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
- **Draw what the viewer needs to inspect.** For a sentence, edit the actual words. For a user choice, show enough of the request to judge the reply. For quantities, use a common reference and scale. Use geometry when its movement, length or position lets the viewer infer something. Remove marks that only repeat a label or announce a result.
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
