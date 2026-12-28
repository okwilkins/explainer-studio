# Storyboard and script swarm with central Feynman review

Use this workflow to cast a wide net across visual metaphors, story arcs, and spoken scripts before writing `scene.py`. Skip the swarm only when the user supplies a finished storyboard or requests a single-beat edit.

Open a todo list with five entries before spawning workers: `Frame`, `Fan out`, `Feynman review`, `Graft and lock`, and `Build and verify`.

## Phase A. Frame

1. Ingest external material first when given an arXiv ID, PDF, or codebase path so every worker reads the same `videos/<slug>/source.md`.
2. Create isolated candidate paths under `videos/<slug>/candidates/` so parallel workers never touch the same file:
   - `videos/<slug>/candidates/01_first_principles.md`
   - `videos/<slug>/candidates/02_counterexample.md`
   - `videos/<slug>/candidates/03_concrete_toy.md`
   - `videos/<slug>/candidates/04_inverted_reveal.md`
3. State the target video length and audience assumptions in one sentence.
4. Check `/home/oli/.config/opencode/pstack-models.md` if present to pick diverse worker and reviewer models. If no model file exists, omit `model` so workers inherit the session model and state that all arms used the same model.

## Phase B. Fan out

Spawn all four `general` subagents in one message. Each worker brief must stand alone and include:

- The topic and target length.
- The exact path to `videos/<slug>/source.md` when present.
- Instruction to read `.opencode/skills/explainer-video/references/pedagogy.md` and `references/writing-style.md`.
- Its own exclusive output file path under `videos/<slug>/candidates/`.
- Its assigned explanatory lens from the table below.
- Instruction to return only a five line summary (`PASS` or `BLOCKED`, central metaphor, beat count, word count, output path) so the main context stays small.

| Candidate file | Lens | Angle |
| :--- | :--- | :--- |
| `01_first_principles.md` | First principles | Strip away all terminology and build the idea from the single underlying invariant. |
| `02_counterexample.md` | Counterexample | Open with the most plausible wrong guess, push it until it breaks, and let the repair expose the real mechanism. |
| `03_concrete_toy.md` | Concrete toy | Run the smallest computable example with real numbers or states, then zoom out to the general law. |
| `04_inverted_reveal.md` | Inverted reveal | Start from the surprising end result or real-world consequence, then peel back one layer at a time to show why it happens. |

Every candidate file must contain these sections:

1. **Central idea in one plain sentence.**
2. **Misconception to break.**
3. **Visual mechanism and fixed color/zone map.**
4. **Named beats** (`01_...`, `02_...`) with exact on-screen visuals and full `self.say("... [bracket] ...")` lines obeying `references/writing-style.md`.
5. **Alternatives rejected** in two to three bullets.

If a worker drops out or fails to write its file, proceed with the remaining candidates and note the dropout in the final synthesis.

## Phase C. Central Feynman review

After all Phase B workers finish, spawn one fresh `feynman-reviewer` subagent. Pass it:

- The topic and target length.
- The path to `videos/<slug>/source.md` when present.
- The exact paths to all completed `videos/<slug>/candidates/*.md` files.

Save the reviewer's returned report verbatim to `videos/<slug>/feynman-review.md`.

If the verdict is `REFRAME`, read the reviewer's stated missing mechanism, sharpen the Phase A framing, and run one fresh Phase B pass before coding.

## Phase D. Graft and lock

Read `videos/<slug>/feynman-review.md` and the winning candidate end to end.

1. Start from the single winning base. Never stitch conflicting visual metaphors from different candidates.
2. Fold each approved graft in by hand so every beat shares one visual language, one color map, and one narrator voice.
3. Audit every final `self.say()` line against `references/writing-style.md`.
4. Write `videos/<slug>/brief.md` with the locked storyboard, full spoken script, and a short `## Synthesis` section naming the winning base, each accepted graft and its source candidate, what was cut, and any worker dropouts.

## Phase E. Build and verify

Proceed to `scene.py`, `explainer inspect`, storyboard PNG reading, and `explainer render` as specified in `SKILL.md`.
