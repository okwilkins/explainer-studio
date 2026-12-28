# Visual direction swarm with central Feynman visual review

Use this workflow after `videos/<slug>/brief.md` is locked so competing ManimGX implementations race on visual craft, symbol richness, and clarity before you commit to the final render.

## Phase A. Prepare shared voice cache and isolated visual arms

1. Scaffold the three isolated visual arms under `videos/<slug>/visual_candidates/`:

	```sh
	explainer visual-candidates <slug>
	```

	This creates three folders and symlinks `voice/` in each arm to `videos/<slug>/voice` when present so all arms reuse the exact same cached audio clips and Whisper word timings without redundant TTS calls:
	- `videos/<slug>/visual_candidates/01_geometric_minimal/scene.py`
	- `videos/<slug>/visual_candidates/02_physical_simulation/scene.py`
	- `videos/<slug>/visual_candidates/03_spatial_diagram/scene.py`

2. Ensure `breeze-voice-server` is running once before the first arm runs, or pre-synthesize the locked script in `videos/<slug>/voice/` so parallel visual arms render offline with zero GPU contention against Breeze.

## Phase B. Fan out three visual builders

Spawn all three `general` subagents in one message. Give every builder the exact same locked `videos/<slug>/brief.md` (with byte-identical `self.say()` lines), `references/manimgx-api.md`, `references/pedagogy.md`, its exclusive `scene.py` path, and one distinct visual direction:

| Arm folder | Visual direction | Rule |
| :--- | :--- | :--- |
| `01_geometric_minimal` | Geometric and symbolic minimalism | Teach through pure 3Blue1Brown geometry, custom vector symbols, curves, waves, and color-linked `MathTex`. Zero rounded-rectangle text slides. |
| `02_physical_simulation` | Computed simulation and quantitative plots | Compute real numbers, particle counts, trajectories, or live bar and curve plots in Python and drive motion from real data. |
| `03_spatial_diagram` | Continuous spatial world and morphing | Build one evolving visual stage with custom icons, arrows, and smooth `Transform` morphs or zoom transitions so context persists across beats. |

Every visual builder must follow two structural rules before reporting `PASS`:

1. Never leave an empty or header-only stage while speaking. Bring the beat's visual subject onto the stage before `self.say()` or on the first one to three spoken words.
2. Run `explainer visual-audit <arm>/scene.py` and read its own `*.visual_review*.png` tiles to fix every layout overlap, empty opening, and low symbol density warning before finishing.

Each builder returns a five line summary (`PASS` or `ISSUES`, visual style used, `visual-audit` issue count, storyboard PNG paths, `scene.py` path).

## Phase C. Central Feynman visual review (Mode 2)

Spawn one fresh `feynman-reviewer` subagent in **Mode 2 (Visual swarm review)**. Pass it:

- `videos/<slug>/brief.md`
- Every candidate's `explainer visual-audit` output
- The exact paths to every candidate's `*.visual_review*.png` storyboard sheets and `scene.py`

Save the reviewer's returned report verbatim to `videos/<slug>/visual-review.md`.

## Phase D. Graft and render final

1. Copy the winning visual candidate to `videos/<slug>/scene.py`.
2. Graft the reviewer's approved visual elements and fixes by hand so the scene keeps one coherent style.
3. Run `explainer visual-audit videos/<slug>/scene.py` and read the updated `*.visual_review*.png` tiles to confirm zero warnings and zero empty section openings.
4. Run `explainer render videos/<slug>/scene.py` for the final 1080p60 MP4 and `.srt` captions.
