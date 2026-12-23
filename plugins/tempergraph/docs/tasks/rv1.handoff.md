# Hand-off: rv1

## Problem

The session review describes a judge's session with the step's tools, drops the finding that a judge could not reach what a grade rests on (the only category the reviewer had for it needs a changed file), and shows no dropped observation. One refused call also counts twice in a digest. The task asks for the judge's own tools, one new judge-side category, reason words, counts across runs, a re-check verb and one refusal per call, all generic engine rules (issue #655).

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/review-unit-declaration.spec.md` (SRV-B51 restated; SRV-B54, SRV-B55; SRV-AC56, SRV-AC64)
- G2: `plugins/tempergraph/docs/specs/review-observations.spec.md` (SRV-B19 gains `judge_out_of_reach` with remedy `judge_view`; SRV-B57 gives its fact; SRV-AC60)
- G3: `plugins/tempergraph/docs/specs/review-observations.spec.md` (SRV-B19's third scenario; SRV-AC59): the `changed_total` condition is unchanged
- G4: `plugins/tempergraph/docs/specs/review-observations.spec.md` (SRV-B58, SRV-B59; SRV-AC61)
- G5: `plugins/tempergraph/docs/specs/review-observations.spec.md` (SRV-B60, SRV-B61; SRV-AC62); `session-review.spec.md` SRV-B23 gains `--window`
- G6: `plugins/tempergraph/docs/specs/review-observations.spec.md` (SRV-B62, SRV-B63; SRV-AC63)
- G7: `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B14, SSN-AC11) for new sessions; `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B56, SRV-AC65) for stored ones; `claude-code-cli-headless.rsrch.md` F23. The code's one refusal per `denied` event is the defect, so no behaviour keeps it
- G8: no new rule is needed. A kept `judge_out_of_reach` reaches the loop only as any kept observation does: it corroborates a model-free finding of its unit (SRV-B7 in `session-review.spec.md`), or, kept in three sessions of a run or in three runs, it is a `review_repeat:judge_out_of_reach` finding of class `fault` that the proposer gets and files (SRV-B26, SRV-B32, SRV-B28 in `review-repeats.spec.md`). No filing rule and no cause code are added; `review-observations.spec.md` says so under Does not own

## Uncertainties closed

- U1: Answered: the session's `session_started` row of `activity.jsonl` lists its tools (`executors/claude.py` lines 323-329, `run/log.py` lines 448-490); `session_opened` holds none (`run/log.py` line 571) and `agent_run.tools` is the calls made (`run/nodes.py` line 532). It is missing when no start was read or the journal was pruned (30 days, LOS-B16); then the judgement record's `views` (`run/nodes.py` line 2581), then the gate's judge views (SRV-B54)
- U2: Answered: the CLI can report one refusal twice; `executors/claude.py` lines 332-333 and 363-365 make a `denied` event of each, and the digest counts events (`improve/digest.py` lines 264-268). Research F4 and F23: both reports carry the call id (SSN-B14, SRV-B56)
- U3: Assumed: `judge_out_of_reach`, `judge_view`, the words `unknown_category`, `turn_not_in_view`, `remedy_not_allowed`, `fact_not_held`, and `improve review recheck`. If wrong: rename in spec, code and tests
- U4: Assumed: a cited `http` or `https` address needs `web_fetch` or `web_search`; a place outside the workspace is seen only through a refused call or `outside_workspace`, no text being read for paths. If wrong: a judge that cites an outside path and never tried to open it is not kept
- U6: Assumed: the reason word is stored on the observation, and a stored review without one reads `not_recorded`. If wrong: `show` and `summary` derive it when they read

## Changed documents

- `plugins/tempergraph/docs/specs/review-observations.spec.md`: new, split from session review; SRV-B19 moved here and extended, SRV-B57 to SRV-B63, SRV-AC59 to SRV-AC63
- `plugins/tempergraph/docs/specs/session-review.spec.md`: SRV-B19 moved out (the spec was at its size cap); SRV-B20 says the catalog's fact "for its category"; SRV-B11 names the call ids read from `raw.jsonl`; SRV-B23 gains `--window`; SRV-B56, SRV-AC65; Depends on and Does not own
- `plugins/tempergraph/docs/specs/review-unit-declaration.spec.md`: SRV-B51 and SRV-AC56 restated; SRV-B54, SRV-B55, SRV-AC64; Purpose and Depends on
- `plugins/tempergraph/docs/specs/session-contract.spec.md`: SSN-B14, SSN-AC11
- `plugins/tempergraph/docs/specs/security.spec.md`: the Depends on rows and the SRV-B19 link of SEC-B11 follow the move
- `plugins/tempergraph/docs/specs/README.md`: the new spec's line
- `plugins/tempergraph/docs/research/claude-code-cli-headless.rsrch.md`: a source, F23, conclusion 7

## Decisions

- The judge's tools come from the session's start record, then the run's judgement record, then the gate's declaration; with none, the view says they are not known (SRV-B54)
- `judge_out_of_reach` needs both the judge's own UNVERIFIABLE grade or `gap` and a limit the engine records; a changed file is not asked for (SRV-B57)
- One refusal, one `denied` event is a rule of the session events, not of one executor (the `claude` executor spec has no room left)
- The re-check writes nothing and counts an observation whose facts are pruned as not checked (SRV-B62, SRV-B63)
- No owner decision is listed by the triage note

## Architectural behaviours

- EWB-B2: met. The rules are in the engine's specs and name no workflow package, setting or identifier.
- EWB-B6: met. Each rule is a general capability of the review that any workflow can use, testable with engine fixtures.

## Inferred behaviours

- SRV-B59, SRV-B60, `not_recorded`: read in `improve/review.py` (lines 694-786): a stored observation holds no reason word
- SRV-B62, "not checked": `local-observability-store.spec.md` (LOS-B16) prunes session logs after 30 days
- SRV-B60, SRV-B62, the window words `30d|7d|24h|all`: `observability-and-cost.spec.md` (OBS-B15)
- SRV-B59, a category outside the catalog shown as `unknown`: the task's limit that `show` carries no text beyond what a kept observation shows

## Open questions

- None

## Left to the plan

- How the "few seconds" of criterion 5 is proven on a store of the reporting size (U5)
- Where each `judge_out_of_reach` fact is read from (the session's answer, or new digest fields); SEC-B10 and SRV-AC4 limit which modules read session logs and review evidence, the re-check among them
- The code report states what G8 says of the loop path, as criterion 9 asks
- Where the re-check takes a view's turns from: the view is not stored, the plan's `slices` are
- `outside_workspace` also counts a served call into a plugin folder or read root (`improve/digest.py` line 307)
- `audit/history.py` (lines 376-405) counts journal `denied` events, so a stored session with doubled events still counts two there
- The `claude` parser reads line by line, so the one-event rule needs state across lines (`executors/launcher.py` lines 215-243)
- `environment_fault`'s error-class fact is never checked (`improve/review.py` lines 667-668); no caller does (#172 territory)
- Older drift, not in this task: SRV-B22 says evidence keeps the view digest and none is written; the view header gives no skills, subagent types or lessons digest that SRV-B51 names; SRV-B11 says refusals are kept by refusal class and the digest keeps one count
- Dropped artifact-review observations stay a count only
- A session reviewed twice or two reviews at once, a window with no reviews (shares not known), and old digests without new fields
- `REVIEW_CATEGORIES` (`improve/report_sets.py` lines 34-37) and `GRADER` (`improve/review.py` line 42) gain the new entries; the reviewer's brief lists the catalog's categories itself (lines 613-616)
- The 0.13.0 change note; CLI help and the guides for `show`, `summary` and `recheck`

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/repeat.py`: marks kept observations of a category as corroborated (lines 1-30)
- `plugins/tempergraph/engine/src/tempergraph/improve/kept_findings.py`: reads kept categories of artifact reviews (lines 1-85)
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py`: shows kept observations by category (lines 30-45)
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`: a widened judge view is a weakening (lines 37-39, 408-412)
- `plugins/tempergraph/engine/src/tempergraph/audit/history.py`: counts `denied` journal rows (lines 376-405)
- `plugins/tempergraph/engine/src/tempergraph/run/guard.py`: builds a judge's view set (lines 28-51)
- `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py`: maps tool names to capabilities (lines 21-37)
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py`: the `review_repeat` family, unchanged (lines 124 on)

## Reading list

- `plugins/tempergraph/docs/specs/review-observations.spec.md` (SRV-B19, SRV-B57 to SRV-B63, SRV-AC59 to SRV-AC63): the category, reason words, show, summary and re-check
- `plugins/tempergraph/docs/specs/review-unit-declaration.spec.md` (SRV-B51, SRV-B54, SRV-B55, SRV-AC56, SRV-AC64): a judge's own tools
- `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B11, SRV-B20, SRV-B23, SRV-B56, SRV-AC65): digest, citation check, verbs, refusal count
- `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B8, SSN-B14): the judgement block and one `denied` event per call
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (lines 41-58, 473-552, 613-669, 694-786, 910-1004): catalog, view header, prompt, check, records, show and summary
- `plugins/tempergraph/engine/src/tempergraph/improve/digest.py` (lines 99-109, 245-323, 370-412): digest build, refusals, `declared_unused`, reading a stored digest
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (lines 59-83): the declaration that gives the step's tools and none of the judge's
- `plugins/tempergraph/engine/src/tempergraph/cli/improve_review.py` (lines 39-115): the text and JSON of the review verbs
- `plugins/tempergraph/engine/src/tempergraph/executors/claude.py` (lines 313-371): the two sources of a `denied` event
- `plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` (lines 215-243): the per-line parse a one-event rule passes through
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 2302-2330, 2572-2594): the judge's views and the judgement record
- `plugins/tempergraph/engine/tests/test_session_review.py` (lines 442-480): the catalog and check tests
