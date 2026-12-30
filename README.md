# Explainer Studio

Use Explainer Studio with your AI assistant to turn a question, a paper, or your code into a narrated animation.

[Set up Studio](#setup) · [Create or edit a video](#create-or-edit-a-video) · [Contribute](CONTRIBUTING.md)

**Watch the demo (1:30)**

We asked Explainer Studio to explain itself. It made this video.

https://github.com/user-attachments/assets/31fc6b4b-5ff5-45f1-b93f-cb1178703830

Unmute for narration or [read the transcript and credits](https://github.com/okwilkins/explainer-studio/pull/20#issuecomment-8220040552).

## Create or edit a video

After [setup](#setup), ask your assistant to make a video:

```text
Use explainer-video to show where a planet moves fastest in its orbit.
```

Choose your audience and approve the story. Review the script and drawings before Studio records the narration. Find the MP4 and captions in `videos/<project>/`.

To edit, describe the scene or give a timestamp:

```text
Show the planet near the Sun and far from the Sun side by side.
Use the same clock for both views.
```

## Setup

Studio renders video and generates narration on your computer. You need Linux, [Nix](https://nixos.org/download/#nix), and an NVIDIA driver with Vulkan support. Reserve 4 GB for the [voice model](#license) in addition to the Nix build.

1. Clone the project with Git.

	```sh
	git clone https://github.com/okwilkins/explainer-studio.git
	```

2. Open `explainer-studio` in Antigravity, Claude Code, Codex, Hermes Agent, OpenCode, or Pi. For Hermes Agent, [trust the project first](docs/setup.md#trust-the-project-in-hermes-agent).
3. Ask for help with a specific step or try the full setup:

	```text
	Use explainer-setup to get Studio ready and show me a test video.
	```

When you see the circle and hear the narrator, [make your own video](#create-or-edit-a-video).

[Set up Studio manually](docs/setup.md#start-the-voice-server) · [Troubleshoot setup](docs/setup.md#fix-a-setup-problem) · [Use the command line](docs/cli.md)

## Contributing

[Report a bug](https://github.com/okwilkins/explainer-studio/issues) or [make your first contribution](CONTRIBUTING.md). You can run the repository checks without the voice model.

## License

The code uses the [MIT License](LICENSE). To use Breeze TTS 2 or its narration commercially, get a [separate written license from BreezeBlue](https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE).
