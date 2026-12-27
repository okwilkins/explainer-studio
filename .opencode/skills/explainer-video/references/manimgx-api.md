# ManimGX reference

Target version is ManimGX 0.1.1 on Python 3.14.

## Scene base and imports

Import `manimgx as m` and inherit from `ExplainerScene` in `explainer_studio.style`.

```python
import manimgx as m

from explainer_studio.style import (
	ACCENT,
	BG,
	HIGHLIGHT,
	MUTED,
	PRIMARY,
	PURPLE,
	SECONDARY,
	SURFACE,
	TEXT,
	ExplainerScene,
	make_axes,
	make_equation_card,
	make_header,
	make_label,
)
```

`ExplainerScene` sets `self.camera.background_color = BG` and binds `voice = DEFAULT_VOICE` (`BreezeVoice` using saved voice `narrator` at `http://127.0.0.1:1923`).

To customize delivery or pick another saved voice on a scene or a single line:

```python
from explainer_studio.voice import make_voice

calm = make_voice("narrator", instruction="Slow, thoughtful mathematical narrator.", cfg_scale=1.0)
emphatic = make_voice("narrator", instruction="Warm, clear realization.", cfg_scale=1.5)
```

## Coordinates and safe area

- Full frame is 14.2 units wide by 8.0 units tall, centered at `(0, 0, 0)`.
- Keep all geometry inside `x in [-6.3, 6.3]` and `y in [-2.95, 3.4]`.
- Keep `y < -2.95` empty for `.srt` subtitles.
- Keep top headers at `to_edge(m.UP, buff=0.45)`.

## Word synced narration

Use bracketed spans in `self.say()` with one animation per bracket pair. Brackets do not nest and are not spoken.

```python
self.say(
	"When we scale [the vector] by two, [the area] grows by four.",
	m.Indicate(vec),
	m.Transform(unit_square, scaled_square),
)
```

- ManimGX caches each synthesized clip and its aligned word timestamps in `voice/` beside `scene.py`.
- Re-renders reuse cached clips offline unless the spoken string or `BreezeVoice` settings change.
- `manimgx render` writes `<Scene>.srt` automatically from `self.say()`.
- Low-level audio classes live in `manimgx.audio` (`from manimgx.audio import Speech, Word, timed`), not at top-level `manimgx`.

## Core mobjects and animations

- Shapes: `m.Square`, `m.Circle`, `m.Rectangle`, `m.Polygon`, `m.Line`, `m.Arrow`, `m.Dot`, `m.Brace`, `m.NumberPlane`, `m.SurroundingRectangle`.
- Text and math: `m.Text("plain")`, `m.MathTex(r"a^2 + b^2 = c^2")`, `m.Tex(r"Area is $r^2$")`. Always use raw strings `r"..."` for LaTeX.
- Graphs: `axes = make_axes((-3, 3, 1), (-1, 5, 1))`, then `axes.plot(lambda x: x**2, color=PRIMARY)`.
- Animations: `m.Create`, `m.Write`, `m.FadeIn`, `m.FadeOut`, `m.Transform`, `m.ReplacementTransform`, `m.TransformMatchingTex`, `m.GrowArrow`, `m.GrowFromCenter`, `m.Indicate`, `m.Circumscribe`, `m.Rotate`.
- Composition: `m.AnimationGroup`, `m.LaggedStart`, `m.Succession`, and `mob.animate.shift(m.RIGHT)`.
- 3D scenes: subclass `m.ThreeDScene`, set `voice = DEFAULT_VOICE`, call `self.set_camera_orientation(phi=65 * m.DEGREES, theta=-45 * m.DEGREES)`, and use `m.Surface`, `m.Cube`, `m.Sphere`, or `m.ThreeDAxes`.

## Differences from Manim Community Edition

- Import `import manimgx as m` rather than `from manim import *`.
- LaTeX runs through Typst and `mitex` inside ManimGX; avoid exotic TeX packages.
- `manimgx inspect scene.py` checks 2D layout overlaps and clipping at sampled play boundaries and writes `<Scene>.storyboard.png`. 3D scenes still get storyboards while skipping 2D overlap lint.
- Keep `run_time` explicit when pairing animations with `self.say()` only as a minimum; `self.say()` stretches an animation when its bracketed words take longer.
