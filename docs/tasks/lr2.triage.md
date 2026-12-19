# Triage: lr2

## Task

`batch-queue/tasks/lr2-a-failing-hold-is-named-after-repeated-passes-and-the-loop-report-is-fast-and-never-a-misleading-zero.md`: name a hold that stays unavailable after repeated passes in `attention` and `report --loop`, make `report --loop` read each run file once, and print "no fix recorded yet" instead of a 0% precision.

## Acceptance criteria

1. On a fixture state root where the newest three `loop_summary` records of a workflow (in time order, over its threads) each hold `held_back` with `hold_unavailable` above 0, `attention` prints for that workflow one line that says the hold has been unavailable for 3 consecutive passes since the time of the oldest of the three, and `attention --json` carries the same as a member of the document's per-workflow loop data with the number of passes and that time (never in `items`). The words and fields hold only the count, a time and the workflow name.
2. On a fixture where one pass has `hold_unavailable` and the next pass filed a finding (a good pass), `attention` and `report --loop` print no word about the hold. A single pass with `hold_unavailable` that is the newest also prints none (the line appears from 2 passes in a row). A pass that filed nothing and held nothing (`filed` 0 and `held_back` `{}`) neither ends nor counts toward a streak: three failing passes with one such pass between them still read as 3 in a row.
3. `report --loop` prints the same line, and `--json` the same member, under each workflow whose hold has been unavailable for 2 or more passes in a row; a state root with no `loop_summary` or with no failing pass prints and carries nothing new (`--json` holds the member only when it applies).
4. After the first good pass, the line of criteria 1 and 3 disappears at the next read, with no file written: criteria 1 to 3 are proved with the state root's hash unchanged before and after each read verb (reads write nothing, FFR-B14).
5. `report --loop` on a fixture state root of 3 workflows with 60 threads each (180 threads), 10 findings per thread (1,800 findings), 8 clusters whose threads overlap, and 4 recorded fixes, opens each `findings.json`, each `run.jsonl` and each `loop.jsonl` of the fixture at most once in one invocation (counted by wrapping the open and read calls of the paths under the state root), whatever the number of workflows and of clusters, and the text and `--json` output are byte for byte the output the unchanged code gives on the same fixture (a golden file built by hand or by the fixture, not by the new code).
6. With filed findings and no fix recorded, `report --loop` prints `precision: no fix recorded yet (N filed)` for the workflow and no percentage; `--json` holds `issue_precision` with `value` null, `with_fix` 0, `filed` N and `not_derived` the word `no fix recorded yet`. With no finding filed it still prints `not enough runs (0 filed)`. With at least one fix recorded it prints the percentage with both counts as today (`50% (1 with a fix of 2 filed)`). The assertion at `test_loop_report_fixes.py` line 93 changes to this and no other existing assertion changes.
7. Each of the above is proved with the CLI on fixture state roots only (the loop summaries, findings, run logs and fix records written as files, as the existing tests do), with no code host and no network.

## Intent

- Goal: a person is told plainly when the loop's hold has failed on several passes in a row (so filing has silently stopped), can get the loop report on a large state root in a time they will wait for, and is never shown a 0% precision that only means no fix was recorded.
- In scope: a streak figure of failing-hold passes read from loop summaries, shown in `attention` and `report --loop` (text and `--json`); reading each of the three run files once per `report --loop` call with unchanged output; the precision wording and fields for "filed, no fix"; spec edits for each behaviour changed; one engine change note; tests on fixture state roots.
- Out of scope: skipped corrupt lines of `improve/fixes.jsonl`; a validated time for `improve fix`; any change to what the hold holds, when a finding is filed or the daily bound; an alarm outside `attention` and `report --loop`; a counter on disk; the other report figures; a wall-clock assertion; f14 findings D2 to D4 and lr1 findings D1 and D2; any workflow package change.
- Assumptions:
  - A1: the engine fixtures name no workflow, unit or criterion of a package (the task says so; EWB-B2). If wrong: tests fail the engine's suite.
  - A2: a dry run's loop summary counts as a pass (the task's proposed design says so). If wrong: the streak rule in the spec changes.
  - A3: "the time of the oldest" is the `ts` of the oldest summary in the streak. If wrong: the printed time and the JSON field change.
  - A4: the 2-pass threshold is a constant named in the spec, not a setting. If wrong: a run setting and its declaration are needed.
  - A5: the design of B (a per-call holder) is not binding; any form that meets criterion 5 is accepted. If wrong: the plan's shape changes, not the behaviours.

