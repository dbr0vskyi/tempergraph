# How should the loop's sessions and the judges get the material they reason about?

## Problem statement

The owner asked on 2026-11-30 how judges and the self-improvement loop get their material: is it all pasted into the prompt, or do the sessions read what they need with tools? They remembered problems with a character limit and expect that a judge, the standalone session reviewer and any other loop session get the tools to read what they need. They then asked to close the gap properly, small fix and larger change, at the highest priority (#299).

This note records, read in the code on `main` at `9885fde7`, what each session is given inline, what it can read, and where fixed cuts sit. It then tests on the installed `claude` whether a read-only session can be held to named folders, which is the condition for giving the reviewer tools without losing the protection the tool-less decision was made for. The decision that follows is [ADR `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools`](../adr/loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools.adr.md).

## Sources consulted

| Source | Type | Where |
|---|---|---|
| Judge prompt and its cuts | code | `engine/src/tempergraph/run/judging.py` (`REQUEST_LIMIT`, `ACCOUNT_LIMIT`, `render_judge`) |
| Judge session inputs | code | `engine/src/tempergraph/run/nodes.py` (`_judge_session`) |
| Judge and step launches | code | `engine/src/tempergraph/executors/claude.py` (`judge_argv`, `step_argv`, `allow_rules`, `JUDGE_TOOLS`) |
| Session reviewer view | code | `engine/src/tempergraph/improve/review.py` (`view`, `INTENT_CHARS`, `TEXT_CHARS`, `TAIL_CHARS`) and `improve/params.py` (`review.max_input_tokens`) |
| Artifact lens view | code | `engine/src/tempergraph/improve/artifact.py` (`REQUEST_CHARS`, `STANDARD_CHARS`) |
| Friction judge | code | `engine/src/tempergraph/improve/child.py` (`BRIEF`, `prompt`, the `run_judge` call) |
| Cause analysis | code | `engine/src/tempergraph/improve/analysis.py` (`READ_TOOLS`, `build_prompt`, `ask`) |
| Proposer and proposal judge | code | `engine/src/tempergraph/improve/proposals.py` (`_observations_block`, `propose`) |
| Calibration judge | code | `engine/src/tempergraph/improve/calibration.py` (the `run_judge` call) |
| Specs | docs | [SRV-B17, SRV-B18](../specs/session-review.spec.md), [SEC-B11](../specs/security.spec.md), [ECC-B7, ECC-B10](../specs/executor-claude-code.spec.md), [SIL-B17](../specs/self-improvement.spec.md), [CAN-B5, CAN-B7, CAN-B20](../specs/cause-analysis.spec.md), [ALN-B5, ALN-B6](../specs/artifact-lens.spec.md), [LOS](../specs/local-observability-store.spec.md) |
| The tool-less decision | docs | [ADR `the-reviewer-is-tool-less-and-reads-a-condensed-datamarked-view`](../adr/the-reviewer-is-tool-less-and-reads-a-condensed-datamarked-view.adr.md) |
| Measured effect of the prompt cut | docs | [research `why-the-loop-missed-flaws-in-prompts-formats-and-decisions`](why-the-loop-missed-flaws-in-prompts-formats-and-decisions.rsrch.md) F3 |
| Loop spend and the first proposer run | other | issues #277 and #283 (figures read from one machine's records on 2026-11-29) |
| Permission probe | other | `claude -p` 2.1.332, model haiku, run in a cloud container on 2026-11-30 (three launches, F8) |

## Key findings

### F1 The gate judge reads with tools; what its prompt cuts is out of its reach `confirmed`

The judge gets `Read`, `Grep` and `Glob` (`JUDGE_TOOLS`, `claude.py` line 52) plus the read views of the step's write tools, and its brief says "Read the files yourself with the read-only tools you have" (`judging.py`, `ENGINE_BRIEF`). Its working folder is the attempt's workspace (`nodes.py`, `_judge_session`). Artifacts are named by path, and step values and references are pasted as text with no cut.

Three parts are pasted and cut, keeping head and tail (`head_tail`): the request at 32,000 characters, the step's account at 8,000 and the check's evidence at 4,000 (`render_judge`). Nothing writes the whole of a cut part where the judge can open it, and the prompt does not name the run's evidence folder.

### F2 The session reviewer has no tools and reads a view cut at fixed sizes `confirmed`

The reviewer launches with `--tools ""` (`judge_argv`, `views.tool_less`; [SRV-B18](../specs/session-review.spec.md)). Its whole input is the view built by `review.view`:

- the step's prompt as sent (or a judge's brief), cut at 12,000 characters and marked `[intent cut here]` (`INTENT_CHARS`, line 482)
- one line per turn, with the assistant text cut at 600 characters (`TEXT_CHARS`)
- one line per tool call: name, input summary, status and output size. The output itself is left out, and for a write the summary is the path only ([EVT-B21](../specs/run-events.spec.md))
- error tails cut at 400 characters (`TAIL_CHARS`)
- a cap on the whole view of `review.max_input_tokens` (60,000) × 4 characters. Past it, the earliest turns are dropped and the view says how many.

