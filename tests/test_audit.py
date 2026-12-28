"""Unit tests for structural visual auditing and clutter detection."""

from __future__ import annotations

from pathlib import Path

from explainer_studio.audit import audit_scene


def test_audit_flags_empty_stage_narration_and_box_slides(
    tmp_path: Path,
) -> None:
    scene_py = tmp_path / "bad_scene.py"
    scene_py.write_text(
        "import io\n"
        "\n"
        "import numpy as np\n"
        "import soundfile as sf\n"
        "import manimgx as m\n"
        "from manimgx.audio import Speech, Word\n"
        "\n\n"
        "def fake_voice(text: str) -> Speech:\n"
        "    buf = io.BytesIO()\n"
        "    pcm = np.zeros(24000 * 5, dtype=np.int16)\n"
        "    sf.write(buf, pcm, 24000, format='WAV')\n"
        "\n"
        "    toks = text.split()\n"
        "    step = 5.0 / len(toks)\n"
        "    words = [\n"
        "        Word(t, i * step, (i + 1) * step)\n"
        "        for i, t in enumerate(toks)\n"
        "    ]\n"
        "    return Speech(buf.getvalue(), text=text, words=words)\n"
        "\n\n"
        "class BadScene(m.Scene):\n"
        "    voice = staticmethod(fake_voice)\n"
        "\n"
        "    def construct(self) -> None:\n"
        '        self.next_section("01_empty")\n'
        "\n"
        "        header = m.Text('Title').to_edge(m.UP)\n"
        "        self.play(m.FadeIn(header), run_time=0.5)\n"
        "\n"
        "        boxes = m.VGroup(\n"
        "            *[m.RoundedRectangle(width=2, height=1)\n"
        "              for _ in range(4)]\n"
        "        )\n"
        "\n"
        "        self.say(\n"
        "            'Wait a long time to show [the boxes] on screen.',\n"
        "            m.FadeIn(boxes),\n"
        "        )\n",
        encoding="utf-8",
    )

    report = audit_scene(scene_py)

    kinds = {issue.kind for issue in report.issues}
    assert "EMPTY_STAGE_SPEAKING" in kinds
    assert "LOW_VISUAL_SYMBOL_DENSITY" in kinds
    assert any(abs(t - 1.1) < 0.1 for t in report.sample_times)


def test_audit_passes_clean_visual_scene_with_immediate_anchor(
    tmp_path: Path,
) -> None:
    scene_py = tmp_path / "good_scene.py"
    scene_py.write_text(
        "import io\n"
        "\n"
        "import numpy as np\n"
        "import soundfile as sf\n"
        "import manimgx as m\n"
        "from manimgx.audio import Speech, Word\n"
        "\n\n"
        "def fake_voice(text: str) -> Speech:\n"
        "    buf = io.BytesIO()\n"
        "    pcm = np.zeros(24000 * 3, dtype=np.int16)\n"
        "    sf.write(buf, pcm, 24000, format='WAV')\n"
        "\n"
        "    toks = text.split()\n"
        "    step = 3.0 / len(toks)\n"
        "    words = [\n"
        "        Word(t, i * step, (i + 1) * step)\n"
        "        for i, t in enumerate(toks)\n"
        "    ]\n"
        "    return Speech(buf.getvalue(), text=text, words=words)\n"
        "\n\n"
        "class GoodScene(m.Scene):\n"
        "    voice = staticmethod(fake_voice)\n"
        "\n"
        "    def construct(self) -> None:\n"
        '        self.next_section("01_hook")\n'
        "\n"
        "        circle = m.Circle(radius=1.5)\n"
        "        eq = m.MathTex(r'A = \\pi r^2')\n"
        "\n"
        "        self.play(m.Create(circle), run_time=0.5)\n"
        "        self.say(\n"
        "            '[Watch] how [area] grows cleanly.',\n"
        "            m.Indicate(circle),\n"
        "            m.Write(eq),\n"
        "        )\n",
        encoding="utf-8",
    )

    report = audit_scene(scene_py)

    assert report.issues == ()
    assert report.symbol_count >= 2


def test_audit_flags_text_and_stage_clutter(tmp_path: Path) -> None:
    scene_py = tmp_path / "cluttered_scene.py"
    scene_py.write_text(
        "import manimgx as m\n"
        "\n\n"
        "class ClutteredScene(m.Scene):\n"
        "    def construct(self) -> None:\n"
        '        self.next_section("01_busy")\n'
        "\n"
        "        labels = m.VGroup(*[m.Text(f'Item {i}') for i in range(11)])\n"
        "        dots = m.VGroup(\n"
        "            *[m.Dot([i * 0.05, 0, 0]) for i in range(85)]\n"
        "        )\n"
        "\n"
        "        self.play(m.FadeIn(labels), m.FadeIn(dots), run_time=0.5)\n",
        encoding="utf-8",
    )

    report = audit_scene(scene_py)

    kinds = {issue.kind for issue in report.issues}
    assert "TEXT_CLUTTER" in kinds
    assert "STAGE_CLUTTER" in kinds
