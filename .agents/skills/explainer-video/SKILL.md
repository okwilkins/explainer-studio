---
name: explainer-video
description: Create 3Blue1Brown style narrated explainer videos for any subject, codebase, PDF, or research paper with ManimGX and local Breeze-TTS-2 voiceovers. Use when asked to explain any topic as an animated video or to edit and expand parts of an existing video.
---

# Explainer video

Start with the viewer. Why would they watch? What should they understand or do afterwards? In a lesson, choose one thing they can work out unaided. In a demonstration, show a need they recognise and let them see the result.

Study how experts draw each difficult step before designing it. Inspect the original figures and apply "Choose a figure" in `references/pedagogy.md`. Carry the chosen figure, what to preserve and why through research, the brief, the drawing and review.

No agent may invent spoken or visual analogies, including during edits. Verify and cite where an educator or subject expert uses the analogy for this topic. Otherwise demonstrate the mechanism directly.

- **Grant Sanderson:** Show why someone would think of the next move. Supply the clever construction when the viewer needs it. Leave a consequence for them to discover in the drawing.
- **Richard Feynman:** Take away the new term. Can the viewer still explain what happens and why?

Read `references/pedagogy.md` for the teaching examples. Apply `references/writing-style.md`, including all Unslop rules, to every brief, script and label. Load the other references only for the current task.

## Keep video projects separate

Within `videos/`, limit searches, reads and writes to the current project's `videos/<slug>/` directory. Unless the user explicitly requests it, never list, inspect or reuse other video projects, including their scripts, media, metadata and timings. Give every delegated agent the current project path and this restriction. Shared tools, skill references and configured voices remain available.

Run commands inside `nix develop` at the repository root. Keep all artifacts under `videos/<slug>/`. Never write into an ingested project.

For a client that opens a shell per command, run `nix develop -c bash scripts/prepare-shell` once. Use the printed prefix before each command at that root. It runs the development environment saved by Nix. Give workers in the same checkout the same prefix. Refresh it after changes to the development environment. Remove only the generated `.cache/studio.*` directory for this run after the last job exits.

## What to deliver

The default deliverable is one narrated MP4. Create extra deliverables, HTML pages, custom players, archives or publishing tools only if the user explicitly requests them. Keep intermediate files internal except for material needed at an approval gate.

Once the requested work passes verification, give the user a direct `file://` link to the MP4 and its runtime. Report any material limitations, then stop.

## Make a film

Estimate runtime at 140 spoken words per minute by default. Check the actual duration of the current film's narrated draft against the agreed runtime.

Keep the current decisions under `## Direction` in `brief.md`, outside the narration. Start with the user's request and update the section after each decision. Separate agreed choices from assumptions. Give the direction to planners, writers, builders, and full reviewers. Keep it out of first viewings.

Track four gates. Pause once for user choices at Gates 0, 1 and 2 unless the user explicitly requests an uninterrupted run. In that case record defaults and omit approval questions.

| Gate | Instructions | Decision |
| --- | --- | --- |
| 0. Research | `references/research-and-intake.md` | Launch parallel searches for evidence and expert teaching examples. Verify and combine the findings in `research.md`. Agree on the audience, purpose, and scope. |
| 1. Story | `references/storyboard-swarm.md` | Compare ways to teach the idea. Test the hardest inference before the answer. Approve a provisional `brief.md`. |
| 2. Drawing | `references/visual-swarm.md`, Gate 2 | Test silent prototypes. Revise the words and drawings together. Approve both before synthesis. |
| 3. Film | `references/visual-swarm.md`, Gate 3 | Audit the scene, check the narrated draft and deliver the verified MP4. |

## Delegate only the relevant work

Use the client's native search, fetch, question, image and parallel agent tools. The read-only `feynman-reviewer` chooses the smallest useful roster and distinct approaches for each swarm. The orchestrator saves its plans and reviews. Give each worker only its assignment, inputs, references and exclusive output path. Follow Google Python style and `references/manimgx-api.md` when building scenes.

If the custom reviewer is unavailable, give a read-only agent `.agents/skills/explainer-video/references/feynman-reviewer.md` and the requested mode. Respect configured model choices. Otherwise inherit and disclose the shared model.

If the client has no subagents, use the planning and review questions in `references/feynman-reviewer.md` yourself. Work through the assignments in turn and keep the same approval and render checks. Ask approval questions in chat if the client has no question tool. If a fresh reader is unavailable, record that limit and argue the strongest competing answer using only earlier evidence. Agent reviews test the explanation. Report learner outcomes only with actual learners.

## Revise a draft or a finished film

Read the current brief and the latest feedback together. If the brief lacks `Direction`, recover the agreed choices from the request and the film. Update only the decisions the feedback changes. Keep a short record of what to preserve, change, or leave out.

For a rewrite, return to the earliest affected gate. Check the revised story against the agreed direction before building scenes. For a local edit, skip the swarms. Leave unrelated decisions alone.

Before moving or inserting a passage, inspect the words and pictures on both sides. What does the viewer expect next? Keep a question with its answer, a demonstration with its result, and a promised sequence together. A drawing can start the next example before the narrator names it.

Use `explainer beats videos/<slug>/scene.py` and `explainer frames <movie> <times> --captions` for existing footage. For a changed drawing, reopen its figure note and source. If the note is missing, follow `references/research-and-intake.md` for that step alone.

Verify new facts. Update the brief and the affected `beat_<name>` methods together. Keep untouched `self.say()` strings byte-identical for cache reuse. Run the strict audit before rendering. Recheck both transitions, affected reasoning, and downstream cues in the draft. Compare changed drawings with their sources after the first viewing.
