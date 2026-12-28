# Dynamic visual direction swarm

Use this workflow after `videos/<slug>/brief.md` is locked so competing ManimGX visual designs race on taste, restraint, and clarity before you commit to the final render.

Never hardcode visual roles such as forcing a simulation or a spatial icon world onto a topic that only needs clean minimal geometry. Let `feynman-reviewer` dictate how many visual designers to run and what each one builds.

## Phase A. Plan the visual swarm (`PLAN_VISUAL_SWARM`)

1. Spawn one `feynman-reviewer` subagent in `PLAN_VISUAL_SWARM` mode and pass it `videos/<slug>/brief.md`.
2. Save its returned charter verbatim to `videos/<slug>/visual-plan.md`. The charter sets:
   - The visual simplicity standard and negative-space target for this topic.
   - The exact number of visual arms to spawn (typically 2 to 4) and each arm's bespoke folder slug (`01_<slug>`, `02_<slug>`, and so on) and design direction.
   - An explicit do-not-draw list forbidding clutter traps for this topic.
3. Scaffold those exact arms so every arm symlinks `videos/<slug>/voice/`:

	```sh
	explainer visual-candidates <slug> <arm_1> <arm_2> ...
	```

4. Pre-synthesize the locked script lines from `brief.md` into `videos/<slug>/voice/` once while `breeze-voice-server` is running (polling `GET /health` until `"busy": false` between requests) so all parallel visual arms audit and inspect offline with zero redundant TTS calls and zero GPU contention.

## Phase B. Fan out the chartered visual builders

Spawn all visual builder subagents defined in `videos/<slug>/visual-plan.md` in one parallel batch. Give every builder:

- `videos/<slug>/brief.md` (with the requirement to keep every `self.say()` line byte-identical)
- `videos/<slug>/visual-plan.md` (including its bespoke visual direction and the explicit do-not-draw list)
- `.agents/skills/explainer-video/references/manimgx-api.md`
- `.agents/skills/explainer-video/references/pedagogy.md`
- Its exclusive output path `videos/<slug>/visual_candidates/<arm_slug>/scene.py`

Every visual builder must pass three gates before reporting `PASS`:

1. **Restraint and taste.** Keep at least 40% calm dark negative space, one clear focal object at a time, and obey every item in the do-not-draw list. Delete any decorative shape that does not carry causal weight.
2. **Immediate visual presence.** Never speak over an empty or header-only stage. Bring the beat's opening visual onto the screen before `self.say()` or on the first one to three words.
3. **Audit and self-inspection.** Run `explainer visual-audit <arm>/scene.py --strict`, inspect generated `*.visual_review*.png` sheets with your harness's image viewer, and fix every empty opening, clutter warning, layout overlap, or awkward frame before finishing.

Each builder returns a five line summary (`PASS` or `ISSUES`, visual design approach, `visual-audit` counts, review PNG paths, `scene.py` path).

## Phase C. Central Feynman visual review (`REVIEW_VISUALS`)

Spawn one fresh `feynman-reviewer` subagent in `REVIEW_VISUALS` mode. Pass it:

- `videos/<slug>/brief.md`
- `videos/<slug>/visual-plan.md`
- Every arm's `explainer visual-audit` output
- The exact paths to every arm's `*.visual_review*.png` sheets and `scene.py`

Save the reviewer's returned report verbatim to `videos/<slug>/visual-review.md`.

## Phase D. Pick whole, graft, or strip clutter and render final

1. Copy the winning visual candidate to `videos/<slug>/scene.py`.
2. If the verdict is `APPROVE_WITH_GRAFTS` or `REVISE_VISUALS`, apply the reviewer's approved visual grafts and clutter deletions by hand so the scene keeps one coherent, restrained visual language.
3. Run `explainer visual-audit videos/<slug>/scene.py --strict` and inspect the updated `*.visual_review*.png` tiles with your harness's image viewer to confirm zero warnings and calm, uncluttered composition.
4. Run `explainer render videos/<slug>/scene.py` for the final 1080p60 MP4 and `.srt` captions.
