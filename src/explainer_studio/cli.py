"""CLI for setting up voices, ingesting sources, and rendering ManimGX explainers."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import httpx
import typer

from explainer_studio.ingest import ingest_target, write_source_packet
from explainer_studio.voice import check_server_health, default_server_url

app = typer.Typer(
    name="explainer",
    help="Build 3Blue1Brown style explainer videos with ManimGX and Breeze-TTS-2.",
    no_args_is_help=True,
)

_SLUG_RE = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class MediaProbe:
    duration_s: float
    stream_codecs: tuple[str, ...]


def _project_root() -> Path:
    env_root = os.environ.get("EXPLAINER_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve()
    return Path.cwd()


def _slugify(value: str) -> str:
    slug = _SLUG_RE.sub("-", value.lower()).strip("-")
    if not slug:
        raise typer.BadParameter("Slug must contain at least one letter or digit.")
    return slug


def _probe_media(mp4_path: Path) -> MediaProbe:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,codec_name,width,height,sample_rate",
            "-show_entries",
            "format=duration",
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
    duration_s = float(fmt.get("duration", 0.0)) if isinstance(fmt, dict) else 0.0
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
    resolved_server_url = server_url or default_server_url()
    root = _project_root()
    failures: list[str] = []

    def report(ok: bool, label: str, detail: str) -> None:
        mark = "OK  " if ok else "FAIL"
        typer.echo(f"[{mark}] {label}: {detail}")
        if not ok:
            failures.append(label)

    for binary in ("manimgx", "breeze-server", "breeze-cli", "ffmpeg", "ffprobe", "pdftotext"):
        found = shutil.which(binary)
        report(found is not None, binary, found or "not found on PATH")

    icd = Path("/run/opengl-driver/share/vulkan/icd.d/nvidia_icd.json")
    report(icd.exists(), "nvidia-vulkan-icd", str(icd) if icd.exists() else "missing")

    model = root / "models" / "breeze-tts-2-q8_0.gguf"
    report(
        model.exists(),
        "breeze-model",
        f"{model} ({model.stat().st_size / (1024**3):.2f} GiB)"
        if model.exists()
        else "missing; run `download-breeze-model`",
    )

    voices_dir = root / "models" / "voices"
    saved_voices = (
        sorted(p.stem for p in voices_dir.glob("*.breeze")) if voices_dir.exists() else []
    )
    report(
        bool(saved_voices),
        "saved-voices",
        ", ".join(saved_voices) if saved_voices else "none; run `explainer create-voice narrator`",
    )

    try:
        health = check_server_health(resolved_server_url)
        voices_resp = httpx.get(f"{resolved_server_url.rstrip('/')}/v1/voices", timeout=3.0)
        voices_resp.raise_for_status()
        voice_ids = [v["id"] for v in voices_resp.json()]
        report(
            True,
            "breeze-server",
            f"{resolved_server_url} loaded={health.get('loaded')} voices={voice_ids}",
        )
    except (httpx.HTTPError, ValueError) as exc:
        typer.echo(
            f"[WARN] breeze-server: offline at {resolved_server_url} ({exc}). "
            "Start with `breeze-voice-server` before generating new voice lines."
        )

    if failures:
        raise typer.Exit(code=1)


@app.command()
def new(
    slug: Annotated[str, typer.Argument(help="Folder name under videos/")],
    title: Annotated[str, typer.Option("--title", help="Video title for the brief")] = "",
) -> None:
    """Create a new video workspace under videos/<slug>/."""
    clean_slug = _slugify(slug)
    workspace = _project_root() / "videos" / clean_slug
    workspace.mkdir(parents=True, exist_ok=True)

    brief_path = workspace / "brief.md"
    if not brief_path.exists():
        heading = title or clean_slug.replace("-", " ").title()
        brief_path.write_text(
            f"# {heading}\n\n"
            "## Core question\n\n"
            "## Misconception to correct\n\n"
            "## Visual mechanism\n\n"
            "## Fixed color and zone map\n\n"
            "## Scene beats\n",
            encoding="utf-8",
        )

    scene_path = workspace / "scene.py"
    if not scene_path.exists():
        scene_path.write_text(
            "import manimgx as m\n\n"
            "from explainer_studio.style import ACCENT, PRIMARY, ExplainerScene, make_header\n\n\n"
            "class Explainer(ExplainerScene):\n"
            "    def construct(self) -> None:\n"
            f'        header = make_header("{title or clean_slug}")\n'
            "        circle = m.Circle(radius=1.6, color=PRIMARY, fill_opacity=0.25)\n"
            "        self.play(m.FadeIn(header), run_time=0.6)\n"
            "        self.say(\n"
            '            "Watch this [circle] appear on screen.",\n'
            "            m.Create(circle),\n"
            "        )\n"
            "        self.play(circle.animate.set_color(ACCENT), run_time=0.8)\n"
            "        self.wait(0.5)\n",
            encoding="utf-8",
        )

    typer.echo(f"Workspace ready: {workspace}")


@app.command()
def ingest(
    target: Annotated[
        str, typer.Argument(help="arXiv ID/URL, alphaXiv URL, PDF path, or code path")
    ],
    slug: Annotated[str, typer.Option("--slug", "-s", help="Target workspace under videos/<slug>")],
) -> None:
    """Extract an arXiv paper, PDF, or codebase into videos/<slug>/source.md."""
    workspace = _project_root() / "videos" / _slugify(slug)
    packet = ingest_target(target)
    md_path, json_path = write_source_packet(packet, workspace)
    typer.echo(f"Ingested {packet.kind}: {packet.title}")
    typer.echo(f"  markdown:  {md_path}")
    typer.echo(f"  json:      {json_path}")
    typer.echo(f"  equations: {len(packet.key_equations)}")


@app.command("create-voice")
def create_voice(
    name: Annotated[str, typer.Argument(help="Voice name saved as models/voices/<name>.breeze")],
    instruction: Annotated[
        str,
        typer.Option(
            "--instruction",
            help="Voice design description when generating a new reference clip",
        ),
    ] = (
        "A calm, warm, articulate male science educator explaining mathematics clearly "
        "at a measured, engaging pace."
    ),
    ref_audio: Annotated[
        Path | None,
        typer.Option(
            "--ref-audio",
            help="Existing reference WAV to clone instead of designing a new voice",
        ),
    ] = None,
    ref_text: Annotated[
        str,
        typer.Option("--ref-text", help="Exact transcript of the reference audio"),
    ] = (
        "Every time you look closely at a familiar formula, a geometric picture is hiding "
        "right underneath it. Take a moment, slow down, and watch what happens when we move "
        "just one piece."
    ),
    seed: Annotated[int, typer.Option("--seed")] = 42,
    cfg_scale: Annotated[float, typer.Option("--cfg-scale")] = 1.5,
    description: Annotated[
        str, typer.Option("--description")
    ] = "Narrator voice for explainer-studio.",
) -> None:
    """Design or clone a speaker and save it as models/voices/<name>.breeze."""
    root = _project_root()
    model = root / "models" / "breeze-tts-2-q8_0.gguf"
    if not model.exists():
        raise typer.BadParameter(f"Model missing at {model}. Run `download-breeze-model` first.")

    voices_dir = root / "models" / "voices"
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


@app.command()
def inspect(
    scene_file: Annotated[Path, typer.Argument(exists=True, readable=True)],
    scene_name: Annotated[str | None, typer.Argument()] = None,
    times: Annotated[
        str | None, typer.Option("-t", "--times", help="Comma separated sample times")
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
        bool, typer.Option("--draft", help="Render 1280x720 at 30 fps for fast review")
    ] = False,
) -> None:
    """Render a ManimGX scene and probe the output MP4 streams."""
    cmd = ["manimgx", "render", str(scene_file)]
    if scene_name:
        cmd.append(scene_name)
    if draft:
        cmd.extend(["-r", "1280x720", "--fps", "30"])
    subprocess.run(cmd, check=True)

    search_dir = scene_file.resolve().parent
    candidates = (
        [search_dir / f"{scene_name}.mp4"]
        if scene_name
        else sorted(search_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    )
    if candidates and candidates[0].exists():
        probe = _probe_media(candidates[0])
        codecs = ", ".join(probe.stream_codecs)
        typer.echo(f"Verified {candidates[0]} ({probe.duration_s:.2f}s, streams: {codecs})")
