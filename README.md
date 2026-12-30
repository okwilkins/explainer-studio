# Explainer Studio

Explainer Studio is a skill for your AI assistant. It turns questions, papers and code into narrated animations.

[Set up Studio](#setup) · [Create or edit a video](#create-or-edit-a-video) · [Contribute](CONTRIBUTING.md)

**Watch the demo (1:30)**

We asked Explainer Studio to explain itself. It made this video.

https://github.com/user-attachments/assets/31fc6b4b-5ff5-45f1-b93f-cb1178703830

Unmute for narration or [read the transcript and credits](https://github.com/okwilkins/explainer-studio/pull/20#issuecomment-8220040552).

## Create or edit a video

After [setup](#setup), open `explainer-studio` in your assistant and ask:

```text
Use explainer-video to show where a planet moves fastest in its orbit.
```

You choose the audience, approve the story and review the script and drawings. Studio saves the MP4 and captions in `videos/<project>/`.

To edit, describe the scene or give a timestamp:

```text
Replay the two parts of the orbit side by side.
Use one clock for both views.
```

## Setup

Studio generates the narration and renders the video on your computer. You need Linux, Git, [Nix](https://nixos.org/download/#nix) with [flakes enabled](https://wiki.nixos.org/wiki/Flakes#Enabling_flakes_permanently), an NVIDIA driver with Vulkan support and 4 GB of free space for the [voice model](#license).

Choose one assistant: Antigravity, Claude Code, Codex, Hermes Agent, OpenCode or Pi. [Hermes requires project trust](docs/setup.md#hermes-agent).

**Terminal 1.** Clone the project and enter the Nix shell:

```sh
git clone https://github.com/okwilkins/explainer-studio.git
cd explainer-studio
nix develop
```

Create the narrator and leave the voice server running:

```sh
download-breeze-model
explainer create-voice narrator
breeze-voice-server
```

**Terminal 2.** In `explainer-studio`, check the setup:

```sh
nix develop -c explainer doctor
```

Look for `voices=['narrator']` on the last line. Then [try the prompt](#create-or-edit-a-video).

[Setup help and voice options](docs/setup.md) · [Command line guide](docs/cli.md)

## Contributing

[Report a bug](https://github.com/okwilkins/explainer-studio/issues) or [improve a confusing instruction](CONTRIBUTING.md). You can run the checks without downloading the voice model.

## License

The code uses the [MIT License](LICENSE). Commercial use of [Breeze TTS 2](https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE) or its generated narration requires a separate written license from BreezeBlue.
