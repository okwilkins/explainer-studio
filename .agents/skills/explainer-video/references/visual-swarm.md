# Dynamic visual direction swarm

Use this workflow after the user approves `videos/<slug>/brief.md`. Test competing ManimGX visual languages cheaply on two to three signature beats first, with zero TTS calls, so the user inspects real rendered PNG frames and gives taste before full scene coding and voice generation run.

Never hardcode visual roles such as forcing a simulation or a spatial icon world onto a topic that needs simple geometry. Let `feynman-reviewer` choose how many visual arms to run, which signature beats to prototype, and what each arm builds.

## Phase A. Plan the visual swarm

1. Spawn one `feynman-reviewer` subagent in `PLAN_VISUAL_SWARM` mode and pass it `videos/<slug>/brief.md` and `videos/<slug>/feynman-review.md` when present.
2. Save its returned charter verbatim to `videos/<slug>/visual-plan.md`. The charter defines:
   - The visual simplicity standard and negative-space target for this topic.
   - Two to three signature key beats from `brief.md`, including the point where a plausible first answer fails. Specify what viewers need to notice before they hear the answer.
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

Treat the script as provisional. Test the words alongside the drawing. If the drawing exposes a missing premise, propose the exact replacement line and show the operation that supports it. Leave the shared brief to the director.

Each builder returns `PASS` or `ISSUES`, visual design approach, `visual-audit` counts, review PNG paths with the last frame before the answer, `styleframes.py` path and any proposed line changes.

### First viewing of frames

For each arm, give a fresh `feynman-reviewer` in `REVIEW_VISUALS` mode the instruction `First viewing of frames`. Supply the audience's starting knowledge, the question, the spoken lines so far and ordered frames through the decisive observation. Withhold the brief, intended answer and later frames. Crop contact sheets to exclude spoilers. If a caption gives away the result, supply only the words heard by that instant alongside an uncaptioned frame.

Ask what follows and which visible detail supports it. Save the first answer with the arm, frame or timestamp and spoken line in `visual-review.md`. If isolation is unavailable, record the limitation and try to support the opposite answer from the same evidence. A layout pass cannot establish meaning.

## Phase C. Central Feynman visual review and user taste checkpoint

1. Run the first viewing above. For the full review, give a fresh `feynman-reviewer` in `REVIEW_VISUALS` mode the first replies, `videos/<slug>/brief.md`, `videos/<slug>/visual-plan.md`, every arm's `explainer visual-audit` output, and the exact paths to every arm's `*.visual_review*.png` sheets and `styleframes.py`.
2. Append the reviewer's report verbatim to `videos/<slug>/visual-review.md`. For `REVISE_VISUALS`, repair the missing or confusing step and repeat the review before presenting a choice. Reopen Gate 1 if the story needs to change.
3. **Pause for user visual taste.** Present the reviewer's **User visual taste digest** along with clickable `file://` links to each arm's rendered PNG sheets and `visual-review.md`. Ask the user to approve the winning visual language, request specific grafts across arms, or flag shapes and layouts to simplify before building the full video.

Skip this pause only if the user explicitly asked to run end to end without stopping.

Update `brief.md` with the chosen words, operation, prediction pause and reveal together. If the explanation changed, repeat the affected storyboard review with a fresh reader and check the revised frames before approval. Revisit user decisions if the story or scope changed. Record which evidence resolved each pending inference in `visual-review.md`. Lock the narration only once these checks pass.

## Phase D. Pre-warm voice, build full `scene.py`, audit, and render

Only after the user approves the visual direction from the styleframes:

1. Pre-synthesize all locked `self.say()` lines from `brief.md` into `videos/<slug>/voice/` once while `breeze-voice-server` is running. Poll `GET /health` until `"busy": false` between requests so Breeze never drops a clip with HTTP 409.
2. Expand the winning arm's approved visual language, reviewer grafts, and user taste edits into the complete `videos/<slug>/scene.py` using every `self.say()` line from `brief.md` byte-for-byte. Follow the Google Python Style Guide.
3. Run `explainer visual-audit videos/<slug>/scene.py --strict` and inspect every generated `*.visual_review*.png` sheet with the active client's image viewer. Confirm zero warnings, zero layout problems, and calm uncluttered framing across every beat.
4. Run `explainer render videos/<slug>/scene.py --draft`. Read the draft captions in order. Use the `.srt` to choose times when the example appears, immediately before and after the key change, and when the result appears. Run `explainer frames videos/<slug>/<Scene>.mp4 <timestamps> --captions`. Open the extracted PNGs. Include neighbouring cues when a sentence crosses a subtitle boundary.
5. Repeat the first viewing above with the draft frames and captions. Check each pending inference in `feynman-review.md`. Compare the reply with the result and the sources. If the opposite answer still fits, identify the earliest missing detail. Record the verdict in `visual-review.md`.
6. Repair any missing cue or explanation and repeat the draft check. Keep `brief.md` and the scene in sync. If a repair changes the agreed story, revisit Gate 1. Once the example and conclusion hold together, run `explainer render videos/<slug>/scene.py` for the final 1080p60 MP4 and `.srt` captions.
