---
name: explainer-setup
description: Help users set up Explainer Studio on Linux. Use for a single setup step, an interrupted installation, a contributor checkout, or a problem with Nix, Vulkan, narration, or rendering.
---

# Help the user set up Explainer Studio

Match the work to the request:

- For **one step**, check only the prerequisites for that step. Stop when you can answer the question or verify the fix.
- For **diagnosis**, report what works and what failed. Ask before you make changes, download models, or start a service.
- For **contributions**, prepare the Nix shell. Run `nix flake check` and report the result. Skip GPU setup, voice downloads, and the sample.
- For **full setup**, follow the steps below. On a retry, reuse the working parts.

Never install drivers, change system settings, grant project trust, or ask for a password. If the user needs to take action, explain the next step and how to resume.

## Prepare the Nix shell

1. Check the host information. For a local build, require Linux on `x86_64` or `aarch64`.
2. Find `flake.nix`, `flake.lock`, `scripts/prepare-shell`, and `.agents/skills/explainer-video/SKILL.md` in the Studio checkout. If the user copied only the skill, point them to the [full repository](https://github.com/okwilkins/explainer-studio). Never install Studio inside a codebase the user wants to explain.
3. Tell the user that Nix can download dependencies and build tools locally. Run this command at the repository root:

	```sh
	nix develop --no-update-lock-file -c bash scripts/prepare-shell
	```

4. Use the printed command prefix for each subsequent command in this checkout, including background tasks. Check that `EXPLAINER_ROOT` resolves to the checkout.

If Nix is missing, direct the user to the [Linux installer](https://nixos.org/download/#nix). Have the user complete any administrator prompts locally.

If Nix reports disabled `nix-command` or `flakes`, prepend the following assignment to the command in Bash. Repeat the assignment before each subsequent command prefix.

```sh
NIX_CONFIG="${NIX_CONFIG:-}"$'\nextra-experimental-features = nix-command flakes'
```

The assignment applies to one command. Link the [instructions for future sessions](https://wiki.nixos.org/wiki/Flakes#Enabling_flakes_permanently).

## Check the GPU and the local server

1. Run `env -u DISPLAY -u WAYLAND_DISPLAY vulkaninfo --summary`. Look for an NVIDIA GPU under `Devices`. If the check fails, [check the driver path](#check-the-driver-path).
2. Check `BREEZE_HOST`, `BREEZE_PORT`, and `BREEZE_TTS_URL` before contacting the server. The default address is `http://127.0.0.1:1923`. Use only matching loopback addresses. Stop if the settings conflict or expose the server to the network.
3. Run `explainer doctor`. On a fresh checkout, expect a missing model, a missing voice, and an offline server. Resolve other failures first.
4. Check the server before changing any files. Substitute the verified loopback address if necessary.

	```sh
	curl --noproxy '*' -fsS --max-time 3 http://127.0.0.1:1923/health
	```

If Breeze is busy, leave the job alone. Stop if another service owns the port. Never stop another session's server.

### Check the driver path

If `vulkaninfo` or `vulkan-icd` fails, look for the NVIDIA driver JSON file in `/usr/share/vulkan/icd.d/` or `/run/opengl-driver/share/vulkan/icd.d/`. Set `VK_ICD_FILENAMES` to that path for the check. If the check passes, keep the setting for subsequent commands. Otherwise, stop.

## Prepare the narrator

1. Check `BREEZE_MODEL_DIR`, `BREEZE_MODEL_FILE`, and `BREEZE_VOICES_DIR`. The default model is `models/breeze-tts-2-q8_0.gguf`. The default voice directory is `voices/` inside the model directory.
2. Before a model download, check free space in the Nix store and the project folder. Allow 4 GB for Breeze in addition to the build. The sample can also download Whisper `base.en` for word timing.
3. Explain that [BreezeBlue requires a separate written license for commercial use](https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE). Unless the user already authorized the downloads and terms, ask once before proceeding.
4. If the default model is missing, run `download-breeze-model`. For a missing custom model, report the expected path and stop.
5. Reuse `narrator.breeze` in the voice directory. If the file is missing, check for `narrator_ref.wav` and `narrator_ref.txt`. Ask before replacing partial files, empty files, or broken links. On a fresh installation, run `explainer create-voice narrator` once.

## Start or reuse the server

1. Check `/health` again. Reuse a healthy server if the model and voice directory match. If you cannot confirm the settings, check with the user.
2. Only if the connection was refused, start `breeze-voice-server` as a background task. Keep the task ID. If the assistant cannot keep the server running, have the user run `nix develop -c breeze-voice-server` in another terminal with the same settings.
3. Repeat the health check with `--retry 10 --retry-delay 1 --retry-connrefused`. Require `"status":"ok"` and `"busy":false`. Expect `"loaded":false` before the first request.
4. Run `explainer doctor` again. Resolve failures and any offline warning before you continue. Require `narrator` in both `saved-voices` and the server's `voices` list. If the lists differ, check the voice directories before changing a saved voice.

## Verify the sample

1. Run `bash .agents/skills/explainer-setup/scripts/check-render` with the same prefix. The script creates a fresh sample and voice cache under `.cache/`.
2. If synthesis runs out of GPU memory, stop only the server you started. Retry once with `breeze-voice-server --low-vram`. Repeat the server checks and the sample.
3. Report that Studio can make videos only after the sample passes. Give the user an absolute `file://` link to the MP4. Leave the server available. Explain how to stop and restart the server with any temporary settings.

If setup fails, name the failed step and preserve completed work. Remove only the temporary shell profile for this run after its commands finish.