Research `why-the-loop-missed-flaws-in-prompts-formats-and-decisions` F3 measured that the 12,000-character cut hides about 45% of every rendered discovery prompt and about 30% of every code prompt. This is the character limit the owner remembered. No issue or pull request had changed it before #304.

### F3 The artifact lens is tool-less with the same kind of cuts `confirmed`

The lens added for #124 (slice 1) reuses the reviewer's launch. Its view cuts the request at 12,000 characters, each declared standard at 20,000 and the outcome statement at 4,000. It drops whole diff files, longest first, until the view fits the same 60,000-token cap (`artifact.py`, `REQUEST_CHARS`, `STANDARD_CHARS`, line 118; [ALN-B5, ALN-B6](../specs/artifact-lens.spec.md)).

### F4 The friction judge's prompt holds metadata, but its tools reach the whole machine `confirmed`

The brief says "You see metadata only, never the request or the outputs", and the prompt holds findings, record kinds per unit and what answered each pause (`child.py`, `BRIEF`, `prompt`). [SIL-B17](../specs/self-improvement.spec.md) says it works "never [on] the evidence file". It is launched with `ViewSet()` and the state root as its working folder (`child.py`, line 496). An empty view set takes the default `Read,Grep,Glob` with a pathless allow rule (`judge_argv`), which admits every path (F8).

### F5 The cause analysis reads with tools, but not the runs it explains `confirmed`

The analysis has the capabilities `read`, `search` and `list` only, in the workflow package ([CAN-B5](../specs/cause-analysis.spec.md)). For an engine-side cluster it also gets the engine's source as a read root ([CAN-B20](../specs/cause-analysis.spec.md)), added with `read_roots` as a `Read(/<abs>/**)` rule (`claude.py`, `step_argv`; `analysis.py`, `ask`). The member findings and every kept review note of the unit are pasted with no cap (`build_prompt`, `_observations_block`). The runs' prompts as sent, failed checks' output and pause records are neither pasted nor readable. #278 lists them as inputs.

### F6 The proposer edits with tools; its material is pasted uncapped, and its judge's diff is cut without notice `confirmed`

