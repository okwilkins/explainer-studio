"""CLI for voices, source ingestion, beat inspection, and ManimGX rendering."""

from __future__ import annotations

import ast
import json
import math
import os
import re
import shutil
import subprocess
import textwrap
from bisect import bisect_right
from dataclasses import dataclass
from fractions import Fraction
from itertools import batched
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated

import typer

from explainer_studio.defaults import DEFAULT_VOICE_DESIGN_INSTRUCTION

app = typer.Typer(
    name="explainer",
    help="Build clear narrated explainer videos with ManimGX and Breeze-TTS-2.",
    no_args_is_help=True,
)

DEFAULT_REF_TEXT = (
    "Whenever an idea looks complicated at first glance, one simple mechanism "
    "usually does the real work underneath. Strip away the jargon, watch what "
    "moves, and the whole thing clicks."
)

_SLUG_RE = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class MediaProbe:
    """Probed duration and stream codecs returned by ffprobe."""

    duration_s: float
    stream_codecs: tuple[str, ...]


@dataclass(frozen=True)
class BeatWindow:
    """Named scene section start and end timestamps in seconds."""

    name: str
    start_s: float
    end_s: float

    @property
    def duration_s(self) -> float:
        """Returns the non-negative duration of this beat in seconds."""
        return max(0.0, self.end_s - self.start_s)


