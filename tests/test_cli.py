"""Behavioral checks for workspace creation, diagnostics, and media output."""

import ast
import json
import os
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from explainer_studio import cli

runner = CliRunner()


def test_reopening_project_preserves_direction_outside_narration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("EXPLAINER_ROOT", str(tmp_path))
    assert runner.invoke(cli.app, ["new", "fractions"]).exit_code == 0
    path = tmp_path / "videos" / "fractions" / "brief.md"
    template = path.read_text()
    assert "## Direction" in template

    brief = template.replace(
        "## Direction", "## Direction\n\nKeep the two strips aligned."
    )
    brief += '```python\nself.say("Which strip is [longer]?")\n```\n'
    path.write_text(brief)

    reopened = runner.invoke(cli.app, ["new", "fractions"])
    narration = runner.invoke(cli.app, ["narration", str(path)])

    assert reopened.exit_code == narration.exit_code == 0
    assert path.read_text() == brief
    assert narration.output == "Which strip is longer?\n"


def test_narration_hides_notes_cues_and_later_explanations(
    tmp_path: Path,
) -> None:
    script = tmp_path / "brief.md"
    script.write_text(
        """# The answer
Ignore the note `self.say("Spoiler")`.
```python
self.next_section("answer")
self.say(
    "Use the [same layers] "
    "again.", fail_if_called()
)
self.wait(0.5)
```
```text
self.say("Production note")
```
- `self.say("What [changes]?")` Visual: draw the answer.
```py
self.say("Earlier words supplied the memory.")
```
"""
    )

    args = ["narration", str(script)]
    opening = runner.invoke(cli.app, [*args, "--through", "2"])
    complete = runner.invoke(cli.app, args)

    assert opening.exit_code == complete.exit_code == 0
    assert opening.output == "Use the same layers again.\nWhat changes?\n"
    assert (
        complete.output
        == opening.output + "Earlier words supplied the memory.\n"
    )
    assert runner.invoke(cli.app, [*args, "--through", "0"]).exit_code == 2


def test_named_stop_tracks_revisions_without_revealing_answer(
    tmp_path: Path,
) -> None:
    script = tmp_path / "brief.md"
    draft = (
        '```python\nself.say("What comes [next]?")\n```\n'
        "<!-- stop: predict -->\n"
        '```python\nself.say("The answer.")\n```\n'
    )
    args = ["narration", str(script), "--stop", "predict"]
    script.write_text(draft)

    first = runner.invoke(cli.app, args)
    script.write_text('self.say("Start here.")\n' + draft)
    revised = runner.invoke(cli.app, args)

    assert first.exit_code == revised.exit_code == 0
    assert first.output == "What comes next?\n"
    assert revised.output == "Start here.\nWhat comes next?\n"
    assert runner.invoke(cli.app, [*args, "--through", "1"]).exit_code == 2


def test_sections_match_each_blind_read(tmp_path: Path) -> None:
    path = tmp_path / "brief.md"
    path.write_text(
        'self.say("First  [clue].")\n'
        "<!-- stop: first -->\n"
        "<!-- Old:\n<!-- stop: rejected -->\n"
        'self.say("Second clue.")\n'
        "<!-- stop: second -->\n"
        'self.say("Reveal.")\n'
    )
    args = ["narration", str(path)]

    result = runner.invoke(cli.app, [*args, "--sections"])

    assert result.exit_code == 0, result.output
    sections = json.loads(result.output)
    assert [s["stop"] for s in sections] == ["first", "second", None]
    previous = ""
    for section in sections:
        previous += "\n".join(section["lines"]) + "\n"
        end = ["--stop", section["stop"]] if section["stop"] else []
        assert runner.invoke(cli.app, [*args, *end]).output == previous

    for extra in (["--through", "1"], ["--stop", "first"]):
        run = runner.invoke(cli.app, [*args, "--sections", *extra])
        assert run.exit_code == 2
        assert "Reveal." not in run.output


@pytest.mark.parametrize(
    "markers",
    [
        "",
        "<!-- stop: a -->\n<!-- stop: a -->",
        "<!-- stop: a -->\n<!-- stop: b -->",
    ],
)
def test_invalid_sections_print_no_speech(tmp_path: Path, markers: str) -> None:
    path = tmp_path / "brief.md"
    path.write_text(f'self.say("Intro.")\n{markers}\nself.say("Reveal.")')

    result = runner.invoke(cli.app, ["narration", str(path), "--sections"])

    assert result.exit_code == 2
    assert "Reveal." not in result.output


def test_blind_read_excludes_rejected_edits(tmp_path: Path) -> None:
    script = tmp_path / "brief.md"
    script.write_text(
        """```python
self.say("Roll two dice.")
```
`self.say("Seven.")` would give the answer away.
- `self.say("Seven.")` was another rejected opening.
<!-- Old draft
```python
self.say("Seven.")
```
-->
```python
self.say("Which total is most likely?")
```
<!-- stop: predict -->
```python
self.say("Seven.")
```
"""
    )

    result = runner.invoke(
        cli.app, ["narration", str(script), "--stop", "predict"]
    )

    assert result.exit_code == 0, result.output
    assert result.output == "Roll two dice.\nWhich total is most likely?\n"


