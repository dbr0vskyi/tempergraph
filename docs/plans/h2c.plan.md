---
task: h2c
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/thread-continuation.spec.md, plugins/tempergraph/docs/specs/run-outcome.spec.md, plugins/tempergraph/docs/specs/central-run-stats.spec.md, plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md, plugins/tempergraph/docs/specs/engine-cli.spec.md]
---

# Plan: a thread continues an earlier thread from an adjusted request and lists what it left out

## 0. Hand-off

- Triage note: `docs/tasks/h2c.triage.md`; hand-off: `docs/tasks/h2c.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/thread-continuation.spec.md` (CTN-B1 to CTN-B13, CTN-AC1 to CTN-AC4), `plugins/tempergraph/docs/specs/run-outcome.spec.md` (OUT-B37, OUT-B38, OUT-AC18), `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B25, CST-B26, CST-AC15), `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md` (CRS-B5, CRS-AC4), `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B10). The accepted records are as the hand-off names them; the plan changes none of the five specs.
- Extra files opened beyond the reading list, and why: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the commands a verification may use, and which outputs get no row); `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` (the allow-list copies every key with `row.get(k)`, so a missing count would appear as `null`, which CST-B25 forbids); `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (line 624: the detail's `run` block is `{**row, …}`, so the status row's `continues` reaches it with no change); `plugins/tempergraph/engine/tests/test_contract_tables.py` (CLI-AC7 reads every `--option` in the specs, and the new options are named in the continuation spec).
- Why this design: the adjustment is part of the request given at the start, so it is written once into the thread's `run.meta` (the place `schedule` and the source's meta copy of a rerun already use) and every reader takes it from there: the `run_started` record, the status row, the outcome record and the ledger row. A new module `run/continuation.py` holds the one parse of an entry, the start refusals, the changed-task refusals and the request-file digest, so `run`, `resume` and `rerun` share one rule. The verdict cap is `met_with_open` (OUT-B38), so no list of verdict words changes.
- Detail rows of the triage note: none. Each line of the hand-off's `Left to the plan` is settled here:
  - Parsers of `resume` and `rerun` take `--input`, `--continues`, `--changed`, `--left-out` and a hidden `request` positional only to refuse them with the message of CTN-B11, first in the verb, before `_pinned_engine` and before any read of state: R7.
  - The adjustment lives in `run.meta.continues` of the checkpoint, written in the start's initial values; a rerun already copies the source's meta, so it keeps it; `_drive` writes `continues` in every segment's `run_started` from the start's value or the meta: R4.
  - `--reason` is added to the `run` parser; it is read when `--continues` is given. Without `--continues` no spec states a behaviour for it, so the plan adds none: it is parsed and recorded nowhere. A person may want a refusal there; that is a spec change for the owner, not this plan.
  - `run --check --continues` prints the refusals of CTN-B3 and CTN-B6 as `error` documents and creates nothing; its `ok` document gains `continues` with the thread, the branch and the base commit: R1, R3.
  - `rerun --check`, `--workspace at-unit` and `--same-branch` of a continuing source keep the adjustment through the meta copy, and need no other change: R4.
  - A workflow with no final criteria writes no outcome record, so its left-out entries show in `continues` and its count in the rows only; a child's record inside a parent gets no `left_out[]`, the parent's record holds it: R5, R6.
  - Rows written before the change hold no count and count 0 in `stats`; the sink allow-list gains the key and copies it only when the row has it: R6.
  - OUT-B26 and the readers of `rerun_of` read that key only, and a continuation sets no `rerun_of`, so they are unchanged; the existing tests of those readers run unchanged: R9.
  - Existing tests that change by the task's one rule are those that pin the closed key list of a row or of a sink row, and a test of a request word or `--input` on `resume` (none was found); each is listed in the code report with its reason: R6, R9.
  - The guide `plugins/tempergraph/docs/guides/running-workflows.guide.md` gains the continuation (section 4); the skills show `resume` and `rerun` as they are, which stay true. One note is added to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` (a `chore` row of the last phase; the path is declared bookkeeping). The index rows of the specs and decision records folders are generated and not written here (documents rule 3).
  - Two starts that continue one thread, the batch, schedule and orchestration starts, and a file request at the base ref: CTN-B1, CTN-B3 and CTN-B9 state them, so they need no row; the continuation's base is `ref:<branch>`, so `request_missing_at_base` already refuses a request file absent there, with the branch in its message, and a test of R3 shows it.