def _project_root() -> Path:
    env_root = os.environ.get("EXPLAINER_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve()
    return Path.cwd()


def _breeze_paths() -> tuple[Path, Path]:
    from explainer_studio.voice import model_file

    models = os.environ.get("BREEZE_MODEL_DIR", "").strip()
    model_dir = (
        Path(models).expanduser() if models else _project_root() / "models"
    )

    voices = os.environ.get("BREEZE_VOICES_DIR", "").strip()
    voices_dir = Path(voices).expanduser() if voices else model_dir / "voices"
    return model_dir / model_file(), voices_dir


def _missing_model_message(model: Path) -> str:
    from explainer_studio.voice import DEFAULT_MODEL_FILE, model_file

    if model_file() == DEFAULT_MODEL_FILE:
        return f"Model missing at {model}. Run `download-breeze-model` first."
    return f"Provide the custom model at {model} or unset BREEZE_MODEL_FILE."


def _slugify(value: str) -> str:
    slug = _SLUG_RE.sub("-", value.lower()).strip("-")
    if not slug:
        raise typer.BadParameter(
            "Slug must contain at least one letter or digit."
        )
    return slug


def parse_timestamp(raw: str) -> float:
    """Parses seconds ('42.5') or clock strings ('1:15.2') into seconds."""
    text = raw.strip()
    if not text:
        raise ValueError("Empty timestamp.")

    parts = text.split(":")
    if any(part.strip().startswith("-") for part in parts):
        raise ValueError(f"Timestamp must be non-negative: {raw!r}")

    if len(parts) == 1:
        seconds = float(parts[0])
    elif len(parts) == 2:
        seconds = int(parts[0]) * 60 + float(parts[1])
    elif len(parts) == 3:
        seconds = int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    else:
        raise ValueError(f"Unsupported timestamp format: {raw!r}")

    if not math.isfinite(seconds):
        raise ValueError(f"Timestamp must be finite: {raw!r}")
    return seconds


def format_timestamp(seconds: float) -> str:
    """Formats seconds into a zero-padded MM:SS.s display string."""
    mins, tenths = divmod(round(seconds * 10), 600)
    return f"{mins:02d}:{tenths / 10:04.1f}"


def collect_beats(
    scene_file: Path, scene_name: str | None = None
) -> tuple[str, list[BeatWindow]]:
    """Read a rendered timeline or evaluate a scene for its section times."""
    if scene_file.suffix.lower() != ".mp4":
        return _scene_beats(scene_file, scene_name)

    path = scene_file.with_suffix(".timeline.json")
    try:
        stat = scene_file.stat()
        data = json.loads(path.read_text())
        if (data["size"], data["mtime_ns"]) != (stat.st_size, stat.st_mtime_ns):
            raise ValueError("Movie has changed since render.")
        name = data["scene"]
        if scene_name and scene_name != name:
            raise ValueError(f"Expected {scene_name}, found {name}.")
        starts = [(s["name"], float(s["start_s"])) for s in data["sections"]]
        return name, _beat_windows(starts, float(data["duration_s"]))
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise typer.BadParameter(
            f"Cannot use {path}: {error} Pass the scene file to recompute."
        ) from error


def _scene_beats(
    scene_file: Path, scene_name: str | None
) -> tuple[str, list[BeatWindow]]:
    """Dry-runs a ManimGX scene to collect every named section window."""
    from manimgx.cli import scenes

    module = scenes.load(scene_file)
    scene_cls = scenes.pick(scene_file, module, scene_name)

    scene = scene_cls()
    film = scene.render(None)
    starts = [(s.name, float(s.start)) for s in film.sections]
    return scene_cls.__name__, _beat_windows(starts, float(scene.clock))


def _beat_windows(
    starts: list[tuple[str, float]], total: float
) -> list[BeatWindow]:
    if not starts:
        return [BeatWindow("scene", 0.0, total)]
    ends = [start for _, start in starts[1:]] + [total]
    return [
        BeatWindow(name, start, end)
        for (name, start), end in zip(starts, ends, strict=True)
    ]


def _probe_media(mp4_path: Path) -> MediaProbe:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,codec_name:format=duration",
            "-of",
            "json",
            str(mp4_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    raw = json.loads(result.stdout)
    fmt = raw.get("format", {})
    duration_s = (
        float(fmt.get("duration", 0.0)) if isinstance(fmt, dict) else 0.0
    )

    streams = raw.get("streams", [])
    codecs = tuple(
        f"{s.get('codec_type', '?')}:{s.get('codec_name', '?')}"
        for s in streams
        if isinstance(s, dict)
    )

    return MediaProbe(duration_s=duration_s, stream_codecs=codecs)


@app.command()
def doctor(
    server_url: Annotated[str | None, typer.Option("--server-url")] = None,
) -> None:
    """Verify ManimGX, GPU Vulkan ICD, Breeze-TTS-2, ffmpeg, and pdftotext."""
    import httpx

    from explainer_studio.voice import check_server_health, default_server_url

    resolved_server_url = server_url or default_server_url()
    failures: list[str] = []

    def report(ok: bool, label: str, detail: str) -> None:
        mark = "OK  " if ok else "FAIL"
        typer.echo(f"[{mark}] {label}: {detail}")
        if not ok:
            failures.append(label)

    for binary in (
        "manimgx",
        "breeze-server",
        "breeze-cli",
        "ffmpeg",
        "ffprobe",
        "pdftotext",
    ):
        found = shutil.which(binary)
        report(found is not None, binary, found or "not found on PATH")

    configured = os.environ.get("VK_ICD_FILENAMES", "")
    if configured:
        icds = configured.split(os.pathsep)
    else:
        fallback = os.environ.get("BREEZE_DEFAULT_VULKAN_ICD", "").strip()
        icds = [
            os.path.expanduser(fallback)
            or "/run/opengl-driver/share/vulkan/icd.d/nvidia_icd.json"
        ]

    for icd in icds:
        report(Path(icd).is_file(), "vulkan-icd", icd)

    model, voices_dir = _breeze_paths()
    report(
        model.is_file(),
        "breeze-model",
        f"{model} ({model.stat().st_size / (1024**3):.2f} GiB)"
        if model.is_file()
        else _missing_model_message(model),
    )

    saved_voices = sorted(p.stem for p in voices_dir.glob("*.breeze"))
    report(
        bool(saved_voices),
        "saved-voices",
        ", ".join(saved_voices)
        if saved_voices
        else "none; run `explainer create-voice narrator`",
    )

    try:
        health = check_server_health(resolved_server_url)

        voices_resp = httpx.get(
            f"{resolved_server_url.rstrip('/')}/v1/voices", timeout=3.0
        )
        voices_resp.raise_for_status()
        voice_ids = [v["id"] for v in voices_resp.json()]

        report(
            True,
            "breeze-server",
            f"{resolved_server_url} loaded={health.get('loaded')} "
            f"voices={voice_ids}",
        )
    except (httpx.HTTPError, ValueError) as exc:
        typer.echo(
            f"[WARN] breeze-server: offline at {resolved_server_url} ({exc}). "
            "Start with `breeze-voice-server` before generating voice lines."
        )

    if failures:
        raise typer.Exit(code=1)


@app.command()
def new(
    slug: Annotated[str, typer.Argument(help="Folder name under videos/")],
    title: Annotated[
        str, typer.Option("--title", help="Video title for the brief")
    ] = "",
) -> None:
    """Create a new video workspace under videos/<slug>/."""
    clean_slug = _slugify(slug)
    workspace = _project_root() / "videos" / clean_slug
    (workspace / "research").mkdir(parents=True, exist_ok=True)
    (workspace / "candidates").mkdir(parents=True, exist_ok=True)

    heading = title or clean_slug.replace("-", " ").title()

    research_path = workspace / "research.md"
    if not research_path.exists():
        research_path.write_text(
            f"# Research packet for {heading}\n\n"
            "## Coverage and gaps\n\n"
            "Link research-plan.md and each report in research/. "
            "What did each search settle? What remains uncertain?\n\n"
            "## Core verified facts and numbers\n\n"
            "## Primary sources\n\n"
            "## Teaching sources\n\n"
            "Find how experts teach this step online. Cite the author, "
            "URL and timestamp, page or section. For any analogy, include "
            "the passage or figure that makes the comparison and explain "
            "its limits.\n\n"
            "## Common misconceptions\n\n"
            "## Optional side topics\n\n"
            "## User scope decisions\n",
            encoding="utf-8",
        )

    brief_path = workspace / "brief.md"
    if not brief_path.exists():
        brief_path.write_text(
            f"# {heading}\n\n"
            "## Direction\n\n"
            "Who will watch? Why will they care? What should they understand "
            "or do afterwards?\n\n"
            "Record the agreed scope, sequence, tone, and visual style. "
            "Which examples are brief? What should each revision keep, "
            "change, or leave out?\n\n"
            "## Opening question and plain answer\n\n"
            "What can the viewer already do? What should they be able "
            "to explain without the new term?\n\n"
            "## Foundations\n\n"
            "What is the idea? Why choose it over the alternative? "
            "How does it work on one example? Never invent an analogy. "
            "Cite the verified passage beside the beat or show the "
            "mechanism directly.\n\n"
            "## Named beats\n\n"
            "Pair literal self.say() calls in Python fences with drawing "
            "notes outside them. Supply the rule. Leave a consequence for "
            "the viewer. Move each stop between fences before its reveal.\n\n"
            "<!-- stop: foundations -->\n\n"
            "Follow the example through the change. What does the evidence "
            "settle? Answer the opening question aloud.\n",
            encoding="utf-8",
        )

    scene_path = workspace / "scene.py"
    if not scene_path.exists():
        scene_path.write_text(
            "import manimgx as m\n"
            "\n"
            "from explainer_studio.style import (\n"
            "    ACCENT,\n"
            "    PRIMARY,\n"
            "    ExplainerScene,\n"
            "    make_header,\n"
            ")\n"
            "\n\n"
            "class Explainer(ExplainerScene):\n"
            "    def construct(self) -> None:\n"
            f"        self.header = make_header({title or clean_slug!r})\n"
            "        self.play(m.FadeIn(self.header), run_time=0.5)\n"
            "\n"
            "        self.beat_01_hook()\n"
            "\n"
            "    def beat_01_hook(self) -> None:\n"
            '        self.next_section("01_hook")\n'
            "\n"
            "        circle = m.Circle(\n"
            "            radius=1.6, color=PRIMARY, fill_opacity=0.25\n"
            "        )\n"
            "\n"
            "        self.say(\n"
            '            "Watch this [circle] appear on screen.",\n'
            "            m.Create(circle),\n"
            "        )\n"
            "\n"
            "        self.play(\n"
            "            circle.animate.set_color(ACCENT), run_time=0.8\n"
            "        )\n"
            "        self.wait(0.6)\n",
            encoding="utf-8",
        )

    typer.echo(f"Workspace ready: {workspace}")


@app.command()
def ingest(
    target: Annotated[
        str,
        typer.Argument(
            help="arXiv ID/URL, alphaXiv URL, PDF path, or code path"
        ),
    ],
    slug: Annotated[
        str,
        typer.Option(
            "--slug", "-s", help="Target workspace under videos/<slug>"
        ),
    ],
) -> None:
    """Extract an arXiv paper, PDF, or codebase into videos/<slug>/source.md."""
    from explainer_studio.ingest import ingest_target, write_source_packet

    workspace = _project_root() / "videos" / _slugify(slug)
    packet = ingest_target(target)
    md_path, json_path = write_source_packet(packet, workspace)

    typer.echo(f"Ingested {packet.kind}: {packet.title}")
    typer.echo(f"  markdown:  {md_path}")
    typer.echo(f"  json:      {json_path}")
    typer.echo(f"  equations: {len(packet.key_equations)}")


@app.command("audition-voice")
def audition_voice(
    instruction: Annotated[
        str,
        typer.Option("--instruction", help="Voice design description to test"),
    ] = DEFAULT_VOICE_DESIGN_INSTRUCTION,
    text: Annotated[
        str,
        typer.Option(
            "--text", help="Sample sentence spoken for every candidate seed"
        ),
    ] = DEFAULT_REF_TEXT,
    seeds: Annotated[
        str,
        typer.Option("--seeds", help="Comma separated RNG seeds to audition"),
    ] = "2160,2177,2191",
    cfg_scale: Annotated[float, typer.Option("--cfg-scale")] = 1.5,
) -> None:
    """Generate candidate voice WAVs so you can pick a narrator by ear."""
    from explainer_studio.voice import transcribe_words

    model, voices_dir = _breeze_paths()
    if not model.is_file():
        raise typer.BadParameter(_missing_model_message(model))

    out_dir = voices_dir / "auditions"
    out_dir.mkdir(parents=True, exist_ok=True)

    seed_list = [int(item.strip()) for item in seeds.split(",") if item.strip()]
    for seed in seed_list:
        wav_path = out_dir / f"candidate_seed_{seed}.wav"
        subprocess.run(
            [
                "breeze-cli",
                str(model),
                "--text",
                text,
                "--instruction",
                instruction,
                "--cfg-scale",
                str(cfg_scale),
                "--seed",
                str(seed),
                "--output",
                str(wav_path),
            ],
            check=True,
        )

        pieces = transcribe_words(wav_path.read_bytes())
        heard = " ".join(word for word, _, _ in pieces)

        typer.echo(f"seed {seed}: file://{wav_path}")
        typer.echo(f"  heard: {heard}")


@app.command("create-voice")
def create_voice(
    name: Annotated[
        str,
        typer.Argument(help="Voice name for the saved .breeze file"),
    ],
    instruction: Annotated[
        str,
        typer.Option(
            "--instruction",
            help="Voice design description for a new reference clip",
        ),
    ] = DEFAULT_VOICE_DESIGN_INSTRUCTION,
    ref_audio: Annotated[
        Path | None,
        typer.Option(
            "--ref-audio",
            help="Existing reference WAV to clone instead of designing one",
        ),
    ] = None,
    ref_text: Annotated[
        str,
        typer.Option(
            "--ref-text", help="Exact transcript of the reference audio"
        ),
    ] = DEFAULT_REF_TEXT,
    seed: Annotated[int, typer.Option("--seed")] = 2191,
    cfg_scale: Annotated[float, typer.Option("--cfg-scale")] = 1.5,
    description: Annotated[
        str, typer.Option("--description")
    ] = "Plainspoken London narrator (2191), dry broadcast booth delivery.",
) -> None:
    """Design or clone a speaker and save it in the voices directory."""
    model, voices_dir = _breeze_paths()
    if not model.is_file():
        raise typer.BadParameter(_missing_model_message(model))

    voices_dir.mkdir(parents=True, exist_ok=True)
    clean_name = _slugify(name).replace("-", "_")

    if ref_audio is None:
        wav_path = voices_dir / f"{clean_name}_ref.wav"
        txt_path = voices_dir / f"{clean_name}_ref.txt"
        txt_path.write_text(ref_text + "\n", encoding="utf-8")

        subprocess.run(
            [
                "breeze-cli",
                str(model),
                "--text",
                ref_text,
                "--instruction",
                instruction,
                "--cfg-scale",
                str(cfg_scale),
                "--seed",
                str(seed),
                "--output",
                str(wav_path),
            ],
            check=True,
        )
    else:
        wav_path = ref_audio.expanduser().resolve()

    subprocess.run(
        [
            "breeze-cli",
            str(model),
            "--ref-audio",
            str(wav_path),
            "--ref-text",
            ref_text,
            "--voices-dir",
            str(voices_dir),
            "--save-voice",
            clean_name,
            "--description",
            description,
        ],
        check=True,
    )

    typer.echo(f"Saved voice: {voices_dir / (clean_name + '.breeze')}")


def _report_presence(path: Path) -> None:
    status = "present" if path.exists() else "missing"
    typer.echo(f"{path.name}: {status} ({path})")


def _spoken_lines(
    path: Path,
    *,
    stop: str | None = None,
    boundaries: dict[str, int] | None = None,
) -> list[str]:
    """Read literal narration in storyboard order without executing Python."""
    lines: list[str] = []
    cutoff: int | None = None
    text = path.read_text(encoding="utf-8")
    # Consume whole fences and parked drafts before matching legacy single
    # calls. Older lists can append a "Visual:" note after the closing tick.
    blocks = re.finditer(
        r"^[ \t]*```(?P<lang>[^\n]*)\n(?P<code>.*?)^[ \t]*```[ \t]*$"
        r"|^[ \t]*<!-- stop: (?P<stop>[\w-]+) -->[ \t]*$"
        r"|(?P<comment><!--.*?(?:-->|\Z))"
        r"|^[ \t]*(?:[-*][ \t]+)?`?(?P<single>self\.say\([^\n`]*\))"
        r"(?:`(?:[ \t]+Visual:[^\n]*)?)?[ \t]*$",
        text,
        re.MULTILINE | re.DOTALL,
    )
    for block in blocks:
        if block["stop"]:
            if boundaries is not None:
                name = block["stop"]
                if name in boundaries:
                    raise ValueError(f"{path}: duplicate stop {name!r}")
                boundaries[name] = len(lines)
            if block["stop"] == stop:
                if cutoff is not None:
                    raise ValueError(f"{path}: duplicate stop {stop!r}")
                cutoff = len(lines)
            continue

        if cutoff is not None or block["comment"]:
            continue

        if block["lang"] and block["lang"].strip() not in {"python", "py"}:
            continue
        group = "single" if block["single"] else "code"
        source = textwrap.dedent(block[group])
        offset = text.count("\n", 0, block.start(group))
        try:
            tree = ast.parse(source)
        except SyntaxError as error:
            line = offset + (error.lineno or 1)
            raise ValueError(f"{path}:{line}: {error.msg}") from error

        calls = (node for node in ast.walk(tree) if isinstance(node, ast.Call))
        for call in sorted(calls, key=lambda n: (n.lineno, n.col_offset)):
            if ast.unparse(call.func) != "self.say":
                continue
            match call.args:
                case [ast.Constant(value=str(script)), *_]:
                    spoken = re.sub(r"\[([^\[\]]*)\]", r"\1", script)
                case _:
                    raise ValueError(
                        f"{path}:{offset + call.lineno}: "
                        "expected literal text in self.say()"
                    )
            # ManimGX keys audio by the exact text, including whitespace.
            lines.append(spoken)

    if stop is not None and cutoff is None:
        raise ValueError(f"{path}: missing stop {stop!r}")
    if not lines:
        raise ValueError(f"{path}: no self.say() lines found")
    return lines


def _sections(path: Path) -> list[dict[str, object]]:
    boundaries: dict[str, int] = {}
    lines = _spoken_lines(path, boundaries=boundaries)
    if not boundaries:
        raise ValueError(f"{path}: no stops found")

    result: list[dict[str, object]] = []
    start = 0
    for stop, end in [*boundaries.items(), (None, len(lines))]:
        if start == end:
            raise ValueError(f"{path}: empty section after line {end}")
        speech = [" ".join(line.split()) for line in lines[start:end]]
        result.append({"stop": stop, "lines": speech})
        start = end
    return result


@app.command()
def narration(
    storyboard: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    through: Annotated[
        int | None,
        typer.Option(min=1, help="Stop after this many spoken lines."),
    ] = None,
    stop: Annotated[
        str | None,
        typer.Option(help="Read up to a <!-- stop: NAME --> marker."),
    ] = None,
    sections: Annotated[
        bool,
        typer.Option("--sections", help="All sections as JSON for the editor."),
    ] = False,
) -> None:
    """Print spoken lines, optionally split at the prediction stops."""
    if sum((through is not None, stop is not None, sections)) > 1:
        raise typer.BadParameter("Choose one of --through, --stop, --sections.")

    try:
        if sections:
            typer.echo(json.dumps(_sections(storyboard), ensure_ascii=False))
            return

        lines = _spoken_lines(storyboard, stop=stop)
    except ValueError as error:
        raise typer.BadParameter(str(error)) from error

    typer.echo("\n".join(" ".join(line.split()) for line in lines[:through]))


@app.command("warm-voice")
def warm_voice(
    storyboard: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    transcripts: Annotated[
        bool, typer.Option("--transcripts", help="Show what Whisper heard.")
    ] = False,
    voice: str = "narrator",
    seed: int = 42,
) -> None:
    """Warm the approved lines serially in the storyboard's voice directory."""
    from manimgx.audio import cached

    from explainer_studio.voice import BreezeVoice, review_transcript

    try:
        lines = _spoken_lines(storyboard)
    except ValueError as error:
        raise typer.BadParameter(str(error)) from error

    folder = storyboard.parent / "voice"
    readings = folder / "transcripts"
    speaker = BreezeVoice(
        voice=voice,
        seed=seed,
        wait_for_slot=True,
        transcript_dir=readings if transcripts else None,
    )
    for number, text in enumerate(lines, 1):
        speech = cached(speaker, text, folder)
        typer.echo(f"{number}/{len(lines)} {speech.duration:.2f}s {text}")
        if transcripts:
            assert isinstance(speech.source, bytes)
            heard = review_transcript(
                speech.source, speaker.whisper_model, readings
            )
            typer.echo(f"  heard: {heard}")


@app.command()
def candidates(
    slug: Annotated[str, typer.Argument(help="Workspace slug under videos/")],
) -> None:
    """List candidate storyboards and review status for a video workspace."""
    workspace = _project_root() / "videos" / _slugify(slug)
    cand_dir = workspace / "candidates"
    cand_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(cand_dir.glob("*.md"))

    _report_presence(workspace / "research.md")
    _report_presence(workspace / "storyboard-plan.md")

    if not files:
        typer.echo(
            f"No candidates yet in {cand_dir}. Run feynman-reviewer in "
            "PLAN_STORYBOARD_SWARM mode to choose roles and filenames."
        )
    else:
        typer.echo(f"{len(files)} candidate(s) in {cand_dir}:")
        for path in files:
            try:
                lines = _spoken_lines(path)
            except ValueError as error:
                typer.echo(f"  {error}")
                continue

            words = sum(len(line.split()) for line in lines)
            typer.echo(
                f"  {path.name:<28} {words:4d} spoken words "
                f"{len(lines):2d} say() lines"
            )

    _report_presence(workspace / "feynman-review.md")


@app.command()
def beats(
    scene_file: Annotated[Path, typer.Argument(exists=True, readable=True)],
    scene_name: Annotated[str | None, typer.Argument()] = None,
) -> None:
    """List beats from an ExplainerScene MP4 or dry-run a Python scene."""
    resolved_name, windows = collect_beats(scene_file, scene_name)

    typer.echo(f"{scene_file}: {resolved_name} ({len(windows)} beats)")
    for window in windows:
        typer.echo(
            f"  {window.name:<24} {format_timestamp(window.start_s)} to "
            f"{format_timestamp(window.end_s)}  ({window.duration_s:.1f}s)"
        )


def _read_captions(path: Path) -> list[tuple[float, float, str]]:
    """Read the timed cues from a ManimGX SRT file."""
    try:
        text = path.read_text(encoding="utf-8-sig").strip()
    except OSError as error:
        raise typer.BadParameter(str(error)) from error

    cues = []
    for block in re.split(r"\n\s*\n", text):
        try:
            number, interval, body = block.split("\n", 2)
            start, end = (
                parse_timestamp(stamp.replace(",", "."))
                for stamp in interval.split(" --> ")
            )
            if not number.isdigit() or start >= end or not body.strip():
                raise ValueError
        except ValueError as error:
            raise typer.BadParameter(
                f"Invalid caption {len(cues) + 1} in {path}"
            ) from error
        cues.append((start, end, " ".join(body.split())))
    return cues


def _sample_mp4(
    video: Path, milliseconds: list[int], folder: Path
) -> dict[int, Path] | None:
    """Select held frames on the original H.264 presentation clock."""
    if video.suffix.lower() != ".mp4" or not milliseconds:
        return None

    probe = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name,time_base,start_pts,duration_ts:packet=pts",
            "-of",
            "json",
            str(video),
        ]
    )
    info = json.loads(probe)
    streams = info.get("streams", [])
    if not streams:
        return None
    stream = streams[0]
    if (
        stream.get("codec_name") != "h264"
        or stream.get("start_pts") != 0
        or not stream.get("duration_ts")
    ):
        return None

    # ManimGX writes one packet per distinct picture. B-frames can arrive
    # out of order, and a single picture can last several seconds.
    packets = info.get("packets", [])
    if any("pts" not in packet for packet in packets):
        return None
    pts = sorted(packet["pts"] for packet in packets)
    if not pts or pts[0] != 0:
        return None

    tick_ms = Fraction(stream["time_base"]) * 1000
    samples = {
        ms: pts[bisect_right(pts, ms // tick_ms) - 1]
        for ms in milliseconds
        if ms < stream["duration_ts"] * tick_ms
    }
    wanted = sorted(set(samples.values()))
    # Bound the FFmpeg filter's argument length and expression depth.
    for batch in batched(wanted, 80, strict=False):
        _decode_pictures(video, folder, batch, tick_ms)
    return {ms: folder / f"{p}.png" for ms, p in samples.items()}


def _decode_pictures(
    video: Path, folder: Path, wanted: tuple[int, ...], tick_ms: Fraction
) -> None:
    # Name files by timestamp so a missing picture can never shift the
    # remaining captions onto the wrong images.
    selection = "+".join(f"eq(pts,{p})" for p in wanted)
    # Seeking to the request can round up to the next keyframe.
    seek_us = int(wanted[0] * tick_ms * 1000)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-copyts",
            "-ss",
            f"{seek_us}us",
            "-noaccurate_seek",
            "-i",
            str(video),
            "-map",
            "0:v:0",
            "-vf",
            f"select='{selection}'",
            "-fps_mode",
            "passthrough",
            "-enc_time_base",
            "demux",
            "-frame_pts",
            "1",
            "-compression_level",
            "1",
            "-frames:v",
            str(len(wanted)),
            str(folder / "%d.png"),
        ],
        check=True,
    )


