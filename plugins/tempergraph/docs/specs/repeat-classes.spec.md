# Repeat classes of friction findings

## Purpose

Whether a repeat only made a step polish its own work, shows a cause that can be fixed so that it does not happen again, or cannot be decided from the run's records, and the words that say which. A repeat is a failed check or a judge's block of a criterion at a unit and item, taken with what the run's records show after it, or a gate's verdict `BACK`. A finding made of repeats holds a repeat class and the signal words that decided it, as ids, words and numbers only, and the words of a repeat that can be fixed name its kind of cause. The repeat class is a field of its own, `repeat_class`: it is never the `class` of [SIL-B11](self-improvement.spec.md) (`fault`, `infra` or `designed`), which every finding holds and which a repeat class leaves as it is. Workflow owners who read the loop's issues and the engine's maintainers depend on it.

## Depends on

- `friction-causes.spec.md`: a trip back (FRC-B1); a spent loop budget (FRC-B20); a cause reads no text (FRC-B18)
- `friction-filing-decisions.spec.md`: the records of a decision (FFD-B4); a recorded finding files nothing (FFD-B11)
- `improvement-proposals.spec.md`: the clusters of the local backlog (PRP-B12)
- `judge-and-verdict.spec.md`: a judge's mark that it did not open a place (JDG-B15); the marks of a block in the judgement record (JDG-B25)
- `run-events.spec.md`: whether an attempt changed files (EVT-B29)
- `self-improvement.spec.md`: the class of a finding (SIL-B11)

## Does not own

- Whether a finding files or is only recorded, and the reason it carries: `friction-filing-decisions.spec.md`
- How a cause is made from records and given its class `fault`, `infra` or `designed`: `friction-causes.spec.md`
- What an issue or a comment shows of a finding's signals: `loop-failure-facts.spec.md`
- How a cause of the environment files: `environment-causes.spec.md`

## Behaviours

### RPC-B1 A finding of a repeat holds its repeat class and the signals that decided it

WHEN the loop makes a finding of cause `check_fail`, `judge_blocked`, `trip_back` or `loop_budget_spent` THE loop SHALL give it `repeat_class`, one of `polish`, `avoidable` and `undecided` (RPC-B11), and `signals`, the number of its repeats under each signal word of RPC-B2, as words and numbers only, as [FRC-B18](friction-causes.spec.md) asks of every cause.

- GIVEN a unit whose check failed once and whose retry changed files and passed WHEN the segment exits THEN `check_fail:<unit>` holds `repeat_class` `polish` and `signals` `repaired` 1
- GIVEN a gate that sent the run back once WHEN the segment exits THEN `trip_back:<unit>` holds `repeat_class` `avoidable` and `signals` `defect_elsewhere` 1
- GIVEN a finding of cause `gap_escalation` WHEN it is made THEN it holds neither field

### RPC-B2 The signal words are a fixed list

WHEN the loop counts a repeat THE loop SHALL count it under one word, the first that fits of `defect_elsewhere`, `paused`, `judge_unread`, `unchanged` and `repeated` (the kinds of cause, RPC-B3 to RPC-B7) and `repaired` (RPC-B8), or under `unrecorded` (RPC-B9) when none fits, and under no other word.

- GIVEN a block that its gate answered with `BACK` and that the judge marked as unread WHEN it is counted THEN its word is `defect_elsewhere`
- GIVEN a failed check that a pause at its unit followed before any later check WHEN it is counted THEN its word is `paused`

### RPC-B3 A gate that answers `BACK` makes the repeat `defect_elsewhere`

WHEN a failed check or a judge's block at a unit and item is followed by a gate verdict `BACK`, whether it routed the run back ([FRC-B1](friction-causes.spec.md)) or the spent loop budget kept it ([FRC-B20](friction-causes.spec.md)), or the judge's marks give the block `defect_in` or `no_change` ([JDG-B25](judge-and-verdict.spec.md)), so that its defect is in an earlier output or beyond the step's own work, THE loop SHALL count the repeat `defect_elsewhere`.

- GIVEN a block on `c1` that a gate verdict `BACK` to an earlier unit followed WHEN it is counted THEN its word is `defect_elsewhere`
- GIVEN a block whose marks hold `no_change`, or `defect_in` naming an earlier output, and a gate that retried the step WHEN it is counted THEN its word is `defect_elsewhere`
- GIVEN a block with no such mark and a gate that retried the step WHEN it is counted THEN its word is not `defect_elsewhere`

### RPC-B4 A repeat that ends in a pause is `paused`

WHEN a failed check or a judge's block at a unit and item is followed, before any later check or judgement of that unit and item, by a pause there or by the end of the run for its spent retry budget THE loop SHALL count the repeat `paused`.

- GIVEN a check that failed and a pause at its unit that the segment ended on WHEN the check is counted THEN its word is `paused`
- GIVEN a check that failed, a pause answered with `retry` and a passing check in the resumed segment WHEN the first segment's repeat is counted THEN its word is `paused`

