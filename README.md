# Explainer studio

Build 3Blue1Brown style narrated explainer videos for any subject with ManimGX, local full precision Breeze-TTS-2 (`f16`), CPU `faster-whisper` word timing, and an OpenCode skill built around Richard Feynman's standard of clarity. One Nix flake provides every binary and Python package with no `venv` and no `nix-ld`.

## Prerequisites

- NixOS with flakes enabled and an NVIDIA Vulkan ICD at `/run/opengl-driver/share/vulkan/icd.d/nvidia_icd.json`.
- At least 7 GB of free disk space for `models/breeze-tts-2-f16.gguf`.

## First time setup

1. Enter the Nix development shell:

	```sh
	nix develop
	```

2. Download and checksum verify the full precision `f16` Breeze-TTS-2 checkpoint:

	```sh
	download-breeze-model
	```

3. Audition candidate British narrator seeds on `f16` and save the one you prefer as `narrator`, or pass `--ref-audio` and `--ref-text` to clone your own clean 5 to 15 second WAV:

	```sh
	explainer audition-voice
	explainer create-voice narrator --seed 42
	```

4. Start the local voice server in a second terminal or background job. It loads on the first request and unloads after 300 seconds idle:

	```sh
	breeze-voice-server
	```

5. Check every tool, checkpoint, and voice:

	```sh
	explainer doctor
	```

## Create or edit a video

Open OpenCode in this directory and ask for an explanation of any topic, codebase, PDF, or arXiv paper. OpenCode loads the project skill at `.opencode/skills/explainer-video/SKILL.md` and the central reviewer agent at `.opencode/agents/feynman-reviewer.md`.

For new videos, the skill runs two parallel swarms judged by `feynman-reviewer`:

1. A four-lens storyboard and script swarm under `videos/<slug>/candidates/` (first principles, counterexample, concrete toy, and inverted reveal) that locks `videos/<slug>/brief.md`.
2. A three-arm visual direction swarm under `videos/<slug>/visual_candidates/` (geometric minimalism, physical simulation, and continuous spatial diagram) sharing `videos/<slug>/voice/`, audited with `explainer visual-audit` and judged on actual rendered PNG tiles before writing the final `videos/<slug>/scene.py`.

To run each stage directly inside `nix develop`, use the `explainer` CLI:

```sh
explainer new my-topic --title "My Topic"
explainer ingest https://arxiv.org/abs/1706.03762 --slug my-topic
explainer candidates my-topic
explainer visual-candidates my-topic
explainer visual-audit videos/my-topic/scene.py --strict
explainer inspect videos/my-topic/scene.py
explainer beats videos/my-topic/scene.py
explainer frames videos/my-topic/Explainer.mp4 0:15,0:42
explainer render videos/my-topic/scene.py --draft
explainer render videos/my-topic/scene.py
```

Outputs land in `videos/<slug>/` as `<Scene>.mp4`, `<Scene>.srt`, `<Scene>.storyboard.png`, and cached voice files under `videos/<slug>/voice/`. To expand or revise one part of a finished video, tell OpenCode which beat or timestamp to edit. Untouched `self.say()` lines play from `videos/<slug>/voice/` without calling Breeze again.

## Verify the repository

Run all Nix checks, covering `nixfmt`, `ruff`, `ty`, `pytest`, skill validation, and a sandboxed ManimGX inspect test:

```sh
nix flake check
```

Format all Nix files with:

```sh
nixfmt flake.nix nix/manimgx.nix nix/packages.nix nix/dev-shell.nix nix/checks.nix
```

## Licensing note

The Breeze-TTS-2 model weights in `models/breeze-tts-2-f16.gguf` use the BreezeBlue Research and Non-Commercial License. Review `BreezeBlue/Breeze-TTS-2` on Hugging Face before using generated narration commercially.
