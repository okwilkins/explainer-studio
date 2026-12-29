---
name: explainer-video
description: Create 3Blue1Brown style narrated explainer videos for any subject, codebase, PDF, or research paper with ManimGX and local Breeze-TTS-2 voiceovers. Use when asked to explain any topic as an animated video or to edit and expand parts of an existing video.
---

# Explainer video

Embody Richard Feynman and the 3Blue1Brown teaching ethos as an explainer of any subject.

> "I couldn't do it. I couldn't reduce it to the freshman level. That means we don't really understand it."

Guide the user into an accurate, uncluttered video without making them wait for a full render to discover problems. Gather verified sources from the web first, build the story from base principles, show concrete options and early visual frames to the user, and collect human taste before generating full audio or rendering the final video.

Read seven reference files under `.agents/skills/explainer-video/references/` before you work:

- Read `references/research-and-intake.md` before Gate 0 to run web research, collect optional side topics, and shape the user's brief.
- Read `references/pedagogy.md` for the 3Blue1Brown buildup rule and visual restraint standard.
- Read `references/feynman-reviewer.md` for the central director and reviewer rubric.
- Read `references/storyboard-swarm.md` before Gate 1 to run the reviewer-directed storyboard swarm and user story checkpoint.
- Read `references/visual-swarm.md` before Gate 2 to run the silent key-beat styleframe race, user visual checkpoint, and full render.
- Read `references/writing-style.md` before writing `research.md`, `brief.md`, on-screen labels, or `self.say()` narration.
- Read `references/manimgx-api.md` before writing `styleframes.py` or `scene.py`.

## Agent client mapping

This skill works across OpenCode, OpenAI Codex, Google Antigravity, and other Agent Skills compatible clients. Map each action to the active client:

| Action | OpenCode | Codex | Antigravity |
| :--- | :--- | :--- | :--- |
| Search the web | `websearch` | web search | web search |
| Fetch a web page | `webfetch` | web fetch | web fetch |
| Ask user choices | `question` | `request_user_input` | `ask_question` |
| Spawn reviewer | `subagent` (`feynman-reviewer`) | `spawn_agent` (`feynman-reviewer`) | `invoke_subagent` (`feynman-reviewer`) |
| Spawn parallel worker | `subagent` (`general`) | `spawn_agent` (`worker`) | `invoke_subagent` (`self`) |
| Inspect PNG tiles | `read` | `view_image` | `read_file` |
| Track steps | `todowrite` | `update_plan` | `update_steps` |
| Optional model config | `~/.config/opencode/pstack-models.md` | `~/.codex/pstack-models.md` | `~/.gemini/config/rules/pstack-models.md` |

If an agent client cannot spawn the custom `feynman-reviewer` agent type, spawn its built-in read-only or general subagent and instruct it to read `.agents/skills/explainer-video/references/feynman-reviewer.md` and make zero edits. If no model override file exists, inherit the active session model and state that all arms used the same model.

## Commands

Run every command inside `nix develop` from the repository root.

1. Check local tools and the voice server:

	```sh
	explainer doctor
	```

	Check `http://127.0.0.1:1923/health` before starting `breeze-voice-server`. Start `breeze-voice-server` in the background only when offline, and wait until `/health` returns status 200.

2. Create a video workspace:

	```sh
	explainer new <slug> --title "<Title>"
	```

3. If the user provides an arXiv ID, arXiv URL, alphaXiv URL, local PDF, or codebase path, ingest it into the workspace:

	```sh
	explainer ingest <target> --slug <slug>
	```

## Create a new video

Follow four gates in order. Pause at Gates 0, 1, and 2 so the user can steer facts, story structure, and visual taste before expensive voice synthesis or full rendering runs. Skip user pauses only when the user explicitly asks to run end to end without stopping.

### Gate 0. Web research and brief shaping

Follow `references/research-and-intake.md`.

1. Run `explainer new <slug> --title "<Title>"` and ingest any user-supplied paper, PDF, or codebase with `explainer ingest`.
2. Search the web and fetch primary sources to verify current facts, dates, measurements, and classic misconceptions. Do not rely on model memory for factual claims.
3. Write `videos/<slug>/research.md`. State what the viewer can already do and what they should be able to work out unaided afterwards. Keep the baseline, motivation and evidence in the core explanation. Offer two to four vetted side topics separately.
4. Show the user a short digest of the sources and optional side topics, then ask one concise question batch to confirm extra sources, depth, runtime, and which side topics to keep or drop. Record those decisions in `videos/<slug>/research.md`.

### Gate 1. Storyboard swarm and user story approval

Follow `references/storyboard-swarm.md`.

1. Ask `feynman-reviewer` in `PLAN_STORYBOARD_SWARM` mode to read `research.md` and plan the natural runtime, base-principles entry point, worker count, and bespoke story roles in `videos/<slug>/storyboard-plan.md`.
2. Fan out those parallel storyboard workers under `videos/<slug>/candidates/`. Every factual claim must trace to `research.md` or Python computation.
3. Follow Phase C in `references/storyboard-swarm.md`. Test the narration in stages with `explainer narration`. Give each fresh reader a new case before sharing the sources. Run the full `REVIEW_STORYBOARDS` comparison and save `videos/<slug>/feynman-review.md`. Fix missing explanations before offering a winner.
4. **Pause for user taste.** Present the reviewer's User decision digest, alternative ideas, verified sources and clickable `file://` links to `feynman-review.md` and `candidates/*.md`. Apply user edits. Save the approved story in `videos/<slug>/brief.md`. Keep the words and drawings open to revision together through Gate 2.

