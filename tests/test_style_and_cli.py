"""Unit tests for style helpers and CLI workspace scaffolding."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import manimgx as m
import pytest
from typer.testing import CliRunner

from explainer_studio.cli import (
    app,
    collect_beats,
    format_timestamp,
    parse_timestamp,
)
from explainer_studio.style import (
    SAFE_Y,
    ExplainerScene,
    make_axes,
    make_equation_card,
    make_header,
)

runner = CliRunner()


def test_create_voice_uses_configured_model_and_writable_voices(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    models = tmp_path / "checkpoints"
    models.mkdir()
    store_file = tmp_path / "store-model"
    store_file.write_bytes(b"model")
    model = models / "custom.gguf"
    model.symlink_to(store_file)
    voices = tmp_path / "speakers"
    monkeypatch.setenv("EXPLAINER_ROOT", str(tmp_path))
    monkeypatch.setenv("BREEZE_MODEL_DIR", str(models))
    monkeypatch.setenv("BREEZE_MODEL_FILE", model.name)
    monkeypatch.setenv("BREEZE_VOICES_DIR", str(voices))

    with patch("explainer_studio.cli.subprocess.run") as run:
        result = runner.invoke(app, ["create-voice", "narrator"])

    assert result.exit_code == 0, result.output
    argv = run.call_args.args[0]
    assert argv[:2] == ["breeze-cli", str(model)]
    assert argv[argv.index("--voices-dir") + 1] == str(voices)
    assert (voices / "narrator_ref.txt").is_file()
    assert not (tmp_path / "models").exists()


def test_style_helpers_construct_manimgx_mobjects() -> None:
    header = make_header("Gradient Descent")
    card = make_equation_card(r"\theta_{t+1} = \theta_t - \eta \nabla L")
    axes = make_axes((-3, 3, 1), (-1, 5, 1))

    assert header.get_top()[1] == pytest.approx(SAFE_Y)
    assert len(card) == 2
    assert axes is not None
    assert issubclass(ExplainerScene, m.Scene)


@pytest.mark.parametrize("keep_group", [False, True])
def test_clear_stage_preserves_nested_members_during_fade(
    keep_group: bool,
) -> None:
    first, second, sibling = m.Dot(), m.Dot(), m.Dot()
    samples: list[tuple[float, float, float]] = []

    class NestedDemo(ExplainerScene):
        def construct(self) -> None:
            if keep_group:
                self.add(first, second, sibling)
                keep = (m.VGroup(first, m.VGroup(second)),)
            else:
                self.add(m.VGroup(first, m.VGroup(second, sibling)))
                keep = (first, second)

            first.add_updater(
                lambda _: samples.append(
                    (
                        first.fill_opacity,
                        second.fill_opacity,
                        sibling.fill_opacity,
                    )
                )
            )
            self.clear_stage(*keep, run_time=0.5)

    scene = NestedDemo()
    scene.render(None)

    assert scene.mobjects == [first, second]
    assert any(0 < fading < 1 for _, _, fading in samples)
    assert all(a == b == 1 for a, b, _ in samples)


def test_cli_new_creates_workspace_files(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("EXPLAINER_ROOT", str(tmp_path))

    result = runner.invoke(
        app, ["new", "Fourier Series!", "--title", "Fourier Series"]
    )

    assert result.exit_code == 0, result.output

    workspace = tmp_path / "videos" / "fourier-series"
    research = (workspace / "research.md").read_text()
    assert (workspace / "research").is_dir()
    assert "## Coverage and gaps" in research
    assert "research-plan.md" in research
    assert "## Teaching sources" in research
    assert "author, URL and timestamp, page or section" in research

    brief = (workspace / "brief.md").read_text()
    assert "Never invent an analogy" in brief
    assert "show the mechanism directly" in brief

    assert (workspace / "scene.py").exists()
    assert (workspace / "candidates").is_dir()

    scene_text = (workspace / "scene.py").read_text()
    assert "ExplainerScene" in scene_text
    assert 'self.next_section("01_hook")' in scene_text

    (workspace / "candidates" / "01_first_principles.md").write_text(
        '# Candidate\nself.say("Watch [this] move.", m.Create(x))\n',
        encoding="utf-8",
    )

    cand_res = runner.invoke(app, ["candidates", "fourier-series"])

    assert cand_res.exit_code == 0, cand_res.output
    assert "research.md: present" in cand_res.output
    assert "storyboard-plan.md: missing" in cand_res.output
    assert "01_first_principles.md" in cand_res.output
    assert "3 spoken words" in cand_res.output
    assert "1 say() lines" in cand_res.output

    vis_empty = runner.invoke(app, ["visual-candidates", "fourier-series"])

    assert vis_empty.exit_code == 0, vis_empty.output
    assert "No visual arms yet" in vis_empty.output

    vis_custom = runner.invoke(
        app,
        [
            "visual-candidates",
            "fourier-series",
            "01_winding_curve",
            "02_pure_phasors",
        ],
    )

    assert vis_custom.exit_code == 0, vis_custom.output
    assert "01_winding_curve" in vis_custom.output
    assert "styleframes=empty" in vis_custom.output
    assert "02_pure_phasors" in vis_custom.output

    for arm in ("01_winding_curve", "02_pure_phasors"):
        link = workspace / "visual_candidates" / arm / "voice"
        assert link.is_symlink()
        assert link.resolve() == workspace / "voice"

    (
        workspace / "visual_candidates" / "01_winding_curve" / "styleframes.py"
    ).write_text("# preview\n", encoding="utf-8")

    vis_list = runner.invoke(app, ["visual-candidates", "fourier-series"])

    assert vis_list.exit_code == 0, vis_list.output
    assert "styleframes=ready" in vis_list.output
    assert "01_winding_curve" in vis_list.output
    assert "02_pure_phasors" in vis_list.output


def test_parse_and_format_timestamp() -> None:
    assert parse_timestamp("12.5") == 12.5
    assert parse_timestamp("1:05.5") == 65.5
    assert parse_timestamp("0:02:10") == 130.0
    assert format_timestamp(65.5) == "01:05.5"

    with pytest.raises(ValueError):
        parse_timestamp("-3")


def test_collect_beats_reads_named_sections(tmp_path: Path) -> None:
    scene_py = tmp_path / "beats_demo.py"
    scene_py.write_text(
        "import manimgx as m\n"
        "\n\n"
        "class TwoBeats(m.Scene):\n"
        "    def construct(self) -> None:\n"
        '        self.next_section("01_hook")\n'
        "        self.play(m.Create(m.Circle()), run_time=1.0)\n"
        "\n"
        '        self.next_section("02_payoff")\n'
        "        self.wait(1.5)\n",
        encoding="utf-8",
    )

    name, windows = collect_beats(scene_py)

    assert name == "TwoBeats"
    assert [w.name for w in windows] == ["01_hook", "02_payoff"]
    assert windows[0].start_s == 0.0
    assert windows[0].end_s == 1.0
    assert windows[1].start_s == 1.0
    assert windows[1].end_s == 2.5


def test_movie_beats_use_the_rendered_timeline(tmp_path: Path) -> None:
    movie = tmp_path / "Example.mp4"
    movie.write_bytes(b"movie")
    path = movie.with_suffix(".timeline.json")
    path.write_text(
        json.dumps(
            {
                "size": movie.stat().st_size,
                "mtime_ns": movie.stat().st_mtime_ns,
                "scene": "Example",
                "sections": [
                    {"name": "start", "start_s": 0},
                    {"name": "finish", "start_s": 2.25},
                ],
                "duration_s": 3.5,
            }
        )
    )

    name, windows = collect_beats(movie)

    assert name == "Example"
    assert [w.end_s for w in windows] == [2.25, 3.5]
    assert runner.invoke(app, ["beats", str(movie), "Other"]).exit_code == 2

    movie.write_bytes(b"replacement")
    assert runner.invoke(app, ["beats", str(movie)]).exit_code == 2
    path.unlink()
    assert runner.invoke(app, ["beats", str(movie)]).exit_code == 2


def test_explainer_scene_transition_to_beat_adds_pacing_and_sections() -> None:
    class PacedDemo(ExplainerScene):
        def construct(self) -> None:
            header = make_header("Demo")
            self.play(m.FadeIn(header), run_time=0.5)

            self.next_section("01_first")
            dot = m.Dot()
            self.play(m.FadeIn(dot), run_time=0.5)

            self.transition_to_beat("02_second", header)
            self.wait(0.5)

    scene = PacedDemo()

    film = scene.render(None)

    assert [s.name for s in film.sections] == [
        "unnamed",
        "01_first",
        "02_second",
    ]
    assert abs(float(scene.clock) - 3.4) < 0.05
