# Explainer studio

Build 3Blue1Brown style narrated explainer videos for any subject with ManimGX, local full precision Breeze-TTS-2 in `f16`, CPU `faster-whisper` word timing, and a portable Agent Skill built around Richard Feynman's standard of clarity.

## Prerequisites

[Install the Nix package manager](https://nixos.org/download/#nix) on your current Linux distribution and [enable flakes](https://wiki.nixos.org/wiki/Flakes#Nix_standalone). When you run `nix develop`, Nix sets up the versions of Python, FFmpeg, and other tools this project needs.

- An NVIDIA driver with Vulkan support.
- At least 7 GB of free disk space for `models/breeze-tts-2-f16.gguf`.

## First time setup

1. Enter the Nix development shell:

	```sh
	nix develop
	```

	Nix builds ManimGX from source. The first build can take several minutes.

2. Download and checksum verify the full precision `f16` Breeze-TTS-2 checkpoint:

	```sh
	download-breeze-model
	```

3. Audition candidate British narrator seeds on `f16` and save the one you prefer as `narrator`, or pass `--ref-audio` and `--ref-text` to clone a clean 5 to 15 second WAV:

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

Open OpenCode, OpenAI Codex, Google Antigravity, or another Agent Skills compatible client in this directory. In OpenCode, run `/explainer <topic>` or mention `@explainer-video`.

- Canonical skill bundle is at `.agents/skills/explainer-video/SKILL.md`, with playbooks and the canonical reviewer prompt at `.agents/skills/explainer-video/references/feynman-reviewer.md`.
- OpenCode slash command is at `.opencode/commands/explainer.md`.
- Native read-only `feynman-reviewer` subagent adapters live at:
  - OpenCode at `.opencode/agents/feynman-reviewer.md`
  - Codex at `.codex/agents/feynman-reviewer.toml`
  - Antigravity at `.agents/agents/feynman-reviewer.md`

For a research paper, the opening should stand alone. What is the underlying idea? Why use it? How does it work on one example? The film then follows the limitation, the authors' change, the evidence and its limits. Each discovery starts with something the viewer can try. The drawing gives them time to predict a step before the narrator reveals it.

The workflow has four stages. You approve the story first. The words and drawings can change together until the visual review resolves any gaps.

1. **Gate 0. Web research and brief shaping.** The agent searches the web for current primary sources, ingests any supplied arXiv paper, PDF, or codebase, writes `videos/<slug>/research.md` with two to four vetted optional side topics, and asks one concise question batch to lock sources, depth, runtime, and side topics.
2. **Gate 1. Storyboard swarm and user story approval.** `feynman-reviewer` plans the story roles. Parallel workers draft scripts under `videos/<slug>/candidates/`. A fresh reviewer reads each script in stages and tries a new case using the explanation. The full review checks the reasoning against the sources. You see the proposed opening, story and conclusion before approving `videos/<slug>/brief.md`.
3. **Gate 2. Key-beat styleframe race and user visual approval.** `feynman-reviewer` plans bespoke visual directions and a do-not-draw list in `videos/<slug>/visual-plan.md`. Parallel builders create fast silent `styleframes.py` previews for two to three signature beats with zero TTS calls, run `explainer visual-audit --strict`, and show you clickable PNG sheets so you pick the visual look before coding the full video.
4. **Gate 3. Full scene build, voice synthesis, audit, and render.** After you approve the styleframes, the agent generates the narration, builds `videos/<slug>/scene.py` and runs `explainer visual-audit --strict`. A fresh reviewer checks whether the draft frames and spoken words support the conclusion before the film gives it away. The agent then renders the 1080p60 MP4 and `.srt` captions.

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

The cache now distinguishes word alignment, loudness normalization, and Whisper model settings. Older clips lack this information. Start `breeze-voice-server` for the first build of an existing scene after upgrading.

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

The Breeze-TTS-2 model weights in `models/breeze-tts-2-f16.gguf` use the BreezeBlue Research and Non-Commercial License. Review `BreezeBlue/Breeze-TTS-2` on Hugging Face before using generated narration commercially.
