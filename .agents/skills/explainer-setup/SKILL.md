---
name: explainer-setup
description: Set up Explainer Studio on this computer, resume an interrupted install, or diagnose why local rendering or narration fails. Use for first-run setup, checking readiness, or preparing a contributor checkout. Use explainer-video for making or editing a film.
---

# Set up Explainer Studio

Run the setup for the user. Work in the Studio checkout. Keep the user informed during long builds. On a retry, check what already works. Never install drivers, grant project trust, change system settings or ask for a password.

## Open the project

The flake supports Linux on `x86_64` and `aarch64`. Check the host information before building. Look for `flake.nix`, `flake.lock`, `scripts/prepare-shell` and `.agents/skills/explainer-video/SKILL.md` at the root. If the user only copied the skill, direct them to the [full project](https://github.com/okwilkins/explainer-studio). Never install into a codebase the user wants to explain.

Explain that Nix builds the project locally and can download dependencies. Run:

```sh
nix develop --no-update-lock-file -c bash scripts/prepare-shell
```

Use the printed `bash .cache/studio.…/run` prefix before each command below, including background commands. It works across separate terminal calls. Keep the same checkout and environment throughout.

- If Nix is missing, point to the [official Linux installer](https://nixos.org/download/#nix). Have the user complete any administrator prompts locally. Resume once their assistant can find `nix`.
- If Nix reports disabled `nix-command` or `flakes`, add `NIX_CONFIG="${NIX_CONFIG:-}"$'\nextra-experimental-features = nix-command flakes'` before the command and each later prefix in Bash. This applies only to these commands. Give the user the [persistent option](https://wiki.nixos.org/wiki/Flakes#Enabling_flakes_permanently) for future sessions.
- For a contributor checkout, run `nix flake check` and report the result. Skip the GPU, voice and sample steps unless the user also wants to make videos.

## Check the machine

1. Check that `EXPLAINER_ROOT` resolves to this checkout. Inspect only the relevant path and address settings. Respect `BREEZE_MODEL_DIR`, `BREEZE_VOICES_DIR` and `BREEZE_MODEL_FILE`. Defaults are `models/`, its `voices/` directory and `breeze-tts-2-q8_0.gguf`.
2. Run `env -u DISPLAY -u WAYLAND_DISPLAY vulkaninfo --summary`. Look for an NVIDIA device under `Devices`. If necessary, locate the NVIDIA driver JSON in `/usr/share/vulkan/icd.d/` or `/run/opengl-driver/share/vulkan/icd.d/`. Test it with `VK_ICD_FILENAMES` and keep that setting for every subsequent command. Stop if the GPU is unavailable.
3. The default server is `http://127.0.0.1:1923`. Check `BREEZE_HOST`, `BREEZE_PORT` and `BREEZE_TTS_URL` before contacting it. Use only a matching loopback address. Resolve conflicting settings with the user. Never expose a listener to the network.
4. Run `explainer doctor`. A missing model, missing voice and offline server are normal on first use. For a diagnostic request, report what you found and stop. For setup, resolve other failures first. If `vulkan-icd` fails, use the driver path check above even if `vulkaninfo` worked.

## Prepare the narrator

Check the server's `/health` before making changes. If it is busy, leave the job alone. If the port serves something else, stop. Preserve existing files, custom voices and running servers. Treat a broken link or an empty file as an interrupted setup. Ask before replacing it.

Before a first download, check free space in the Nix store and project folder. Explain that Breeze needs about 4 GB in addition to Nix dependencies. The sample also fetches Whisper `base.en` on first use. Link the [BreezeBlue license](https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE). Commercial use requires a separate written license. Confirm the downloads and terms once unless already authorized.

- If the default model is absent, run `download-breeze-model`. Never replace a custom checkpoint. For a missing custom model, report its expected path.
- Reuse `narrator.breeze`. If it is missing, first check `narrator_ref.wav` and `narrator_ref.txt` in the configured voice directory. Preserve partial work and ask before replacing anything. On a clean setup run `explainer create-voice narrator` once. This creates a synthetic voice.

## Start one server

Recheck `/health` with `curl --noproxy '*' -fsS --max-time 3 http://127.0.0.1:1923/health`. Substitute the verified local address if different.

- Reuse a healthy server with the same checkpoint and voice directory. If the configuration is uncertain, confirm it before using the server. Never stop another session's server.
- Only on connection refusal, start `breeze-voice-server` as a managed background task. Keep its handle. If the client cannot keep it running, give the user `nix develop -c breeze-voice-server` to run in a separate terminal with the same settings.
- Allow startup time. Retry the health check with `--retry 10 --retry-delay 1 --retry-connrefused`. Require `status: ok` and `busy: false`. `loaded: false` is normal before the first line.

Run `explainer doctor` again. Require no failures, a live server and `narrator` in **both** `saved-voices` and the server's `voices` list. An offline server only produces a warning. If a voice is missing from the server, check the directory before doing anything to the saved voice.

## Prove it works

Run `bash .agents/skills/explainer-setup/scripts/check-render` with the same prefix. It uses a fresh sample and voice cache. It never opens an existing video project. If synthesis runs out of GPU memory, stop only the server you started, retry once with `breeze-voice-server --low-vram` and repeat verification.

Report video readiness only after the sample passes. Give an absolute `file://` link to the MP4 and suggest one prompt for `explainer-video`. Leave the server available for the user. Explain how to stop and restart it, including any temporary settings needed next time.

On failure, name the step and give one specific next action. Stop a failed server only if you started it. Preserve completed work. Remove only this run's temporary shell profile once its commands have finished.
