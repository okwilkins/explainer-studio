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
2. **Base-principles starting ground and story arc** showing how each beat earns the next question instead of dumping the viewer in.
3. **Minimal visual motif and fixed color and zone map.**
4. **Named beats** such as `01_...` and `02_...` with restrained ManimGX visual staging and full `self.say("... [bracket] ...")` lines obeying `references/writing-style.md`.
5. **Alternatives rejected** in two to three bullets.

If a worker drops out, proceed with the remaining candidates and note the dropout in `brief.md`.

## Phase C. Central Feynman review

After all workers complete, run `explainer candidates <slug>` and spawn one fresh `feynman-reviewer` subagent in `REVIEW_STORYBOARDS` mode. Pass it:

- `videos/<slug>/research.md`
- `videos/<slug>/storyboard-plan.md`
- `videos/<slug>/source.md` when present
- Every completed `videos/<slug>/candidates/*.md` file

Save its report verbatim to `videos/<slug>/feynman-review.md`.

If the verdict is `REFRAME`, fix the stated buildup or source gap and run one fresh Phase B pass before showing the digest to the user.

## Phase D. User story taste checkpoint and `brief.md` lock

Before locking `videos/<slug>/brief.md` or synthesizing any audio, present the reviewer's **User decision digest** from `videos/<slug>/feynman-review.md` directly to the user:

- The recommended beat-by-beat spine with one plain sentence per beat.
- Two to three standout hooks or alternative angles from losing candidates.
- Clickable `file://` links to `research.md`, `feynman-review.md`, and `candidates/*.md`.
- One direct question asking whether to approve the spine, swap in parts from another candidate, or adjust tone, pacing, or facts.

Skip this pause only if the user explicitly asked to run end to end without stopping.

Once the user responds:

1. Start from the approved winning base, or take it verbatim when `APPROVE_WHOLE` needs no edits.
2. Fold in only the reviewer's and user's approved grafts by hand so every beat keeps one story voice and one visual motif.
3. Audit every final `self.say()` line against `references/writing-style.md` and `videos/<slug>/research.md`.
4. Write `videos/<slug>/brief.md` including a short `## Synthesis` note recording the roster, winning base, user and reviewer edits, and any dropouts.
