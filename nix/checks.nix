{
  self,
  pkgs,
  packages,
}:
{
  nix-fmt =
    pkgs.runCommand "check-nix-format"
      {
        nativeBuildInputs = [ pkgs.nixfmt ];
      }
      ''
        cd ${self}
        nixfmt --check flake.nix nix/manimgx.nix nix/packages.nix nix/dev-shell.nix nix/checks.nix
        touch "$out"
      '';

  python-lint =
    pkgs.runCommand "check-python-lint"
      {
        nativeBuildInputs = [
          packages.python
          pkgs.ruff
          pkgs.ty
        ];
      }
      ''
        cd ${self}
        export RUFF_NO_CACHE=true

        ruff check src scripts tests
        ruff format --check src scripts tests
        ty check --python ${packages.python}/bin/python3 src scripts tests
        touch "$out"
      '';

  python-tests =
    pkgs.runCommand "check-python-tests"
      {
        nativeBuildInputs = [ packages.python ];
      }
      ''
        cd ${self}
        export HOME="$TMPDIR"
        export PYTHONPATH="$PWD/src:$PWD/scripts"

        pytest -q -p no:cacheprovider
        touch "$out"
      '';

  skill-valid =
    pkgs.runCommand "check-skill-valid"
      {
        nativeBuildInputs = [ packages.python ];
      }
      ''
        cd ${self}
        bash -n .agents/skills/explainer-setup/scripts/check-render
        python3 - << 'PY'
        import re
        import tomllib
        from pathlib import Path

        def check_skill(name):
            directory = Path(".agents/skills") / name
            claude = Path(".claude/skills") / name
            assert claude.resolve() == directory.resolve(), f"incorrect Claude Code link: {name}"

            text = (directory / "SKILL.md").read_text(encoding="utf-8")
            front = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
            assert front, f"missing SKILL.md frontmatter: {name}"
            header = front.group(1)
            assert re.search(rf"^name:\s*{name}\s*$", header, re.MULTILINE)
            assert re.search(r"^description:\s*\S+", header, re.MULTILINE)

            for ref in re.findall(r"references/[a-zA-Z0-9._-]+", text):
                assert (directory / ref).is_file(), f"missing referenced file: {ref}"
            return directory, text

        setup_dir, setup = check_skill("explainer-setup")
        assert str(setup_dir / "scripts/check-render") in setup

        skill_dir, text = check_skill("explainer-video")
        canonical_reviewer = skill_dir / "references/feynman-reviewer.md"
        assert canonical_reviewer.exists(), "missing canonical feynman-reviewer.md"

        canon_text = canonical_reviewer.read_text(encoding="utf-8")
        research = skill_dir / "references/research-and-intake.md"
        assert "references/research-and-intake.md" in text
        assert "## PLAN_RESEARCH_SWARM" in canon_text
        assert "`PLAN_RESEARCH_SWARM`" in research.read_text(encoding="utf-8")
        for ref in re.findall(r"\.agents/skills/explainer-video/references/[a-zA-Z0-9._-]+", canon_text):
            assert Path(ref).exists(), f"missing reviewer reference: {ref}"

        explainer_cmd = Path(".opencode/commands/explainer.md")
        assert explainer_cmd.exists(), "missing OpenCode /explainer command"

        cmd_text = explainer_cmd.read_text(encoding="utf-8")
        cmd_front = re.match(r"^---\n(.*?)\n---\n", cmd_text, re.DOTALL)
        assert cmd_front, "missing OpenCode /explainer frontmatter"
        assert re.search(r"^description:\s*\S+", cmd_front.group(1), re.MULTILINE)

        assert ".agents/skills/explainer-video/SKILL.md" in cmd_text
        assert "$ARGUMENTS" in cmd_text

        opencode_agent = Path(".opencode/agents/feynman-reviewer.md")
        assert opencode_agent.exists(), "missing OpenCode feynman-reviewer.md"

        oc_text = opencode_agent.read_text(encoding="utf-8")
        oc_front = re.match(r"^---\n(.*?)\n---\n", oc_text, re.DOTALL)
        assert oc_front, "missing OpenCode agent frontmatter"
        assert re.search(r"^mode:\s*subagent\s*$", oc_front.group(1), re.MULTILINE)
        assert ".agents/skills/explainer-video/references/feynman-reviewer.md" in oc_text

        # Antigravity native subagent adapter
        agy_agent = Path(".agents/agents/feynman-reviewer.md")
        assert agy_agent.exists(), "missing Antigravity feynman-reviewer.md"

        agy_text = agy_agent.read_text(encoding="utf-8")
        agy_front = re.match(r"^---\n(.*?)\n---\n", agy_text, re.DOTALL)
        assert agy_front, "missing Antigravity agent frontmatter"
        assert re.search(r"^name:\s*feynman-reviewer\s*$", agy_front.group(1), re.MULTILINE)
        assert re.search(r"^subagent:\s*true\s*$", agy_front.group(1), re.MULTILINE)
        assert ".agents/skills/explainer-video/references/feynman-reviewer.md" in agy_text

        codex_agent = Path(".codex/agents/feynman-reviewer.toml")
        assert codex_agent.exists(), "missing Codex feynman-reviewer.toml"

        codex_data = tomllib.loads(codex_agent.read_text(encoding="utf-8"))
        assert codex_data.get("name") == "feynman-reviewer"
        assert codex_data.get("sandbox_mode") == "read-only"
        assert ".agents/skills/explainer-video/references/feynman-reviewer.md" in codex_data.get(
            "developer_instructions", ""
        )
        PY
        touch "$out"
      '';

  manimgx-inspect-smoke =
    pkgs.runCommand "check-manimgx-inspect-smoke"
      {
        nativeBuildInputs = [
          packages.python
          pkgs.ffmpeg
        ];
      }
      ''
        export HOME="$TMPDIR"
        export PYTHONPATH="${self}/src"
        mkdir -p "$TMPDIR/smoke"

        cat > "$TMPDIR/smoke/scene.py" << 'PY'
        import manimgx as m

        from explainer_studio.style import ExplainerScene, make_equation_card, make_header


        class Smoke(ExplainerScene):
            def construct(self) -> None:
                self.add_sound("silence.wav")
                header = make_header("Smoke Test")
                card = make_equation_card(r"a^2 + b^2 = c^2")

                self.play(m.FadeIn(header), m.Write(card), run_time=0.5)
        PY

        cd "$TMPDIR/smoke"
        ffmpeg -v error -f lavfi -i anullsrc=r=24000:cl=mono -t 0.25 silence.wav
        manimgx inspect scene.py
        test -f Smoke.storyboard.png

        manimgx render scene.py -r 320x180 --fps 4
        test -s Smoke.timeline.json
        explainer beats Smoke.mp4 Smoke
        ffmpeg -v error -xerror -i Smoke.mp4 -map 0:v:0 -map 0:a:0 -f null -
        touch "$out"
      '';
}
