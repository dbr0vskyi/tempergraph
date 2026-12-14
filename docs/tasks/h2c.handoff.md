# Hand-off: h2c

## Problem

A caller who adjusts a task outside a run and goes on from the earlier work starts a new thread by hand under a new task id: no record links it to the earlier thread, a criterion left out is nowhere marked as not met, nothing counts it, and `resume` and `rerun` stay open to a changed task. The documents now state a thread that continues another from an adjustment given at its start, a left-out criterion listed as not met with the verdict capped, its count in the rows and in `stats`, and the refusal of a changed task by `resume`, a rewind and `rerun`, with a decision record beside the accepted one.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/thread-continuation.spec.md` (CTN-B1 to CTN-B4, CTN-B9, CTN-B10); a spec of its own by capability, since a rerun forks a checkpoint of a source and a continuation starts a new thread at a branch tip with an adjustment, and `plugins/tempergraph/docs/specs/reruns-and-feedback.spec.md` is a dense spec of long behaviours that RRN-B8 and RRN-B17 need not change for a thread that continues none (CTN-B10 states what a rerun of a continuing thread keeps)
- G2: `plugins/tempergraph/docs/specs/run-outcome.spec.md` (OUT-B37, OUT-B38, OUT-AC18)
- G3: `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B25, CST-B26, CST-AC15); `plugins/tempergraph/docs/specs/published-run-rows.spec.md` is not edited, because PRR-B3 says a field outside the facts of PRR-B2 is not read, so the added count reaches no figure of the aggregate (criterion 4)
- G4: `plugins/tempergraph/docs/specs/thread-continuation.spec.md` (CTN-B11 to CTN-B13, CTN-AC4) and `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B10 no longer lists `--input` for `resume`, and a `Does not own` row names the new spec)
- G5: `plugins/tempergraph/docs/specs/thread-continuation.spec.md` (CTN-B5, CTN-B6, CTN-AC2); `plugins/tempergraph/docs/specs/worktree-mode.spec.md` is not edited, because WTR-B21 already states the start at `ref:<name>` with `base_branch` the pull request base, and a continuation derives that ref from the thread it names
- G6: `plugins/tempergraph/docs/specs/thread-continuation.spec.md` (CTN-B7, CTN-B8, CTN-AC3); `plugins/tempergraph/docs/specs/run-detail-document.spec.md` is not edited, because RDD-B7 writes in `run` every field of the status row, so the continuation reaches the detail through the status row that CTN-B8 states
- G7: `plugins/tempergraph/docs/adr/a-thread-continues-another-from-an-adjustment-given-at-its-start.adr.md`, standing beside `plugins/tempergraph/docs/adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md`, each with a pointer line to the other; `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md` (CRS-B5, CRS-AC4) says that an adjustment given at a start changes no gate's criteria, so CRS-B1 to CRS-B4 hold as written

## Uncertainties closed

- U1: Answered: CRS-B1 to CRS-B3 (`plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md`, lines 23-45) are triggered by what a session, the engine's retry, trip back or re-open, or a person's answer does inside a run, and a start option is none of these; the accepted record says an adjustment is made outside the run and that continuing it as a new run is separate work (`plugins/tempergraph/docs/adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md`, Decision and Consequences); labels with reasons given at the start are not an adjusted criterion, since each gate is graded by the content's criteria (CRS-B5), so a record beside the accepted one is enough and no CRS-B1 to CRS-B4 changes
- U2: Assumed: no file names the new things, so the names are chosen here: the options `--continues`, `--changed <label>=<reason>`, `--left-out <label>=<reason>` and `--reason` on `run`; the key `continues` in `run_started`, the status row and `run` of the detail document; `left_out[]` with the status `left_out` in the outcome record; `criteria_left_out` in the rows; `request_file_digest` in `run_started`; no `lineage.json` entry, since criterion 1 says the earlier thread is unchanged. If wrong: the names change in CTN-B1 to CTN-B13, OUT-B37, CST-B25 and CST-B26 and the tests that carry their ids
- U3: Assumed: the verdict of a run whose gates all pass and that left a criterion out is `met_with_open` (OUT-B38), the one word that changes no list: `OutcomeVerdict` (`plugins/tempergraph/engine/src/tempergraph/contracts.py` line 1069) and the sets of met words (`improve/aims.py` line 26, `improve/bench.py` line 332, `improve/measure.py` line 75, `improve/trials.py` lines 183 and 198, `run/outcome_record.py` lines 172 and 224) stay. If wrong: a new word changes the Literal, OUT-B18, OUT-B19, OUT-B26 and those sets, and the record's option E replaces it
- U4: Answered: `--input` is on `run` only (`plugins/tempergraph/engine/src/tempergraph/cli/main.py` line 123); the `resume` parser (lines 127-155) and the `rerun` parser (lines 157-179) have none and no request word, so the line of CLI-B10 that lists `--input` for `resume` was false and is removed, and CTN-B11 states that `resume` and `rerun` refuse `--input` and a request word with the message of the refusal
- U5: Assumed: a request file is a changed task when its bytes differ from the SHA-256 recorded in `run_started` at the start (CTN-B12, CTN-B13); a file request is recorded by its path only today (`plugins/tempergraph/engine/src/tempergraph/catalog.py` lines 127-133), so the digest is new data; a file that is gone, and a thread that recorded no digest, are not refused, and a request file at the base ref of a continuation is read and digested like any file. If wrong: the baseline is another one (the file's blob at the base commit) and CTN-B12 and CTN-B13 are rewritten
- U6: Answered: rewind is not a verb but `resume --decision rewind:<unit>` (CON-B12 in `plugins/tempergraph/docs/specs/contracts.spec.md`; RRN-B16), so the verbs that take a task refusal are `resume`, a rewind among its decisions, and `rerun`; the options that carry a changed task are a request word, `--input`, `--continues`, `--changed` and `--left-out`, and a request file changed since the start (CTN-B11, CTN-B13)
- U7: Assumed: the left-out count is a count of labels the caller names; the engine checks only the form of a label and a reason (CTN-B2), a label that names no criterion is accepted, a label equal to a gate criterion's id changes no gate (CRS-B5) and a label occurring twice is refused. If wrong: a label list checked against the request needs the engine to read the request, which the task rules out
- U8: Assumed: a continuation accepts a thread in any state but `none` and `running`, as RRN-B17 and RRN-B19 accept a source for a rerun (`plugins/tempergraph/engine/src/tempergraph/run/rerun.py` lines 150-154), leaves a paused thread's pause open and lets one thread be continued more than once, since nothing limits a source to one successor (CTN-B3, CTN-B9). If wrong: CTN-B3 and CTN-B9 add a refusal for a paused or an already continued thread

## Changed documents

- `plugins/tempergraph/docs/specs/thread-continuation.spec.md`: new
- `plugins/tempergraph/docs/adr/a-thread-continues-another-from-an-adjustment-given-at-its-start.adr.md`: new
- `plugins/tempergraph/docs/adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md`: one pointer line under its existing pointer line
- `plugins/tempergraph/docs/specs/run-outcome.spec.md`: OUT-B37, OUT-B38, OUT-AC18 and a `Depends on` row
- `plugins/tempergraph/docs/specs/central-run-stats.spec.md`: CST-B25, CST-B26, CST-AC15 and a `Depends on` row
- `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md`: CRS-B5, CRS-AC4, a `Depends on` row, and in the Purpose a clause that links the new record (the one edit that no behaviour needs; reported as collateral)
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: CLI-B10 no longer lists `[--input k=v]` (its sentence was over 500 characters before the edit and is 16 characters shorter after it; the check lists it as a lead and it is not split here), and a `Does not own` row
- `docs/tasks/h2c.handoff.md`: this note

## Decisions

- None of the triage note: it lists no owner decision (its `Owner decisions` section holds `None`) and the run has no owner answer
- A1 to A4 of the triage note are taken as written; A4 is closed as U3 above (`met_with_open`)
- The new record stands beside the accepted one, since it only draws a boundary the accepted record did not address, so each carries a pointer line to the other and no spec names a replaced record; the new record names no other record by path, so no further pair appears
- An adjustment with no changed and no left-out entry is refused (CTN-B3), since criterion 1 starts a thread by naming the thread and the adjustment
- The pairs of older records that the check lists as leads (for example `overrides-never-change-what-verifies-the-work` and the records that cite it) are left as they are: none names the new record or the accepted one beside it, and a pointer line in each would be an edit of accepted records for no change of decision

## Architectural behaviours

- EWB-B2: met. Every behaviour says thread, criterion, branch and gate and names no workflow; the scenarios use `w` and `c3` as placeholders and the fixtures of the criteria name no workflow
- EWB-B6: met. The need is a mechanism any workflow can use: a continuation with labels and reasons, which the engine never reads as request text

## Inferred behaviours

- CTN-B2: the form of an entry (a label of 1 to 40 letters, digits, `.`, `_` or `-`, a reason of 1 to 200 characters, no repeated label, at most 20 entries); the task says only that an adjustment names a reason; neighbouring specs ROP-B10 (a task id of 1 to 64 characters) and CST-B11 (an alias of 1 to 40 characters)
- CTN-B3, cases "gives no entry" and "names the continued thread as its own": the task names the thread that does not exist or is running, a reason missing and an agent with no reason; read in `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (lines 151-152 and 175-176) for the same two refusals of a rerun
- CTN-B6: a thread with no recorded branch, a deleted branch, `--worktree-base` beside `--continues` and a start that would run in place are refused; read in `plugins/tempergraph/engine/src/tempergraph/workspace.py` (lines 214-232: `ref:` fails with `base_unresolved` when it does not resolve) and `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (lines 195-201: the branch is read from the source's `workspace` record)
- CTN-B9, second and third scenarios: a paused thread's pause stays open and a thread may be continued twice; neighbouring specs RRN-B17 and RRN-B19, and read in `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (lines 150-154)
- CTN-B10: a rerun of a continuing thread keeps the adjustment, so a rerun's outcome record still lists the left-out criteria; read in `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (line 230: the new thread's `meta` is the source's `run.meta` with `origin` and `rerun_of` added)
- CTN-B12 and CTN-B13: the digest of a file request and the exceptions for a file that is gone and a thread with no digest; the task asks only for "a request file changed since the start"
- CST-B26: `stats` totals the count by group, a row without the field counting 0; CST-B14 groups rows with `--by` and the task asks that the stats count them per run
- OUT-B37, third scenario: a run that continues no thread has no `left_out` key; criterion 2 asks for the record of the base

