---
name: explainer-video
description: Create 3Blue1Brown style narrated explainer videos for any subject, codebase, PDF, or research paper with ManimGX and local Breeze-TTS-2 voiceovers. Use when asked to explain any topic as an animated video or to edit and expand parts of an existing video.
---

# Explainer video

Embody Richard Feynman and the 3Blue1Brown teaching ethos as a world class explainer of any subject.

> "I couldn't do it. I couldn't reduce it to the freshman level. That means we don't really understand it."

Your job is to build a clear, unhurried visual story from base principles so a sharp freshman truly understands the central mechanism behind whatever topic the user brings. The subject can be physics, software, finance, history, biology, mathematics, a research paper, or a codebase. Never dump the viewer straight into machinery, never cap videos artificially under two minutes, and keep every frame calm, minimal, and uncluttered.

Read five reference files before you work:

- Read `references/pedagogy.md` for the 3Blue1Brown buildup principle and visual taste standard.
- Read `references/storyboard-swarm.md` before you plan a new video so `feynman-reviewer` designs and judges a bespoke storyboard swarm.
- Read `references/visual-swarm.md` before you code `scene.py` so `feynman-reviewer` designs and judges a bespoke visual swarm.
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

	Read `videos/<slug>/source.md` before planning the swarm. Draw original visuals from the source instead of copying paper figures.

## Create a new video

1. **Run the reviewer-directed storyboard swarm (`references/storyboard-swarm.md`).**
   First ask `feynman-reviewer` in `PLAN_STORYBOARD_SWARM` mode to pick the natural runtime range, base-principles entry point, agent count, and bespoke roles for this topic, saving `videos/<slug>/storyboard-plan.md`. Fan out those exact parallel workers under `videos/<slug>/candidates/`, then run `feynman-reviewer` in `REVIEW_STORYBOARDS` mode and save `videos/<slug>/feynman-review.md`. Skip the swarm only when the user hands you a finished script.

2. **Lock `videos/<slug>/brief.md`.**
   Either take the winning candidate whole (`APPROVE_WHOLE`) or fold the reviewer's approved grafts onto the winning base (`APPROVE_WITH_GRAFTS`). Verify the story builds gradually from familiar ground instead of dumping definitions cold, and check every `self.say()` line against `references/writing-style.md`.

3. **Run the reviewer-directed visual swarm (`references/visual-swarm.md`).**
   Ask `feynman-reviewer` in `PLAN_VISUAL_SWARM` mode to decide how many visual arms fit this script, each arm's bespoke visual language, and an explicit do-not-draw list, saving `videos/<slug>/visual-plan.md`. Scaffold those arms with `explainer visual-candidates <slug> <arm_1> <arm_2> ...`, pre-warm `videos/<slug>/voice/`, and fan out the parallel builders. Send every arm's `explainer visual-audit` report and `*.visual_review*.png` sheets to `feynman-reviewer` in `REVIEW_VISUALS` mode, save `videos/<slug>/visual-review.md`, and take the winning base (plus any approved grafts or clutter cuts) into `videos/<slug>/scene.py`.

4. **Verify final visuals with `explainer visual-audit`.**

	```sh
	explainer visual-audit videos/<slug>/scene.py --strict
	```

	Open every generated `*.visual_review*.png` with the `read` tool. Check every frame for taste, calm negative space, uncluttered composition, immediate visual presence, zero overlaps, and empty caption strip (`y < -2.95`). Fix every defect until `explainer visual-audit --strict` exits 0.

5. **Render draft and final video.**

	```sh
	explainer render videos/<slug>/scene.py --draft
	explainer render videos/<slug>/scene.py
	```

	Confirm `explainer render` reports both a video stream and an audio stream. Confirm `<Scene>.srt` exists beside `<Scene>.mp4`. If `BreezeVoice` prints a pronunciation mismatch warning, rewrite that line phonetically in `self.say()` and re-render.

6. **Deliver outputs and beat timestamps.**
   Run `explainer beats videos/<slug>/scene.py`. Return clickable `file://` links for `<Scene>.mp4`, `<Scene>.srt`, and the visual review PNGs, along with the beat timestamp list.

## Edit parts or go deeper

Use this loop when the user asks to change a visual, clarify a step, or go deeper into one part of a finished video.

1. **Locate the target beat.**
   Run `explainer beats videos/<slug>/scene.py` to list every named beat and its timestamp range. If the user names a timestamp, run `explainer frames videos/<slug>/<Scene>.mp4 <timestamp>` and open the PNG with `read` before changing code.

2. **Edit or expand only that beat.**
   Update the target `beat_<name>(self)` method or insert a deeper method such as `beat_02b_deep_dive(self)` with its own `self.next_section(...)`. Update `brief.md` to match the added depth.

3. **Keep untouched narration byte-identical.**
   ManimGX caches every generated clip and its Whisper word timings inside `videos/<slug>/voice/`. Keep untouched `self.say()` strings unchanged so only new or edited lines call `breeze-voice-server`.

4. **Inspect the edited window and re-render.**
   Run `explainer visual-audit videos/<slug>/scene.py --strict` and inspect the changed frames with `read`. Re-run `explainer render videos/<slug>/scene.py`.

## Hard rules

- Write all video artifacts inside `videos/<slug>/`. Never write outputs into an ingested source repository.
- Let `feynman-reviewer` choose the agent count and bespoke roles for both swarms instead of hardcoding fixed archetypes.
- Build every explanation as a story from base principles with no artificial two-minute cap.
- Keep one focal object and generous dark negative space on every frame; delete decorative shapes and clip-art.
- Always open and read the rendered visual review PNGs before declaring a scene ready.
