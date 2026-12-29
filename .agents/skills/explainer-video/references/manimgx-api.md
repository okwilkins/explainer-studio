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

`ExplainerScene` sets `self.camera.background_color = BG` and binds `voice = DEFAULT_VOICE`. `DEFAULT_VOICE` runs pure `gen clone` on the saved 1st generation `narrator` voice (`cfg_scale = 1.0`, empty `instruction`) with per clip RMS loudness leveling so every sentence stays consistent. Never save a cloned clip as a new reference voice; chaining clones compounds neural codec roominess.

To adjust delivery or select another saved voice on a scene or a single line, build a voice with `make_voice`:

```python
from explainer_studio.voice import make_voice

calm = make_voice(
	"narrator",
	instruction="Calm, understated educated London British narrator, intimate close-mic studio sound.",
	cfg_scale=1.0,
)
emphatic = make_voice(
	"narrator",
	instruction="Calm educated London British narrator with quiet, dry emphasis on the key point.",
	cfg_scale=1.5,
)
```

## Coordinates and safe area

- Full frame is 14.2 units wide by 8.0 units tall, centered at `(0, 0, 0)`.
- Keep all geometry inside `x` from `-6.3` to `6.3` and `y` from `-2.95` to `3.4`.
- Keep `y < -2.95` empty for `.srt` subtitles.
- Use `make_header()` to align the top of each header with the safe area.

## Use or redraw a figure

Open the original view linked in the beat's figure note. Resolve local assets relative to the scene file. Check the path again when moving a prototype into `scene.py`.

- For a photo or a rendered panel, use `m.ImageMobject(path)`. Check the crop at the largest planned zoom. At 1080p, one scene unit spans 135 pixels. Enlarging a small bitmap adds no detail.
- For SVG artwork, `m.SVGMobject(path)` reads shapes but skips text. Restore missing labels with `m.Text` or `m.MathTex`, or use a sharp rendering of the complete figure. Compare the result with the original.
- For a redraw, build the parts that must move separately. Use `m.Group` for images with overlays. Pass the parts that should stay visible to `self.transition_to_beat(name, *keep)`.

Inspect the smallest labels in an actual frame with captions. The layout check cannot measure text inside a bitmap. A single still image during speech can trigger `EMPTY_STAGE_SPEAKING`. Time a useful highlight to the spoken cue or let the viewer inspect the figure during `self.wait()`.

## Word synced narration and sections

Use `explainer warm-voice <brief.md> --transcripts` for the locked script. It waits for a free slot on each cache miss and saves what Whisper heard during alignment. Resume with the same command after an interruption. Review those readings before requesting retakes. Check the mixed movie separately. A fully cached script needs no voice server.

Call `self.next_section("<beat_name>")` for the opening beat, and `self.transition_to_beat("<beat_name>", self.header)` between later beats. `transition_to_beat` holds the finished beat (`0.85 s`), fades out the old objects (`0.50 s`), starts the next section, and pauses (`0.55 s`) before the narrator speaks again.

Use bracketed spans in `self.say()` with one animation per bracket pair. Brackets do not nest and are not spoken. `ExplainerScene.say()` appends a natural `0.45 s` breath after each line (`pause_after=0.45`), which you can override per line when needed.

```python
self.next_section("01_scaling")
self.say(
	"When we double [the vector], [the area] grows by four.",
	m.Indicate(vec),
	m.Transform(unit_square, scaled_square),
)
```

- ManimGX caches each synthesized clip and its aligned word timestamps in `voice/` beside `scene.py`.
- Re-renders reuse cached clips offline unless the spoken string or `BreezeVoice` fields change.
- `manimgx render` writes `<Scene>.srt` from `self.say()`.
- Low level audio classes live in `manimgx.audio` (`from manimgx.audio import Speech, Word, timed`), not at top level `manimgx`.

## Playback review

Collect the timestamps for one movie and run `explainer frames <movie> <comma-separated-times> --captions` once. The command extracts distinct pictures together and prints the results in request order. Keep the reveal frames separate when sharing clues with a reader.

If you already have the `Film` returned by `scene.render()`, call `film.captions()` for the ordered caption objects. For example, `film.captions()[:2]` gives the first two cues. Call `film.subtitles()` for SRT text. Both are methods.

## Core mobjects and animations

- If one token must move separately, create a separate `m.Text` for it. Group the labels for shared moves. `m.Text` has no `get_parts_by_text` method.
- Place a formula beside the arrow with `formula.next_to(arrow, m.RIGHT, buff=0.25)` for a rightward arrow. Centering the formula on the endpoint can put the tip through the text. Check the frame again after the formula changes width.
- End a TeX command before adding a letter. For example, `r"\quad " + "g(h,k)"` keeps the space that separates the command from `g`.
- Shapes: `m.Square`, `m.Circle`, `m.Rectangle`, `m.RoundedRectangle`, `m.Polygon`, `m.Line`, `m.DashedLine`, `m.Arrow`, `m.Dot`, `m.Brace`, `m.NumberPlane`, `m.SurroundingRectangle`.
- Text and math: `m.Text("plain")`, `m.MathTex(r"a^2 + b^2 = c^2")`, `m.Tex(r"Area is $r^2$")`. Always use raw strings `r"..."` for LaTeX.
- Graphs: create axes with `axes = make_axes((-3, 3, 1), (-1, 5, 1))`, then plot with `axes.plot(lambda x: x**2, color=PRIMARY)`.
- Animations: `m.Create`, `m.Write`, `m.FadeIn`, `m.FadeOut`, `m.Transform`, `m.ReplacementTransform`, `m.TransformMatchingTex`, `m.GrowArrow`, `m.GrowFromCenter`, `m.Indicate`, `m.Circumscribe`, `m.Rotate`.
- Composition: `m.AnimationGroup`, `m.LaggedStart`, `m.Succession`, and `mob.animate.shift(m.RIGHT)`.
- 3D scenes: subclass `m.ThreeDScene`, set `voice = DEFAULT_VOICE`, call `self.set_camera_orientation(phi=65 * m.DEGREES, theta=-45 * m.DEGREES)`, and use `m.Surface`, `m.Cube`, `m.Sphere`, or `m.ThreeDAxes`.

## Differences from Manim Community Edition

- Import `import manimgx as m` instead of `from manim import *`.
- Follow the Google Python Style Guide in `scene.py` (80 character lines, Google docstrings, `snake_case` helpers, `CapWords` scenes).
- ManimGX compiles LaTeX through Typst and `mitex`. Avoid custom TeX packages.
- `manimgx inspect scene.py` checks 2D layout overlaps and clipping at sampled play boundaries and writes `<Scene>.storyboard.png`. Set `stroke_width=0` on filled background strips placed behind text so layout lint does not flag stroke crossings. 3D scenes write storyboards without 2D overlap checks.
- Inside `self.say()`, `run_time` acts as a minimum duration. ManimGX stretches each animation when its bracketed words take longer.
