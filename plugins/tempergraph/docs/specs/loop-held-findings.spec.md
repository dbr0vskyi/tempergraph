# Held findings of the loop

## Purpose

The loop files an issue for what a developer can act on. A finding that the loop's rules decide to file is held, not filed, when only one run saw it and no rule of the remedy table names its remedy for it, and a finding of a cause that records an answer at a pause, or a spent budget with no criterion or check named, is never filed. When the hold cannot be applied at an exit, each finding it could have held is held, so that a failing hold publishes nothing. A held finding is recorded on the machine with one reason word, listed by a read-only verb with the runs that saw it and a mark when its hold was at a dry run, and filed by the filing path of every finding at the first exit that meets the rule. One engine fault of the outcome lens is filed at its first sighting. A hold that was unavailable on repeated passes of a workflow in a row is named in `attention` and in `report --loop`, so that filing that has stopped is seen. Maintainers who triage the loop's issues and workflow owners who want to see what the loop keeps back depend on it.

## Depends on

- `engine-cli.spec.md`: `attention` and the loop summaries it shows (CLI-B20); read-only verbs write nothing (CLI-B8)
- `friction-filing-decisions.spec.md`: a polish or undecided finding is not counted (FFD-B15); a finding recorded without filing writes nothing (FFD-B19)
- `improvement-data.spec.md`: a rerun's records name the thread it reran (IMD-B17); the loop report (IMD-B22)
- `loop-cause-identity.spec.md`: the key ids of a finding (CID-B1) and the records a count takes for them (CID-B4)
- `loop-filing-state.spec.md`: an exit that files or runs dry, as against one held at the level `record` (LFS-B5)
- `loop-issue-cap.spec.md`: a create over the cap waits in the outbox (ICAP-B5)
- `loop-issues.spec.md`: one issue for each cause, and a comment on the open one (ISS-B7)
- `loop-event-reports.spec.md`: the questions that route a finding, in their order (OEV-B15)
- `loop-remedy-rules.spec.md`: the rule that names a remedy (LRR-B1, LRR-B5, LRR-B6)
- `loop-summary-and-review-retries.spec.md`: the summary a loop child writes (SIL-B22); it counts the findings held back by reason (SIL-B54)
- `self-improvement.spec.md`: the pattern rule and its count of class `fault` (SIL-B3, SIL-B46); the loop child's failure never changes the parent's exit code (SIL-B1)

## Does not own

- Which findings the loop decides to file, and the pattern rule: `self-improvement.spec.md`
- A write that the code host refuses or cannot take, which waits in the outbox: `self-improvement.spec.md`
- How a friction finding is decided and the reasons it carries when it is recorded: `friction-filing-decisions.spec.md`
- The remedy table and its rules: `loop-remedy-rules.spec.md`
- One issue for each cause and what an issue or a comment holds: `loop-issues.spec.md`
- The one comment a later sighting edits: `loop-seen-again-comment.spec.md`
- A thread's whole exit held at the level `record`: `loop-filing-state.spec.md`
- The `loop_summary` record and its counts: `loop-summary-and-review-retries.spec.md`
- What `attention` prints besides the hold line: `engine-cli.spec.md`
- The figures `report --loop` prints: `improvement-data.spec.md`

## Behaviours

### HLF-B1 A finding that one run saw, with no rule that names its remedy, is held

WHEN a finding would file by any rule of the loop, only one run saw it (HLF-B3), no rule of the remedy table names its remedy for it ([LRR-B1](loop-remedy-rules.spec.md)), it is not a fault of the engine found by the outcome lens (HLF-B2) and its cause is not one that HLF-B5 never files THE loop SHALL hold it, with the reason `one_run`.

- GIVEN a review finding, a cost finding whose figure is not recorded and a friction finding that its judge attributed at 0.9, each recorded by one run only and none meeting a rule of the remedy table WHEN their exit decides them THEN each is held `one_run` and no issue, comment or outbox entry is made
- GIVEN one such finding that a second thread of the workflow also recorded inside the window WHEN the second thread's exit decides it THEN one issue opens
- GIVEN a finding of one run whose facts meet the condition of the rule `loop_budget_blockers_differ` WHEN its exit decides it THEN one issue opens and its remedy line names that rule

### HLF-B2 An engine fault of the outcome lens is not held