## Existing documents

- `plugins/tempergraph/docs/specs/loop-held-findings.spec.md`: HLF-B11 (a failing hold is recorded `hold_unavailable`), HLF-B12, HLF-B6. It says nothing about repeated failing passes.
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md`: SIL-B54 (`held_back` counted by reason in the summary).
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: CLI-B20 (`attention` shows the newest loop summary per workflow as `loop[]`, writes nothing; CLI-AC10, CLI-AC11). It says nothing about a streak.
- `plugins/tempergraph/docs/specs/improvement-data.spec.md`: IMD-B22 (loop metrics, a figure is "not derived", never zero), IMD-B3 (precision; today a 0 value with both counts, no case for "no fix recorded"), IMD-B25, IMD-B26, IMD-AC4, IMD-AC6.
- `plugins/tempergraph/docs/specs/filed-finding-recurrence.spec.md`: FFR-B14 (the listing writes nothing).
- `plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md`: CRV-B14 (one read of the workflow's logs for the rates); line 149 states the clusters in `report --loop`.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural (EWB).

## Architectural behaviours

- EWB-B2: meets. The task is engine-generic and each criterion is proved on a fixture that names no workflow.
- EWB-B6: meets. The need is written as a mechanism any workflow can use.

## Uncertainties

- U1 data: where does the streak's pass list come from when one workflow has summaries over several threads with equal or missing `ts`? Shapes how passes are ordered (a tie rule) and so which behaviours are written. Route: code
- U2 names: what are the exact words of the line and the name and shape of the JSON member (criterion 1 gives only "count, a time and the workflow name")? Shapes the observable names the spec fixes. Route: docs
- U3 existing behaviour: does the report's window change which runs are read once in B, and does the golden output depend on the window? Shapes IMD-B22 and CRV-B14 wording. Route: code
- U4 limits: criterion 5 counts opens "at most once" but names no wrap point; two readers could count differently (open versus read, a status file). Detail for the test, not a behaviour. Route: plan
- U5 life cycle: for a workflow with no summary at all, or after the `loop.jsonl` files are removed, the streak is none; the task does not say so for a removed thread. Detail of an empty state. Route: plan

## Gaps

- G1 spec gap: a streak of failing-hold passes and its notice (count, time, the neutral-pass rule, the threshold 2, only in `attention` and `report --loop`, never in `items`). Searched `plugins/tempergraph/docs/specs/` for "hold_unavailable", "consecutive", "streak", "passes in a row": only HLF-B11 and SIL-B54 (the per-pass record) appear. Owner: `plugins/tempergraph/docs/specs/loop-held-findings.spec.md`, with the display in `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B20) and `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B22). Findable
- G2 spec update: precision with filed findings and no fix recorded. `improvement-data.spec.md` IMD-B3 states a value over filed with both counts and has no case for "no fix recorded yet". Findable
- G3 spec gap: `report --loop` reads each of the three run files of a thread at most once per invocation. Searched the specs for "read once", "opens each", "at most once": only CRV-B14 for the rates. Owner: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B22). Findable
- G4 existing behaviour: the report's current reading of `findings.json`, `run.jsonl` and `loop.jsonl` across clusters, rates and fixes in `improve/loop_report.py`, `proposals.py`, `rates.py`, `fixes.py`; no spec states which files it reads or how often. Searched the code with `_findings`, `_repeat_cost`, `_issues`, `scan`, `filed`. Owner: `plugins/tempergraph/docs/specs/improvement-data.spec.md`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
