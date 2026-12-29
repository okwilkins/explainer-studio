# Gate 0. Choose the question

Run `explainer new <slug> --title "<Title>"`. Paths below are relative to `videos/<slug>/`. For a supplied paper, PDF or codebase run `explainer ingest <target> --slug <slug>` and read `source.md`.

## Plan the searches

Give `feynman-reviewer` in `PLAN_RESEARCH_SWARM` mode the request, audience assumptions, constraints and any `source.md`. Save its reply as `research-plan.md`. Keep technical verification and the search for how experts teach the hardest step independent.

## Search in parallel

Launch all planned workers together before reading any results. Give each a self-contained brief with the topic, audience, relevant source paths, assigned question, search strategy, evidence needed and exclusive `research/<name>.md` path. Include the inspection steps below and "Choose a figure" in `pedagogy.md`. Only the orchestrator edits `research.md`. If agents are unavailable, disclose that and run the planned searches yourself.

Each worker searches beyond the supplied material. Open the originals. Record what each source establishes, its author, URL and timestamp, page or section. For local code cite the revision, file and lines. For teaching examples, trace how the educator introduces the problem, demonstrates the mechanism and lets the viewer predict a consequence. Never invent a spoken or visual analogy. Return the path, key finding, conflicting evidence and any gaps. Distinguish an unsuccessful search from a source you couldn't access.

Write each finding once. Use a short entry with the claim, evidence location and limit. Group claims that share a source. Link the saved calculation or figure beside the entry. Skip search diaries and paper summaries. Give each calculation one owner. The orchestrator can check it against the original inputs while the remaining searches run.

## Inspect figures before choosing examples

Search for how experts draw each difficult step, including explanations that use a different example. Look at promising figures in the supplied material and outside sources before narrowing the list. A caption or the text in `source.md` cannot establish what the viewer sees.

- Open the illustrated PDF page. Zoom into the relevant panel. Check for scalable artwork or a better original before judging a thumbnail. For example, `pdftocairo -png -singlefile -f 3 -l 3 -r 180 paper.pdf page3` renders page 3 for inspection. `pdfimages -list paper.pdf` lists embedded bitmaps and can miss drawings made of paths.
- View the rendered web page, including inline SVG and charts drawn by scripts. For an interactive lesson or video, inspect the states before and after the critical change. Record the controls or timestamps.
- If you cannot see the figure, mark it visually unverified and try another source. Keep any independently verified facts separate.

In the worker report, link each useful view and describe what its layout lets the viewer work out. Apply "Choose a figure" in `pedagogy.md` and record the recommendation. Identify any permission or credit requirements. For read-only reviewers, point to a local PDF page or save permitted images under `research/<name>/`.

### Inspect an interactive figure with a local browser

If you launch Chromium, give each worker a fresh temporary profile. Keep the browser's `TMPDIR` short. A deep project path can exceed the Unix socket limit before the page loads. Use the shell's temporary directory for browser state and save the evidence under `research/<name>/`.

If a Node probe closes the browser through its control connection, the child can exit on a signal before cleanup. `exitCode` then stays null. Check both fields before waiting, or the probe can wait for a second exit and finish with status 13.

```js
if (browser.exitCode === null && browser.signalCode === null) {
  const exited = once(browser, "exit")
  browser.kill("SIGTERM")
  await exited
}
```

Import `once` from `node:events`. Confirm that each saved view opens at the exact path you give the reviewer.

## Check and combine

Collect every result. Compare the reports with the plan. Retry missing work or incomplete citations once with a different search. Record remaining gaps. Count copies of one source once. Open the strongest visual candidates before choosing examples. Reopen the original passages and figures behind every retained claim and example. Check dates, versions and measurement conditions. Recalculate numbers in Python. Resolve disagreements against primary evidence. Omit unsupported claims. If the central question remains unresolved, narrow it to what the evidence supports or report the blocker before drafting.

Write `research.md` once after checking the reports. Include the facts, source locations and figure choices needed to draft the story. Link to the worker's entry for supporting detail. Record later changes beside the affected claim. Use these headings:

- **Coverage and gaps.** Link the plan and reports. State what each search settled and what remains uncertain.
- **Core verified facts and numbers.** Pair each claim with a source location or calculation. Trace one example through the baseline, its purpose, cost and proposed change. For measurements record the comparison, units, conditions and limits. Separate experiments and label toy rules.
- **Primary sources.** Link each source and say what it establishes.
- **Teaching sources.** Record the strongest examples and how the author introduces them. Cite the author, URL and timestamp, page or section. Verify each analogy in the original. Include a short excerpt or link the inspected figure. Explain what corresponds and where it fails. If none fits, record a direct demonstration.
- **Figures.** Compare the strongest inspected candidates for each difficult step. Write a short figure note for the preferred one. Link the original and any local view. Identify the page and panel, timestamp or interaction state. Describe the visible relationship. Recommend reuse, redraw or adaptation. Record the reason, required changes and credit. If none fits, use the note to explain why the step needs an independent drawing.
- **Common misconceptions.** What plausible shortcut could give the right answer here for the wrong reason? Identify the smallest change that distinguishes the two explanations. Mark guesses about viewers as assumptions.
- **Optional side topics.** Offer only verified additions that sharpen the question. Give the time cost. Leave out unrequested tangents.
- **User scope decisions.** Name something the audience can already do, what they should work out unaided afterwards and what would justify their answer. A procedure calls for a next action. A mechanism calls for a consequence. A disputed claim calls for evidence that could change a judgment.

Check that the planner, builders and full reviewers can open the selected views. If you cannot share a view, record the limit and do the comparison yourself. Show one summary with the packet, main sources, strongest teaching example, linked figures and gaps. Ask one batch about unresolved choices of audience, sources, depth, runtime and optional topics. Record answers or authorised defaults. Keep prerequisites in scope even when the user declines extras.
