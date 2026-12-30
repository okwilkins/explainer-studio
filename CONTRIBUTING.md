# Contribute to Explainer Studio

For a first contribution, fix a confusing instruction in the [setup guide](docs/setup.md). Use GitHub's file editor to preview the change and open a pull request. You can do this without installing Studio.

## Report a problem

[Search existing issues](https://github.com/okwilkins/explainer-studio/issues) before you open a new one. Remove private text, file paths, and recordings from your example.

Include the following details:

- The shortest prompt or command that reproduces the problem.
- What you expected and what happened.
- The scene or timestamp if the problem appears in a video.

## Choose a file to change

| Task | Where to start |
| --- | --- |
| Clarify a setup step | [Setup guide](docs/setup.md) or [setup skill](.agents/skills/explainer-setup/SKILL.md) |
| Improve an explanation | [Teaching guide](.agents/skills/explainer-video/references/pedagogy.md) |
| Change how the assistant plans or reviews a video | [Video skill](.agents/skills/explainer-video/SKILL.md) or [review instructions](.agents/skills/explainer-video/references/feynman-reviewer.md) |
| Fix a command or a render check | [Python package](src/explainer_studio/) and [tests](tests/) |

Edit shared skills in `.agents/skills/`. Claude Code follows links to those files.

## Work on a local branch

You can run the repository checks on Linux without a GPU or the voice model.

1. Install [Nix](https://nixos.org/download/#nix) and [enable flakes](https://wiki.nixos.org/wiki/Flakes#Enabling_flakes_permanently).
2. Fork the repository on GitHub. Clone your fork and open a terminal in the clone.
3. Create a separate working folder for your branch. Replace `fix-setup` with your branch name throughout the example.

	```sh
	nix develop -c git worktree add -b fix-setup ../fix-setup origin/main
	cd ../fix-setup
	nix develop
	```

4. Edit the files in the new folder. For a bug fix, add a test that reproduces the problem.
5. Stage any new files with `git add` so Nix includes them. Run the checks:

	```sh
	nix flake check
	```

For help with the checks, open the new folder in your assistant and ask:

```text
Use explainer-setup to prepare this checkout for contributing.
```

The render check uses silent audio. If you change narration or video output, [run a narrated test](docs/setup.md#test-the-narrator-and-the-video).

## Submit a pull request

1. Commit one change at a time. Use a message such as `docs(setup): explain how to restart the voice server`.
2. Push the branch to your fork. Keep generated videos, voice files, and model weights out of Git.
3. Open a pull request against `main` in `okwilkins/explainer-studio`.
4. Describe the problem, the change, and the checks you ran. For a skill change, include the prompt and the difference in the response.

See [AGENTS.md](AGENTS.md) for coding conventions, packaging rules, and dependency updates.
