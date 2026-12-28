"""Behavioral checks for workspace creation, diagnostics, and media output."""

import ast
import os
from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from explainer_studio import cli

runner = CliRunner()


def test_new_preserves_title(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("EXPLAINER_ROOT", str(tmp_path))
    title = 'What is "time"?\nA clock\\timer'

    result = runner.invoke(cli.app, ["new", "time", "--title", title])

    assert result.exit_code == 0
    tree = ast.parse((tmp_path / "videos/time/scene.py").read_text())
    assert any(
        isinstance(node, ast.Constant) and node.value == title
        for node in ast.walk(tree)
    )


@pytest.mark.parametrize("raw", ["nan", "1:inf", "1:02:1e999", "1:-1"])
def test_invalid_timestamp(raw: str) -> None:
    with pytest.raises(ValueError):
        cli.parse_timestamp(raw)


def test_rounding_carries_into_next_minute() -> None:
    assert cli.format_timestamp(59.96) == "01:00.0"


@pytest.mark.parametrize("explicit", [True, False])
def test_doctor_checks_launcher_icd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, explicit: bool
) -> None:
    icd = tmp_path / "custom.json"
    icd.touch()
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("BREEZE_DEFAULT_VULKAN_ICD", "~/custom.json")
    monkeypatch.delenv("VK_ICD_FILENAMES", raising=False)
    if explicit:
        other = tmp_path / "other.json"
        other.touch()
        monkeypatch.setenv("BREEZE_DEFAULT_VULKAN_ICD", "missing.json")
        monkeypatch.setenv("VK_ICD_FILENAMES", f"{other}{os.pathsep}{icd}")

    with patch.object(cli, "check_server_health", side_effect=ValueError):
        result = runner.invoke(cli.app, ["doctor"])

    assert any(
        "[OK  ]" in line and str(icd) in line
        for line in result.output.splitlines()
    )


@pytest.mark.parametrize("data", [None, b"", b"frame"])
def test_frames_requires_fresh_png(tmp_path: Path, data: bytes | None) -> None:
    video = tmp_path / "demo.mp4"
    video.touch()
    png = tmp_path / "frames/demo_0002_00s.png"
    png.parent.mkdir()
    png.write_bytes(b"previous")

    def ffmpeg(cmd: list[str], **kwargs: object) -> None:
        if data is not None:
            Path(cmd[-1]).write_bytes(data)

    with patch.object(cli.subprocess, "run", side_effect=ffmpeg):
        result = runner.invoke(cli.app, ["frames", str(video), "2"])

    assert (result.exit_code == 0) == bool(data)
    assert (" -> " in result.output) == bool(data)
    assert png.read_bytes() == (data or b"previous")


@pytest.mark.parametrize("name", [[], ["Demo"]])
@pytest.mark.parametrize("missing", [True, False])
def test_render_probes_only_selected_output(
    tmp_path: Path, name: list[str], missing: bool
) -> None:
    source = tmp_path / "scene.py"
    source.write_text("raise AssertionError('unexpected second import')")
    link = tmp_path / "render here/scene.py"
    link.parent.mkdir()
    link.symlink_to(source)
    video = link.with_name("Demo.mp4")
    if not missing:
        video.write_bytes(b"video")
    (tmp_path / "other.mp4").touch()
    link.with_name("other.mp4").touch()
    summary = f"{video}  1.00 s, 1280x720 at 30 fps, 0.1 MB (rendered in 0.2 s)"

    with (
        patch.object(cli.subprocess, "run") as run,
        patch.object(cli, "_probe_media") as probe,
    ):
        run.return_value.stdout = f"log\n{summary}\nstoryboard: test.png\n"
        run.return_value.returncode = 0
        probe.return_value = cli.MediaProbe(1, ("video:h264",))
        result = runner.invoke(cli.app, ["render", str(link), *name])

    if missing:
        assert result.exit_code != 0
        probe.assert_not_called()
    else:
        assert result.exit_code == 0, result.output
        probe.assert_called_once_with(video)
        assert f"Verified {video}" in result.output
