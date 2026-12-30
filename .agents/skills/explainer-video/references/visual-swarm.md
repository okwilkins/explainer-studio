# Gate 2. Test the drawing

Use `videos/<slug>/` for the paths below. Give `brief.md`, its linked figures and `feynman-review.md` to `feynman-reviewer` in `PLAN_VISUAL_SWARM` mode. Save the reply as `visual-plan.md`. Keep each chosen beat's figure note with its assignment. Run `explainer visual-candidates <slug> <arm_1> <arm_2> ...` for the chosen names.

Compare the shortest sequence that distinguishes the drawings. When the same visual choice recurs, test it at the hardest occurrence. Include other beats only when they pose a separate question or supply a necessary clue. Give builders the same starting state, cue and stop. Put reusable drawing functions in the prototype so the film can call them.

Launch the planned builders together. Give each the brief, plan, assigned source figures, `pedagogy.md`, `writing-style.md`, `manimgx-api.md` and its own `visual_candidates/<arm>/styleframes.py`. Open each assigned figure before drawing. Build only the chosen beats in `ExplainerScene` with `self.play()` and `self.wait()`. No speech synthesis. Compute quantities in Python. Follow the plan's exclusions.

Each builder runs `explainer visual-audit <path> --strict`, inspects every `*.visual_review*.png` sheet and repairs failures. Check labels and paths at the intended display size. Return the result, paths, last safe frame before the answer, any change to the figure choice and any proposed line change. Only the orchestrator edits the brief.

## First viewing of frames

Use a fresh `REVIEW_VISUALS` session per arm with `First viewing of frames`. Stop before either the words or the drawing give the answer. Crop later frames off contact sheets. Withhold the source figures, notes and answer.

Start each independent first viewing as soon as its arm passes. Keep each reader's clues, speech, and reveal in order. Collect all replies before comparing arms. Save each reply verbatim in `visual-review.md` with its cue, frame, and decision. Link that entry in later reviews.

1. Give assumed knowledge, a neutral question, and ordered, uncaptioned frames through the clues. Ask the reviewer to trace the visible relationship.
2. Supply only the speech heard up to that frame. Ask what follows and which detail shows why. Save this answer separately. Then check the reveal.

## Review the film's visual style

View the opening, main drawing, and ending together at the intended display size. Include a frame for each distinct treatment. Reuse preview frames. Sketch missing stills once for all approaches that share them. Keep this overview out of first viewings.

Give a fresh full `REVIEW_VISUALS` reviewer the overview, both original replies, the brief, source figures, teaching sources, plan, audits, and review sheets. Compare each source with the corresponding frame. Append the decision and reasons to `visual-review.md`. Repair and retest failed inferences.

For approval, show the overview with direct links to the preview MP4 and relevant source figures. Use `file://` links for local files. Explain what the drawing keeps or changes and why. Recommend an approach and show meaningful alternatives. Ask what to keep or simplify. Apply the agreed changes to words and actions together. Update the figure notes and remove stale staging notes. Recheck changed reasoning with a fresh reader. Lock `brief.md` only after resolving the story review's pending questions.

## Voice server on a busy GPU

If GPU memory is tight, use `breeze-voice-server --low-vram` when starting the server at Gate 3. This keeps speech generation on the GPU with a CPU text encoder and small fixed chunks. Check the server log for the backend and test a representative locked line before the batch. If allocation fails, check free memory and defer competing GPU work. Restart only an idle server you started. Resume from cached lines. A full CPU run can take much longer. Check the first clip's cost before committing to one.

## Gate 3. Build and check playback

After approval, start narration in the background while building the scene. Reuse the chosen drawing functions. Bind their actions to the approved speech cues. Wait for the required clips before checking timing. Keep GPU work serial when the voice model and renderer cannot fit together.

Use the studio commands below for the checks they cover. Run them on the scene and movie directly. Write a project script only for a check the commands cannot perform. Group independent reads and checks in the same turn. Record the failing cue, repair and result together.

1. Check `http://127.0.0.1:1923/health` before starting `breeze-voice-server`. Start it only when offline. Once healthy, run `explainer doctor` and pre-warm locked lines into `voice/` one at a time. Wait for `"busy": false` before each request.
2. Build `scene.py` with one `beat_<name>` method per step and named sections. Follow the figure notes. Open the sources for beats that had no prototype. Match every locked `self.say()` string including brackets. Run `explainer visual-audit <scene.py> --strict`. Inspect every sheet and fix warnings and layout errors until it passes. For a long comparison, finish the spoken cue and give quiet inspection time with `self.wait()`. Never add decorative movement to clear a warning.
3. Run `explainer render <scene.py> --draft`. Check the SRT against the script. For the hardest inferences, look at the last complete question, the clues, the first reveal and the consequence. Use `explainer frames <movie> <timestamps> --captions`. The command prints the subtitle beside the PNG path. Check actual pictures and speech. A subtitle boundary alone cannot identify a safe frame.
4. Repeat the first viewing with the raw PNGs. Supply the words only after the first reply. Include the preceding question during silence. Check that each verb matches its action, the narration conveys essential visual relationships, and the captions leave them readable. Compare new or changed figures with their sources.
5. Follow the draft in order. Check the transitions with subtitles at playback speed when supported. Otherwise inspect adjacent frames against cue timings and state that limit. Check that the ending answers the opening and that each example fits its agreed role. Record the cue, objection, and resolution in `visual-review.md`. Repair the earliest fault, update the brief, and repeat only affected checks. Revisit user approval for changed scope or story unless the user requested an uninterrupted run.
6. Run `explainer render <scene.py>` for 1080p60. Verify video, audio, SRT and required figure credits. Use `explainer beats <movie.mp4>` to read the exact section times for that render. The adjacent `.timeline.json` also records speech intervals. Move it with the movie when keeping a draft. Use `explainer beats <scene.py>` for an unrendered edit. Keep the SRT, review frames and timeline internal unless the user requests them. By default, give the user a direct `file://` link to the MP4 and its runtime. Report any material limitations, then stop.