- Review note: CST-B25 says "built by the function of CST-B9", a function reference the spec rule avoids; this step may not edit a spec, so the wording is left for the next discovery visit. The open question whether a run that left a criterion out counts in the met rate stays at the hand-off's default (yes, as `met_with_open` does) and blocks nothing.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | `run` with `--continues <thread>` and at least one `--changed` or `--left-out` entry starts a new thread with those entries as its adjustment; an entry is a label of 1 to 40 characters with a reason of 1 to 200; a thread that does not exist or is running, no entry, an entry with no reason, a repeated label, a twenty-first entry and a thread named as its own are refused with exit 2 before spend, writing nothing, and `run --check` gives each refusal | CTN-B1, CTN-B2, CTN-B3, CTN-AC1 |
| R2 | AC 1 | A start by an agent that gives no `--reason` is refused with exit 2 naming `--reason` and the six words; with one of them, or by a person without one, it starts | CTN-B4, CTN-AC1 |
| R3 | AC 1 | The new thread's worktree starts at the tip of the continued thread's branch with that branch as the pull request base; a thread with no recorded branch, a deleted branch, `--worktree-base` beside `--continues` and a start that would run in place are refused with exit 2 and a named cause | CTN-B5, CTN-B6, CTN-AC2 |
| R4 | AC 1 | `run_started` of every segment, the status row and the detail's `run` hold the same `continues` (thread, `changed`, `left_out`, `operator_reason` when given) beside the caller block; a rerun of a continuing thread keeps it; a thread that continues none has no `continues`; the continued thread's checkpoint, run folder, status row, pause, branch and workspace are unchanged | CTN-B7, CTN-B8, CTN-B9, CTN-B10, CTN-AC3 |
| R5 | AC 2 | The outcome record of a thread that left criteria out holds `left_out[]` (label, reason, status `left_out`), never read as `MET`, and its verdict is `met_with_open` when every gate passed; a start that only changed a criterion, and a run that continues none, give no `left_out` key and the verdict of the base; no gate's criteria change | OUT-B37, OUT-B38, OUT-AC18, CRS-B5, CRS-AC4 |
| R6 | AC 2 | `criteria_left_out` (a number) is in the `run` row, stats row, ledger row and sink row of a thread that left criteria out and in none of a thread that left none; `stats` totals it per group, a row without it counting 0 | CST-B25, CST-B26, CST-AC15 |
| R7 | AC 3 | `resume`, a rewind (`resume --decision rewind:<unit>`) and `rerun`, for a person and an agent, exit 2 saying that a task changes only on a new thread started with `run --continues`, and write nothing, when given a request word, `--input`, `--continues`, `--changed` or `--left-out` | CTN-B11, CTN-AC4, CLI-B10 |
| R8 | AC 3 | A file request's SHA-256 is written in `run_started` as `request_file_digest`; `resume`, a rewind and `rerun` of a thread whose request file now holds other bytes exit 2 and write nothing; a file that is gone and a thread with no digest are not refused | CTN-B12, CTN-B13, CTN-AC4 |
| R9 | AC 4 | A run that continues no thread, `rerun`, `--worktree-base`, `--carry`, the five answers at a pause, rulings, the outcome verdicts, the stats rows and the aggregate behave as on the base: no continuation key (`continues`, `left_out`, `criteria_left_out`) appears in a record of a thread that continues none, the one other new key being `request_file_digest` in `run_started` of a thread started with a file request, continuing or not (CTN-B12), and the existing tests pass unchanged except those the task's one rule names | CTN-B10, CTN-B12, OUT-B37, CST-B25, CST-B26, CLI-B10 |

## 2. Phases

### Phase 1: The start that continues a thread

Goal: `run --continues` takes the entries and refuses every case of CTN-B2, CTN-B3, CTN-B4 and CTN-B6 before spend and writes nothing, and a valid start creates its worktree at the tip of the continued branch with that branch as base.
Weight: medium

### Phase 2: The continuation in the records

Goal: the adjustment is written once at the start and `run_started` of every segment, the status row, the detail's `run` and the new thread of a rerun hold the same `continues`, while the continued thread's files are byte-equal after the start.
Weight: medium

### Phase 3: What was left out is listed, capped and counted

Goal: the outcome record lists the left-out criteria as `left_out`, the verdict is `met_with_open` when every gate passed, and the count is in the `run`, stats, ledger and sink rows and in the `stats` totals, with no new key on a thread that left none.
Weight: medium

### Phase 4: A changed task is refused on a thread that exists

Goal: `resume`, a rewind and `rerun` exit 2 and write nothing when given a request word, `--input`, `--continues`, `--changed`, `--left-out`, or a request file whose bytes differ from `request_file_digest` recorded at the start.
Weight: medium

### Phase 5: The base is unchanged, and the documents

Goal: the gate-criteria fixture of CRS-AC4 passes, the existing tests that pin a closed list of row fields are changed by the task's rule and reported, the running guide names the continuation, and the changelog note is added.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_thread_continuation.py tests/test_continuation_outcome.py tests/test_continuation_refusals.py tests/test_rerun.py tests/test_outcome_record.py tests/test_criteria_stay_as_stated.py tests/test_cli.py tests/test_run_aggregate.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_outcome.py tests/test_outcome_escapes.py tests/test_first_request_criteria.py tests/test_pr_finding_state.py tests/test_pr_later.py tests/test_pr_read_host.py tests/test_pr_read_skipped.py tests/test_pr_reads.py tests/test_pr_run_files.py tests/test_subworkflow_measures.py tests/test_audit_history_rules_more.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_central_stats_forget.py tests/test_reports.py tests/test_sinks.py tests/test_detached_cli.py tests/test_feedback.py tests/test_suite_isolation.py tests/test_contract_tables.py tests/test_cli_help.py tests/test_detail.py tests/test_status_finalizer.py tests/test_provenance.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_specs_name_no_workflow.py tests/test_loop_report_closed_sets.py tests/test_command_turn_text.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The proof table is written by the expand step. The tests named above that are not in a phase's rows are run because they carry an id of a spec this run edits (the outcome, stats, CLI and criteria specs), test the form of those specs, or name an edited file or the guide by its path (`tests/test_loop_report_closed_sets.py`, `tests/test_command_turn_text.py`); the full suite is not a criterion of the task and is not listed.

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: `run` gains `--continues`, `--changed`, `--left-out` and `--reason`, and `resume` and `rerun` refuse a changed task, which the guide's account of the verbs does not say
