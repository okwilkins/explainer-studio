# Dynamic storyboard and script swarm

Use this workflow to explore genuinely different story arcs and scripts before locking `videos/<slug>/brief.md`. Skip it only when the user hands you a finished script or asks for a surgical edit to one beat.

Never hardcode the number of agents or their roles. Let `feynman-reviewer` dictate the exact swarm roster for each topic.

Track five workflow steps using your harness's plan tool: `Plan swarm`, `Fan out`, `Feynman review`, `Synthesize brief`, and `Visual swarm and render`.

## Phase A. Plan the storyboard swarm (`PLAN_STORYBOARD_SWARM`)

1. Ingest external material first when given an arXiv ID, PDF, or codebase path so every worker reads the same `videos/<slug>/source.md`.
2. Spawn one `feynman-reviewer` subagent in `PLAN_STORYBOARD_SWARM` mode (using your harness's subagent tool mapped in `SKILL.md`, or a read-only subagent instructed to read `.agents/skills/explainer-video/references/feynman-reviewer.md`). Pass it the topic, any user preferences, and `videos/<slug>/source.md` when present.
3. Save its returned charter verbatim to `videos/<slug>/storyboard-plan.md`. The charter sets:
   - The natural runtime range for this topic (no artificial two-minute cap).
   - The familiar starting ground and base-principles buildup sequence.
   - The exact number of storyboard workers to spawn (typically 2 to 5) and each worker's bespoke filename slug (`01_<slug>.md`, `02_<slug>.md`, and so on) and narrative design angle.
   - Shared story guardrails naming what must be built gradually rather than dumped cold.
4. Check the user's harness model preference file if present (`~/.config/opencode/pstack-models.md`, `~/.codex/pstack-models.md`, or `~/.gemini/config/rules/pstack-models.md`). If absent, omit model overrides so workers inherit the active session model and note that all arms used the same model.

## Phase B. Fan out the chartered storyboard workers

Spawn all storyboard worker subagents defined in `videos/<slug>/storyboard-plan.md` in one parallel batch. Each worker prompt must stand alone and include:

- The topic, natural runtime target, and shared guardrails from `videos/<slug>/storyboard-plan.md`.
- The exact path to `videos/<slug>/source.md` when present.
- Instruction to read `.agents/skills/explainer-video/references/pedagogy.md` and `.agents/skills/explainer-video/references/writing-style.md`.
- Its own exclusive output file path `videos/<slug>/candidates/<agent_slug>.md`.
- Its bespoke role, narrative entry point, and trap to avoid from `storyboard-plan.md`.
- Instruction to return only a five line summary (`PASS` or `BLOCKED`, central story spine, beat count, word count, output path).

Every candidate file must contain these sections:

1. **Central idea in one plain sentence.**
2. **Base-principles starting ground and story arc** showing how each beat earns the next question instead of dumping the viewer in.
3. **Minimal visual motif and fixed color/zone map.**
4. **Named beats** (`01_...`, `02_...`) with restrained ManimGX visual staging and full `self.say("... [bracket] ...")` lines obeying `references/writing-style.md`.
5. **Alternatives rejected** in two to three bullets.

If a worker drops out, proceed with the remaining candidates and note the dropout in `brief.md`.

## Phase C. Central Feynman review (`REVIEW_STORYBOARDS`)

After all workers complete, run `explainer candidates <slug>` and spawn one fresh `feynman-reviewer` subagent in `REVIEW_STORYBOARDS` mode. Pass it:

- `videos/<slug>/storyboard-plan.md`
- `videos/<slug>/source.md` when present
- Every completed `videos/<slug>/candidates/*.md` file

Save its report verbatim to `videos/<slug>/feynman-review.md`.

If the verdict is `REFRAME`, read the reviewer's stated buildup gap and run one fresh Phase B pass before writing `brief.md`.

## Phase D. Pick whole or graft into `brief.md`

Read `videos/<slug>/feynman-review.md` and the winning candidate end to end.

- If the verdict is `APPROVE_WHOLE`, lock the winning candidate's story and script directly into `videos/<slug>/brief.md`.
- If the verdict is `APPROVE_WITH_GRAFTS`, start from the single winning base and fold in only the reviewer's approved parts by hand so the video keeps one unified story voice and visual motif.
- Audit every final `self.say()` line against `references/writing-style.md`.
- Include a short `## Synthesis` note recording the reviewer's roster, the winning base, any accepted grafts or cuts, and any dropouts.