@app.command()
def frames(
    video_file: Annotated[Path, typer.Argument(exists=True, readable=True)],
    timestamps: Annotated[
        str,
        typer.Argument(
            help="Comma separated timestamps such as '0:12,0:45.5' or '12,45.5'"
        ),
    ],
    out_dir: Annotated[Path | None, typer.Option("-o", "--out-dir")] = None,
    captions: Annotated[
        bool, typer.Option("--captions", help="Print the matching SRT cue.")
    ] = False,
) -> None:
    """Extract the PNG frame visible at each requested millisecond."""
    resolved = video_file.expanduser().resolve()
    cues = _read_captions(resolved.with_suffix(".srt")) if captions else []
    target_dir = (
        out_dir.expanduser().resolve()
        if out_dir
        else resolved.parent / "frames"
    )
    target_dir.mkdir(parents=True, exist_ok=True)

    requests: list[tuple[str, int]] = []
    for raw in timestamps.split(","):
        if not raw.strip():
            continue

        try:
            sec = round(parse_timestamp(raw), 3)
        except ValueError as exc:
            raise typer.BadParameter(str(exc)) from exc
        requests.append((raw, round(sec * 1000)))

    with TemporaryDirectory(dir=target_dir) as temp:
        folder = Path(temp)
        samples = _sample_mp4(resolved, [ms for _, ms in requests], folder)
        for raw, ms in requests:
            sec = ms / 1000
            stamp = f"{sec:08.3f}"
            label = stamp.removesuffix("0").replace(".", "_")
            out_png = target_dir / f"{resolved.stem}_{label}s.png"
            if samples is None:
                frame = folder / "single.png"
                subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-copyts",
                        "-start_at_zero",
                        "-ss",
                        stamp,
                        "-noaccurate_seek",
                        "-i",
                        str(resolved),
                        "-vf",
                        f"fps=1000:start_time={stamp}:round=up",
                        "-frames:v",
                        "1",
                        str(frame),
                    ],
                    check=True,
                )
            else:
                frame = samples.get(ms)

            if not frame or not frame.is_file() or not frame.stat().st_size:
                typer.echo(f"No frame at {raw} in {resolved}", err=True)
                raise typer.Exit(code=1)
            if samples is None:
                frame.replace(out_png)
            else:
                shutil.copyfile(frame, folder / "output.png")
                (folder / "output.png").replace(out_png)

            minutes, seconds = divmod(sec, 60)
            typer.echo(f"{int(minutes):02d}:{seconds:06.3f} -> {out_png}")
            if captions:
                active = [
                    body for start, end, body in cues if start <= sec < end
                ]
                typer.echo("  " + (" ".join(active) or "[no caption]"))


