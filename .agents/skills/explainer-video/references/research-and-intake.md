# Gate 0. Choose the question

Run `explainer new <slug> --title "<Title>"`. Paths below are relative to `videos/<slug>/`. For a supplied paper, PDF or codebase run `explainer ingest <target> --slug <slug>` and read `source.md`.

## Plan the searches

Give `feynman-reviewer` in `PLAN_RESEARCH_SWARM` mode the request, audience assumptions, constraints and any `source.md`. Save its reply as `research-plan.md`. Keep technical verification and the search for how experts teach the hardest step independent.

## Search in parallel

Launch all planned workers together before reading any results. Give each a self-contained brief with the topic, audience, relevant source paths, assigned question, search strategy, evidence needed and exclusive `research/<name>.md` path. Only the orchestrator edits `research.md`. If agents are unavailable, disclose that and run the planned searches yourself.

Each worker searches beyond the supplied material. Open the originals. Record what each source establishes, its author, URL and timestamp, page or section. For local code cite the revision, file and lines. For teaching examples, trace how the educator introduces the problem, demonstrates the mechanism and lets the viewer predict a consequence. Never invent a spoken or visual analogy. Return the path, key finding, conflicting evidence and any gaps. Distinguish an unsuccessful search from a source you couldn't access.

## Check and combine

Collect every result. Compare the reports with the plan. Retry missing work or incomplete citations once with a different search. Record remaining gaps. Count copies of one source once. Reopen the original passages and figures behind every retained claim and example. Check dates, versions and measurement conditions. Recalculate numbers in Python. Resolve disagreements against primary evidence. Omit unsupported claims. If the central question remains unresolved, narrow it to what the evidence supports or report the blocker before drafting.

Keep `research.md` short. Use these headings:

- **Coverage and gaps.** Link the plan and reports. State what each search settled and what remains uncertain.
- **Core verified facts and numbers.** Pair each claim with a source location or calculation. Trace one example through the baseline, its purpose, cost and proposed change. For measurements record the comparison, units, conditions and limits. Separate experiments and label toy rules.
- **Primary sources.** Link each source and say what it establishes.
- **Teaching sources.** Record the strongest examples and how the author introduces them. Cite the author, URL and timestamp, page or section. Verify each analogy in the original. Include a short excerpt or describe the figure. Explain what corresponds and where it fails. If none fits, record a direct demonstration.
- **Common misconceptions.** What plausible shortcut could give the right answer here for the wrong reason? Identify the smallest change that distinguishes the two explanations. Mark guesses about viewers as assumptions.
- **Optional side topics.** Offer only verified additions that sharpen the question. Give the time cost. Leave out unrequested tangents.
- **User scope decisions.** Name something the audience can already do, what they should work out unaided afterwards and what would justify their answer. A procedure calls for a next action. A mechanism calls for a consequence. A disputed claim calls for evidence that could change a judgment.

Show one summary with the packet, main sources, strongest teaching example and gaps. Ask one batch about unresolved choices of audience, sources, depth, runtime and optional topics. Record answers or authorised defaults. Keep prerequisites in scope even when the user declines extras.
