# AGENTS.md

Pure Nix repository (`explainer-studio`) for generating 3Blue1Brown style narrated explainer videos with ManimGX, local Q8_0 Breeze-TTS-2 voiceovers, and CPU `faster-whisper` word alignment.

## Environment and commands

Run all commands inside `nix develop` from the repository root. Never create a `.venv`, run `pip` or `uv`, or assume `nix-ld`. `nix develop` exports `EXPLAINER_ROOT`, `PYTHONPATH="$EXPLAINER_ROOT/src"`, GPU `LD_LIBRARY_PATH`, and `VK_ICD_FILENAMES` for NVIDIA Vulkan.

For repeated commands in one worktree, run `nix develop -c bash scripts/prepare-shell` once. It saves the same development environment with `nix print-dev-env` and prints a command prefix. Use that prefix for the batch, for example `bash .cache/studio.XXXXXXXX/run pytest -q` with the generated path. Pass the prefix to workers in that worktree. Use it only at that root. Prepare a new shell after changing package inputs, pins, scripts or Nix files. Run `nix flake check` against the current tree. Remove the generated directory when all jobs finish to release its Nix profile.

- Full verification (CI equivalent): `nix flake check`
  - Runs `nix-fmt`, `python-lint` (`ruff check`, `ruff format --check`, `ty check`), `python-tests`, `skill-valid`, and `manimgx-inspect-smoke`.
  - Flake checks read git-tracked files only: `git add` new files before running `nix flake check`.
- Focused loops inside `nix develop`:
  - Format: `nixfmt flake.nix nix/*.nix && ruff format src scripts tests`
  - Lint and typecheck: `ruff check src scripts tests && ty check src scripts tests`
  - Generated Python: `python scripts/check_python.py --fix videos/<slug>/scene.py <other new files>` sorts imports and formats the files before running Ruff and ty. Use `--fix` only for new files you own. Omit it for reviews and existing files. Check import order when imports have side effects. For long narration, split the string into adjacent literals and preserve every space and cue. Use `strict=True` for `zip` when both sequences must have equal length. Rerun the checks after edits.
  - All tests: `pytest -q`
  - Single test: `pytest -q tests/test_audit.py -k test_audit_flags_text_and_stage_clutter`
  - After script approval: `explainer warm-voice videos/<slug>/brief.md --transcripts` waits for a free slot on each cache miss and reuses the alignment transcript for review.
  - Pre-render visual gate: `explainer visual-audit videos/<slug>/scene.py --strict`
  - Draft or final render: `explainer render videos/<slug>/scene.py --draft` or `explainer render videos/<slug>/scene.py`

## Git and Python style conventions

- **Use a separate Git worktree for each new feature.** Before editing, create a dedicated branch and worktree from the intended base with `git worktree add -b <branch> <path> <base>`. Make changes, run checks, and commit from that worktree. Leave the original checkout untouched.
- **Atomic Conventional Commits.** Every commit must represent one logical change; never bundle unrelated refactors, feature work, or docs in one commit. Format every commit message as `<type>(<optional scope>): <short imperative summary>` using standard types (`feat`, `fix`, `docs`, `refactor`, `style`, `test`, `chore`, `build`, `ci`).
- **Separate ideas with a blank line.** Keep statements that do one job together. Leave one blank line when the code changes purpose, such as between parsing input, processing data, and writing output. Keep a value next to the check that validates it. In tests, separate setup, the action, and the assertions.
- **Google Python Style Guide.** All Python code in `src/`, `scripts/`, `tests/`, and generated `videos/<slug>/scene.py` must follow the Google Python Style Guide, enforced in `pyproject.toml`:
  - 80-character line length (`ruff format`, `E501`).
  - Google-style docstrings (`Args:`, `Returns:`, `Raises:`) on public modules, classes, methods, and functions (`D` with `pydocstyle.convention = "google"`; `D` ignored in `tests/*.py`).
  - Google naming (`snake_case` modules, functions, variables; `CapWords` classes; `UPPER_SNAKE_CASE` constants; leading `_` for internals), enforced by Ruff `N`.
  - Explicit type annotations checked by `ty`, no wildcard imports, and no mutable default arguments (`B006`).
- **Keep shell scripts short.** Use Bash or POSIX shell for a few plain commands or for hooks that export variables into the current shell. Use Python for branching, loops, functions, argument parsing, retries, checksums, or longer workflows.
- **Use only the Python standard library in `scripts/`.** Never import third-party packages or application modules. Allow environment variables to override defaults. `tests/test_scripts.py` checks imports.

## Repository structure and packaging constraints

- `flake.nix`, `nix/manimgx.nix`, `nix/packages.nix`, `nix/dev-shell.nix`, `nix/checks.nix`: pure Nix packaging.
  - `manimgx`, `manimgx-fonts`, `manimgx-fonts-cjk`, and `explainer-studio` set `dontWrapPythonPrograms = true` and share one `python314.buildEnv` closure so `manimgx` and `explainer` execute inside the same Python environment with Vulkan GPU libraries.
  - Package standalone scripts in `scripts/` with `pkgs.writers.writePython3Bin` without extra `libraries`.
  - `nix/packages.nix` pins the Breeze checkpoint URL and SHA-256 in `breeze-model`. Keep the model out of the default shell and checks. `download-breeze-model` links the store file into `models/` on demand. Keep `models/voices/` writable.
  - PDF ingestion uses `poppler-utils` (`pdftotext`), not `pymupdf` (which fails to compile under Clang 23 in nixpkgs-unstable).
  - `nix/checks.nix` lists `.nix` files explicitly in `nix-fmt`; update that line if you add a new `.nix` file.
  - For dependency updates, run `nix flake update` for flake inputs or `npins update` for ManimGX. Review the changes to `flake.lock` or `npins/sources.json` before committing.
