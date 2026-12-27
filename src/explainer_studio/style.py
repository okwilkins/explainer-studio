"""Shared 3Blue1Brown visual vocabulary and scene base class for ManimGX."""

from __future__ import annotations

import manimgx as m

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


def make_header(title: str, *, color: str = TEXT, font_size: float = 40) -> m.Text:
    return m.Text(title, font_size=font_size, color=color, weight=m.BOLD).to_edge(m.UP, buff=0.45)


def make_label(text: str, *, color: str = TEXT, font_size: float = 26) -> m.Text:
    return m.Text(text, font_size=font_size, color=color)


def make_equation_card(
    tex: str,
    *,
    color: str = TEXT,
    border_color: str = PRIMARY,
    font_size: float = 44,
) -> m.VGroup:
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
    return m.Axes(
        x_range=x_range,
        y_range=y_range,
        x_length=x_length,
        y_length=y_length,
        axis_config={"color": MUTED, "stroke_width": 2.0},
    )


class ExplainerScene(m.Scene):
    """Base ManimGX scene preconfigured with the 3B1B palette and local BreezeVoice."""

    voice = DEFAULT_VOICE

    def setup(self) -> None:
        self.camera.background_color = BG
        super().setup()

    def clear_stage(self, *keep: m.Mobject, run_time: float = 0.6) -> None:
        keep_ids = {id(obj) for obj in keep}
        to_fade = [obj for obj in self.mobjects if id(obj) not in keep_ids]
        if to_fade:
            self.play(*[m.FadeOut(obj) for obj in to_fade], run_time=run_time)
