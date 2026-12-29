# How to build an explanation

## Give the viewer a problem worth solving

Start with a decision the viewer can make. Never invent analogies. Simplify or redraw a sourced analogy only if the relationships hold. Otherwise use a sourced example, a calculation or the mechanism itself.

For an improvement, let the opening stand alone. What does the original method do? Why choose it over a plausible alternative under the same constraint? How does one input become the output? Let the viewer encounter the cost. Run the same example with the change. Interpret the evidence and answer the opening question aloud.

Use those questions to plan. A striking result can come first when it gives viewers a reason to investigate. If the lesson asks them to judge the evidence themselves, keep the verdict back. Spend time on the missing prerequisite. Cut secondary claims first.

## Sanderson: make the next move discoverable

Work backwards from the hardest step. Why would anyone try it? What can the viewer already do? Choose the move that fits:

- **They know the rule.** Which numbers enter the second pass? Show the original input and the first result. Hold both still. Trace the return path in [Gouws and Dehghani's Universal Transformer diagram](https://research.google/blog/moving-beyond-translation-with-the-universal-transformer/) while the weights stay fixed.
- **They lack the rule.** Supply it or work one example. Sanderson gives the viewer two spheres in his [cone proof](https://youtu.be/pQa_tWZmlGs?t=279). Once they know the string test for an ellipse, they can look for the two fixed pins. Asking them to invent the spheres would stall the lesson.
- **Two answers fit.** Change one fact that makes the answers diverge. Before highlighting the winner, give time to trace the difference. Explain why the other answer would work under different conditions. Use a documented misconception when available. Otherwise ask a neutral question.

Let the drawing do some reasoning. Before straightening a ring, identify the edge whose length we know. The other edge is longer. That discrepancy motivates thinner rings. For any transformation, show what stays fixed, what changes and where an approximation loses information. Put a symbol beside its referent once the viewer needs it.

## Feynman: find out what the example actually explains

In [What Is Science?](https://feynman.com/science/what-is-science/), removing "energy" exposes how little a label explains about a windup toy. Open the toy. Show how the spring turns the gear. Try the same deletion on the central term in your script. Restore the term once the viewer can describe the action.

**Test any analogy where it breaks.** Show what the real system does there. Or compare mechanisms directly. Remove the first result in an ordinary loop and the second pass must wait. In [Zhu et al., section 3.2](https://arxiv.org/pdf/2611.34923), both MoLT-KV passes start with the word's original numbers. Only earlier words supply feedback. Try the input "The key is in the attic".

> Erase the entry for "in". When will we first miss it? While processing "in", or when we reach "the"?

Keep "in" current while the viewer decides. Trace the intact paths. Then move to "the". Only now does the path reach the gap. A viewer who sees the empty box can name it. A viewer who anticipates the missing input has used the rule. The missing input alone cannot tell us how the prediction changes.

**Separate the mechanism from the measurement.** Explain what a score means and which direction is better. Compare like conditions, units and scales. Say what other explanation still fits. Two penalties can trade places and leave their average unchanged. Show that swap before interpreting close averages. Label illustrations and distinguish measured results from guarantees. Never ask a viewer to deduce a benchmark from a diagram.

## Choose a figure

What should the viewer be able to trace, compare or predict? Compare the strongest source figures on that task. Identify the feature that makes the answer visible, such as aligned axes or a path that stays in place while one input changes.

Check the source version against the system you are explaining. Check permission for the intended use and keep the required credit. If permission is unclear, explain the verified facts in an independent drawing.

- **Reuse the original** when it is accurate, legible at its largest and smallest planned sizes, and easy to follow in the time available. A crop or a timed highlight can suffice. Keep the scale, legend and relevant context.
- **Redraw in ManimGX** when the layout works but small labels, a poor image or the need to reveal parts in sequence makes the original hard to follow. Recreate the useful grouping, positions and paths. Keep common parts fixed across steps.
- **Adapt** when only part of the figure fits. Name what to keep, what to change and why. Check each change against the target version. Distinguish the adaptation from the source.
- **Draw independently** when no suitable reference is available or the alternatives obscure the point. Record the reason and show the verified mechanism directly.

Before rebuilding a figure, name what the viewer will find easier to see. For example, keep a readable plot of measured results and highlight the two points to compare. If you redraw the plot, use verified data and preserve units, axes and uncertainty. Never guess values from the picture.

## Pair the words and drawing

- Give each important spoken verb a visible subject and action. Say who reads what. Support colour with position, shape or a visible break. Keep the previous state available for a comparison.
- Animate the change a viewer needs to follow. Hold still when they need to count or trace. Let the viewer anticipate the consequence before announcing it. Answer even if they never pause. Save most questions for review.
- Use one focus or a direct comparison. Aim for 40% clear dark space. Delete any mark that contributes no evidence. Keep roles and positions consistent: `PRIMARY` input, `SECONDARY` result, `ACCENT` invariant or probe, `HIGHLIGHT` conflict, `PURPLE` boundary, `MUTED` context.
- Speak to one attentive friend in calm British English. Keep one thought per line, usually 10 to 20 words. Spell out numbers and symbols for speech. Mark the one to four words where each animation belongs. Read the lines together for cause and consequence.
