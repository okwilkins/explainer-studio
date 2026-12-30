# Set up Explainer Studio

Open the [cloned project](../README.md#setup) in your assistant. Ask for help with the step you need:

```text
Use explainer-setup to check whether Studio can use my GPU.
```

For full setup, ask the assistant to prepare Studio and render a test video. If setup stops, ask the assistant to resume. Keep the model and narrator you already have.

In OpenCode, you can mention `@explainer-setup`. If your assistant can't find the skill, ask it to read [the setup instructions](../.agents/skills/explainer-setup/SKILL.md).

## Trust the project in Hermes Agent

Hermes Agent requires your approval before it loads local skills. Review the [setup skill](../.agents/skills/explainer-setup/SKILL.md), the [video skill](../.agents/skills/explainer-video/SKILL.md), and the [Hermes trust instructions](https://hermesagent.com/docs/user-guide/features/skills#project-local-skills). If you trust the checkout, run `hermes skills trust` in the project folder.

## Start the voice server

For manual setup, use Linux with an NVIDIA driver that supports Vulkan. Install [Nix](https://nixos.org/download/#nix) and [enable flakes](https://wiki.nixos.org/wiki/Flakes#Enabling_flakes_permanently). If you already have a narrator, [restart the server](#restart-the-voice-server).

1. Open a terminal in `explainer-studio`. Enter the Nix shell. The first build can take several minutes.

	```sh
	nix develop
	```

2. Review the [BreezeBlue license](https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE). Reserve 4 GB for the voice model in addition to the Nix build.
3. Download the model and create the default narrator.

	```sh
	download-breeze-model
	explainer create-voice narrator
	```

4. Start the voice server. Leave the terminal open while you use Studio.

	```sh
	breeze-voice-server
	```

## Test the narrator and the video

1. Open a second terminal in `explainer-studio`. Check the tools and the server.

	```sh
	nix develop -c explainer doctor
	```

2. Look for `narrator` in `saved-voices` and in the server's `voices` list. If the server is still starting, wait a few seconds and repeat the check.
3. Render the sample. The first run can download the Whisper `base.en` model to time the words.

	```sh
	nix develop -c bash .agents/skills/explainer-setup/scripts/check-render
	```

4. Open the MP4 at the path after `Sample:`. You should hear the narrator as a circle appears. Look for `Explainer.srt` beside the MP4.

To [make your own video](../README.md#create-or-edit-a-video), give your assistant a question, an arXiv link, a PDF path, or a code folder. In OpenCode, you can also mention `@explainer-video` or use the following command:

```text
/explainer How does a maze solver find the shortest way out?
```

## Restart the voice server

1. In `explainer-studio`, run `nix develop -c explainer doctor`.
2. If the last line lists `narrator`, reuse the running server. An idle server can report `loaded=False`.
3. If the connection fails because the server has stopped, run `nix develop -c breeze-voice-server`. Leave the terminal open.

To stop a server you started, press **Ctrl+C** in its terminal.

## Fix a setup problem

Run `nix develop -c explainer doctor` in `explainer-studio`. Check the last line even if the command succeeds. An offline server produces a warning.

| Result | Action |
| --- | --- |
| `vulkan-icd` fails | Set `VK_ICD_FILENAMES` to the path of the NVIDIA Vulkan driver JSON file in both terminals. |
| `breeze-model` fails | For the default model, run `nix develop -c download-breeze-model`. Nix verifies the [Q8_0 model](https://huggingface.co/HoppouAI/Breeze-TTS-2.cpp) and links it into `models/`. |
| `saved-voices` lacks `narrator` | Check `models/voices/` for an existing narrator or reference recording. If neither exists, run `nix develop -c explainer create-voice narrator`. |
| Only the server's `voices` list lacks `narrator` | Check that the server and client use the same `BREEZE_VOICES_DIR`. Keep the saved voice. |
| The GPU runs out of memory during narration | Stop your server. Run `nix develop -c breeze-voice-server --low-vram` to move the text encoder to the CPU. |

## Choose a different narrator

1. In the Nix shell, run `explainer audition-voice`. Listen to the WAV files at the paths the command prints.
2. Find the seed number for the voice you prefer. The default seed is `2191`.
3. Back up `models/voices/narrator.breeze` and the `narrator_ref` files before you replace them. Substitute your seed in this command:

	```sh
	explainer create-voice narrator --seed 2191
	```

To use a recording, get the speaker's explicit consent and the rights to use the voice first. Choose a clean WAV recording of 5 to 15 seconds. Pass the path with `--ref-audio` and the exact transcript with `--ref-text`. Run `explainer create-voice --help` for the available options.

## Switch from F16 to Q8_0

1. Stop your server. Keep the saved narrator and the F16 model.
2. Run `unset BREEZE_MODEL_FILE` in the server and client shells.
3. In the Nix shell, run `download-breeze-model`. Start `breeze-voice-server` again.
4. Check the timing of the next render. Studio regenerates the recordings and word timings when the model filename changes.

To switch back, stop the server. Run `export BREEZE_MODEL_FILE=breeze-tts-2-f16.gguf` in both shells before you restart the server and client.
