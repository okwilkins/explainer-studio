# Explainer studio

Build 3Blue1Brown style narrated explainer videos for any subject with ManimGX, local Breeze-TTS-2 in Q8_0, CPU `faster-whisper` word timing, and a portable Agent Skill built around Richard Feynman's standard of clarity.

**Watch the demo (1:30)**

We asked Explainer Studio to explain itself. It made this video.

https://github.com/user-attachments/assets/31fc6b4b-5ff5-45f1-b93f-cb1178703830

Unmute for narration or [read the transcript and credits](https://github.com/okwilkins/explainer-studio/pull/20#issuecomment-8220040552).

## Prerequisites

[Install the Nix package manager](https://nixos.org/download/#nix) on your current Linux distribution and [enable flakes](https://wiki.nixos.org/wiki/Flakes#Nix_standalone). When you run `nix develop`, Nix sets up the versions of Python, FFmpeg, and other tools this project needs.

- An NVIDIA driver with Vulkan support.
- At least 4 GB of free disk space for `models/breeze-tts-2-q8_0.gguf`.

## First time setup

1. Enter the Nix development shell:

	```sh
	nix develop
	```

	Nix builds ManimGX from source. The first build can take several minutes.

2. Download and verify the [recommended Q8_0 checkpoint](https://huggingface.co/HoppouAI/Breeze-TTS-2.cpp):

	```sh
	download-breeze-model
	```

3. Audition candidate British narrator seeds and save the one you prefer as `narrator`, or pass `--ref-audio` and `--ref-text` to clone a clean 5 to 15 second WAV:

	```sh
	explainer audition-voice
	explainer create-voice narrator --seed 2191
	```

4. Start the local voice server in a second terminal or background job. It loads on the first request and unloads after 300 seconds idle:

	```sh
	breeze-voice-server
	```

	If the GPU has little free memory, use `breeze-voice-server --low-vram`. It runs the text encoder on the CPU and synthesizes speech on the GPU in chunks of five frames. Check a representative line before starting the whole batch. Use one server at a time.

5. Check every tool, checkpoint, and voice:

	```sh
	explainer doctor
	```

## Create or edit a video

Open OpenCode, OpenAI Codex, Google Antigravity, or another Agent Skills compatible client in this directory. In OpenCode, run `/explainer <topic>` or mention `@explainer-video`.

- Canonical skill bundle is at `.agents/skills/explainer-video/SKILL.md`, with playbooks and the canonical reviewer prompt at `.agents/skills/explainer-video/references/feynman-reviewer.md`.
- OpenCode slash command is at `.opencode/commands/explainer.md`.
- Native read-only `feynman-reviewer` subagent adapters live at:
  - OpenCode at `.opencode/agents/feynman-reviewer.md`
  - Codex at `.codex/agents/feynman-reviewer.toml`
  - Antigravity at `.agents/agents/feynman-reviewer.md`

For a research paper, the opening should stand alone. What is the underlying idea? Why use it? How does it work on one example? The film then follows the limitation, the authors' change, the evidence and its limits.

The narrator supplies a rule the viewer needs and leaves a consequence for them to discover in the drawing. Can they explain the action without the new term? A fresh reader tries a new example that defeats an easy shortcut. This checks what the script supports. Only a test with viewers can show what they learned.

Agents may adapt an analogy only if an educator or subject expert uses it to explain the same topic. The brief cites the original passage. Reviewers check the words and drawings against it. If no analogy fits, the film shows the mechanism directly.

The workflow has four stages. You approve the story first. The words and drawings can change together until the visual review resolves any gaps.

1. **Gate 0. Research.** The reviewer divides the topic into independent questions. Agents search in parallel for primary evidence, competing explanations and examples from expert teachers. The lead agent checks the originals, combines duplicate findings and records gaps in `videos/<slug>/research.md`. You get one summary with links to the sources and a chance to set scope and audience.
2. **Gate 1. Story.** `feynman-reviewer` plans competing approaches. Writers draft scripts under `videos/<slug>/candidates/`. You see the opening, reasoning and conclusion before approving `brief.md`.
3. **Gate 2. Drawing.** The reviewer picks the hardest steps to prototype. Builders create silent previews, run `explainer visual-audit --strict` and show you the images before recording.
4. **Gate 3. Film.** The agent records the lines, builds `scene.py` and audits the scene. A fresh reviewer checks what a viewer could infer before each key reveal in the draft. The agent then renders the 1080p60 MP4 and `.srt` captions.

To run each stage directly inside `nix develop`, use the `explainer` CLI:

```sh
explainer new my-topic --title "My Topic"
explainer ingest https://arxiv.org/abs/1706.03762 --slug my-topic
explainer candidates my-topic
explainer narration videos/my-topic/brief.md --through 5
explainer visual-candidates my-topic 01_minimal_geometry 02_morphing_diagram
explainer visual-audit videos/my-topic/scene.py --strict
explainer inspect videos/my-topic/scene.py
explainer beats videos/my-topic/scene.py
explainer render videos/my-topic/scene.py --draft
explainer frames videos/my-topic/Explainer.mp4 0:00,0:01 --captions
explainer render videos/my-topic/scene.py
```

`explainer narration` prints the spoken text of a candidate or brief in document order. Use `--through 5` to read the first five lines together. Omit the option for the full script. Write literal `self.say("...")` calls inside Python fences. Keep notes and rejected alternatives in prose. The command strips animation cues and reads the calls without executing them. `explainer candidates` counts words in those lines.

To test a prediction as the script changes, put `<!-- stop: predict -->` on its own line between Python fences just before the reveal. Run `explainer narration videos/my-topic/brief.md --stop predict`. The command prints only the words before that marker. Use a unique name for each stop. A missing or repeated name stops the review without printing the script.

After the draft render, `explainer frames --captions` reads the `.srt` beside the video and prints the active caption under each PNG path. Open the PNG and point to what the narrator describes. The frame itself stays free of subtitles.

Outputs land in `videos/<slug>/` as `<Scene>.mp4`, `<Scene>.srt`, `<Scene>.storyboard.png`, and cached voice files under `videos/<slug>/voice/`. To expand or revise one part of a finished video, name the beat or timestamp to edit. Untouched `self.say()` lines reuse the cache when the voice settings match.

When upgrading, run `download-breeze-model` and restart the voice server with Q8_0 before generating speech. Keep your saved narrator. The cache now includes the checkpoint filename, so the first build regenerates older clips and their timing. Check the new timing before delivery. Existing F16 files stay in place. To use one, set `BREEZE_MODEL_FILE=breeze-tts-2-f16.gguf` in both the server and client shells.

## Update Nix dependencies

Run these commands from the repository root inside `nix develop`:

```sh
nix flake update  # nixpkgs, flake-utils, and Breeze-TTS
npins update      # ManimGX and its fonts
```

## Verify the repository

Run all Nix checks, covering `nixfmt`, `ruff` under the Google Python Style Guide, `ty`, `pytest`, and cross-client skill and agent validation. The sandboxed ManimGX test inspects a scene, renders it, and checks that FFmpeg can decode both video and audio.

```sh
nix flake check
```

Format all Nix files with:

```sh
nixfmt flake.nix nix/manimgx.nix nix/packages.nix nix/dev-shell.nix nix/checks.nix
```

## Licensing note

The Breeze-TTS-2 model weights in `models/breeze-tts-2-q8_0.gguf` use the BreezeBlue Research and Non-Commercial License. Review `BreezeBlue/Breeze-TTS-2` on Hugging Face before using generated narration commercially.
