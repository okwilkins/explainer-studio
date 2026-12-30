# Work on a video from the command line

Use these commands to edit the script and render a scene yourself. To have your assistant make the video, [ask for a video in the project folder](../README.md#create-or-edit-a-video).

Run `nix develop` in `explainer-studio`. For command options, run `explainer <command> --help`.

## Create a project for a paper

1. Create the `attention` project.

	```sh
	explainer new attention --title "Which words does the model connect?"
	```

2. Import [*Attention Is All You Need*](https://arxiv.org/abs/1706.03762).

	```sh
	explainer ingest https://arxiv.org/abs/1706.03762 --slug attention
	```

3. Open `videos/attention/source.md` to read the extracted text. Use `brief.md` for the script. The initial `scene.py` draws a sample circle.

## Check what the narrator says

1. Add this example to `videos/attention/brief.md`. Include the lines with the backticks. Keep drawing notes outside the Python blocks.

	````markdown
	```python
	self.say("In Figure 4, which word does '[its]' point to?")
	```

	<!-- stop: predict -->

	```python
	self.say("This arrow points back to '[Law]'.")
	```
	````

2. Print the question without the answer. Give each stop marker a unique name.

	```sh
	explainer narration videos/attention/brief.md --stop predict
	```

3. Omit `--stop predict` to read the whole script. To check just the opening, limit the output to the first five lines:

	```sh
	explainer narration videos/attention/brief.md --through 5
	```

`explainer narration` reads the `self.say()` strings without running Python. The brackets mark animation cues and disappear from the spoken text.

## Compare drafts

- To compare word counts, put Markdown drafts in `videos/attention/candidates/`. Run `explainer candidates attention`.
- To try different drawings with the same recordings, run `explainer visual-candidates attention arrows highlights`. Create a `scene.py` in each new folder under `videos/attention/visual_candidates/`.

## Render and review the video

1. Replace the sample circle in `videos/attention/scene.py` with your animation. Match the script and cues in `brief.md`. Follow the [ManimGX guide](../.agents/skills/explainer-video/references/manimgx-api.md) to time each action.
2. [Start the voice server](setup.md#restart-the-voice-server). Check the layout and the timing of each section. Resolve any errors before you render.

	```sh
	explainer visual-audit videos/attention/scene.py --strict
	explainer inspect videos/attention/scene.py
	explainer beats videos/attention/scene.py
	```

3. Render a draft at 720p and 30 frames per second.

	```sh
	explainer render videos/attention/scene.py --draft
	```

4. Compare the drawings with the captions at the start and one second later. If you renamed the `Explainer` class, use the new name in the MP4 path.

	```sh
	explainer frames videos/attention/Explainer.mp4 0:00,0:01 --captions
	```

	Open each PNG. Read the matching caption under its path in the terminal. The PNG contains only the drawing.

5. Render the final video at 1080p and 60 frames per second.

	```sh
	explainer render videos/attention/scene.py
	```

Find the MP4, SRT captions, and storyboard beside `scene.py`. Keep the `.timeline.json` file beside the MP4 so `explainer beats` can read the section times. Keep `voice/` to reuse recordings when the text and voice settings match.