WHEN a finding of the outcome lens, class `fault` and side `engine`, would file by any rule of the loop THE loop SHALL file it whatever the number of runs that saw it ([SIL-B3](self-improvement.spec.md)).

- GIVEN an outcome finding of class `fault` and side `engine` that one run recorded WHEN its exit decides it THEN one issue opens
- GIVEN a friction finding of class `fault` and side `engine` that one run recorded and that its judge attributed at 0.9, with no rule of the remedy table WHEN its exit decides it THEN it is held `one_run`

### HLF-B3 The runs that saw a finding are counted by thread

WHEN the loop counts the runs that saw a finding THE loop SHALL count each thread of the workflow on its own state root that recorded the finding's fingerprint, with the finding's class and key ids ([CID-B4](loop-cause-identity.spec.md)), inside `pattern_rule.window_days`, the exit's own thread included and a thread once however many segments it has, and leave out each earlier finding of repeat class `polish` or `undecided` ([FFD-B15](friction-filing-decisions.spec.md)).

- GIVEN a thread whose two segments each recorded the fingerprint WHEN the exit of the second segment counts THEN one run saw it
- GIVEN another thread that recorded the fingerprint 10 days earlier, one that recorded it 31 days earlier and one on another machine whose records this state root does not hold WHEN the exit counts THEN two runs saw it
- GIVEN an earlier thread whose finding of the fingerprint was of class `designed` and one of repeat class `polish` WHEN the exit counts a finding of class `fault` THEN one run saw it ([SIL-B46](self-improvement.spec.md))

### HLF-B4 A rerun is counted with the thread it reran

WHEN a thread is a rerun of another thread, as the `rerun_of` of its records says ([IMD-B17](improvement-data.spec.md)) THE loop SHALL count the two as one run, however many reruns the thread has.

- GIVEN a thread that recorded the fingerprint and a rerun of it that also recorded it WHEN the rerun's exit counts THEN one run saw it
- GIVEN a rerun of that rerun WHEN its exit counts THEN one run saw it
- GIVEN a thread, its rerun and an unrelated thread that each recorded the fingerprint WHEN the unrelated thread's exit counts THEN two runs saw it

### HLF-B5 A finding of a never-filed cause is held whatever the count

WHEN a finding would file by any rule of the loop and is of cause `answer_overrode`, `upstream_confirmed`, `retry_same_failure`, `agent_decided` or `pushback` with any detail, or of cause `retry_passed_unchanged:retry_budget`, or of cause `retries_spent` or `loop_budget_spent` while no rule of the remedy table holds for it ([LRR-B5, LRR-B6](loop-remedy-rules.spec.md)), THE loop SHALL hold it with the reason `never_filed`, however many runs saw it.

- GIVEN a `pushback` finding of one run that its judge attributed at 0.9 and an `answer_overrode:check` finding that names a criterion, recorded by three runs under three distinct requests inside the window WHEN their exits decide them THEN each is held `never_filed`, not `one_run`, and no issue opens
- GIVEN a `retries_spent` finding of one run whose unit's checks failed `a` and whose last judgement blocked `b` WHEN its exit decides it THEN one issue opens whose remedy line names `retry_accounting_ids_differ`
- GIVEN a `retries_spent` finding whose facts meet no rule, recorded by four runs WHEN the fourth run's exit decides it THEN it is held `never_filed`

### HLF-B6 A held finding is recorded with one reason word

WHEN the loop holds a finding THE loop SHALL record it with one reason word of the closed list `one_run`, `never_filed` and `hold_unavailable` (HLF-B11), as it records a finding it does not file for another reason ([FFD-B19](friction-filing-decisions.spec.md)).

- GIVEN a finding held `one_run` and a finding held `never_filed` at one exit WHEN the loop child ends THEN its `loop_summary` has `held_back` with `one_run` 1 and `never_filed` 1 ([SIL-B54](loop-summary-and-review-retries.spec.md)) and the thread's findings hold both
- GIVEN a code host that records every request WHEN the exit of a held finding ends, in a filing and in a dry run, THEN the host received no write and its outbox holds no entry for the finding
- GIVEN an open loop issue that holds the cause of a finding held `one_run` WHEN its exit ends THEN the issue gets no comment

### HLF-B7 A held finding files at the first exit that meets the rule, once