def _arm_slug(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "_", raw.lower()).strip("_-")
    if not slug:
        raise typer.BadParameter(
            f"Visual arm name {raw!r} must contain letters or digits."
        )
    return slug


@app.command("visual-candidates")
def visual_candidates(
    slug: Annotated[str, typer.Argument(help="Workspace slug under videos/")],
    arms: Annotated[
        list[str] | None,
        typer.Argument(
            help="Arm slugs chosen by feynman-reviewer (omit to list existing)",
        ),
    ] = None,
) -> None:
    """Scaffold or list reviewer-chosen visual arms sharing voice/."""
    workspace = _project_root() / "videos" / _slugify(slug)

    shared_voice = workspace / "voice"
    shared_voice.mkdir(parents=True, exist_ok=True)
    arms_root = workspace / "visual_candidates"
    arms_root.mkdir(parents=True, exist_ok=True)

    _report_presence(workspace / "visual-plan.md")

    if arms:
        target_arms = [_arm_slug(name) for name in arms]
        for arm in target_arms:
            arm_dir = arms_root / arm
            arm_dir.mkdir(parents=True, exist_ok=True)

            voice_link = arm_dir / "voice"
            if not voice_link.exists() and not voice_link.is_symlink():
                voice_link.symlink_to("../../voice")
    else:
        target_arms = sorted(p.name for p in arms_root.iterdir() if p.is_dir())

    if not target_arms:
        typer.echo(
            f"No visual arms yet in {arms_root}. Run feynman-reviewer in "
            "PLAN_VISUAL_SWARM mode, then pass its arm slugs to "
            "`explainer visual-candidates`."
        )
    else:
        for arm in target_arms:
            arm_dir = arms_root / arm
            styleframes_py = arm_dir / "styleframes.py"
            scene_py = arm_dir / "scene.py"
            reviews = sorted(arm_dir.glob("*.visual_review*.png"))

            sf_state = "ready" if styleframes_py.exists() else "empty"
            scene_state = "ready" if scene_py.exists() else "empty"
            typer.echo(
                f"  {arm:<28} styleframes={sf_state:<6} "
                f"scene={scene_state:<6} review_sheets={len(reviews)} "
                f"({arm_dir})"
            )

    _report_presence(workspace / "visual-review.md")