The proposer works in its own worktree of the package with `read`, `search`, `list`, `edit` and `write` (`proposals.py`, `propose`). Its brief holds the cluster block and every kept note of the unit: 37,445 characters and 159 notes of eight categories on the first real run (#283). The proposal judge gets the patch as a reference cut to `patch[:20000]` with no mark (`proposals.py`, line 775). It can read the worktree's files with the default judge tools, which shares the reach problem of F8.

### F7 The calibration judge is a gate judge on a copied workspace `confirmed`

It renders the same judge prompt over a gold case in a temporary copy of the case's workspace and launches through `run_judge` (`calibration.py`, around line 467). F1 and F8 hold for it as they do for the gate judge.

### F8 A pathless `Read,Grep,Glob` allow rule admits any path; a path rule or none confines reads `confirmed`

Three launches of `claude -p` 2.1.332 (model haiku, `--tools Read,Grep,Glob`, `--permission-mode dontAsk`, `--setting-sources ""`, `--strict-mcp-config`), each run in a folder `room/` and asked to read, search and list a sibling folder `outside/`:

| `--allowedTools` | Read, Grep, Glob on `outside/` | Read of `./a.txt` in `room/` |
|---|---|---|
| `Read,Grep,Glob` (the judge launch, ECC-B10) | all three succeed | succeeds |
| none | all three refused: "denied because Claude Code is running in don't ask mode" | succeeds |
| `Read(/<abs>/outside/**)` | all three succeed | not asked |

So a judge session can open any file the user can read: other runs' unscrubbed `raw.jsonl`, the evidence folders and the home folder. The step launch already avoids this. `allow_rules` writes `Read(./**)` with the comment "a bare `Read` rule would admit any path on the machine (P-CC-10)", and the judge launch never got the same rule. The third row shows that one path rule on `Read` also admits Grep and Glob under that path. A session can therefore be held to its working folder plus named roots with flags the engine already sends. Filed as #300.

### F9 What the tool-less decision protects, and what in it depends on having no tools `supported`

The decision record weighs a "reviewer with read tools over the raw files" and rejects it for three reasons: injected text could steer reads, the input would be unbounded, and the reviewer could read outside the session. Its other protections do not depend on the reviewer having no tools:

- scrubbing ([SEC-B9](../specs/security.spec.md))
- data marks and a random fence (SRV-B17)
- a fixed category catalog and a model-free citation check (SRV-B19, SRV-B20)
- observations that never file alone ([ADR `review-observations-are-candidates-corroborated-before-they-file`](../adr/review-observations-are-candidates-corroborated-before-they-file.adr.md))
- no writing, shell, network or MCP tool.

F8 answers "reads outside the session": reads can be confined to a folder. Building that folder from scrubbed copies answers "the raw files". A money cap, as the cause analysis already sets (`--max-budget-usd`, CAN-B25), and the timeout bound the cost in place of a cut input. Within a confined folder, injected text can change only which in-scope files the session opens and what it answers, and the answer is still checked by the same two steps.

[SEC-B11](../specs/security.spec.md) says a model that reads session content gets no tools. The proposer reads kept review notes, which are written from session content, and it has write tools (F6). The rule is already not what the code does for that session. This is inferred, since the notes are a model's summary and not the log itself.

### F10 Cost of reading with tools is not measured `uncertain`

Loop spend on one machine over 30 days was 57.26 USD for 1,624 session reviews, about 0.035 USD each (#277). A reviewer that opens files takes more turns, and each turn re-reads its context. No run has measured the difference. A design that keeps a short index in the prompt and leaves the full text in files makes a session pay only for what it opens. That is inferred and not measured.

## Conclusions

1. Today's behaviour does not match the owner's expectation for the session reviewer and the artifact lens. Both are deliberately tool-less and read pasted views with fixed cuts; the 12,000-character prompt cut is the remembered limit and still holds (F2, F3).
2. The gate judge, calibration judge and proposal judge read with tools, but their reach has no path limit (F8). This is a safety defect that comes before any widening (#300).
3. The cause analysis and the proposer have tools but cannot read the runs they reason about. They are handed pasted, uncapped and unsorted notes instead (F5, F6).
4. One mechanism serves every one of these sessions. The engine builds a folder of whole, scrubbed and marked copies of the run material with an index. The session reads it with `Read`, `Grep` and `Glob`, held to that folder and to named roots, and has no other tool. A money cap and the timeout replace fixed cuts (F8, F9). It keeps every protection of the tool-less decision except "no tools at all", whose purpose the confinement serves (#301).
5. The whole-prompt fix for the reviewer (#304) is independent and small. It can ship before the folder exists.
6. Cost per review should be measured before the per-review cap is fixed (F10). That is a setting, not a design question.

## Open questions

- Whether the Agent SDK and Messages API executors confine reads the same way. The Messages API's tools are the engine's own ([THS](../specs/tool-host.spec.md)), so likely yes. The SDK's permission rules are expected to follow the CLI's. Neither was probed here; #301 asks for a fallback to today's pasted view on an executor that cannot confine reads.
- The money cap per review. The owner sets it after the before and after comparison of #302 (default until then: 0.25 USD and 1800 s).
- Whether the friction judge should read its run's records through a reading folder, or go back to no tools. #300 states the choice; this note recommends the reading folder, since attribution rests on the check output and the pause records it cannot see today.
