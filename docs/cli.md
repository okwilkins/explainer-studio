# Working with video files

To make a video by asking your assistant, [start here](../README.md#create-or-edit-a-video). Use the commands below to work on the underlying files yourself.

Run `nix develop` in the project folder. Use `explainer --help` to list commands and `explainer <command> --help` for options.

## Start a project

```sh
explainer new attention --title "Which words does the model connect?"
explainer ingest https://arxiv.org/abs/1706.03762 --slug attention
```

`new` creates `videos/attention/` with a brief template, research notes and a sample scene. `ingest` extracts the paper into `source.md` and `source.json`. You or your assistant still need to write the script and replace the sample scene.

## Check the script

Add the following example to `videos/attention/brief.md`, including the Python fences. Write drawing notes outside the fences.

````markdown
```python
self.say("In Figure 4, which word does '[its]' point to?")
```

<!-- stop: predict -->

```python
self.say("This arrow points back to '[Law]'.")
```
````

```sh
explainer narration videos/attention/brief.md --stop predict
explainer narration videos/attention/brief.md --through 5
```

The first command prints only the question. The second prints up to five lines. Omit the options to read the whole script. `narration` strips cue brackets and reads literal `self.say()` strings without executing Python. Each stop name must be unique.

To compare drafts, put Markdown files in `videos/attention/candidates/` and run `explainer candidates attention`. It lists existing drafts and counts their spoken words. To prepare two drawing folders with a shared voice cache, run `explainer visual-candidates attention arrows highlights`.

## Check a scene and render it

Write the animation in `videos/attention/scene.py`. Match the spoken text and cues in the brief. The [ManimGX guide](../.agents/skills/explainer-video/references/manimgx-api.md) explains how to link actions to words.

With the [voice server running](setup.md#start-another-session), check the scene and render a draft:

```sh
explainer visual-audit videos/attention/scene.py --strict
explainer inspect videos/attention/scene.py
explainer beats videos/attention/scene.py
explainer render videos/attention/scene.py --draft
```

The draft runs at 720p30. For a scene class named `Explainer`, inspect two frames and their captions:

```sh
explainer frames videos/attention/Explainer.mp4 0:00,0:01 --captions
```

`frames` prints the matching SRT cue under each PNG path. Open the PNG to check that the drawing matches the words. The image itself has no subtitles.

After review, render at 1080p60:

```sh
explainer render videos/attention/scene.py
```

The MP4, SRT captions and storyboard sit beside `scene.py`. Keep the `.timeline.json` file with the MP4 so `explainer beats` can read the recorded section times. Keep `voice/` to reuse recordings when the text and voice settings match.

## How Studio reviews a video

The [teaching guide](../.agents/skills/explainer-video/references/pedagogy.md) draws on 3Blue1Brown and Richard Feynman. Can the viewer work out the next step from the drawing? Can they explain it in plain language?

The [skill](../.agents/skills/explainer-video/SKILL.md#make-a-film) asks you to choose the audience and scope after research, approve the story, then review the narration and silent previews together. You can ask for an uninterrupted run to skip those pauses. The assistant still checks the sources, drawings and narrated draft before the final render.
