"""Structural visual audit for ManimGX scenes before rendering."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import manimgx as m
from manimgx.animation.timeline import (
    Animation,
    AnimationGroup,
    Succession,
    Wait,
)
from manimgx.audio import Speech
from manimgx.cli.scenes import load as load_scene_module
from manimgx.cli.scenes import pick as pick_scene_class
from manimgx.rendering.film import Play

EMPTY_STAGE_DELAY_LIMIT_S = 1.0
LATE_VISUAL_DELAY_LIMIT_S = 2.5
STATIC_SPEECH_GAP_LIMIT_S = 5.0

MAX_CONCURRENT_TEXTS = 9
MAX_CONCURRENT_PRIMITIVES = 85


@dataclass(frozen=True)
class VisualIssue:
    """Single structural or clutter finding reported by the visual auditor."""

    kind: str
    time_s: float
    beat: str
    detail: str


@dataclass(frozen=True)
class VisualAuditReport:
    """Summary metrics, warnings, and sample timestamps for one scene."""

    scene_name: str
    duration_s: float
    issues: tuple[VisualIssue, ...]
    sample_times: tuple[float, ...]

    symbol_count: int
    text_count: int
    box_count: int


def _animation_start_and_end(anim: Animation) -> tuple[float, float]:
    if isinstance(anim, Succession):
        cursor = 0.0
        first_visual: float | None = None
        last_visual = 0.0

        for child in anim.animations:
            dur = float(child.run_time)
            if not isinstance(child, Wait | Speech):
                if first_visual is None:
                    first_visual = cursor
                last_visual = cursor + dur
            cursor += dur

        if first_visual is None:
            return cursor, cursor
        return first_visual, last_visual

    return 0.0, float(anim.run_time)


def _count_scene_kinds(mobjects: list[m.Mobject]) -> tuple[int, int, int]:
    symbols = 0
    texts = 0
    boxes = 0
    seen: set[int] = set()

    def walk(mob: m.Mobject) -> None:
        nonlocal symbols, texts, boxes

        if id(mob) in seen:
            return
        seen.add(id(mob))

        if isinstance(mob, m.MathTex | m.Tex):
            symbols += 1
            return
        if isinstance(mob, m.Text):
            texts += 1
            return

        if isinstance(mob, m.RoundedRectangle | m.SurroundingRectangle):
            boxes += 1
        elif isinstance(mob, m.Group | m.VGroup) and mob.submobjects:
            for child in mob.submobjects:
                walk(child)
            return
        else:
            symbols += 1

    for root in mobjects:
        walk(root)

    return symbols, texts, boxes


def audit_scene(
    scene_file: Path, scene_name: str | None = None
) -> VisualAuditReport:
    """Audits empty-stage speech, static gaps, box slides, and stage clutter.

    Args:
        scene_file: Path to the Python file defining a ManimGX scene.
        scene_name: Optional scene class name to select from ``scene_file``.

    Returns:
        A ``VisualAuditReport`` with findings and dense inspection timestamps.
    """
    module = load_scene_module(scene_file)
    scene_cls = pick_scene_class(scene_file, module, scene_name)
    scene = scene_cls()

    issues: list[VisualIssue] = []
    sample_times: list[float] = []
    clutter_flagged: set[tuple[str, str]] = set()

    prev_mobject_count = 0
    peak_symbols = 0
    peak_texts = 0
    peak_boxes = 0

    def current_beat() -> str:
        sections = scene.film.sections
        return sections[-1].name if sections else "scene"

    def hook(play: Play, animations: tuple[Animation, ...]) -> None:
        nonlocal prev_mobject_count, peak_symbols, peak_texts, peak_boxes

        start_s = float(play.start)
        end_s = float(play.end)
        dur_s = end_s - start_s
        beat = current_beat()

        symbols, texts, boxes = _count_scene_kinds(scene.mobjects)
        peak_symbols = max(peak_symbols, symbols)
        peak_texts = max(peak_texts, texts)
        peak_boxes = max(peak_boxes, boxes)

        if (
            texts > MAX_CONCURRENT_TEXTS
            and ("TEXT_CLUTTER", beat) not in clutter_flagged
        ):
            clutter_flagged.add(("TEXT_CLUTTER", beat))
            issues.append(
                VisualIssue(
                    kind="TEXT_CLUTTER",
                    time_s=round(end_s, 2),
                    beat=beat,
                    detail=(
                        f"Frame holds {texts} concurrent text labels "
                        f"(limit {MAX_CONCURRENT_TEXTS}). Remove checklist "
                        "sidebars or fade earlier labels so one focal idea "
                        "owns the stage."
                    ),
                )
            )

        total_primitives = symbols + texts + boxes
        if (
            total_primitives > MAX_CONCURRENT_PRIMITIVES
            and ("STAGE_CLUTTER", beat) not in clutter_flagged
        ):
            clutter_flagged.add(("STAGE_CLUTTER", beat))
            issues.append(
                VisualIssue(
                    kind="STAGE_CLUTTER",
                    time_s=round(end_s, 2),
                    beat=beat,
                    detail=(
                        f"Frame holds {total_primitives} simultaneous shapes "
                        f"and labels (limit {MAX_CONCURRENT_PRIMITIVES}). "
                        "Simplify the diagram, remove decorative shapes, or "
                        "fade older elements."
                    ),
                )
            )

        is_say = (
            len(animations) == 1
            and isinstance(animations[0], AnimationGroup)
            and any(
                isinstance(child, Speech) for child in animations[0].animations
            )
        )

        if is_say:
            group = animations[0]
            assert isinstance(group, AnimationGroup)
            visual_children = [
                child
                for child in group.animations
                if not isinstance(child, Speech | Wait)
            ]

            # Sample right after speech begins to catch empty openings.
            sample_times.append(round(min(end_s, start_s + 0.6), 2))
            if dur_s > 6.0:
                sample_times.append(round(start_s + dur_s * 0.5, 2))
            sample_times.append(round(end_s, 2))

            if not visual_children:
                if prev_mobject_count <= 1:
                    issues.append(
                        VisualIssue(
                            kind="EMPTY_STAGE_SPEAKING",
                            time_s=round(start_s, 2),
                            beat=beat,
                            detail=(
                                f"Stage holds {prev_mobject_count} object(s) "
                                f"while speaking for {dur_s:.1f}s with no "
                                "visual animation."
                            ),
                        )
                    )
                elif dur_s > STATIC_SPEECH_GAP_LIMIT_S:
                    issues.append(
                        VisualIssue(
                            kind="STATIC_SPEECH_GAP",
                            time_s=round(start_s, 2),
                            beat=beat,
                            detail=(
                                f"Stage stays frozen for {dur_s:.1f}s "
                                "during speech."
                            ),
                        )
                    )
            else:
                windows = sorted(
                    _animation_start_and_end(child) for child in visual_children
                )

                first_start = windows[0][0]
                if (
                    prev_mobject_count <= 1
                    and first_start > EMPTY_STAGE_DELAY_LIMIT_S
                ):
                    issues.append(
                        VisualIssue(
                            kind="EMPTY_STAGE_SPEAKING",
                            time_s=round(start_s, 2),
                            beat=beat,
                            detail=(
                                f"Stage holds only {prev_mobject_count} "
                                f"object(s) for {first_start:.1f}s after "
                                "narration starts. Move the first visual "
                                "earlier or bring the subject on stage before "
                                "self.say()."
                            ),
                        )
                    )
                elif first_start > LATE_VISUAL_DELAY_LIMIT_S:
                    issues.append(
                        VisualIssue(
                            kind="LATE_VISUAL_START",
                            time_s=round(start_s, 2),
                            beat=beat,
                            detail=(
                                f"First visual animation waits "
                                f"{first_start:.1f}s into narration."
                            ),
                        )
                    )

                covered_until = windows[0][1]
                for w_start, w_end in windows[1:]:
                    gap = w_start - covered_until
                    if gap > STATIC_SPEECH_GAP_LIMIT_S:
                        issues.append(
                            VisualIssue(
                                kind="STATIC_SPEECH_GAP",
                                time_s=round(start_s + covered_until, 2),
                                beat=beat,
                                detail=(
                                    f"No visual motion for {gap:.1f}s "
                                    "during narration."
                                ),
                            )
                        )

                    covered_until = max(covered_until, w_end)

                tail_gap = dur_s - covered_until
                if tail_gap > STATIC_SPEECH_GAP_LIMIT_S:
                    issues.append(
                        VisualIssue(
                            kind="STATIC_SPEECH_GAP",
                            time_s=round(start_s + covered_until, 2),
                            beat=beat,
                            detail=(
                                f"Final {tail_gap:.1f}s of narration has "
                                "no visual change."
                            ),
                        )
                    )
        elif not all(isinstance(anim, Wait) for anim in animations):
            sample_times.append(round(end_s, 2))

        prev_mobject_count = len(scene.mobjects)

    scene.render(None, plays=hook)

    if peak_boxes >= 4 and peak_symbols < peak_boxes:
        issues.append(
            VisualIssue(
                kind="LOW_VISUAL_SYMBOL_DENSITY",
                time_s=0.0,
                beat="scene",
                detail=(
                    f"Peak geometric/math symbols ({peak_symbols}) is below "
                    f"peak text boxes ({peak_boxes}). Replace boxed labels "
                    "with visual mechanisms, curves, or equations."
                ),
            )
        )

    dedup_times: list[float] = []
    for t in sorted(set(sample_times)):
        if not dedup_times or t - dedup_times[-1] >= 0.45:
            dedup_times.append(t)

    return VisualAuditReport(
        scene_name=scene_cls.__name__,
        duration_s=round(float(scene.clock), 2),
        issues=tuple(issues),
        sample_times=tuple(dedup_times),
        symbol_count=peak_symbols,
        text_count=peak_texts,
        box_count=peak_boxes,
    )