@pytest.mark.parametrize(
    "markers",
    [
        "```text\n<!-- stop: test -->\n```",
        "<!-- stop: test -->\n<!-- stop: test -->",
        "<!-- stop: testing -->",
    ],
)
def test_invalid_stop_withholds_script(tmp_path: Path, markers: str) -> None:
    script = tmp_path / "brief.md"
    script.write_text(f'self.say("Start.")\n{markers}\nself.say("Secret.")')

    result = runner.invoke(
        cli.app, ["narration", str(script), "--stop", "test"]
    )

    assert result.exit_code == 2
    assert "stop" in result.output
    assert "Secret" not in result.output


@pytest.mark.parametrize(
    ("source", "error"),
    [
        ("# No script", "no self.say()"),
        ("```python\nself.say(name)\n```", "brief.md:2"),
        ("```python\nself.say(\n```", "brief.md:2"),
    ],
)
def test_narration_reports_invalid_scripts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: str, error: str
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("brief.md").write_text(source)

    result = runner.invoke(cli.app, ["narration", "brief.md"])

    assert result.exit_code == 2
    assert error in result.output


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

    with patch(
        "explainer_studio.voice.check_server_health", side_effect=ValueError
    ):
        result = runner.invoke(cli.app, ["doctor"])

    assert any(
        "[OK  ]" in line and str(icd) in line
        for line in result.output.splitlines()
    )


@pytest.mark.parametrize("timescale", ["30", "15360"])
def test_frames_keep_separate_samples_across_a_reveal(
    tmp_path: Path, timescale: str
) -> None:
    video = tmp_path / "question.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=black:size=64x64:rate=30:duration=2",
            "-vf",
            "drawbox=color=white:t=fill:enable='gte(n,31)'",
            "-video_track_timescale",
            timescale,
            str(video),
        ],
        check=True,
    )

    # The first white frame starts at 31 / 30 seconds, after 1.033.
    result = runner.invoke(cli.app, ["frames", str(video), "1.032,1.033,1.034"])

    assert result.exit_code == 0, result.output
    paths = [Path(row.split(" -> ")[1]) for row in result.output.splitlines()]
    assert len(set(paths)) == 3
    before, last_black, first_white = (path.read_bytes() for path in paths)
    assert before == last_black != first_white


def test_frames_batch_in_request_order_across_a_hold(tmp_path: Path) -> None:
    video = tmp_path / "hold.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=64x64:rate=30:duration=4",
            "-vf",
            "select='eq(n,0)+gte(n,90)'",
            "-fps_mode",
            "vfr",
            str(video),
        ],
        check=True,
    )

    with patch.object(cli.subprocess, "run", wraps=subprocess.run) as run:
        result = runner.invoke(
            cli.app, ["frames", str(video), "3,2.999,0,3,2.8"]
        )

    assert result.exit_code == 0, result.output
    commands = [call.args[0][0] for call in run.call_args_list]
    assert commands.count("ffmpeg") == 1
    paths = [Path(row.split(" -> ")[1]) for row in result.output.splitlines()]
    assert paths[0] == paths[3]
    assert (
        paths[1].read_bytes() == paths[2].read_bytes() == paths[4].read_bytes()
    )
    assert paths[0].read_bytes() != paths[1].read_bytes()


def test_large_review_keeps_timestamps_across_batches(tmp_path: Path) -> None:
    video = tmp_path / "long.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=32x32:rate=25:duration=11",
            str(video),
        ],
        check=True,
    )
    times = [i * 40 for i in range(257)]

    samples = cli._sample_mp4(video, times, tmp_path)

    assert samples is not None
    assert sorted(samples) == times
    assert len(set(samples.values())) == 257
    assert all(path.is_file() for path in samples.values())


def test_frames_extracts_held_frame_and_rejects_eof(tmp_path: Path) -> None:
    video = tmp_path / "demo.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=64x64:rate=1:duration=2",
            str(video),
        ],
        check=True,
    )
    frames = tmp_path / "frames"

    result = runner.invoke(cli.app, ["frames", str(video), "0.9,1,1.5"])

    assert result.exit_code == 0, result.output
    first, second, held = sorted(frames.glob("*.png"))
    assert first.read_bytes() != second.read_bytes() == held.read_bytes()

    args = ["frames", str(video), "0.9,1,1.5", "--captions"]
    assert runner.invoke(cli.app, args).exit_code == 2
    video.with_suffix(".srt").write_text(
        "1\n00:00:00,000 --> 00:00:01,000\nFirst\npass.\n\n"
        "2\n00:00:01,000 --> 00:00:01,500\nSecond pass.\n"
    )

    result = runner.invoke(cli.app, args)

    assert result.exit_code == 0, result.output
    assert result.output.splitlines()[1::2] == [
        "  First pass.",
        "  Second pass.",
        "  [no caption]",
    ]

    stale = frames / "demo_0003_00s.png"
    stale.write_bytes(b"previous")
    result = runner.invoke(cli.app, ["frames", str(video), "3"])

    assert result.exit_code != 0
    assert " -> " not in result.output
    assert stale.read_bytes() == b"previous"


@pytest.mark.parametrize("name", [[], ["Demo"], ["Other"]])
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

    assert run.call_args.args[0] == ["manimgx", "render", str(link), *name]
    if missing or name == ["Other"]:
        assert result.exit_code != 0
        probe.assert_not_called()
    else:
        assert result.exit_code == 0, result.output
        probe.assert_called_once_with(video)
        assert f"Verified {video}" in result.output
