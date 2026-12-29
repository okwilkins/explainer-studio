# Dynamic visual direction swarm

Use this workflow after the user approves `videos/<slug>/brief.md`. Test competing ManimGX visual languages cheaply on two to three signature beats first, with zero TTS calls, so the user inspects real rendered PNG frames and gives taste before full scene coding and voice generation run.

Never hardcode visual roles such as forcing a simulation or a spatial icon world onto a topic that needs simple geometry. Let `feynman-reviewer` choose how many visual arms to run, which signature beats to prototype, and what each arm builds.

## Phase A. Plan the visual swarm

1. Spawn one `feynman-reviewer` subagent in `PLAN_VISUAL_SWARM` mode and pass it `videos/<slug>/brief.md` and `videos/<slug>/feynman-review.md` when present.
2. Save its returned charter verbatim to `videos/<slug>/visual-plan.md`. The charter defines:
   - The visual simplicity standard and negative-space target for this topic.
   - Two to three signature key beats from `brief.md` to prototype first as silent styleframes.
   - The exact arm count, typically 2 to 4, and each arm's bespoke folder slug such as `01_<slug>` and `02_<slug>` and visual language.
   - An explicit do-not-draw list forbidding clutter traps for this topic.
3. Create the arm directories and `voice/` symlinks:

	```sh
	explainer visual-candidates <slug> <arm_1> <arm_2> ...
	```

## Phase B1. Fast silent key-beat styleframe race

Spawn all visual builder subagents defined in `videos/<slug>/visual-plan.md` in one parallel batch. Give every builder:

- `videos/<slug>/brief.md`
- `videos/<slug>/visual-plan.md`, including the chosen signature key beats, its bespoke visual direction, and the explicit do-not-draw list
- `.agents/skills/explainer-video/references/manimgx-api.md`
- `.agents/skills/explainer-video/references/pedagogy.md`
- Its exclusive preview path `videos/<slug>/visual_candidates/<arm_slug>/styleframes.py`

Rules for `styleframes.py`:

1. **Zero TTS calls.** Subclass `ExplainerScene` and animate only the two to three signature key beats from `visual-plan.md` using `self.play(...)` and `self.wait(...)` with zero `self.say()` calls so every arm renders PNG sheets in seconds offline.
2. **Restraint and taste.** Keep at least 40 percent calm dark negative space, one focal object at a time, and obey every item in the do-not-draw list. Delete any decorative shape that does not carry causal weight.
3. **Google Python style.** Keep lines within 80 characters, add clean docstrings, and compute real physics or data values in Python.
4. **Audit and self-inspect.** Run `explainer visual-audit <arm>/styleframes.py --strict`, open every generated `*.visual_review*.png` sheet with the active client's image viewer, and fix every clutter warning, layout overlap, or awkward frame before reporting `PASS`.

Each builder returns a five line summary stating `PASS` or `ISSUES`, visual design approach, `visual-audit` counts, review PNG paths, and `styleframes.py` path.

## Phase C. Central Feynman visual review and user taste checkpoint

1. Spawn one fresh `feynman-reviewer` subagent in `REVIEW_VISUALS` mode. Pass it `videos/<slug>/brief.md`, `videos/<slug>/visual-plan.md`, every arm's `explainer visual-audit` output, and the exact paths to every arm's `*.visual_review*.png` sheets and `styleframes.py`.
2. Save the reviewer's report verbatim to `videos/<slug>/visual-review.md`. For `REVISE_VISUALS`, repair the missing or confusing step and repeat the review before presenting a choice.
3. **Pause for user visual taste.** Present the reviewer's **User visual taste digest** along with clickable `file://` links to each arm's rendered PNG sheets and `visual-review.md`. Ask the user to approve the winning visual language, request specific grafts across arms, or flag shapes and layouts to simplify before building the full video.

Skip this pause only if the user explicitly asked to run end to end without stopping.

## Phase D. Pre-warm voice, build full `scene.py`, audit, and render

Only after the user approves the visual direction from the styleframes:

1. Pre-synthesize all locked `self.say()` lines from `brief.md` into `videos/<slug>/voice/` once while `breeze-voice-server` is running. Poll `GET /health` until `"busy": false` between requests so Breeze never drops a clip with HTTP 409.
2. Expand the winning arm's approved visual language, reviewer grafts, and user taste edits into the complete `videos/<slug>/scene.py` using every `self.say()` line from `brief.md` byte-for-byte. Follow the Google Python Style Guide.
3. Run `explainer visual-audit videos/<slug>/scene.py --strict` and inspect every generated `*.visual_review*.png` sheet with the active client's image viewer. Confirm zero warnings, zero layout problems, and calm uncluttered framing across every beat.
4. Run `explainer render videos/<slug>/scene.py --draft`. Read the draft captions in order. Use the `.srt` to choose times when the example appears, immediately before and after the key change, and when the result appears. Run `explainer frames videos/<slug>/<Scene>.mp4 <timestamps> --captions`. Open the extracted PNGs. Include neighbouring cues when a sentence crosses a subtitle boundary.
5. For each selected moment, point to what the voice describes. Check the first viewing questions in `feynman-review.md`. Can the viewer identify each input, see what changed and interpret the comparison before the next claim? Record the timestamp, spoken words and visible evidence in `visual-review.md`. A clean layout report alone cannot answer these questions.
6. Repair any missing cue or explanation and repeat the draft check. Keep `brief.md` and the scene in sync. If a repair changes the agreed story, revisit Gate 1. Once the example and conclusion hold together, run `explainer render videos/<slug>/scene.py` for the final 1080p60 MP4 and `.srt` captions.
