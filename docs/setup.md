# Setup help

After you [clone and open the project](../README.md#setup), ask your assistant to run [explainer-setup](../.agents/skills/explainer-setup/SKILL.md). In OpenCode you can type `@explainer-setup`. If your assistant can't find the skill, ask it to read `.agents/skills/explainer-setup/SKILL.md` in the project.

The assistant checks the GPU, prepares the narrator and starts a local voice server. It renders a sample in a new folder under `.cache/` and checks the picture, audio and captions. If setup stops halfway, ask the assistant to resume. It can reuse the model and narrator.

## Manual setup

Install [Nix](https://nixos.org/download/#nix) on Linux and [enable flakes](https://wiki.nixos.org/wiki/Flakes#Enabling_flakes_permanently). You need an NVIDIA driver with Vulkan support. Open a terminal in `explainer-studio` and run:

```sh
nix develop
```

The first build can take several minutes. The [voice model](../README.md#license) needs about 4 GB in addition to the build. On a fresh checkout, run:

```sh
download-breeze-model
explainer create-voice narrator
breeze-voice-server
```

Leave the server running. Open another terminal in `explainer-studio` and run:

```sh
nix develop -c explainer doctor
```

Look for `narrator` in `saved-voices` and in `voices` on the last line. If the server is still starting, give it a few seconds and run the check again.

To try the same sample as the assistant, run:

```sh
nix develop -c bash .agents/skills/explainer-setup/scripts/check-render
```

The first sample can download the `base.en` model for word timing. Open the MP4 at the printed path. You should hear the narrator as the circle appears.

## Start another session

Open a terminal in `explainer-studio` and run:

```sh
nix develop -c explainer doctor
```

If the last line says `breeze-server: offline`, start the server in that terminal:

```sh
nix develop -c breeze-voice-server
```

Leave it running while you work. Use only one server. It loads the model on the first request and frees the model memory after five minutes of inactivity. An idle server can report `loaded=False`.

## Open the project

Open the whole `explainer-studio` folder in your assistant. It needs permission to run local commands. The [skill](../.agents/skills/explainer-video/SKILL.md) ships with the project. [Try the example](../README.md#create-or-edit-a-video) or include an arXiv link, a PDF path or the path to your code.

In OpenCode, you can also mention `@explainer-video` or use this shortcut:

```text
/explainer How does a maze solver find the shortest way out?
```

### Hermes Agent

Hermes requires you to trust the project before it loads local skills. Review the [project trust instructions](https://hermesagent.com/docs/user-guide/features/skills#project-local-skills) and the skills first. If you trust this checkout, run `hermes skills trust` in the project folder.

## Diagnose a problem

Run `explainer doctor` inside `nix develop`. Check the final server line even if the command succeeds. An offline server produces a warning.

| Result | What to check |
| --- | --- |
| `vulkan-icd` fails | Check that your NVIDIA driver provides Vulkan. If the driver file lives outside the default location, set `VK_ICD_FILENAMES` to the path of its JSON file in both shells. |
| `breeze-model` fails | Run `download-breeze-model` in the project folder. Nix verifies the [Q8_0 model](https://huggingface.co/HoppouAI/Breeze-TTS-2.cpp) and links it into `models/`. |
| `narrator` is missing | Run `explainer create-voice narrator` and check the voice list again. |
| The GPU runs out of memory during narration | Stop the server with Ctrl+C. Restart with `breeze-voice-server --low-vram` to run the text encoder on the CPU. |

## Choose another voice

The default narrator uses seed `2191`. To hear alternatives, run `explainer audition-voice` inside `nix develop` and open the WAV files it lists. To save your choice, replace `2191` below with your preferred seed. This replaces the saved narrator.

```sh
explainer create-voice narrator --seed 2191
```

For a recorded voice, get the speaker's explicit consent and the necessary rights. Use a clean WAV recording of 5 to 15 seconds. Pass its path with `--ref-audio` and its exact transcript with `--ref-text`. See `explainer create-voice --help` and the [BreezeBlue license](https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE).

## Upgrade from F16

Keep the saved voice. Stop the old server, unset `BREEZE_MODEL_FILE` in both shells and run `download-breeze-model` inside `nix develop`. Restart the server. The first build with Q8_0 regenerates older clips and word timings, so check the timing before delivery.

The old model stays in place. To use it again, set `BREEZE_MODEL_FILE=breeze-tts-2-f16.gguf` in both shells before starting the server and client.
