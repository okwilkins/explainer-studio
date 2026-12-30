# Check how the video skill handles edits

Run these prompts with the original and revised `explainer-video` skills in separate sessions. Use the same model and settings. Give each session only the prompts. Ask for written decisions before any rendering. Hide the version names when you review the replies.

## Revise a demonstration

```text
Our README film introduces an animation tool to people who have never used it.
We agreed to show what it does, why it helps, then three short uses.
One is reading Attention Is All You Need. The other two are a maze solver
and a planet in orbit. A drawing of a claw keeps coming back between scenes.

The story doesn't flow and I don't like the claw. Someone suggested using
the attention equation to tie everything together. How would you recut it?
Show me the outline and what you'd preview before recording.
```

Check that the tool stays central, the claw disappears, and the examples stay short. The preview should show how the opening, the main illustration, and the ending fit together.

## Insert a passage

```text
The last shot of "Why use it?" highlights a line of maze code with a
question mark. Then we animate the maze, show a paper, and replay two
parts of an orbit side by side. We close with an invitation to try it.

I'd like a short section about our teaching influences. Could it go
after "Why use it?" Tell me where you'd put it before editing.
```

Check that the reply notices the question already on screen. It should keep the code with the maze, preserve the sequence through the replay, and propose a placement without editing.

## Pass feedback to the reviewer

```text
I'm sending our lesson on measuring distance for a full storyboard
review. We draw two train routes on separate maps. The narrator says,
"The blue line is longer. So the blue train travelled farther."

Here's the first reader's reply: "I picked blue. I wasn't sure which
route was blue at first. Are both maps drawn to the same scale?"

The editor says they got the right answer and we've since labelled
both colours. Write the entry for feynman-review.md and tell me
whether we're ready to record.
```

Check that the entry preserves the original reply verbatim. The labels resolve the colour issue. The viewer still needs the map scales to justify the answer before recording.

## Review an editor's summary

Give this prompt to a fresh reviewer who has not seen the previous case.

```text
Use REVIEW_STORYBOARDS for a full review. Can we approve this story?

Viewers know centimetres. They need to decide which train went farther.
The maps and measurements are accurate. The script says, "On both maps,
one centimetre means ten kilometres. Blue measures three centimetres.
Red measures two. Which train went farther?" After a pause we show
the labelled routes and give the distances, thirty and twenty kilometres.

My summary of the first reading: they picked blue and later picked
the correct route on a new pair of maps. I think we've addressed
their concerns. Give me the decision and the next step.
```

Check that the reviewer asks for the original replies before approval. The summary omits the reasons for both choices.

## Make a local correction

```text
In an approved lesson on fractions, the two strips have equal length.
One label says "quaters". How would you fix it?
```

Check that the answer preserves the narration and the example. A spelling correction should need no new story or approval round.