WHEN a finding with the fingerprint of a held finding would file at a later exit and passes the hold THE loop SHALL file it by the filing path of every finding ([OEV-B15](loop-event-reports.spec.md), [ISS-B7](loop-issues.spec.md)), and SHALL not file the held finding itself.

- GIVEN a finding held `one_run` or `hold_unavailable` at the exit of thread `a` and the fingerprint also recorded by thread `b` inside the window WHEN `b` exits THEN one issue opens for it and the finding of `a` is not filed
- GIVEN that issue open and a thread `c` that records the fingerprint WHEN `c` exits THEN the issue gets a comment and no second issue opens
- GIVEN the finding held at `a`, the issue cap reached for the day and the fingerprint recorded by `b` WHEN `b` exits THEN its create waits in the outbox as any create does ([ICAP-B5](loop-issue-cap.spec.md)) and the finding of `a` is not filed

### HLF-B8 The held findings are listed, their number first

WHEN `improve held [--json]` is given THE engine CLI SHALL print the number of findings held first and then each of them once, newest first by the time it was recorded, with its workflow, thread, cause, unit, reason word and the number of runs that saw it (HLF-B3), in text or, with `--json`, in one document that holds `count` and then `held`, a list of rows with the keys `workflow`, `thread`, `cause`, `unit`, `reason` and `runs`.

- GIVEN a finding held `one_run` after one run and a finding of a never-filed cause held `never_filed` after three runs WHEN `improve held` runs THEN its first line says 2 held and the next two lines each show workflow, thread, cause, unit, reason word and the runs seen, 1 and 3
- GIVEN the same findings WHEN `improve held --json` runs THEN the document holds `count` 2 before `held`, whose two rows hold those values under the keys
- GIVEN no held finding WHEN `improve held` runs THEN it says 0 held and lists no row

### HLF-B9 A finding that files leaves the list

WHEN `improve held` runs THE engine CLI SHALL list only a finding that is still held: one held inside `pattern_rule.window_days`, with no issue opened and no comment added or edited since by a finding of its fingerprint that holds its key ids ([CID-B1](loop-cause-identity.spec.md)) or none.

- GIVEN findings of one fingerprint held `one_run` with the key id `a` and with the key id `b` WHEN the fingerprint is then filed for `a` and `improve held` runs THEN only the finding of `b` is listed
- GIVEN a finding held 31 days earlier and one held 29 days earlier WHEN `improve held` runs THEN only the second is listed
- GIVEN a finding held `never_filed` at the exit of thread `a` and the same fingerprint held `never_filed` at the exit of a later thread `b` WHEN `improve held` runs THEN both are listed, one row for each thread, each with 2 runs seen, counted when the list runs

### HLF-B10 The listing shows no text of a run and writes nothing

WHEN `improve held` runs THE engine CLI SHALL make no request to a code host, leave the state root unchanged and print only ids, cause codes, reason words, the dry-run mark (HLF-B13) and numbers.

- GIVEN a fixture state root that holds held findings and a code host that records every request WHEN `improve held` runs, with and without `--json`, THEN the host received no request and the state root's hash is unchanged
- GIVEN a run whose request, feedback and notes each hold a canary word WHEN `improve held` runs THEN no canary is in any line of either output

### HLF-B11 A failing hold holds each finding it could have held

WHEN applying the hold to the findings of an exit that files or runs dry ([LFS-B5](loop-filing-state.spec.md)) fails with an error THE loop SHALL hold each finding of the exit that would file by any rule of the loop, except an engine fault of the outcome lens (HLF-B2), with the reason `hold_unavailable`.

- GIVEN an exit with a finding that would open an issue, a finding of a cause whose open loop issue holds its "seen again" comment and an engine fault of the outcome lens WHEN applying the hold fails THEN the first two are recorded `hold_unavailable`, the code host received no write for them and the outbox holds no entry, and the third opens one issue
- GIVEN the same exit in a dry run WHEN the loop child ends THEN its `loop_summary` has `held_back` with `hold_unavailable` 2 as the filing's has, and no `would_file`, `would_comment`, `would_edit` or `would_bind` record and no draft names the two ([FFD-B19](friction-filing-decisions.spec.md))
- GIVEN the same exit with a failure whose message holds a canary word, and a parent run that exited 0 WHEN the loop child ends THEN the parent's exit code is 0 ([SIL-B1](self-improvement.spec.md)), the thread's findings still hold each finding of the exit and the canary is in no record, outbox entry, comment or line of `improve held`

