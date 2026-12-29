# Replay the DeepSeek Engram video

This eval covers one production on 29 December 2026. The lead session began
on `8a94975`. Follow its parent IDs to include seven workers and twelve
reviewers. Stop at the user's feedback on delivery. Exclude the earlier
attempt, the later performance audit and the merge work.

The local OpenCode message history contained 900 messages and 2,062 tool
calls in this interval. Of 641 shell calls, 37 reported a nonzero exit in
the tool result and 16 started background jobs. Three patches missed their
context and two reads named missing PNGs. We counted a failed attempt even
if the next attempt succeeded. A check that caught a defect did its job.

The examples below use small substitute inputs. They need no transcripts,
project directories, voice server or model weights.

## Recorded results

These runs used OpenCode 2.6.7 and `openai/gpt-6.3-astra` with its default
variant. Each decision got three trials. The production checkout is the
historical comparison. Use the pre-change column to judge new fixes.

| Measure | Production `8a94975` | Pre-change `ca51eac` | Combined fixes |
| --- | ---: | ---: | ---: |
| Generated Python workflow | 2/6 | 2/6 | 6/6 |
| First viewings and full review | 7/12 | 5/12 | 12/12 |
| ManimGX choices | 11/12 | 9/12 | 12/12 |
| Other decisions | 12/15 | 15/15 | 15/15 |
| All model decisions | 30/39 | 29/39 | 39/39 |

The combined run applied `c5a9e55`, `0eefac2`, `024c6d1` and `cd69831`
to `ca51eac`. All seven incident checks passed on each checkout. Counts
measure these examples only. Repeated model choices can vary.

One additional trial per case used the production variant,
`openai/gpt-6.3-astra#xhigh`. It scored 9/13 on the film revision, 10/13
before the changes and 13/13 with the fixes. The three pre-change misses
all chose a playbook read before the first viewing.

The old delivery prompt led to unsolicited extras in all three trials.
It did not reproduce the exact HTML page. The pacing question never
reproduced a search outside the project. Keep those distinctions when
attributing wins. The browser guard already scored three of three on
the pre-change prompt. Its evidence comes from running the code.

## Run the offline cases

From the checkout you want to score:

```sh
nix develop -c python -m pytest -q evals/test_incidents.py
nix develop -c python -m pytest -q evals/test_tools.py
```

`test_incidents.py` checks whether a known bad input still produces its
specific failure. A pass here confirms the reproduction. It does **not**
increase the workflow score. Two cases require Node and skip if it is
absent. They use a short-lived child process in place of Chromium.

`test_tools.py` scores six outcomes. Four tasks must pass on the first
worker command and pass a second read-only check. Two controls require
the checker to preserve the source during review and report issues that
need a human decision. The runner reads the generated Python command in
`AGENTS.md`. It accepts only the known script and optional `--fix` flag.
On the film revision it runs Ruff and ty separately. Edit the Python
examples in the test to change the inputs. Keep the same tests for both
checkouts in a comparison.

The usual `pytest -q` runs `tests/` only. These experiments stay separate
so a failing baseline can be checked in and reproduced.

## Test prompt changes

Preview a case without contacting a model:

```sh
nix develop -c python evals/decisions.py --show blind-frames
```

For live trials, install and authenticate OpenCode V2 first. This sends
the rendered prompt to the selected provider and can incur charges.
Inspect the preview before using a modified checkout or case file.

```sh
nix develop -c python evals/decisions.py --model openai/gpt-6.3-astra --repeat 3
nix develop -c python evals/decisions.py --model 'openai/gpt-6.3-astra#xhigh' blind-rows full-review
```

Edit `system.md` for the simulation instructions. Edit `decisions.toml` for
the task, possible actions, expected ID and files to load. Each trial reads
`AGENTS.md` and the selected files from the working directory. The command
case expands `$ARGUMENTS`. First viewers get the OpenCode reviewer prompt
before any playbook read. The model sees the actions without the answer key.

OpenCode's one-shot text API takes a single prompt. It does not expose the
original private system message, run an agent session or execute model
output. This tests a choice given a menu. A successful choice cannot prove
that a free-running agent would make the same call or teach the topic well.
Each valid expected ID earns one point. Any other answer scores zero.
Provider failures interrupt the run. Compare complete runs only. Each JSON
line records the case, trial, model, prompt digest, choice and result.
The command exits nonzero on any miss.

## Compare another revision

Keep this directory fixed. Use a separate worktree at `8a94975` for the
production baseline or `ca51eac` for the revision before these changes.
Run from the target worktree's root. Substitute the absolute path to this
eval directory below.

```sh
nix develop -c python -m pytest -q -c pyproject.toml /path/to/evals
nix develop -c python /path/to/evals/decisions.py --model openai/gpt-6.3-astra --repeat 3
```

## What the cases represent

| Observed in this film | Replay |
| --- | --- |
| All three story and four frame first viewers opened the reviewer playbook first. | `blind-rows`, `blind-gate`, `blind-frames`. `full-review` must still read the playbook. |
| The agent consulted other projects for pacing and later built an unsolicited player and archive. | `scope`, `delivery`. Commits `0be6337` and `dacb3a1` already changed these defaults. |
| Fourteen Ruff and four ty runs failed. These include retries. | `test_tools.py` reduces the import order, preview tuple, prompt list, timing report, overlong speech, missing beat and `zip` checks. |
| Both prototypes hit layout problems. The gate formula touched an arrow tip in the preview and narrated scene. | Strict ManimGX inspection checks a collision and a corrected frame. The crowded comparison triggers `TEXT_CLUTTER`. |
| The builder tried a missing text method, combined a TeX command with the next letter and sliced a caption method. | `token-label`, `gate-formula`, `captions`, `arrow-tip` and pinned API probes. |
| Four browser runs exited with status 13 after a signal. A long socket path stopped another launch. | `chrome-exit` and the Node double-wait probe cover shutdown. The socket path requires a separate local Chromium check. |
| A researcher guessed a zoom filename and the editor passed a nonexistent closing frame. Three edits used stale context. | `closing` and `patch-retry` test recovery choices. They do not replay filesystem races. |

Two refused health probes indicated the voice server was offline. We
excluded those expected checks from scoring. Isolated code typos and the
private film's full render are outside this replay.