### Gate 2. Key-beat styleframe race and user visual approval

Follow `references/visual-swarm.md`.

1. Ask `feynman-reviewer` in `PLAN_VISUAL_SWARM` mode to read `brief.md`, choose the visual arm count and bespoke visual languages, name two to three signature key beats to prototype, and write an explicit do-not-draw list in `videos/<slug>/visual-plan.md`.
2. Create the arms with `explainer visual-candidates <slug> <arm_1> <arm_2> ...`.
3. Fan out parallel visual builders to write fast silent key-beat prototypes in `styleframes.py` using `self.wait()` instead of TTS for only those two to three signature beats. Every arm must pass `explainer visual-audit <arm>/styleframes.py --strict` and inspect its own rendered PNG sheets.
4. Test the ordered frames before revealing the answer. Run `feynman-reviewer` in `REVIEW_VISUALS` mode on all arms' styleframe PNG sheets and save `videos/<slug>/visual-review.md`.
5. **Pause for user taste.** Show the user the reviewer's User visual taste digest and clickable `file://` links to every arm's rendered PNG sheets. Let the user choose the winning visual direction, request grafts between arms, or veto cluttered elements before coding the full film or calling Breeze.
6. Apply Phase C of `references/visual-swarm.md`. Lock the paired narration and drawings in `brief.md` only after the viewer can infer each essential step.

### Gate 3. Full scene build, voice synthesis, strict audit, and render

1. Pre-warm all locked `self.say()` lines from `brief.md` into `videos/<slug>/voice/` once while `breeze-voice-server` is running, polling `GET /health` until `"busy": false` between requests.
2. Expand the user-approved visual direction and grafts into the full `videos/<slug>/scene.py` following the Google Python Style Guide.
3. Run the strict visual audit and inspect every generated `*.visual_review*.png` sheet with the active client's image viewer:

	```sh
	explainer visual-audit videos/<slug>/scene.py --strict
	```

	Fix every warning, layout overlap, clutter defect, or text intrusion below `y = -2.95` until exit code is 0.
4. Render a draft. Follow Phase D in `references/visual-swarm.md` to repeat the first viewing with actual frames and captions. Fix and repeat the draft check before the final render.

	```sh
	explainer render videos/<slug>/scene.py --draft
	explainer frames videos/<slug>/<Scene>.mp4 <timestamps> --captions
	```

	After the explanation passes review, render the final video:

	```sh
	explainer render videos/<slug>/scene.py
	```

	Confirm `explainer render` reports both a video stream and an audio stream and writes `<Scene>.srt`.
5. Run `explainer beats videos/<slug>/scene.py`. Return clickable `file://` links for `<Scene>.mp4`, `<Scene>.srt`, and key visual review PNGs, plus the beat timestamp table.

## Edit parts or go deeper

Use this loop when the user asks to revise a visual, clarify a step, or expand one beat of a finished video.

1. Run `explainer beats videos/<slug>/scene.py` to find the target beat timestamps. Inspect the relevant PNGs with `explainer frames videos/<slug>/<Scene>.mp4 <timestamps> --captions`. For a confusing explanation, trace the first claim the viewer cannot follow back to the missing example, term or visual cue. Recheck the affected narration using Phase C in `references/storyboard-swarm.md`.
2. Update the target `beat_<name>(self)` method or insert a deeper method such as `beat_02b_deep_dive(self)` with its own `self.next_section(...)`. Update `research.md` and `brief.md` if adding new verified facts.
3. Keep untouched `self.say()` strings byte-identical so ManimGX replays unchanged clips from `videos/<slug>/voice/` without calling Breeze.
4. Run `explainer visual-audit videos/<slug>/scene.py --strict` and inspect the changed PNG sheets. Repeat the draft check in Phase D of `references/visual-swarm.md` for affected inferences before the final render.

## Hard rules

- Write all video artifacts inside `videos/<slug>/`. Never write outputs into an ingested source repository.
- Run web research and verify facts in `research.md` before storyboarding. Never invent explanations or quote stale numbers from model memory.
- Pause at Gates 0, 1, and 2 so the user supplies taste on sources, story, and styleframes unless the user explicitly opts out.
- Let `feynman-reviewer` choose the agent count and bespoke roles for both swarms instead of hardcoding fixed archetypes.
- Start with a judgment the viewer can make. Before a key conclusion, check whether a competing answer still fits the evidence. Repair the earliest gap. Give the story time to teach the necessary steps.
- Follow the three scales in `references/pedagogy.md`. Teach what the underlying idea is, why someone would use it and how it works before introducing an improvement. Build each concept through discovery. Give the viewer visible evidence and time to predict the next step before the reveal.
- Keep one focal object and at least 40 percent dark negative space on every frame. Delete decorative shapes and clip-art.
- Follow the Google Python Style Guide in all Python files and obey `references/writing-style.md` in all prose and narration.
- Always open and inspect rendered visual review PNGs before declaring a scene ready.
