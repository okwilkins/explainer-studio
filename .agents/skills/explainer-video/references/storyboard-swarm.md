# Gate 1. Choose the story

Paths below are relative to `videos/<slug>/`. For a finished user script, skip competing drafts and check the supplied story directly.

## Draft in parallel

Give `feynman-reviewer` in `PLAN_STORYBOARD_SWARM` mode the verified `research.md` and any `source.md`. Save its reply as `storyboard-plan.md`. Launch the planned workers together. Give each the source paths, plan, assigned approach, `pedagogy.md`, `writing-style.md` and its own `candidates/<name>.md`. Give the planner and writers access to the actual figures linked in `research.md`. Use only findings verified in the packet. Leave unresolved claims out of the story.

When approaches share a setup or conclusion, write those beats once. Have each writer draft the part where the explanations differ, with enough context for the prediction and its consequence. Assemble each reading with the shared beats before testing it. Use full competing drafts when the approaches change the whole story.

Read the opening, transitions, and ending together with the drawing notes. What does each scene make the viewer want to see next? Cut or move detours. If the user asked for a brief example, try replacing it. If the opening question or conclusion collapses, the example has become the subject.

Each writer returns the path and central idea. In the file:

- State the question and plain answer. Trace facts to research or computation. Use only analogies verified in `research.md`. Cite each beside its beat outside narration. Keep the citation in `brief.md`.
- Open the relevant figures. Attach the figure note to the beat outside the spoken lines. Say what the viewer sees first, what stays fixed and what the next cue reveals. Explain any departure from the research recommendation.
- Write named beats. Beside the spoken lines note the visible operation, the tempting alternative and what settles the choice. Mark when to hold and what the viewer needs next. Avoid repeating a separate outline.
- Put only active narration in lowercase Python fences. Use literal `self.say("... [cue] ...")` calls. Describe rejected alternatives in plain prose. Put each unique stop on its own line between fences, **after the clues and before the first answer**.

For example, assume the viewer knows the current total is 77 and the process stops at 100 or more.

```python
self.say("The next step adds [thirty]. Will the process stop?")
```

<!-- stop: threshold -->

```python
self.say("We only needed [twenty three]. Thirty takes the total to [a hundred and seven].")
```

## Check the reasoning

For a script with several stops, the orchestrator can run `explainer narration <path> --sections` once. Keep this JSON private. It contains all the answers. Each entry gives only the new lines up to its stop. A null stop marks the ending. Give each reader only the next set of lines after recording the previous reply. Repeat extraction after any edit.

Run `explainer candidates <slug>` and compare extracted lines with the intended speech. Fix omissions or spoilers before sharing. Choose the hardest inference, even when it falls between chapter boundaries. Also check the standalone foundations before an improvement and the interpretation before measured results where relevant. Combine coincident stops.

1. After seeing the drafts, privately choose a new input that tests the promised ability. Verify the consequence from sources or calculation. Try solving it by copying the example's positions, labels or answer. If that works, change one fact so the shortcut fails. For example, use a new sentence and move the missing entry one word earlier. Use a paired case only when needed. Give candidates the same test.
2. Start a fresh `REVIEW_STORYBOARDS` session per candidate with `First viewing`. Give only assumed knowledge and the output of `explainer narration <path> --stop <name>` up to the first stop. For older scripts use `--through N`. After each reply send only the next portion. Finish the script, then give the new input without hints. Ask what follows and why. Withhold notes, sources and answers.
3. Save first replies verbatim in `feynman-review.md`. Give a fresh full reviewer those replies, the assembled drafts, verified reasoning, cases, plan, sources, and linked figures. Append its `REVIEW_STORYBOARDS` decision. For `REFRAME`, repair the earliest gap. Recheck changed reasoning with a fresh reader and unused case. If all writers miss the same step, revisit their shared premise.

## Agree on the story

Keep `Direction` at the top of `brief.md`. Replace the draft below it with the selected story. Complete any missing beats. Test the full sequence before approval. Reuse a first reply only if the reader would receive exactly the same evidence through that stop. When an earlier clue changes, test every prediction that depends on it again.

Show the recommended opening, progression, conclusion and meaningful alternatives. Link the candidates, sources and review. Ask for story or pacing changes. Save the chosen beats in `brief.md` with a short note on the base, borrowed ideas, user edits and dropouts. Keep each beat's figure note and working links in the brief, including for a supplied script. Recheck any change to the explanation. Leave wording and staging open through Gate 2.

If the user wants a learner study, compare matched cuts with one change. Ask real viewers to explain an unseen example later without replay. Record preference separately.
