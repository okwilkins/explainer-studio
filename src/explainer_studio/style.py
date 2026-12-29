"""Shared 3Blue1Brown visual vocabulary and scene base class for ManimGX."""

from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import manimgx as m
from manimgx.animation.timeline import Animation
from manimgx.audio import Speech, Voice
from manimgx.rendering.film import (
    DEFAULT_ENCODER_CRF,
    DEFAULT_ENCODER_PRESET,
    Film,
    FrameSink,
    PlayHook,
    Take,
    X264Preset,
)

from explainer_studio.voice import DEFAULT_VOICE

BG = "#14181F"
SURFACE = "#1D2430"

PRIMARY = "#58C4DD"
SECONDARY = "#83C167"
ACCENT = "#F4D35E"
HIGHLIGHT = "#FC6255"
PURPLE = "#B189C6"

TEXT = "#ECEFF4"
MUTED = "#8B95A5"
GRID = "#2A3444"

OPACITY_PRIMARY = 1.0
OPACITY_CONTEXT = 0.42
OPACITY_GRID = 0.22

SAFE_X = 6.3
SAFE_Y = 3.4
CAPTION_FLOOR_Y = -2.95


def make_header(
    title: str, *, color: str = TEXT, font_size: float = 40
) -> m.Text:
    """Creates a bold section header anchored near the top edge."""
    return m.Text(
        title, font_size=font_size, color=color, weight=m.BOLD
    ).move_to(SAFE_Y * m.UP, aligned_edge=m.UP)


def make_label(
    text: str, *, color: str = TEXT, font_size: float = 26
) -> m.Text:
    """Creates a clean unboxed text label in the shared palette."""
    return m.Text(text, font_size=font_size, color=color)


def make_equation_card(
    tex: str,
    *,
    color: str = TEXT,
    border_color: str = PRIMARY,
    font_size: float = 44,
) -> m.VGroup:
    """Creates a framed MathTex equation card for focal callouts."""
    eq = m.MathTex(tex, font_size=font_size, color=color)
    box = m.SurroundingRectangle(
        eq,
        color=border_color,
        fill_color=SURFACE,
        fill_opacity=0.85,
        buff=0.28,
        corner_radius=0.12,
        stroke_width=2.5,
    )
    return m.VGroup(box, eq)


def make_axes(
    x_range: tuple[float, float, float],
    y_range: tuple[float, float, float],
    *,
    x_length: float = 7.2,
    y_length: float = 4.4,
) -> m.Axes:
    """Creates muted coordinate axes sized for the standard explainer stage."""
    return m.Axes(
        x_range=x_range,
        y_range=y_range,
        x_length=x_length,
        y_length=y_length,
        axis_config={"color": MUTED, "stroke_width": 2.0},
    )


DEFAULT_LINE_PAUSE = 0.45
DEFAULT_BEAT_HOLD = 0.85
DEFAULT_BEAT_FADE = 0.5
DEFAULT_BEAT_BREATH = 0.55


class ExplainerScene(m.Scene):
    """Base ManimGX scene configured with the 3B1B palette and BreezeVoice."""

    voice = DEFAULT_VOICE

    def render(
        self,
        video: str | os.PathLike[str] | None = None,
        *,
        preset: X264Preset = DEFAULT_ENCODER_PRESET,
        crf: float = DEFAULT_ENCODER_CRF,
        frames: FrameSink | None = None,
        plays: PlayHook | None = None,
        take: Take | None = None,
    ) -> Film:
        """Render normally and save the finished movie's actual timeline."""
        film = super().render(
            video, preset=preset, crf=crf, frames=frames, plays=plays, take=take
        )
        if video is not None and film.export is not None:
            self._write_timeline(Path(video))
        return film

    def _write_timeline(self, video: Path) -> None:
        stat = video.stat()
        timeline = {
            "scene": type(self).__name__,
            "size": stat.st_size,
            "mtime_ns": stat.st_mtime_ns,
            "fps": float(self.film.fps),
            "duration_s": float(self.clock),
            "sections": [
                {"name": section.name, "start_s": float(section.start)}
                for section in self.film.sections
            ],
            "speech": [
                {
                    "text": clip.sound.text,
                    "start_s": float(clip.start),
                    "end_s": min(
                        float(clip.start) + clip.sound.duration,
                        float(clip.end if clip.end is not None else self.clock),
                    ),
                }
                for clip in self.film.clips
                if isinstance(clip.sound, Speech)
            ],
        }

        with TemporaryDirectory(dir=video.parent) as tmp:
            path = Path(tmp) / "timeline.json"
            path.write_text(json.dumps(timeline, indent=2) + "\n")
            path.replace(video.with_suffix(".timeline.json"))

    def setup(self) -> None:
        """Applies the dark background color before constructing the scene."""
        self.camera.background_color = BG
        super().setup()

    def say(
        self,
        script: str,
        *animations: Animation,
        voice: Voice | None = None,
        pause_after: float = DEFAULT_LINE_PAUSE,
    ) -> Speech:
        """Speaks one word-synced line followed by a short calm pause.

        Args:
            script: Narration text with optional ``[bracketed]`` cue spans.
            *animations: Animations aligned to each bracketed cue span.
            voice: Optional voice override; defaults to ``self.voice``.
            pause_after: Silent pause duration in seconds after speech ends.

        Returns:
            The generated or cached ``Speech`` clip.
        """
        speech = super().say(script, *animations, voice=voice)
        if pause_after > 0:
            self.wait(pause_after)
        return speech

    def clear_stage(
        self, *keep: m.Mobject, run_time: float = DEFAULT_BEAT_FADE
    ) -> None:
        """Fades out everything except kept objects and their descendants."""
        kept = {member for obj in keep for member in obj.get_family()}
        to_fade: list[m.Mobject] = []

        def collect(obj: m.Mobject) -> None:
            if obj in kept:
                return
            if not kept or kept.isdisjoint(obj.get_family()):
                to_fade.append(obj)
                return

            for child in obj.submobjects:
                collect(child)

        for obj in self.mobjects:
            collect(obj)

        if to_fade:
            self.play(*[m.FadeOut(obj) for obj in to_fade], run_time=run_time)

    def transition_to_beat(
        self,
        name: str,
        *keep: m.Mobject,
        hold: float = DEFAULT_BEAT_HOLD,
        fade_time: float = DEFAULT_BEAT_FADE,
        breath: float = DEFAULT_BEAT_BREATH,
    ) -> None:
        """Holds, clears stage, starts a named section, and pauses briefly.

        Args:
            name: Named section identifier for beat lookup and editing.
            *keep: Mobjects carried across the section boundary.
            hold: Seconds to hold before fading out the previous beat.
            fade_time: Fade-out duration in seconds.
            breath: Silent breath duration after starting the new section.
        """
        if hold > 0:
            self.wait(hold)
        self.clear_stage(*keep, run_time=fade_time)

        self.next_section(name)
        if breath > 0:
            self.wait(breath)