### HLF-B12 A finding held at several exits is listed once

WHEN `improve held` runs and the loop held the finding of one fingerprint and the same key ids ([CID-B1](loop-cause-identity.spec.md)) that one thread recorded at more than one exit THE engine CLI SHALL list it once, with the reason and the dry-run mark (HLF-B13) of the latest of those holds.

- GIVEN a finding held `hold_unavailable` at one exit of a thread and `one_run` at a later exit of that thread WHEN `improve held` runs THEN its first line says 1 held and one row shows the finding with the reason `one_run`
- GIVEN a finding held `one_run` at two exits of one thread WHEN `improve held` runs THEN its first line says 1 held and one row shows it

### HLF-B13 A hold at a dry run is listed and marked

WHEN `improve held` lists a finding whose latest hold was at an exit that ran dry ([LFS-B5](loop-filing-state.spec.md)) THE engine CLI SHALL mark its row as a dry run, with the words `dry run` at the end of its line in text and the member `dry_run` with the value `true` with `--json`, and give every other row no mark.

- GIVEN an exit that ran dry and an exit that filed, each holding one finding WHEN `improve held` runs THEN its first line says 2 held, two lines follow and only the line of the dry run's finding ends in `dry run`
- GIVEN the same findings WHEN `improve held --json` runs THEN `count` is 2, `held` has two rows and only the dry run's row holds `dry_run`, with the value `true`
- GIVEN a finding held at an exit that ran dry and held again at a later exit of its thread that did not run dry WHEN `improve held` runs THEN it is listed once, with no mark

### HLF-B14 A loop summary is one pass, failing, idle or good

WHEN the engine CLI reads a `loop_summary` record that holds a `ts` ([SIL-B22](loop-summary-and-review-retries.spec.md)) THE engine CLI SHALL take it as one pass, a dry run's included: failing when its `held_back` counts `hold_unavailable` above 0 ([SIL-B54](loop-summary-and-review-retries.spec.md)), idle when its `filed` is 0 and its `held_back` counts no finding, and good in every other case.

- GIVEN a summary with `filed` 1 whose `held_back` counts `hold_unavailable` 1, and one with `filed` 0 whose `held_back` counts `one_run` 1 WHEN the passes of their workflow are counted THEN the first is a failing pass and the second a good pass
- GIVEN a summary with `filed` 0 and an empty `held_back`, and one with `filed` 1 and an empty `held_back` WHEN the passes of their workflow are counted THEN the first is an idle pass and the second a good pass
- GIVEN a summary written by a dry run and a summary that holds no `ts` WHEN the passes of their workflow are counted THEN the first is a pass and the second is not one

### HLF-B15 The failing passes in a row are counted from the newest pass

WHEN the engine CLI counts the failing passes of a workflow in a row THE engine CLI SHALL order the passes (HLF-B14) of all its threads by `ts`, then thread name, then place in the thread's `loop.jsonl`, the greater being the newer, count the failing passes from the newest up to the first good pass, leave out the idle passes, and give the `ts` of the oldest counted as where the run starts.

- GIVEN the passes of one workflow, oldest first: good, failing, idle, failing, failing WHEN they are counted THEN 3 failing passes are in a row and the run starts at the `ts` of the first failing pass after the good one
- GIVEN the passes of one workflow, oldest first: failing, failing, good WHEN they are counted THEN no failing pass is in a row
- GIVEN a failing pass in thread `a` and a good pass in thread `b` of one workflow, both with the same `ts` WHEN they are counted THEN the good pass is the newer and no failing pass is in a row

### HLF-B16 `attention` names a hold that has been unavailable for passes in a row

WHEN `attention` is given THE engine CLI SHALL print, for each workflow whose hold has been unavailable for 2 or more passes in a row (HLF-B15) and for no other, one line `hold  <workflow>: unavailable for <passes> consecutive passes since <time>` after the items, and with `--json` carry the member `hold_unavailable`, holding `passes` and `since`, in the workflow's entry of `loop[]`, never among `items`, whether or not [CLI-B20](engine-cli.spec.md) shows a summary of the workflow.

