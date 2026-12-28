# Explainer studio

Build 3Blue1Brown style narrated explainer videos for any subject with ManimGX, local full precision Breeze-TTS-2 (`f16`), CPU `faster-whisper` word timing, and a portable Agent Skill built around Richard Feynman's standard of clarity. One Nix flake provides every binary and Python package with no `venv` and no `nix-ld`.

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
	explainer create-voice narrator --seed 2191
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

Open OpenCode, OpenAI Codex, Google Antigravity, or another Agent Skills compatible tool in this directory and ask for an explanation of any topic, codebase, PDF, or arXiv paper.

- Canonical skill bundle: `.agents/skills/explainer-video/SKILL.md` (with playbooks and the canonical `references/feynman-reviewer.md` prompt)
- Native read-only `feynman-reviewer` subagent adapters:
  - OpenCode: `.opencode/agents/feynman-reviewer.md`
  - Codex: `.codex/agents/feynman-reviewer.toml`
  - Antigravity: `.agents/agents/feynman-reviewer.md`

For new videos, `feynman-reviewer` dynamically plans and judges two parallel swarms with no hardcoded agent roles and no artificial two-minute runtime cap:

1. **Storyboard and script swarm.** `feynman-reviewer` chooses the natural runtime, base-principles starting point, worker count, and bespoke story roles (`videos/<slug>/storyboard-plan.md`), fans out candidates under `videos/<slug>/candidates/`, and picks a winning story whole or combines the strongest parts into `videos/<slug>/brief.md`.
2. **Visual direction swarm.** `feynman-reviewer` reads `brief.md`, decides how many visual designers fit this topic, assigns bespoke minimal visual directions plus an explicit do-not-draw list (`videos/<slug>/visual-plan.md`), audits every arm under `videos/<slug>/visual_candidates/` with `explainer visual-audit`, and judges the rendered PNG sheets on taste, restraint, negative space, and clarity before writing `videos/<slug>/scene.py`.

To run each stage directly inside `nix develop`, use the `explainer` CLI:

```sh
explainer new my-topic --title "My Topic"
explainer ingest https://arxiv.org/abs/1706.03762 --slug my-topic
explainer candidates my-topic
explainer visual-candidates my-topic 01_minimal_geometry 02_morphing_diagram
explainer visual-audit videos/my-topic/scene.py --strict
explainer inspect videos/my-topic/scene.py
explainer beats videos/my-topic/scene.py
explainer frames videos/my-topic/Explainer.mp4 0:15,0:42
explainer render videos/my-topic/scene.py --draft
explainer render videos/my-topic/scene.py
```

Outputs land in `videos/<slug>/` as `<Scene>.mp4`, `<Scene>.srt`, `<Scene>.storyboard.png`, and cached voice files under `videos/<slug>/voice/`. To expand or revise one part of a finished video, name the beat or timestamp to edit. Untouched `self.say()` lines play from `videos/<slug>/voice/` without calling Breeze again.

## Verify the repository

Run all Nix checks, covering `nixfmt`, `ruff` (Google Python Style Guide), `ty`, `pytest`, cross-harness skill and agent validation, and a sandboxed ManimGX inspect test:

```sh
nix flake check
```

Format all Nix files with:

```sh
nixfmt flake.nix nix/manimgx.nix nix/packages.nix nix/dev-shell.nix nix/checks.nix
```

## Licensing note

The Breeze-TTS-2 model weights in `models/breeze-tts-2-f16.gguf` use the BreezeBlue Research and Non-Commercial License. Review `BreezeBlue/Breeze-TTS-2` on Hugging Face before using generated narration commercially.
