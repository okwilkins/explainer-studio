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
        ruff check src tests
        ruff format --check src tests
        ty check --python ${packages.python}/bin/python3 src tests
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
        export PYTHONPATH="$PWD/src"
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
        python3 - << 'PY'
        import re
        from pathlib import Path

        skill_dir = Path(".opencode/skills/explainer-video")
        skill_md = skill_dir / "SKILL.md"
        assert skill_md.exists(), "missing SKILL.md"
        text = skill_md.read_text(encoding="utf-8")
        front = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
        assert front, "missing YAML frontmatter"
        header = front.group(1)
        assert re.search(r"^name:\s*explainer-video\s*$", header, re.MULTILINE)
        assert re.search(r"^description:\s*\S+", header, re.MULTILINE)
        for ref in re.findall(r"references/[a-zA-Z0-9._-]+", text):
            assert (skill_dir / ref).exists(), f"missing referenced file: {ref}"

        reviewer_md = Path(".opencode/agents/feynman-reviewer.md")
        assert reviewer_md.exists(), "missing feynman-reviewer.md"
        rev_text = reviewer_md.read_text(encoding="utf-8")
        rev_front = re.match(r"^---\n(.*?)\n---\n", rev_text, re.DOTALL)
        assert rev_front, "missing reviewer YAML frontmatter"
        rev_header = rev_front.group(1)
        assert re.search(r"^mode:\s*subagent\s*$", rev_header, re.MULTILINE)
        assert re.search(r"^description:\s*\S+", rev_header, re.MULTILINE)
        for ref in re.findall(r"\.opencode/skills/explainer-video/references/[a-zA-Z0-9._-]+", rev_text):
            assert Path(ref).exists(), f"missing reviewer reference: {ref}"
        PY
        touch "$out"
      '';

  manimgx-inspect-smoke =
    pkgs.runCommand "check-manimgx-inspect-smoke"
      {
        nativeBuildInputs = [ packages.python ];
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
                header = make_header("Smoke Test")
                card = make_equation_card(r"a^2 + b^2 = c^2")
                self.play(m.FadeIn(header), m.Write(card), run_time=0.5)
        PY
        cd "$TMPDIR/smoke"
        manimgx inspect scene.py
        test -f Smoke.storyboard.png
        touch "$out"
      '';
}