### RPC-B5 A block the judge did not read is `judge_unread`

WHEN a judge's block carries the mark that its grade rests on a place the judge did not open ([JDG-B15](judge-and-verdict.spec.md)) THE loop SHALL count the repeat `judge_unread`.

- GIVEN a block on `c1` whose marks hold `unread` for `c1`, followed by a retry WHEN it is counted THEN its word is `judge_unread`
- GIVEN a block on `c1` whose marks are empty, followed by a retry that changed files and whose judgement does not block on `c1` WHEN it is counted THEN its word is not `judge_unread`

### RPC-B6 A retry that changed nothing is `unchanged`

WHEN the next attempt of the unit and item is recorded to have changed no file in the workspace ([EVT-B29](run-events.spec.md)) THE loop SHALL count the repeat `unchanged`, whether its check or judgement passes or fails.

- GIVEN a failed check and a next attempt whose gate says it changed no file and whose check passed WHEN the failure is counted THEN its word is `unchanged`
- GIVEN a block on `c1` and a next attempt whose gate says it changed no file and whose judgement blocks on `c1` WHEN the block is counted THEN its word is `unchanged`

### RPC-B7 A failure that comes at the next attempt too is `repeated`

WHEN the next check of the unit and item fails, or its next judgement blocks on the same criterion, THE loop SHALL count the repeat `repeated`.

- GIVEN a block on `c1` and a next judgement of the same unit and item that blocks on `c1` after a retry that changed files WHEN the block is counted THEN its word is `repeated`
- GIVEN a block on `c1` and a next judgement that blocks on `c2` only, after a retry that changed files WHEN the block on `c1` is counted THEN its word is `repaired`

### RPC-B8 A retry that answered the feedback with a change is `repaired`

WHEN the next attempt of the unit and item, with no pause between, is recorded to have changed files and its check passes or its judgement does not block on the criterion, and, for a judge's block, the block's judgement was recorded with its marks, THE loop SHALL count the repeat `repaired`.

- GIVEN a failed check, a retry whose gate says it changed files and a passing check WHEN the failure is counted THEN its word is `repaired`
- GIVEN a block on `c1` recorded with no marks given and a retry that changed files whose judgement does not block on `c1` WHEN the block is counted THEN its word is `repaired`
- GIVEN a block on `c1` whose judgement record holds no marks field WHEN the block is counted THEN its word is not `repaired`

### RPC-B9 A repeat the records do not decide is `unrecorded`

WHEN none of RPC-B3 to RPC-B8 fits a repeat because a record it reads is missing (no later check or judgement of the unit and item, no record of whether the next attempt changed files, or a judgement with no marks field) THE loop SHALL count it `unrecorded`.

- GIVEN a failed check that ended a segment with no pause and no later check of its unit and item WHEN the failure is counted THEN its word is `unrecorded`
- GIVEN a failed check followed by a passing check whose gate record says nothing of changed files WHEN the failure is counted THEN its word is `unrecorded`

### RPC-B10 A trip back and a spent loop budget are `defect_elsewhere`

WHEN the loop makes the finding `trip_back:<unit>` or `loop_budget_spent` THE loop SHALL count each gate verdict `BACK` it is made of as one repeat, under `defect_elsewhere`.

- GIVEN a gate that sent the run back twice to one unit WHEN the segment exits THEN `trip_back:<unit>` holds `signals` `defect_elsewhere` 2
- GIVEN a gate whose verdict `BACK` paused the run for its spent loop budget WHEN the segment exits THEN `loop_budget_spent` holds `signals` `defect_elsewhere` 1

### RPC-B11 A finding is `avoidable` when a repeat shows a kind of cause

WHEN the loop gives a finding `repeat_class` THE loop SHALL give it `avoidable` when its `signals` hold a kind of cause, `undecided` when they hold `unrecorded` and no kind of cause, and `polish` otherwise.

- GIVEN `signals` `repaired` 5 and `repeated` 1 WHEN the class is given THEN it is `avoidable`
- GIVEN `signals` `repaired` 5 and `unrecorded` 1 WHEN the class is given THEN it is `undecided`
- GIVEN `signals` `repaired` 5 WHEN the class is given THEN it is `polish`, which [FFD-B11](friction-filing-decisions.spec.md) records without filing

### RPC-B12 The record of a decision holds the repeat class and the signals

WHEN the loop writes a `loop_result`, `issue_filed` or `issue_commented` record for a finding that holds `repeat_class` THE loop SHALL put in it `repeat_class` and `signals` as the finding holds them, beside the numbers of [FFD-B4](friction-filing-decisions.spec.md), a dry run's `would_file` and `would_comment` records included.

- GIVEN an avoidable finding that files WHEN its issue opens THEN its `issue_filed` record holds `repeat_class` `avoidable` and its `signals`
- GIVEN a finding recorded `polish` WHEN the loop child ends THEN its `loop_result` record holds `repeat_class` `polish` and its `signals`
- GIVEN a dry run in which an avoidable finding would file WHEN the loop child ends THEN its `would_file` record holds both