- `scripts/breeze_voice_server.py`: local voice server launcher (`breeze-voice-server`), configurable via `EXPLAINER_ROOT`, `BREEZE_*`, and `VK_ICD_FILENAMES`.
- `src/explainer_studio/`:
  - `cli.py`: Typer entrypoint (`explainer`).
  - `style.py`: `ExplainerScene` base class, 3B1B palette, safe-zone constants (`SAFE_X = 6.3`, `SAFE_Y = 3.4`, `CAPTION_FLOOR_Y = -2.95`), `say()` (`0.45 s` default pause), and `transition_to_beat()`.
  - `voice.py`: `BreezeVoice` HTTP adapter, streaming WAV header repair, RMS loudness leveling, and CPU `faster-whisper` word alignment.
  - `audit.py`: pre-render structural and clutter auditor (`explainer visual-audit`).
  - `ingest.py`: arXiv, alphaXiv, local PDF, and codebase extractor writing `videos/<slug>/source.md`.
- `models/` and `videos/` are gitignored runtime trees. Never write video outputs into an ingested source repository.

## Voice server and rendering gotchas

- `breeze-voice-server` serves `models/breeze-tts-2-q8_0.gguf` lazily on `127.0.0.1:1923` (`--idle-unload 300`). Check `http://127.0.0.1:1923/health` before starting it. Use a single instance and keep `BREEZE_MODEL_FILE` consistent across the server and clients.
- `breeze-server` has one generation slot and returns HTTP `409 Conflict` while busy. When pre-warming many clips in a loop, poll `GET /health` until `"busy": false` before sending the next line.
- `BreezeVoice` omits `"instructions"` by default (`DEFAULT_INSTRUCTION = ""`, `DEFAULT_CFG_SCALE = 1.0`) so `breeze-server` runs pure `gen clone` against `models/voices/narrator.breeze` without exaggerated delivery or reverb. Do not re-add a default delivery prompt.
- ManimGX caches WAVs and word timings under `videos/<slug>/voice/` keyed by exact spoken text. Keep untouched `self.say()` lines byte-identical during edits. `explainer visual-candidates <slug> <arm_1> <arm_2> ...` symlinks each arm's `voice/` to `../../voice` so parallel visual builds audit and inspect offline.
- `explainer visual-audit --strict` fails on `EMPTY_STAGE_SPEAKING` (> 1.0 s with `<= 1` mobject), `LATE_VISUAL_START` (> 2.5 s), `STATIC_SPEECH_GAP` (> 5.0 s), `TEXT_CLUTTER` (> 9 concurrent `m.Text`), `STAGE_CLUTTER` (> 85 concurrent primitives), `LOW_VISUAL_SYMBOL_DENSITY`, and ManimGX 2D layout lint errors. Keep all mobjects inside `x in [-6.3, 6.3]`, `y in [-2.95, 3.4]`, and set `stroke_width=0` on filled background strips placed behind text so layout lint does not flag stroke crossings.

## Cross-client skills and reviewer adapters

- Use `.agents/skills/explainer-setup/SKILL.md` for setup or troubleshooting. Stop after the step the user requested. Full setup renders a fresh sample under `.cache/`. Contributors can run the checks without a GPU or a voice model.
- Canonical Agent Skill bundle is at `.agents/skills/explainer-video/SKILL.md`, with reference playbooks under `.agents/skills/explainer-video/references/` covering `research-and-intake.md`, `pedagogy.md`, `writing-style.md`, `feynman-reviewer.md`, `storyboard-swarm.md`, `visual-swarm.md`, and `manimgx-api.md`.
- OpenCode, Codex, Antigravity, Pi, and Hermes Agent read `.agents/skills/`. Hermes requires the user to trust the project first. Claude Code follows the relative links in `.claude/skills/`. Edit each skill in `.agents/skills/` for all clients.
- OpenCode `/explainer` at `.opencode/commands/explainer.md` starts Gate 0 with parallel research and brief shaping.
- Native read-only `feynman-reviewer` subagent adapters point to `.agents/skills/explainer-video/references/feynman-reviewer.md` as the single prompt source:
  - OpenCode: `.opencode/agents/feynman-reviewer.md`
  - Codex: `.codex/agents/feynman-reviewer.toml`
  - Antigravity: `.agents/agents/feynman-reviewer.md`
- `skill-valid` in `nix/checks.nix` checks skill metadata, Claude Code links, and the syntax of `check-render`. It also checks the video references, `.opencode/commands/explainer.md`, and the reviewer definitions.
- Never hardcode agent counts or roles. `feynman-reviewer` plans each swarm with `PLAN_RESEARCH_SWARM`, `PLAN_STORYBOARD_SWARM` or `PLAN_VISUAL_SWARM`. The orchestrator checks original sources and writes `research.md`. The reviewer judges drafts and drawings with `REVIEW_STORYBOARDS` and `REVIEW_VISUALS`.
- Apply `.agents/skills/explainer-video/references/writing-style.md` to all briefs, spoken narration, on-screen labels, and repository documentation.
