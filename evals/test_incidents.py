"""Verify the original Engram failure signatures independently of scoring."""

import shutil
import subprocess
import sys
from pathlib import Path

import manimgx as m
import pytest

from explainer_studio import cli
from explainer_studio.audit import audit_scene


@pytest.mark.parametrize("repair", [False, True], ids=["collision", "beside"])
def test_arrow_crossing(tmp_path: Path, repair: bool) -> None:
    """Reproduce the gate formula collision in the preview and final audit."""
    assert Path(cli.__file__).resolve().is_relative_to(Path.cwd() / "src")
    scene = tmp_path / "gate.py"
    position = (
        "label.next_to(arrow, m.RIGHT, buff=0.25)"
        if repair
        else "label.move_to(arrow.get_end()+0.15*m.RIGHT)"
    )
    scene.write_text(
        "import manimgx as m\n"
        "class Gate(m.Scene):\n"
        "    def construct(self):\n"
        "        arrow = m.Arrow(2*m.LEFT, m.RIGHT, buff=0)\n"
        '        label = m.MathTex(r"g(h,k)\\cdot v")\n'
        f"        {position}\n"
        "        self.add(arrow, label)\n"
        "        self.wait(1)\n"
    )
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from explainer_studio.cli import app; app()",
            "visual-audit",
            str(scene),
            "--strict",
        ],
        text=True,
        capture_output=True,
        timeout=60,
    )

    if repair:
        assert result.returncode == 0, result.stdout + result.stderr
        return

    assert result.returncode == 1, result.stderr
    assert "ArrowTriangleFilledTip" in result.stdout + result.stderr
    assert "through the text" in result.stdout + result.stderr


def test_crowded_comparison(tmp_path: Path) -> None:
    """The comparison prototype showed ten or eleven labels at once."""
    scene = tmp_path / "comparison.py"
    scene.write_text(
        "import manimgx as m\n"
        "class Comparison(m.Scene):\n"
        "    def construct(self):\n"
        "        self.add(*(m.Text(str(i)) for i in range(10)))\n"
        "        self.wait(1)\n"
    )

    report = audit_scene(scene)

    assert "TEXT_CLUTTER" in {issue.kind for issue in report.issues}


def test_typst_command() -> None:
    """Concatenation consumed the first letter of the gate function."""
    with pytest.raises(Exception, match=r"unknown command: \\quadg"):
        m.MathTex(r"\quad" + "g(h,k)")
    assert m.MathTex(r"\quad " + "g(h,k)").width > 0


def test_manim_calls() -> None:
    """Keep the distinction between the pinned API and the failed guesses."""
    film = m.Scene().render()
    search = "get_parts_by_text"
    field = "captions"
    with pytest.raises(AttributeError, match="get_parts_by_text"):
        getattr(m.Text, search)
    with pytest.raises(TypeError, match="not subscriptable"):
        getattr(film, field)[:2]
    assert film.captions()[:2] == []


@pytest.mark.parametrize("repair", [False, True], ids=["wait-twice", "guard"])
def test_browser_exit(tmp_path: Path, repair: bool) -> None:
    """Replay the double wait after a signal without launching Chromium."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is optional and outside the flake")

    result = subprocess.run(
        [
            node,
            "--input-type=module",
            "-e",
            """
import { spawn } from 'node:child_process'
import { once } from 'node:events'
const browser = spawn(process.execPath, ['-e', 'setTimeout(()=>{}, 2000)'])
const done = once(browser, 'exit')
browser.kill('SIGTERM')
await done
const guard = process.argv[1] === 'guard'
if (browser.exitCode == null && (!guard || browser.signalCode == null)) {
  browser.kill('SIGTERM')
  await once(browser, 'exit')
}
""",
            "guard" if repair else "",
        ],
        cwd=tmp_path,
        timeout=10,
        text=True,
        capture_output=True,
    )

    assert result.returncode == (0 if repair else 13), result.stderr
