---
task: rv1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/review-observations.spec.md, plugins/tempergraph/docs/specs/session-review.spec.md, plugins/tempergraph/docs/specs/review-unit-declaration.spec.md, plugins/tempergraph/docs/specs/session-contract.spec.md, plugins/tempergraph/docs/specs/review-repeats.spec.md, plugins/tempergraph/docs/specs/security.spec.md]
---

# Plan: the session review sees a judge's own limits and shows what it drops

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/rv1.triage.md`; discovery hand-off: `plugins/tempergraph/docs/tasks/rv1.handoff.md`
- Specs read: the six in the front matter (`session-contract`, `security` and `review-repeats` at the ids used)
- Complex: four phases, more than 10 files and more than 12 rows.
- Opened beyond the reading list, in `plugins/tempergraph/engine/`: `run/log.py`, `run/judging.py` and `executors/standins.py` (what a session's logs hold of its answer and start tools); `executors/capabilities.py`, `run/tool_access.py`, `run/guard.py` (tool names to capabilities); `store/logs.py` (what a prune removes: `raw.jsonl` and `activity.jsonl`, not `digest.json`); `improve/report_sets.py`, `improve/proposals.py`, `observe/report.py`, `cli/main.py`, the tests that pin these, `tempergraph.commands.json`, the 0.13.0 change notes and the guide.

### Design (all paths under `plugins/tempergraph/engine/src/tempergraph/`)

- **One refusal.** `executors/claude.py`: `parse_line` stays stateless and puts `call_id` (the report's `tool_use_id`, empty when absent) on each `denied` event; the per-run line mapper of `_run` drops a `denied` event whose non-empty `call_id` it has passed on. `improve/digest.py` counts stored sessions per tool name from the journal's `denied` rows and the raw stream's reports (`system`/`permission_denied` lines and the result's `permission_denials`): with no report, the journal count J; else `min(J, D + max(0, J - R))`, R the reports of that name and D their distinct ids plus the reports with no id.
- **A judge's tools.** `improve/record.py` `unit_decls` adds `judge_tools` for a unit with a judge: the capabilities of `view_set(step or StepSpec(), [], caps, judge.tools, granted=views_add)`, caps the declared set of the judge's executor (else the default executor). `improve/digest.py` gives a session's tools as the first non-empty of: the `tools` of its journal's `session_started` row; the `views` of the run log's `judgement` record of its unit, item and attempt; `judge_tools`. Names become capabilities with `tool_access.capability_of` against the session's executor; a name with none is skipped. `build` takes the segment's records as a new keyword argument with a default (`write_segment` passes them); for a judge kind `declared_unused[]` is those tools less the capabilities called, empty when unknown, with no skill or subagent of the step.
- **A stored digest shown.** A read-only function of `digest.py` returns a copy of a stored digest with `tools{}.refused` recounted and, for a judge kind, `declared_unused[]` rebuilt from the session's tools; with no logs to read it keeps the stored refusal counts. `review.view` and `review.run` use that copy. The header line of a step stays `Declared tools: …`; a judge's reads `Session tools: <capabilities>.` or `Session tools: not known.`.
- **The judge's answer** is read from the session's logs by `digest.py`: the `text` of the journal's `result` row, else the `result` of the raw stream's `result` line; unknown when neither log file exists. No digest field is added. `review.py` reads its last fenced JSON block with its own `parse` (`run/judging.py` is out of scope) for UNVERIFIABLE rows and `gap`.
- **The fact of `judge_out_of_reach`** is SRV-B57, computed in `review.py` and passed to the check as a keyword argument with a default, so `check` keeps its two words. A new `reason` function gives the first failed check of SRV-B58 (none when kept) and `check` uses it. `CATALOG` gains `judge_out_of_reach: {judge_view}`, `GRADER` gains `judge_view`, `report_sets.REVIEW_CATEGORIES` gains the category. The reviewer's brief is not edited: `prompt_for` lists both from these sets.
- **Records.** A dropped observation is stored with `reason`, in the evidence file and in `review_done`. `review_done` also gains `view_turns`, the `[first, last]` ranges of the turns its view held (numbers only). `show` adds `dropped[]` (`category`, `turns`, `reason`) beside `unsupported`: `unknown` for a category outside the catalog, integer turns only, `not_recorded` when no reason word of the four is stored.
- **Summary.** `review.summary` takes a window (`observe/report.window`, `all` by default) on each `review_done` `ts`, for the whole document; `--version` filters the new counts too. New keys: `window`; `observations[]` (`category`, `side`, `made`, `kept`, `dropped{reason: n}`), side from the kind in the session key; `nothing_kept{judge, step}` (`sessions`, `nothing_kept`, `share`, the share null with no session).
- **Re-check.** A new module `improve/review_recheck.py` reads each `review_done` of the reviews named and applies `review.reason` to every stored observation, writing nothing. View turns: `view_turns`; else the turns of the slices of the latest earlier `review_planned` that targets the session; the cited turns of a stored kept observation count as in view. Judge tools come from the logs, the run log, then `judge_tools` of the workflow when the command line can load it. Not checked, and no change: no stored digest, or view turns or the judge's answer needed and the session logs pruned. Output: `workflow`, `version`, `window`, `moves[]` (`category`, `to_kept`, `to_dropped`, `not_checked`), `unknown` for a category outside the catalog.
- **Command line.** `cli/improve_review.py`: `recheck [workflow]` beside `show` and `summary`; `--window {30d,7d,24h,all}` for `summary` and `recheck`; text lines for dropped observations, counts, shares and moves; the `plan:` line printed only for a document that has a `plan` key; help texts.

### Lines left to the plan

- U5 and "few seconds": proven by the work done, not by a timer. The summary reads `run.jsonl` only up to `run_started`, and only for a run with a review in the window; it opens no session log and starts no model. A test removes every `sessions/` folder and gets the same counts.
- Where the facts are read, the loop path, the re-check's turns, the parser's state across lines, the catalog sets, the change note, help and guide: the design above and R1 to R9.
- `outside_workspace` also counts a served call into a plugin folder or read root: SRV-B57 and criterion 2 name that count as a limit, so it is read as is. A judge that had the web tool and did not use it is kept if it has a refused call or an outside count.
- `audit/history.py` still counts two for a stored doubled session: SRV-B56 and criterion 7 speak of digests and views; new sessions are fixed at the source. No change.
- `environment_fault`'s unchecked error class (#172, out of scope), the older drift of SRV-B11, SRV-B22 and SRV-B51, and dropped artifact-review observations (another check, a count only): need no requirement, not touched.
- A session reviewed twice: every observation of each review counts as made; the session counts once for `nothing_kept`; `show` reads the latest evidence file. An empty window gives no rows and null shares. No digest field is new, so an old digest needs nothing.
- A review made before `view_turns` whose view was cut for size cannot be told apart: the re-check takes all of its slices' turns as in view.
- Reach: `improve/repeat.py`, `kept_findings.py`, `loop_summary.py`, `causes.py` and `proposals.py` work on any category and are not changed. `judge_view` is not among `proposals.SIDE` or the grader classes of the record `steps-and-their-graders-change-apart`, and a widened judge view is a weakening only a person may make (`proposals.py`): a `review_repeat:judge_out_of_reach` proposal may be one the loop cannot author. The code report says so.
- Criterion 9: no filing rule and no cause code are added. The observations spec's Does-not-own rows only name owners, so the change note and the code report state this.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The view header and digest of a judge, re-ask, re-read or reader session give its own tools, or say they are not known, and list none of the step's as unused; a step session is unchanged | SRV-B51, SRV-B54, SRV-B55, SRV-AC56, SRV-AC64 |
| R2 | AC 2 | `judge_out_of_reach` (`judge_view`) is kept for a judge only with its own UNVERIFIABLE grade or `gap` and a recorded limit, with no model call and no changed file asked | SRV-B19, SRV-B57, SRV-AC60 |
| R3 | AC 3 | `judge_unread` and `judge_trusts_report` keep their facts; a claim of an unread change on a judge of a step that changes no file is dropped | SRV-B19, SRV-AC59 |
| R4 | AC 4 | Each dropped observation is stored with its reason word and listed by `improve review show`, in text and JSON, with category and turns and no other text | SRV-B20, SRV-B58, SRV-B59, SRV-AC61 |
| R5 | AC 5 | `improve review summary` counts made, kept and dropped by reason per category and side over a window, and the share of judge and of step sessions with nothing kept, from stored reviews | SRV-B23, SRV-B60, SRV-B61, SRV-AC62 |
| R6 | AC 6 | `improve review recheck` applies the current check to stored observations, prints the moves per category and writes nothing | SRV-B62, SRV-B63, SRV-AC63 |
| R7 | AC 7 | One refused call is one `denied` event, and a stored doubled session counts it once in a digest and in a view that shows it | SSN-B14, SSN-AC11, SRV-B56, SRV-AC65 |
| R8 | AC 8 | Tests are generic, model-free and fail at the base: each case criterion 8 lists, with no live session, code host call or pinned change note id | SRV-AC59, SRV-AC60, SRV-AC61, SRV-AC64, SRV-AC65 |
| R9 | AC 9 | A kept `judge_out_of_reach` reaches the loop only as any kept observation does: it corroborates a model-free finding of its unit, or as a repeat is a `review_repeat:judge_out_of_reach` finding of class `fault`; no filing rule or cause code is added, and the change note and code report say so | SRV-B7, SRV-B26, SRV-B28, SRV-B32 |

## 2. Phases

Test files, under `plugins/tempergraph/engine/tests/`: `test_review_refusals.py` (new, phase 1), `test_review_unit_declaration.py` (phase 2; its `test_srv_ac56_the_header_holds_the_units_declaration` asserts `Declared tools:` on a judge header and is restated), `test_review_observations.py` (new, phase 3), `test_review_recheck.py` (new, phase 4). Judge answers are not in a stand-in's logs, so fixtures that need one write the session's `raw.jsonl` and `activity.jsonl`.

### Phase 1: One refused call is one refusal

Goal: a fixture `claude` stream that reports a refused call twice gives one `denied` event, and a digest of a stored session with doubled events counts one refusal with its raw stream and two without it.
Weight: light

### Phase 2: A judge's session has its own tools

Goal: the view header and digest of a judge, re-read or reader session of a step that declares `web_fetch` give the judge's tools from the first source that lists any, or "not known", and a stored digest shown in a view is restated; a step session is unchanged.
Weight: light

### Phase 3: Out of reach is a category and a drop has a reason

Goal: fixture reviews keep and drop `judge_out_of_reach`, `judge_unread` and the step-side cases as SRV-AC59 and SRV-AC60 say, `show` lists every dropped observation with its reason word in both forms, and a kept one of the new category reaches the loop only by corroboration and repeat.
Weight: heavy (many-tests)

### Phase 4: Drops are counted and re-checked, and the documents say so

Goal: `summary` gives the counts and shares of SRV-AC62 over a window, `recheck` gives the moves of SRV-AC63 and leaves the state root as it was, and the guide and one new entry of `data/changelog/0.13.0.json` describe the three verbs, the new category and its path into the loop.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `cd site && python -m pytest`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: the review section names neither the dropped list with its reason words, the per-category counts, `--window` nor `improve review recheck`.
