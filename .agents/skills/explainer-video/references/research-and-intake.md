# Web research and user intake

Run this stage before writing any storyboard. Do not explain a topic from model memory alone. Search the web for current primary sources, verify numbers and dates, and present clear choices to the user so the video starts on solid ground.

## Step 1. Gather primary sources

1. If the user provides an arXiv ID, URL, PDF path, or codebase path, run `explainer ingest <target> --slug <slug>` and read `videos/<slug>/source.md`.
2. Run targeted web searches for the topic using the active agent client's web search and web fetch tools. Prioritize primary sources:
   - Peer-reviewed papers, textbooks, official specifications, and reference documentation.
   - Current dates, benchmarks, measurements, and version numbers.
   - Real historical context and common misconceptions verified by authoritative explanations.
3. Verify every number or claim you plan to cite. If a claim cannot be verified from a fetched source or computed in Python, cut it or mark it as unverified.

## Step 2. Identify optional side topics

While reading sources, look for two to four adjacent ideas, edge cases, or surprising consequences that the user may not have considered. Filter every candidate side topic through two tests before showing it to the user.

- **Relevance test.** Does this side topic sharpen or illuminate the central mechanism?
- **Overwhelm test.** Can a freshman grasp this side topic in 20 to 40 seconds without losing the main thread?

Drop any side topic that fails either test. Present the surviving two to four candidates to the user as optional add-ons with one sentence explaining what each adds and one sentence noting its runtime cost. Never force side topics into the script without user approval.

## Step 3. Write `videos/<slug>/research.md`

Record all gathered material in `videos/<slug>/research.md` using five sections:

1. **Core verified facts and numbers.** Pair each claim with its source. For papers, identify the original task, how the baseline works, why someone would use it, its cost, the authors' change and their conclusion. Select the simplest experiment that tests the claim. Record the baseline and new values, units, direction of improvement, conditions and limits. Keep results from different experiments separate.
2. **Primary sources.** Title, date, URL or path, and one factual sentence noting what each source establishes.
3. **Common misconceptions.** Two to four plausible wrong guesses a curious listener holds, paired with the concrete fact that breaks each guess.
4. **Optional side topics.** Two to four vetted side branches the user can choose to include or skip.
5. **User scope decisions.** After Step 4, record the user's choices. Give one task the viewer can already attempt and one they should be able to do unaided after watching. State what evidence would justify the answer. For a walkthrough, specify what the user could ask for or correct and why. For a paper, specify a prediction or comparison the viewer could explain.

Under the core facts, answer what the underlying method does, why someone would choose it and how one example works. Identify a familiar starting point for each missing prerequisite. Separate illustrative rules from measured behaviour.

## Step 4. Guide the user through one brief-shaping checkpoint

Show the user a short summary of `videos/<slug>/research.md`, including clickable `file://` links to the packet and the main web sources found. Then ask one short structured question batch using the active agent client's question tool:

1. **Sources and angle.** Ask whether the user wants to add any URLs, papers, code paths, or specific questions beyond the sources already fetched.
2. **Depth and runtime.** Offer concrete choices suited to the topic, such as a focused 2 to 4 minute explanation, a 5 to 8 minute story from base principles, or a 10 to 15 minute deep dive.
3. **Optional side topics.** Let the user pick which of the vetted side topics to include, or skip all of them to keep the story narrow.
4. **Audience and emphasis.** Name a concrete starting point. For example, "I will assume you know how a model predicts the next word and explain why it would run its layers twice." Ask about a prerequisite only if the answer would change the story. A job title alone gives no evidence that someone knows the paper's method.

Record the user's answers under `## User scope decisions` in `videos/<slug>/research.md` before launching Gate 1. Distinguish confirmed knowledge from assumptions. Teach prerequisites for the chosen question even when the user skips all side topics. If time is tight, reduce the number of claims or variants.

If the user explicitly instructs you to run end to end without pausing, record sensible defaults under `## User scope decisions`, include zero unrequested side topics unless one resolves a direct misconception, and proceed straight to Gate 1.