## Open questions

- Should a run that left a criterion out count in the outcome met rate (OUT-B19) as `met_with_open` does? Options: a) yes, the count `criteria_left_out` tells those runs apart; b) no, a new verdict word that the met sets leave out. Until answered: a
- Should the continued thread's own status row show that it was continued? Options: a) no, the earlier thread is unchanged (CTN-B9); b) yes, through an entry in its `lineage.json` as a rerun's source has one. Until answered: a

## Left to the plan

- How `resume` and `rerun` accept the options and a stray request word only to refuse them with the message of CTN-B11, since argparse gives its own message today (`plugins/tempergraph/engine/src/tempergraph/cli/main.py` lines 127-179 have no `--input`, no request word and no `--continues`)
- Where the adjustment lives so that `run_started` of every segment, the status row and a rerun's new thread agree: the thread's `run.meta` carries `rerun_of` that way (`run/rerun.py` line 230, `durability/status.py` lines 36 and 141-159) and a continuation's key is not a four-key subset
- `--reason` is new on `run` (only `resume` has it, `cli/main.py` line 136); the plan decides where the six words live and whether `run` refuses `--reason` without `--continues`
- `run --check` with `--continues` prints the refusals of CTN-B3 and CTN-B6 and creates nothing; the fields of its `ok` document (the thread continued, the branch and its tip) are the plan's
- `rerun --check` of a continuing source, and `rerun --workspace at-unit` or `--same-branch` of one: CTN-B10 states only that the adjustment is kept
- A workflow with no final criteria writes no outcome record (`run/outcome_record.py` lines 56-58), so its left-out entries show in `continues` and its count in the rows only; a sub-workflow's child record (`child`, lines 99-104) and whether the entries sit on the parent's record only
- Rows of threads written before the change hold no `criteria_left_out` and count 0 (CST-B26); the sink allow-list (`observe/sinks.py` lines 45-49) needs the field
- A continuation is not a rerun of a task, so OUT-B26's escape count (a run graded `met` or `met_with_open` that has a rerun of its task) and the readers of `rerun_of` do not join it; the plan checks that none of them breaks on a thread with `continues` and no `rerun_of`
- The existing tests that change by the one rule of the task: a test that pins a request word or `--input` on `resume`, and a test that pins the closed list of fields of a row (`tests/test_cli.py`, the rows and sinks tests); each is listed in the code report with its reason
- The guides and skills that name the verbs (`plugins/tempergraph/docs/guides/running-workflows.guide.md`) gain the continuation; the changelog note of `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`; the index rows of `plugins/tempergraph/docs/adr/README.md` and `plugins/tempergraph/docs/specs/README.md` are generated and not written here
- Two starts that continue one thread at once, and a thread that starts as a continuation while its continued thread is resumed in another process: the second is refused if the first made the thread `running` (CTN-B3), otherwise both start
- The batch, schedule and orchestration starts, which also take `--input`: CTN-B1 gives the options on `run` only
- A request file at the base ref of a continuation: `file_missing_at_base` (CLI-B1) reads it at the earlier branch's tip, so the adjusted file has to be committed there; the plan checks the refusal message names the branch

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (lines 150-176, 195-206, 230, 249-260): the refusals before spend, the branch read from the source's workspace record, `rerun_of` and the lineage write; a continuation sits beside them and writes no lineage
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 417, 459, 891-894): `rerun_of` enters `run_started`; `request_missing_at_base` refuses a file request absent at the base ref
- `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 36-37, 141-159, 190-193, 205): `RUN_FIELDS` and `_lineage` copy a fixed list of keys into the status row
- `plugins/tempergraph/engine/src/tempergraph/run/outcome_record.py` (lines 21-22, 51-105, 108-121): `PASSED`, `FAILED`, `build` and `verdict`, which read the `criteria` rows only
- `plugins/tempergraph/engine/src/tempergraph/observe/rows.py` (lines 225-243) and `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` (lines 45-49): the `run` row and the sink allow-list the count joins
- `plugins/tempergraph/engine/src/tempergraph/workspace.py` (lines 167-184, 214-232): `file_missing_at_base` and the `ref:` start with `base_branch`
- `plugins/tempergraph/engine/src/tempergraph/catalog.py` (lines 127-133): a file request is resolved to `inputs["file"]` and a task id from the path
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 118-180, 377-405, 682-780): the `run`, `resume` and `rerun` parsers, `_run_options`, and the `--check` path that calls `file_missing_at_base`
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 991, 1069): `rerun_of` on the run record and `OutcomeVerdict`
- `plugins/tempergraph/engine/src/tempergraph/audit/history.py` (line 257), `improve/record.py` (lines 309-327), `improve/promotion.py` (line 78), `improve/reliability.py` (line 160), `improve/issue_context.py` (lines 179 and 635), `improve/filing.py` (line 493) and `improve/report_fields.py` (line 158): read `rerun_of`; a continuation adds a key beside it that none of them reads
- `plugins/tempergraph/engine/src/tempergraph/improve/aims.py` (line 26), `improve/bench.py` (line 332), `improve/measure.py` (line 75) and `improve/trials.py` (lines 183 and 198): hard-coded sets of the verdicts that count as met, which `met_with_open` leaves as they are

## Reading list

- `plugins/tempergraph/docs/specs/thread-continuation.spec.md` (CTN-B1 to CTN-B13, CTN-AC1 to CTN-AC4): the behaviours the plan implements
- `plugins/tempergraph/docs/adr/a-thread-continues-another-from-an-adjustment-given-at-its-start.adr.md` (C1 to C5, F1 to F4, A1 to A3): why the adjustment is given at a start and what the verdict cap costs
- `plugins/tempergraph/docs/specs/run-outcome.spec.md` (OUT-B18, OUT-B19, OUT-B26, OUT-B36 to OUT-B38, OUT-AC18): the record, the verdict words and the new `left_out[]`
- `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B9, CST-B11, CST-B14, CST-B25, CST-B26, CST-AC15): the row and the count
- `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md` (CRS-B1 to CRS-B5, CRS-AC4): the absence the fixture of the label equal to a criterion's id proves
- `plugins/tempergraph/docs/specs/reruns-and-feedback.spec.md` (RRN-B8, RRN-B16 to RRN-B19): what a rerun keeps and which states accept it
- `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B1, CLI-B9 to CLI-B11, CLI-AC7, CLI-AC21): the verbs, the check and the options rule that every long option is named in a spec
- `plugins/tempergraph/docs/specs/decision-reasons.spec.md` (CLI-B24, CLI-B30, CLI-AC19): the six words and the agent's duty the start copies
- `plugins/tempergraph/docs/specs/worktree-mode.spec.md` (WTR-B15, WTR-B17, WTR-B21): the base of a worktree and `ref:`
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md` (PRV-B13, PRV-B16, PRV-B17): the caller block that says who gave the adjustment
- `plugins/tempergraph/docs/specs/durability-and-resume.spec.md` (DUR-B11) and `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B7): the status row and the detail's `run` block
- `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B10): the `run_started` record that gains `continues` and `request_file_digest`
- `plugins/tempergraph/docs/specs/published-run-rows.spec.md` (PRR-B2, PRR-B3, PRR-B7): why the aggregate reads no new field
- `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (lines 150-176, 195-260): the refusals and the link a continuation sits beside
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 417-459, 885-895): `run_started` and the base-ref check of a file request
- `plugins/tempergraph/engine/src/tempergraph/run/outcome_record.py` (lines 21-22, 51-121): the record and the verdict to extend
- `plugins/tempergraph/engine/src/tempergraph/observe/rows.py` (lines 225-243): the `run` row builder
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 118-180, 377-405, 682-780): the parsers of `run`, `resume` and `rerun`
- `plugins/tempergraph/engine/src/tempergraph/workspace.py` (lines 167-184, 214-232): `file_missing_at_base` and the `ref:` start
- `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 36-37, 141-159): the status row's fixed key lists
- `plugins/tempergraph/engine/src/tempergraph/catalog.py` (lines 127-133): how a file request is recorded today