@app.command("visual-audit")
def visual_audit(
    scene_file: Annotated[Path, typer.Argument(exists=True, readable=True)],
    scene_name: Annotated[str | None, typer.Argument()] = None,
    strict: Annotated[
        bool,
        typer.Option(
            "--strict", help="Exit non-zero when structural warnings are found"
        ),
    ] = False,
) -> None:
    """Audit narration pacing, clutter, and render dense visual sheets."""
    from explainer_studio.audit import audit_scene

    report = audit_scene(scene_file, scene_name)

    typer.echo(
        f"{scene_file}: {report.scene_name} ({report.duration_s:.1f}s) "
        f"symbols={report.symbol_count} text={report.text_count} "
        f"boxes={report.box_count}"
    )

    if not report.issues:
        typer.echo("audit: no structural visual problems")
    else:
        typer.echo(f"audit: {len(report.issues)} warning(s)")
        for issue in report.issues:
            ts = format_timestamp(issue.time_s)
            typer.echo(
                f"  [{issue.kind}] t={ts} ({issue.beat}): {issue.detail}"
            )

    out_png = (
        scene_file.resolve().parent / f"{report.scene_name}.visual_review.png"
    )
    times_arg = (
        ",".join(f"{t:.2f}" for t in report.sample_times)
        if report.sample_times
        else "end"
    )

    cmd = ["manimgx", "inspect", str(scene_file)]
    if scene_name:
        cmd.append(scene_name)
    cmd.extend(["-t", times_arg, "-o", str(out_png)])

    result = subprocess.run(cmd)
    if result.returncode != 0:
        raise typer.Exit(code=result.returncode)

    if strict and report.issues:
        raise typer.Exit(code=1)