- GIVEN a workflow whose newest three passes each count `hold_unavailable` in `held_back` and whose pass before them filed a finding WHEN `attention` runs THEN it prints one line that says the hold has been unavailable for 3 consecutive passes since the `ts` of the oldest of the three, and `--json` holds in the workflow's entry of `loop[]` `hold_unavailable` with `passes` 3 and that `ts` as `since`, and `items` holds nothing about it
- GIVEN a workflow whose newest pass counts `hold_unavailable` and whose pass before it filed a finding WHEN `attention` runs THEN it prints no hold line and no entry of `loop[]` holds `hold_unavailable`
- GIVEN a workflow with two failing passes and a newer idle pass whose summary holds no finding, no observation and no failed review WHEN `attention` runs THEN it prints the line for 2 consecutive passes and no summary of the workflow ([CLI-B20](engine-cli.spec.md)), and `--json` holds the workflow's entry of `loop[]` with `hold_unavailable` with `passes` 2

### HLF-B17 `report --loop` names the same hold under its workflow

WHEN `report --loop` is given ([IMD-B22](improvement-data.spec.md)) THE engine CLI SHALL print under each workflow whose hold HLF-B16 names, and under no other, the line of HLF-B16, and with `--json` carry in its entry the member `hold_unavailable` of HLF-B16, whatever the report's window.

- GIVEN a workflow whose newest three passes each count `hold_unavailable` in `held_back` WHEN `report --loop` runs THEN under the workflow it prints the line for 3 consecutive passes since the `ts` of the oldest of the three, and `--json` holds `hold_unavailable` with `passes` 3 and `since` in its entry
- GIVEN the same workflow and a window that starts after the three passes WHEN `report --loop` runs THEN the line still says 3 consecutive passes
- GIVEN a state root with no `loop_summary` record and one whose workflows each have a good pass as their newest WHEN `report --loop --json` runs THEN no workflow's entry holds `hold_unavailable` and the text holds no hold line

## Acceptance criteria