### RPC-B13 A trip back and a spent loop budget name what failed

WHEN the loop makes the finding `trip_back:<unit>` or `loop_budget_spent` THE loop SHALL give it `failed`, the ids of the failed checks and the blockers of its unit's last attempt, as [FFD-B20](friction-filing-decisions.spec.md) gives them to `retries_spent`.

- GIVEN a gate that sent the run back after a judgement that blocked on `c1` WHEN the segment exits THEN `trip_back:<unit>` holds `failed` `c1`
- GIVEN a loop budget spent after a check that failed the criteria `a` and `b` WHEN the segment exits THEN `loop_budget_spent` holds `failed` `a` and `b`
- GIVEN a gate whose last attempt named no id WHEN the segment exits THEN the finding holds no `failed`

### RPC-B14 A repeat class leaves the class of a finding as it is

WHEN the loop gives a finding a repeat class THE loop SHALL keep in the thread's findings the `class` that its cause gives it ([SIL-B11](self-improvement.spec.md)), whatever the repeat class.

- GIVEN a `check_fail:<unit>` finding of repeat class `polish` WHEN the thread's findings are read THEN its class is `fault`
- GIVEN a `trip_back:<unit>` finding of repeat class `avoidable` WHEN the thread's findings are read THEN its class is `fault`
- GIVEN a `check_fail:<unit>` finding of repeat class `undecided` WHEN `improve backlog` lists its clusters ([PRP-B12](improvement-proposals.spec.md)) THEN a cluster holds its fingerprint

## Acceptance criteria

- RPC-AC1 (RPC-B1, RPC-B11): A fixture run whose check fails once and passes on a retry that changed files leaves `check_fail:<unit>` with `repeat_class` `polish` and `signals` `repaired` 1, one whose gate sends the run back once leaves `trip_back:<unit>` with `avoidable` and `defect_elsewhere` 1, `signals` of `repaired` 5 and `repeated` 1 give `avoidable`, of `repaired` 5 and `unrecorded` 1 give `undecided` and of `repaired` 5 alone give `polish`, and a finding of another cause holds neither field
- RPC-AC2 (RPC-B2): A fixture repeat that fits several words is counted under the first of `defect_elsewhere`, `paused`, `judge_unread`, `unchanged`, `repeated` and `repaired`, one that fits none under `unrecorded`, and no finding of a fixture run holds a signal word outside those seven
- RPC-AC3 (RPC-B3, RPC-B10): Fixture runs whose gate answers a block or a failed check with `BACK`, routed or kept by the spent loop budget, and one whose judge marks the defect of a block in an earlier unit under a retrying gate leave `defect_elsewhere`, a block marked `no_change` under a retrying gate does too, a block with no such mark under a retrying gate does not, a gate that sends the run back twice leaves `trip_back:<unit>` with `defect_elsewhere` 2, and a verdict `BACK` that pauses for the spent loop budget leaves `loop_budget_spent` with `defect_elsewhere` 1
- RPC-AC4 (RPC-B4): A fixture failed check that a pause ends the segment on, and one whose pause was answered with `retry` and whose next check passes in the resumed segment, each leave `paused` for the first segment's repeat
- RPC-AC5 (RPC-B5, RPC-B6): A fixture block marked `unread` leaves `judge_unread`, one with empty marks does not, and a next attempt whose gate says it changed no file leaves `unchanged` for a failed check that then passes and for a block that the next judgement repeats
- RPC-AC6 (RPC-B7, RPC-B8): A fixture block on `c1` whose next judgement, after a retry that changed files, blocks on `c1` leaves `repeated`, one whose next judgement blocks on `c2` only leaves `repaired`, a failed check, a retry whose gate says it changed files and a passing check leave `repaired`, and a block whose judgement record holds no marks field does not
- RPC-AC7 (RPC-B9): A fixture failed check that ends a segment with no pause and no later check, one whose passing check has a gate record that says nothing of changed files, and a block recorded with no marks field each leave `unrecorded`
- RPC-AC8 (RPC-B12): The `issue_filed` record of a fixture avoidable finding, the `loop_result` record of one recorded `polish` and the `would_file` record of one that would file in a dry run each hold `repeat_class` and `signals` as the finding holds them
- RPC-AC9 (RPC-B13): A fixture gate that sends the run back after a block on `c1` leaves `trip_back:<unit>` with `failed` `c1`, a spent loop budget after a check that fails the criteria `a` and `b` leaves `loop_budget_spent` with `failed` `a` and `b`, and a last attempt that names no id leaves no `failed`
- RPC-AC10 (RPC-B14): A fixture `check_fail` finding of repeat class `polish` and a `trip_back` finding of repeat class `avoidable` hold class `fault` in the thread's findings, and a `check_fail` finding of repeat class `undecided` is held by a cluster that `improve backlog` lists