@app.command()
def inspect(
    scene_file: Annotated[Path, typer.Argument(exists=True, readable=True)],
    scene_name: Annotated[str | None, typer.Argument()] = None,
    times: Annotated[
        str | None,
        typer.Option("-t", "--times", help="Comma separated sample times"),
    ] = None,
) -> None:
    """Run ManimGX storyboard and 2D layout inspection on a scene."""
    cmd = ["manimgx", "inspect", str(scene_file)]
    if scene_name:
        cmd.append(scene_name)
    if times:
        cmd.extend(["-t", times])

    result = subprocess.run(cmd)
    raise typer.Exit(code=result.returncode)


@app.command()
def render(
    scene_file: Annotated[Path, typer.Argument(exists=True, readable=True)],
    scene_name: Annotated[str | None, typer.Argument()] = None,
    draft: Annotated[
        bool,
        typer.Option(
            "--draft", help="Render 1280x720 at 30 fps for fast review"
        ),
    ] = False,
) -> None:
    """Render a ManimGX scene and probe the output MP4 streams."""
    cmd = ["manimgx", "render", str(scene_file)]
    if scene_name:
        cmd.append(scene_name)
    if draft:
        cmd.extend(["-r", "1280x720", "--fps", "30"])

    result = subprocess.run(cmd, stdout=subprocess.PIPE, text=True)
    typer.echo(result.stdout, nl=False)
    if result.returncode:
        raise typer.Exit(code=result.returncode)

    # ManimGX reports <class>.mp4 beside the supplied path, even for links.
    reported = re.findall(
        r"^(.+\.mp4)  \d+\.\d+ s, .* \(rendered in .* s\)$",
        result.stdout,
        re.MULTILINE,
    )
    outputs = [
        path
        for path in map(Path, reported)
        if path.parent == scene_file.parent
        and (not scene_name or path.stem == scene_name)
    ]
    if len(outputs) != 1 or not outputs[0].is_file():
        typer.echo("Cannot identify the rendered MP4.", err=True)
        raise typer.Exit(code=1)

    video = outputs[0]
    probe = _probe_media(video)
    codecs = ", ".join(probe.stream_codecs)
    typer.echo(f"Verified {video} ({probe.duration_s:.2f}s, streams: {codecs})")
