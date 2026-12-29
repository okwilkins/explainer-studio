# Gate 2. Test the drawing

Use `videos/<slug>/` for the paths below. Give `brief.md` and `feynman-review.md` to `feynman-reviewer` in `PLAN_VISUAL_SWARM` mode. Save the reply as `visual-plan.md`. Run `explainer visual-candidates <slug> <arm_1> <arm_2> ...` for the chosen names.

Launch the planned builders together. Give each the brief, plan, `pedagogy.md`, `writing-style.md`, `manimgx-api.md` and its own `visual_candidates/<arm>/styleframes.py`. Build only the chosen beats in `ExplainerScene` with `self.play()` and `self.wait()`. No speech synthesis. Compute quantities in Python. Follow the plan's exclusions.

Each builder runs `explainer visual-audit <path> --strict`, inspects every `*.visual_review*.png` sheet and repairs failures. Return the result, paths, last safe frame before the answer and any proposed line change. Only the orchestrator edits the brief.

## First viewing of frames

Use a fresh `REVIEW_VISUALS` session per arm with `First viewing of frames`. Give assumed knowledge, the question, speech so far and ordered frames through the clues. Stop before any channel supplies the answer. Crop later frames off contact sheets. Ask what follows and which detail shows why. Save the first reply once with its cue and frame in `visual-review.md`. Then check the reveal.

Give a fresh full `REVIEW_VISUALS` reviewer the first replies, brief, teaching sources, plan, audits and all review sheets. Append its decision. Repair and retest failed inferences. Show the user linked sheets, the recommended approach and alternatives. Ask what to keep or simplify. Apply the agreed changes to words and actions together. Remove stale staging notes. Recheck changed reasoning with a fresh reader. Lock `brief.md` only after resolving the story review's pending questions.

## Gate 3. Build and check playback

1. Check `http://127.0.0.1:1923/health` before starting `breeze-voice-server`. Start it only when offline. Once healthy, run `explainer doctor` and pre-warm locked lines into `voice/` one at a time. Wait for `"busy": false` before each request.
2. Build `scene.py` with one `beat_<name>` method per step and named sections. Match every locked `self.say()` string including brackets. Run `explainer visual-audit <scene.py> --strict`. Inspect every sheet and fix warnings and layout errors until it passes. For a long comparison, finish the spoken cue and give quiet inspection time with `self.wait()`. Never add decorative movement to clear a warning.
3. Run `explainer render <scene.py> --draft`. Check the SRT against the script. For the hardest inferences, look at the last complete question, the clues, the first reveal and the consequence. Use `explainer frames <movie> <timestamps> --captions`. Include the preceding question during silence. Check actual pictures and speech. A subtitle boundary alone cannot identify a safe frame.
4. Repeat the first viewing with draft frames and words available by that instant. Check the transition at playback speed when supported. Otherwise inspect adjacent frames against cue timings and state that limit. Check that each verb matches its action, the narration conveys essential visual relationships and the captions leave them readable. Record the cue and verdict in `visual-review.md`. Repair the earliest fault, update the brief and repeat only affected checks. Revisit user approval for changed scope or story.
5. Run `explainer render <scene.py>` for 1080p60. Verify video, audio and SRT. Run `explainer beats <scene.py>`. Deliver the beat times and links to the MP4, SRT and key review images.
