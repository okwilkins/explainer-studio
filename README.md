# Explainer studio

Build 3Blue1Brown style explainer videos with ManimGX, local Breeze-TTS-2 voiceovers, faster-whisper word timing, and an OpenCode skill. Everything runs from one Nix flake with no `venv` and no `nix-ld`.

## Prerequisites

- NixOS with flakes enabled and an NVIDIA Vulkan ICD at `/run/opengl-driver/share/vulkan/icd.d/nvidia_icd.json`.
- Around 4 GB of free disk space for `models/breeze-tts-2-q8_0.gguf`.

## First time setup

1. Enter the development shell:
   ```sh
   nix develop
   ```
2. Download and checksum verify the Breeze-TTS-2 Q8 model:
   ```sh
   download-breeze-model
   ```
3. Create the default saved narrator voice, or clone a clean 5 to 15 second reference WAV with `--ref-audio`:
   ```sh
   explainer create-voice narrator
   ```
4. Start the local voice server in a second terminal or background job. It loads lazily on the first request and unloads after 300 seconds idle:
   ```sh
   breeze-voice-server
   ```
5. Verify the full environment:
   ```sh
   explainer doctor
   ```

## Create a video

Open OpenCode in this directory and ask for any topic, codebase, PDF, or arXiv paper. OpenCode discovers the project skill at `.opencode/skills/explainer-video/SKILL.md`.

You can also run each stage manually inside `nix develop`:

```sh
explainer new my-topic --title "My Topic"
explainer ingest https://arxiv.org/abs/1706.03762 --slug my-topic
explainer inspect videos/my-topic/scene.py
explainer render videos/my-topic/scene.py --draft
explainer render videos/my-topic/scene.py
```

Outputs land in `videos/<slug>/` with `<Scene>.mp4`, `<Scene>.srt`, `<Scene>.storyboard.png`, and cached voice clips under `videos/<slug>/voice/`.

## Verify the repository

Run all Nix checks, including Nix formatting, `ruff`, `ty`, `pytest`, skill validation, and a headless ManimGX inspect test:

```sh
nix flake check
```

Format Nix files with:

```sh
nixfmt flake.nix nix/*.nix
```

## Notes on licensing

Breeze-TTS-2 model weights (`models/breeze-tts-2-q8_0.gguf`) use the BreezeBlue Research and Non-Commercial License. See `BreezeBlue/Breeze-TTS-2` on Hugging Face before using generated narration commercially.
