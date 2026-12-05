One verb prints a cause's occurrences against their denominator per workflow version, and the backlog and the loop report show the current version's rate (issue: #395, slice 1)

Ready (2026-12-03). Slot 2. Slice 1 of #395: the rate and the verb. Engine only (`plugins/tempergraph`); the engine names no workflow. Until it lands, recurrence after a fix of a machine-filed issue is counted by the orchestrator from the cluster's records and stated on the issue.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

Engine 0.11.0, one machine's records on 2026-12-03:

- `improve backlog` gives a cluster `runs`: an all-time count (23 for cluster `762f46222d8a7663`, 25 for `94a131ad0e05c795`), no denominator, no workflow version. `report --loop` has no row per cause.
- Counted by hand from `run.jsonl`: `ts-phs-change` blocks 38 of 364 phase judgements in 46 runs; `ts-rdg-answers` blocks 34 of 559 reading judgements in 56 runs. No verb prints either.
- A run's log holds `judgement` records (unit, item, attempt, statuses, blockers) and `unit_entered`; the workflow version a run used is recorded with the run.

## Acceptance criteria

1. One verb prints, for one cause at one unit, a row per workflow version: occurrences, their denominator, the rate, and the first and last run of that version. For a judge-block cause the denominator is the judgements of that criterion at that unit; for any other cause it is the runs that reached the unit.
2. The backlog shows, beside a cluster's all-time count, the rate on the workflow's current version, and says when that version has too few runs to state one. `report --loop` gains the same per cluster it lists.
3. The JSON form holds the same figures under stable keys; runs of trials, scenarios, evals and dry runs are not counted (as PRO-B8 counts real runs).
4. Fixtures: records of two workflow versions where a cause occurs in the first and not in the second give two rows, the second with rate 0 and its denominator; a cause with no run on the current version says so. The spec states criteria 1 to 3; each new test carries the id it proves.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_reports.py tests/test_cause_analysis_cli.py tests/test_loop_summary.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `improvement-proposals.spec.md` (PRP-B9, at its byte budget: new behaviours go to a spec of their own), `self-improvement.spec.md` (SIL-B5), `friction-filing-decisions.spec.md` (FFD-B14), `promotion-check.spec.md` (PRO-B8). Discovery may choose otherwise and says why.

- A function beside `improve/measure.py` reads the runs' `judgement` and `unit_entered` records; the verb is a form of `improve show <cluster>` or `improve backlog --rates`.

## Later slices

- Slice 2 (DRAFT, not in this file's criteria): when a cause with an open loop issue has not occurred in N runs that reached its unit on a newer version, the loop adds one comment with the two rates; a proposal whose patch is in the base branch by a hand merge is read as merged, and a person can name the change a cause was fixed by. Open questions: N (10, as `trial.after_release_runs`?); whether the comment passes the publish check of `f2a` and `f2b`; how a hand merge is recognised (proposal `c5cd99849caf` is the test case).

## Out of scope

Slice 2; ranking a cluster by rate (#280); the recovered mark (`m4`).

Likely files: `improve/measure.py` or a new module, `improve/loop_report.py`, `cli/improve.py`, a new spec, new test files; the version files and one change note.

Must not run beside: a request that edits `cli/improve.py` or `improve/loop_report.py` (`f1b`, `f5`, `f4b`, `i295b`, `i296`, `i256`, `m3`). Expected lane: standard.

Order: slot 2, after `m2`.
