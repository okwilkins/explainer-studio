"""Unit tests for style helpers and CLI workspace scaffolding."""

from __future__ import annotations

from pathlib import Path

import manimgx as m
from typer.testing import CliRunner

from explainer_studio.cli import app
from explainer_studio.style import ExplainerScene, make_axes, make_equation_card, make_header

runner = CliRunner()


def test_style_helpers_construct_manimgx_mobjects() -> None:
    header = make_header("Gradient Descent")
    card = make_equation_card(r"\theta_{t+1} = \theta_t - \eta \nabla L")
    axes = make_axes((-3, 3, 1), (-1, 5, 1))
    assert header is not None
    assert len(card) == 2
    assert axes is not None
    assert issubclass(ExplainerScene, m.Scene)


def test_cli_new_creates_workspace_files(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("EXPLAINER_ROOT", str(tmp_path))
    result = runner.invoke(app, ["new", "Fourier Series!", "--title", "Fourier Series"])
    assert result.exit_code == 0, result.output
    workspace = tmp_path / "videos" / "fourier-series"
    assert (workspace / "brief.md").exists()
    assert (workspace / "scene.py").exists()
    assert "ExplainerScene" in (workspace / "scene.py").read_text()