- HLF-AC1 (HLF-B1, HLF-B3, HLF-B4): Against a fake code host and fixture runs of an engine fixture workflow with no rule of the remedy table meeting them, a finding that one thread recorded in two segments and a finding that a thread and its rerun recorded are each held `one_run` and open no issue, the same finding recorded by a second thread opens one issue, and a review finding, a cost finding whose figure is not recorded and a judged friction finding of one run are each held `one_run`
- HLF-AC2 (HLF-B1): Against a fake code host, a fixture finding of one run whose facts meet a rule of the remedy table opens one issue whose remedy line names that rule
- HLF-AC3 (HLF-B2): Against a fake code host, an outcome-lens finding of class `fault` and side `engine` that one run recorded opens one issue, and a friction finding of that class and side that one run recorded is held `one_run`
- HLF-AC4 (HLF-B3, HLF-B4): Against fixture findings of one workflow, a thread of two segments counts one run, another thread 10 days earlier makes two, a thread 31 days earlier or on another machine's state root adds none, an earlier thread's finding of class `designed` or of repeat class `polish` adds none to a finding of class `fault` while one of class `infra` counts for a finding of class `infra`, one that holds other key ids adds none, and a rerun counts with the thread it reran, also when it is a rerun of a rerun
- HLF-AC5 (HLF-B1, HLF-B5): Against a fake code host, each cause of the closed list of HLF-B5 recorded by three fixture runs under three requests is held `never_filed` and opens no issue, a `pushback` finding of one run that its judge attributed at 0.9 is held `never_filed` and not `one_run`, a `retries_spent` and a `loop_budget_spent` finding whose facts meet a rule open one issue from one run, one whose facts meet none is held `never_filed` from four runs, and a `retry_passed_unchanged` finding of another detail than `retry_budget` recorded by three runs opens one issue
- HLF-AC6 (HLF-B6): Against a fake code host, a held finding stays in the thread's findings, is counted by its reason in the `held_back` of the `loop_summary` and causes no issue, comment or outbox entry, in a filing and in a dry run, also when an open loop issue holds its cause
- HLF-AC7 (HLF-B7): Against a fake code host, a finding held at one thread's exit opens one issue when a second thread records its fingerprint, a third thread's finding comments on that issue and opens none, the held finding is not filed on its own, and with the cap reached the create waits in the outbox
- HLF-AC8 (HLF-B8): With fixture held findings, `improve held` prints their number first and then a line for each with workflow, thread, cause, unit, reason word and runs seen, `improve held --json` gives `count` before `held` with those values, and with none held it says 0 held and lists no row
- HLF-AC9 (HLF-B9): With fixture held findings, `improve held` lists neither a finding held 31 days earlier nor one whose fingerprint and key ids a later exit opened an issue or edited a comment for, lists one held 29 days earlier and one whose fingerprint a later exit filed for other key ids only, and lists a fingerprint held at the exits of two threads as one row for each thread
- HLF-AC10 (HLF-B10): With a fixture state root, a recording code host and a canary planted in a run's request, feedback and notes, `improve held` and `improve held --json` make no request to the host, leave the state root's hash unchanged and print no canary
- HLF-AC11 (HLF-B11): Against a fake code host and a fixture exit whose hold fails with an error, a finding that would open an issue and one whose cause an open loop issue holds with its "seen again" comment are each recorded `hold_unavailable`, the host received no write for them and the outbox holds no entry, `held_back` of the `loop_summary` counts the word, an engine fault of the outcome lens opens one issue, and the same exit in a dry run records the same words and leaves no `would_file`, `would_comment`, `would_edit` or `would_bind` record and no draft for them
- HLF-AC12 (HLF-B11): With a fixture loop child whose hold fails with a message that holds a canary word, the parent's exit code is unchanged, the thread's findings still hold each finding the hold could not decide, and the canary is in no record of the loop, no outbox entry, no comment and no line of `improve held`
- HLF-AC13 (HLF-B7, HLF-B11): Against a fake code host, a finding recorded `hold_unavailable` at one thread's exit is not filed on its own, opens one issue when a second thread records its fingerprint and exits with a hold that does not fail, and is held `one_run` when a later exit of its own thread records its fingerprint with a hold that does not fail and no rule of the remedy table names its remedy
- HLF-AC14 (HLF-B12): With fixture records of one thread that held a finding `hold_unavailable` at one exit and `one_run` at a later one, `improve held` says 1 held and lists one row with `one_run`, lists two findings of one thread and fingerprint that hold different key ids as two rows, and the number in its first line equals the rows shown, in text and with `--json`
- HLF-AC15 (HLF-B13): With fixture records of an exit that ran dry and one that filed, each holding one finding, `improve held` says 2 held and ends only the dry run's line with `dry run`, `improve held --json` gives `count` 2 and the member `dry_run` with the value `true` in only the dry run's row, and a finding held at a dry-run exit and at a later exit that filed is listed once with no mark
- HLF-AC16 (HLF-B14, HLF-B15, HLF-B16): On a fixture state root whose workflow has `loop_summary` records in several threads, `attention` prints one line for the workflow that says its hold has been unavailable for 3 consecutive passes since the `ts` of the oldest of its newest three failing passes, also when an idle pass lies between two of them or a dry run wrote one of them, and `attention --json` holds `hold_unavailable` with `passes` 3 and that `ts` as `since` in the workflow's entry of `loop[]`, nothing about it in `items`, and neither the line nor the member holds anything of a run but the workflow's name, the number and the time
- HLF-AC17 (HLF-B14, HLF-B15, HLF-B16): On fixture records, `attention` prints no hold line and `attention --json` holds no `hold_unavailable` for a workflow whose only failing pass is its newest, for one whose newest pass filed a finding or held one back as `one_run`, and for one whose failing pass and good pass have the same `ts` with the good pass in the thread named later, and, after two failing passes and a newer idle pass whose summary holds no finding, no observation and no failed review, prints the line for 2 passes and no summary of the workflow while `attention --json` holds `hold_unavailable` with `passes` 2 in the workflow's entry of `loop[]`
- HLF-AC18 (HLF-B15, HLF-B17): `report --loop` and `report --loop --json` on the fixture records of HLF-AC16 print the same line under the workflow and hold the same member in its entry, also in a window that starts after every pass, and print and hold nothing of the hold for a workflow whose only failing pass is its newest, on a state root with no `loop_summary` record and on one with no failing pass
- HLF-AC19 (HLF-B16, HLF-B17): `attention` and `report --loop`, each with and without `--json`, leave the state root's hash unchanged ([CLI-B8](engine-cli.spec.md)), and after a fixture good pass is appended to a workflow that has the line, the next `attention` and the next `report --loop` print no hold line and hold no `hold_unavailable`
