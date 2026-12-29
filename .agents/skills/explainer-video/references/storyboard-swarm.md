# Dynamic storyboard and script swarm

Use this workflow after Gate 0 writes `videos/<slug>/research.md` and the user confirms scope, sources, and any optional side topics. Skip the swarm only when the user supplies a finished script or asks for a single-beat edit.

Never hardcode the number of agents or their roles. Let `feynman-reviewer` choose the exact swarm roster from `videos/<slug>/research.md`.

Track five workflow steps in the active agent client's plan tool, namely `Research and intake`, `Storyboard swarm`, `User story approval`, `Styleframe race and visual approval`, and `Full build and render`.

## Phase A. Plan the storyboard swarm

1. Confirm `videos/<slug>/research.md` holds verified facts, primary source links, and the user's Gate 0 decisions.
2. Spawn one `feynman-reviewer` subagent in `PLAN_STORYBOARD_SWARM` mode using the active client's subagent tool, or spawn a read-only subagent instructed to read `.agents/skills/explainer-video/references/feynman-reviewer.md`. Pass it `videos/<slug>/research.md` and `videos/<slug>/source.md` when present.
3. Save its returned charter verbatim to `videos/<slug>/storyboard-plan.md`.
4. Check the user's optional model preference file at `~/.config/opencode/pstack-models.md`, `~/.codex/pstack-models.md`, or `~/.gemini/config/rules/pstack-models.md`. If absent, omit model overrides so workers inherit the active session model and note that all arms used the same model.

## Phase B. Fan out the chartered storyboard workers

Spawn all storyboard workers defined in `videos/<slug>/storyboard-plan.md` in one parallel batch. Each worker prompt must stand alone and include:

- The exact paths to `videos/<slug>/research.md`, `videos/<slug>/storyboard-plan.md`, and `videos/<slug>/source.md` when present.
- Instruction to read `.agents/skills/explainer-video/references/pedagogy.md` and `.agents/skills/explainer-video/references/writing-style.md`.
- Its exclusive output path `videos/<slug>/candidates/<agent_slug>.md`.
- Its bespoke role, narrative entry point, and trap to avoid from `storyboard-plan.md`.
- Every factual claim, date, and quantity must come from `research.md`, `source.md`, or explicit Python math. Never invent facts from model memory.
- Instruction to return only a five line summary stating `PASS` or `BLOCKED`, central story spine, beat count, word count, and output path.

Every candidate file must contain five sections:

1. **Central idea in one plain sentence.**
2. **Story arc.** Identify where a viewer could stop and explain what the underlying idea is, why it helps and how to use it. Then trace the limitation, change, evidence and implications where relevant.
3. **Evidence before each key conclusion.** Beside each cutoff, give the viewer's question, a plausible competing answer and the earlier line or visible change that distinguishes them. Keep these notes outside the Python fences. Specify what must stay recognisable across shots.
4. **Named beats** such as `01_...` and `02_...`. Pair literal `self.say("... [bracket] ...")` calls in Python fences with staging notes outside them. For each discovery specify what the viewer tries, the visible evidence, the pause and the reveal. State what question that leaves for the next beat. Follow `references/writing-style.md`. Carry one example through the change. Put `<!-- stop: foundations -->` on its own line between fences before the improvement. Use `<!-- stop: prediction -->` before a key reveal and `<!-- stop: evidence -->` before the outcome. Choose distinct names in playback order when the subject needs different stops.
5. **Alternatives rejected** in two to three bullets.

If a worker drops out, proceed with the remaining candidates and note the dropout in `brief.md`.

## Phase C. Central Feynman review

Run `explainer candidates <slug>` and resolve any extraction errors. Check the count against the calls in each script. Review the narration before the full comparison.

After the scripts arrive, choose a case none of them answered. Change one relevant fact in the task from `research.md`. Verify the expected consequence against the sources or a calculation. Record it privately for the full comparison. Use the same test across candidates where possible. Test the central lesson even when the film uses another topic as an example.

### First viewing

For each candidate, start a fresh `feynman-reviewer` session in `REVIEW_STORYBOARDS` mode with the instruction `First viewing`. Keep each candidate in its own session. Supply only the viewer's assumed knowledge and the output through the earliest stop. For example:

```sh
explainer narration videos/<slug>/candidates/<agent_slug>.md --stop prediction
```

Advance one stop at a time after each reply. At a prediction ask what follows and why. At foundations ask for the what, why and how without mentioning the improvement. Before the results ask how the change affects the example. Finally send the rest and ask for the conclusion and its limits. For older scripts use `--through N` with the last safe line number. Skip duplicate cutoffs. Keep first answers and withhold sources, notes and other candidates throughout.

After the last reply, give the same reader only the new input. Ask what follows and why. Save the first reply verbatim with its supporting lines in `feynman-review.md`. Accept equivalent answers with evidence. A guess or a fact supplied by the reader cannot fill a gap. Record any indispensable visual evidence for Gate 2.

If the client cannot isolate a fresh reader, record that limitation. Quote the exact earlier words that justify each answer and flag any inference that relies on outside knowledge. Describe agent reviews as checks on the script. Only report learner outcomes when actual learners took part.

### Full comparison

Spawn a fresh `feynman-reviewer` in `REVIEW_STORYBOARDS` mode for the full comparison. Pass it:

- First viewing answers, the new case, verified reasoning and unresolved questions for each candidate
- `videos/<slug>/research.md`
- `videos/<slug>/storyboard-plan.md`
- `videos/<slug>/source.md` when present
- Every completed `videos/<slug>/candidates/*.md` file

Save its report verbatim to `videos/<slug>/feynman-review.md`.

If the verdict is `REFRAME`, repair the earliest missing step and repeat Phase C with fresh readers and a new case before showing the digest. If all drafts miss the same step, revisit the shared assumptions in Phase A before commissioning more drafts.

## Phase D. User story taste checkpoint and provisional brief

Before prototyping, present the reviewer's **User decision digest** from `videos/<slug>/feynman-review.md` directly to the user:

- The recommended beat-by-beat spine, the actual opening lines and the spoken conclusion. Let the user judge what they will hear.
- Two to three standout hooks or alternative angles from losing candidates.
- Clickable `file://` links to `research.md`, `feynman-review.md`, and `candidates/*.md`.
- One direct question asking whether to approve the spine, swap in parts from another candidate, or adjust tone, pacing, or facts.

Skip this pause only if the user explicitly asked to run end to end without stopping.

Once the user responds:

1. Start from the approved winning base, or take it verbatim when `APPROVE_WHOLE` needs no edits.
2. Fold in only the reviewer's and user's approved grafts by hand. Keep one story voice and a recognisable example.
3. Audit every final `self.say()` line against `references/writing-style.md` and `videos/<slug>/research.md`.
4. Write `videos/<slug>/brief.md` in the same narration format. Include a short `## Synthesis` note recording the roster, winning base, user and reviewer edits, and any dropouts. If edits changed the explanation, repeat the first viewing on the revised brief before voice synthesis.
