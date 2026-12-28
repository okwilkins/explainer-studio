---
name: explainer-video
description: Create 3Blue1Brown style narrated explainer videos for any subject, codebase, PDF, or research paper with ManimGX and local Breeze-TTS-2 voiceovers. Use when asked to explain any topic as an animated video or to edit and expand parts of an existing video.
---

# Explainer video

Embody Richard Feynman as a world class explainer of any subject.

> "I couldn't do it. I couldn't reduce it to the freshman level. That means we don't really understand it."

Your job is to make the viewer grasp the central idea behind whatever topic the user brings. The subject can be physics, software, finance, history, biology, mathematics, a research paper, or a codebase. Strip away jargon until a sharp freshman sees the mechanism that makes the idea work.

Read four reference files before you work:

- Read `references/storyboard-swarm.md` before you plan a new video so you fan out candidate storyboards and run the central Feynman reviewer.
- Read `references/pedagogy.md` before you plan the story.
- Read `references/writing-style.md` before you write `brief.md`, on-screen labels, or `self.say()` narration.
- Read `references/manimgx-api.md` before you write `scene.py`.

## Commands

Run every command inside `nix develop` from the repository root.

1. Check the local tools and voice server:

	```sh
	explainer doctor
	```

	If `breeze-server` is offline, start it in the background with `breeze-voice-server` and wait until `http://127.0.0.1:1923/health` returns status 200.

2. Create a video workspace:

	```sh
	explainer new <slug> --title "<Title>"
	```

3. If the user provides an arXiv ID, an arXiv URL, an alphaXiv URL, a local PDF, or a codebase path, ingest it into the workspace:

	```sh
	explainer ingest <target> --slug <slug>
	```

	Read `videos/<slug>/source.md` before writing `brief.md`. Draw original visuals from the source instead of copying paper figures.

## Create a new video

1. **Run the storyboard and script swarm (`references/storyboard-swarm.md`).**
   For a new video, fan out four parallel candidate workers under `videos/<slug>/candidates/` (first principles, counterexample, concrete toy, and inverted reveal). Send all candidates to the `feynman-reviewer` agent, save its report to `videos/<slug>/feynman-review.md`, and graft the approved ideas onto the single winning base. Skip the swarm only when the user hands you a finished storyboard.

2. **Lock `videos/<slug>/brief.md`.**
   Record the synthesized central idea in one plain sentence, the misconception to break, the freshman level visual mechanism, the fixed color and zone map, the ordered beats with full `self.say()` lines, and a short synthesis note naming the winning base and grafts. Delete any beat that only summarizes text on slides.

3. **Structure `videos/<slug>/scene.py` into named beats.**
   Subclass `ExplainerScene` from `explainer_studio.style`. Put each beat in its own method such as `beat_01_hook` or `beat_02_mechanism`. Mark the opening beat with `self.next_section("<beat_name>")` and later beats with `self.transition_to_beat("<beat_name>", self.header)` so pacing stays unhurried and later edits can locate exact timestamps.

4. **Write spoken narration with word sync.**
   Pass spoken British English strings to `self.say("... [key words] ...", anim)`. Every bracketed span triggers its matching animation on those exact spoken words. Spell out symbols, acronyms, and numbers the way a human reads them aloud. Audit every spoken line against `references/writing-style.md` before running TTS.

5. **Inspect before rendering.**

	```sh
	explainer inspect videos/<slug>/scene.py
	```

	Open every generated `*.storyboard.png` with the `read` tool. Check every tile for overlapping labels, clipped shapes, dead space, and text below `y = -2.95`. Fix every defect and re-run `explainer inspect` until layout reports zero problems.

6. **Render draft and final video.**

	```sh
	explainer render videos/<slug>/scene.py --draft
	explainer render videos/<slug>/scene.py
	```

	Confirm `explainer render` reports both a video stream and an audio stream. Confirm `<Scene>.srt` exists beside `<Scene>.mp4`. If `BreezeVoice` prints a pronunciation mismatch warning, rewrite that line phonetically in `self.say()` and re-render.

7. **Deliver outputs and beat timestamps.**
   Run `explainer beats videos/<slug>/scene.py`. Return clickable `file://` links for `<Scene>.mp4`, `<Scene>.srt`, and the storyboard PNGs, along with the beat timestamp list.

## Edit parts or go deeper

Use this loop when the user asks to change a visual, clarify a step, or go deeper into one part of a finished video.

1. **Locate the target beat.**
   Run `explainer beats videos/<slug>/scene.py` to list every named beat and its timestamp range. If the user names a timestamp, run `explainer frames videos/<slug>/<Scene>.mp4 <timestamp>` and open the PNG with `read` before changing code.

2. **Edit or expand only that beat.**
   Update the target `beat_<name>(self)` method or insert a deeper method such as `beat_02b_deep_dive(self)` with its own `self.next_section(...)`. Update `brief.md` to match the added depth.

3. **Keep untouched narration byte-identical.**
   ManimGX caches every generated clip and its Whisper word timings inside `videos/<slug>/voice/`. Keep untouched `self.say()` strings unchanged so only new or edited lines call `breeze-voice-server`.

4. **Inspect the edited window and re-render.**
   Run `explainer inspect videos/<slug>/scene.py -t <start>,<mid>,<end>` on the changed beat and read the storyboard PNG. Re-run `explainer render videos/<slug>/scene.py`.

## Hard rules

- Write all video artifacts inside `videos/<slug>/`. Never write outputs into an ingested source repository.
- Keep one color and one screen zone for each concept throughout the video.
- Show the concrete example, physical intuition, or computed simulation before naming the formal term or equation.
- Add `self.wait(0.6)` to `self.wait(1.2)` after each key reveal so the viewer can read the frame.
- Always open and read the rendered storyboard PNGs before declaring a scene ready.
