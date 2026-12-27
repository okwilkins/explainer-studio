---
name: explainer-video
description: Create 3Blue1Brown style narrated explainer videos from a topic, arXiv paper, PDF, or codebase using ManimGX and local Breeze-TTS-2 voiceovers with faster-whisper word sync. Use when the user asks to animate or explain any concept, math proof, algorithm, research paper, or system as a narrated video.
---

# Explainer video

Direct and render a 3Blue1Brown style explainer video inside `videos/<slug>/` using ManimGX, local Breeze-TTS-2 voiceovers, and faster-whisper word timing.

Read `references/pedagogy.md` before designing the visuals. Read `references/manimgx-api.md` before writing `scene.py`.

## Commands

Run all commands inside `nix develop` from the repository root.

1. Check tools and voice server health:
   ```sh
   explainer doctor
   ```
   If `breeze-server` is offline, start it in the background with `breeze-voice-server` and wait for `http://127.0.0.1:1923/health` to return status 200.
2. Create the workspace:
   ```sh
   explainer new <slug> --title "<Title>"
   ```
3. Ingest external material when given an arXiv ID, arXiv URL, alphaXiv URL, PDF, or codebase path:
   ```sh
   explainer ingest <target> --slug <slug>
   ```
   Read `videos/<slug>/source.md` before writing `brief.md`. Never copy paper figures; draw original geometry and equations from the source.

## Workflow

1. **Write `videos/<slug>/brief.md`.**
   State one core question, the misconception to correct, the visual mechanism that exposes the invariant, the fixed color and zone map, and the ordered beats. Keep the video focused on one central idea rather than every detail of a paper.
2. **Write `videos/<slug>/scene.py`.**
   Subclass `ExplainerScene` from `explainer_studio.style`. Use `self.say("... [key words] ...", anim)` so each animation starts on its bracketed words and lasts through them. Write spoken English in `self.say()` strings, such as `"x squared"` and `"two x"`, instead of raw symbols like `"x^2"` or `"2x"`.
3. **Inspect before rendering.**
   ```sh
   explainer inspect videos/<slug>/scene.py
   ```
   Open every generated `*.storyboard.png` with the `read` tool and examine every tile for colliding labels, off-frame geometry, dead space, or text intruding into the bottom caption strip below `y = -2.95`. Fix any layout errors and re-run `explainer inspect` until layout reports zero problems.
4. **Render a draft, then render final 1080p60.**
   ```sh
   explainer render videos/<slug>/scene.py --draft
   explainer render videos/<slug>/scene.py
   ```
   Confirm `explainer render` reports both a video stream and an audio stream and verify that `<Scene>.srt` exists beside `<Scene>.mp4`. If `BreezeVoice` prints a pronunciation mismatch warning, rewrite the offending line phonetically in `self.say()` and re-render. Unchanged lines come from `videos/<slug>/voice/` without re-calling Breeze.
5. **Deliver paths.**
   Return the paths to `videos/<slug>/<Scene>.mp4`, `videos/<slug>/<Scene>.srt`, and `videos/<slug>/<Scene>.storyboard.png`.

## Rules

- Keep all generated artifacts inside `videos/<slug>/`. Never write video files into a source repo you ingested.
- Keep every concept tied to one color and one screen zone for the full video.
- Show geometry, motion, or a real computed simulation before introducing its equation.
- Leave a `self.wait(0.6)` to `self.wait(1.2)` pause after major reveals so the viewer can absorb the frame.
- Never claim a scene looks right from code alone. Always inspect the rendered storyboard PNGs first.
