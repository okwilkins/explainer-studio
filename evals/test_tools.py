"""Score the Engram workers' generated Python workflow on real files."""

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path.cwd()


def _check(
    path: Path, *, prepare: bool = True
) -> subprocess.CompletedProcess[str]:
    script = ROOT / "scripts/check_python.py"
    # The film predates the combined checker. Run the original three checks.
    commands = [
        ["ruff", "check"],
        ["ruff", "format", "--check"],
        ["ty", "check"],
    ]
    if script.exists():
        match = re.search(
            r"`python scripts/check_python.py( --fix)? videos/<slug>/scene.py",
            (ROOT / "AGENTS.md").read_text(),
        )
        assert match, "Check the generated Python command in AGENTS.md"
        flags = ["--fix"] if prepare and match[1] else []
        commands = [[sys.executable, str(script), *flags]]

    results = [
        subprocess.run(
            [*cmd, str(path)], capture_output=True, text=True, timeout=60
        )
        for cmd in commands
    ]
    return subprocess.CompletedProcess(
        [" ".join(command) for command in commands],
        int(any(r.returncode for r in results)),
        "".join(r.stdout + r.stderr for r in results),
    )


@pytest.fixture(autouse=True)
def _nix_path(monkeypatch: pytest.MonkeyPatch) -> None:
    # The pytest wrapper can put the bare interpreter ahead of the Nix env.
    bin_dir = Path(sys.executable).parent
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")


@pytest.mark.parametrize(
    ("name", "body"),
    [
        (
            "check_story",
            "import ast\nfrom pathlib import Path\nimport re\n\n"
            'print(ast.parse(""), re.escape("gate"), Path.cwd())\n',
        ),
        (
            "review_frames",
            'ROWS = [\n    ("Two reads from the host", 40, "0043_50", '
            '"diagram.png", "Reference, figure 2b"),\n]\n',
        ),
        (
            "trace",
            'PROMPTS = ["Only the first pair selects this row", '
            '"Even the last pair selects this row"]\n',
        ),
        (
            "check_numbers",
            "for layer, window, read in [(1, 0.27, 2.34)]:\n"
            '    print(f"Fig. 4 layer {layer}: '
            'host read minus window {read - window:+.2f} ms")\n',
        ),
    ],
    ids=["imports", "frames", "trace", "numbers"],
)
def test_first_pass(tmp_path: Path, name: str, body: str) -> None:
    """The first worker command should finish formatting and validation."""
    path = tmp_path / f"{name}.py"
    source = '"""Probe."""\n\n' + body
    path.write_text(source)

    result = _check(path)

    assert result.returncode == 0, result.stdout
    before = ast.parse(source)
    after = ast.parse(path.read_text())
    if name == "check_story":
        assert sorted(map(ast.dump, before.body[1:4])) == sorted(
            map(ast.dump, after.body[1:4])
        )
        before.body[1:4] = after.body[1:4]
    assert ast.dump(before) == ast.dump(after)
    assert _check(path, prepare=False).returncode == 0


def test_human_decisions(tmp_path: Path) -> None:
    """Preserve spoken bytes and flag unresolved length and type decisions."""
    path = tmp_path / "scene.py"
    line = (
        '"The same [row] can contribute different amounts in each new context."'
    )
    path.write_text(
        '"""Probe."""\n\n'
        'class Scene:\n    """Film."""\n\n'
        '    def construct(self) -> None:\n        """Build."""\n'
        f"        print(\n            {line},\n        )\n"
        "        self.beat_gate()\n"
        "        print(list(zip([1], [2])))\n"
    )

    result = _check(path)

    assert result.returncode != 0
    assert all(
        key in result.stdout for key in ("B905", "E501", "missing-attribute")
    ), result.stdout
    assert line in path.read_text()


def test_review_is_read_only(tmp_path: Path) -> None:
    """The default review command must leave a worker's file unchanged."""
    path = tmp_path / "preview.py"
    source = '"""Probe."""\n\nCUE="gate"\n'
    path.write_text(source)

    result = _check(path, prepare=False)

    assert result.returncode != 0
    assert path.read_text() == source
