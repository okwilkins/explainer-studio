# Contributing to Explainer Studio

You can help by reporting a confusing step, improving a prompt or fixing a bug. The repository checks run without downloading the voice model or creating a narrator.

## Report a problem

[Search existing issues](https://github.com/okwilkins/explainer-studio/issues) first. If you open a new issue, include the smallest prompt or command that reproduces the problem, what you expected and what happened. For a video, name the scene or timestamp. Remove private text, paths and recordings.

## Choose a starting point

| What you want to improve | Where to start |
| --- | --- |
| A confusing setup step | [README](README.md#setup) or [setup help](docs/setup.md). Include the result a reader should see. |
| How Studio explains a topic | [Teaching guide](.agents/skills/explainer-video/references/pedagogy.md). Give a prompt and show which step needs a clearer explanation. |
| How an assistant follows the workflow | [Shared skill](.agents/skills/explainer-video/SKILL.md) and [review questions](.agents/skills/explainer-video/references/feynman-reviewer.md). Change the shared instructions once. |
| A command or a render check | [Python package](src/explainer_studio/) and [tests](tests/). Add a test that reproduces the bug. |

For a wording fix, you can use GitHub's file editor, preview the change and propose it in a pull request. For local work, follow the steps below.

## Make a local change

On Linux, install [Nix](https://nixos.org/download/#nix) and [enable flakes](https://wiki.nixos.org/wiki/Flakes#Enabling_flakes_permanently). Fork the repository and clone your fork. To check your environment, you can ask your assistant:

```text
Use explainer-setup to prepare this checkout for contributing.
```

Create a separate working folder for your branch. Replace `fix-setup` with a short branch name.

```sh
nix develop -c git worktree add -b fix-setup ../fix-setup origin/main
cd ../fix-setup
nix develop
```

Edit files in the new worktree. For Python changes, run a focused test as you work, for example:

```sh
pytest -q tests/test_cli.py
```

Stage any new files you want Nix to check. Then run:

```sh
nix flake check
```

This checks Nix formatting, Python style and types, tests, skill links and a short render with silent audio. For a change to narration or video output, also [set up Studio](README.md#setup) and check a short example.

## Open a pull request

Keep each commit about one change. Use a message such as `docs(setup): explain how to restart the voice server`. Push your branch to your fork and open a pull request against `okwilkins/explainer-studio` on `main`.

Describe the problem, show what changed and list the checks you ran. For a skill change, include the prompt you tried and how the response changed. Leave generated videos, voice files and model weights out of Git.

## Maintainer reference

See [AGENTS.md](AGENTS.md) for the Python conventions, assistant integration files and packaging rules. Run these commands inside `nix develop` only when changing the corresponding dependencies or Nix files:

```sh
nix flake update  # nixpkgs, flake-utils and Breeze-TTS
npins update      # ManimGX and its fonts
nixfmt flake.nix nix/*.nix
```
