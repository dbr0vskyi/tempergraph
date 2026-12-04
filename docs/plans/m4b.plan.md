---
task: m4b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/repeat-classes.spec.md, plugins/tempergraph/docs/specs/environment-causes.spec.md, plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md, plugins/tempergraph/docs/specs/friction-causes.spec.md, plugins/tempergraph/docs/specs/judge-and-verdict.spec.md, plugins/tempergraph/docs/specs/run-events.spec.md, plugins/tempergraph/docs/specs/loop-failure-facts.spec.md, plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md, plugins/tempergraph/docs/specs/self-improvement.spec.md]
---

# Plan: the loop files a repeat only when its cause can be fixed, and names the kind of cause

## 0. Hand-off

- Triage note: `docs/tasks/m4b.triage.md`
- Hand-off: `docs/tasks/m4b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/repeat-classes.spec.md` (RPC-B1 to RPC-B13), `plugins/tempergraph/docs/specs/environment-causes.spec.md` (ENC-B1 to ENC-B4), `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (whole), `plugins/tempergraph/docs/specs/friction-causes.spec.md` (FRC-B1, B7, B14, B17, B19, B20), `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` (JDG-B25, JDG-AC16), `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B29, EVT-AC14), `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md` (LFF-B12, LFF-AC12), `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B54, SIL-AC65), and the task `batch-queue/tasks/m4-polish-or-avoidable-repeat.md`. No spec is missing, open or contradictory for this plan.
- Extra files opened, beyond the hand-off's reading list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands, and that no output of a regeneration is a file of this change); `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` lines 1040-1276 (where `file` writes the `recorded`, `would_file` and `would_comment` results that a decision's records copy) and `improve/loop_summary.py` lines 30-100 (the summary reads those results, so it needs no code change); `plugins/tempergraph/engine/src/tempergraph/improve/child.py` lines 446-672 (where the records of a decision are written); and by search, the existing tests that pin the rules that change: `test_friction_causes.py`, `test_improve.py`, `test_answer_findings.py`, `test_filing.py`, `test_filing_rule_from_runs.py`, `test_friction_replay.py`, `test_friction_base_rate.py`, `test_friction_rate_causes.py`, `test_loop_summary.py`, `test_hold_filing_guide.py`.
- Why this design: the hand-off's specs already fix every rule, so the work is three layers in the order the data flows. The run writes the two facts a repeat is read from (`marks`, `changed`); `improve/causes.py` counts each repeat under one signal word and gives the finding its class; the decision reads the class and the machines. The summary, the dry run and the "seen again" comment need no rule of their own: they read the same decision and the same results.
- Lines left to the plan, and where each is settled:
  - U7 (where the polish count is kept): in each finding's `signals` (`repaired`) and in each summary's `held_back` (`polish`); both are R4 and R8, and `m5` needs no further field, so none is added.
  - U8 (byte budgets): the two new specs hold the rules and the changed specs are within their budgets as discovery left them; R10 runs `tests/test_spec_budget.py` and a code change that needs a spec edit stops the run.
  - U9 (the `d2` record is not on this branch): no row; no spec of this change carries the mark "changes with request m4b", so none is removed, and the wording is aligned when the record merges.
  - The tests for AC 5 build the three issues' records to the shape the engine wrote before `marks` and `changed` existed, with generic ids (R9); the owner's machine records are not in the repository.
  - Pairing a failed check or a block with the next attempt of its unit and item (a look-ahead over the segment's records, keyed by child, unit and item, skipping a step session that failed between): R3.
  - A retry budget spent with no pause record (run exit reason `budget`) is `paused`, read at the unit of the last open failure: R3.
  - Order in `filing.decide`: the repeat class is read before the count and attribution rules, and the environment rule before the early return for a class other than `fault`: R5, R7.
  - SIL-B18 and SIL-B35 are read as findings of class `fault`, the only ones the friction judge is asked about (`improve/child.py` line 452); a finding of class `infra` files by ENC-B3 with no judge answer: R7.
  - An older history line holding `recovered` and no `repeat_class` is counted as FFD-B15 says, so the code stops reading `recovered`: R5.
  - The friction judge's prompt still lists a polish finding, which FFD-B11 records whatever it answers; no change: R5.
  - The remedy of `environmental` and of `answer_overrode:environment` names the check and the environment (ENC-B1, FRC-B14); no spec states another text for `infra:<cause>`, so it keeps its own: R7.
  - A person's `retry` findings, `retries_spent`, `check_repeat`, `no_change`, `retry_burst` and `retry_same_path` keep today's rules and hold no repeat class (RPC-B1 names four causes): no requirement.
  - The executor version is not compared when an infra cause recurs; ENC-B2 and ENC-B3 count machines only: no requirement.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 3 | The `judgement` record holds `marks`, the judge's marks of each blocker as ids and booleans, an empty object when none was given | JDG-B25, JDG-AC16 |
| R2 | AC 3 | The `gate` record holds `changed`, whether the attempt's step changed files, and none when the attempt ran no step session | EVT-B29, EVT-AC14 |
| R3 | AC 1, AC 3 | Each failed check or judge block is counted as one repeat under the first fitting signal word of `defect_elsewhere`, `paused`, `judge_unread`, `unchanged`, `repeated`, `repaired`, else `unrecorded`, from the next records of its unit and item | RPC-B2, RPC-B3, RPC-B4, RPC-B5, RPC-B6, RPC-B7, RPC-B8, RPC-B9, RPC-AC2, RPC-AC3, RPC-AC4, RPC-AC5, RPC-AC6, RPC-AC7, FRC-B17 |
| R4 | AC 1, AC 2, AC 3 | A finding of `check_fail`, `judge_blocked`, `trip_back` or `loop_budget_spent` holds `repeat_class` and `signals` (ids, words, numbers); a trip back and a spent loop budget are class `fault` and count each `BACK` under `defect_elsewhere` and hold `failed`; a judge block is class `fault` whatever its gate did | RPC-B1, RPC-B10, RPC-B11, RPC-B13, FRC-B1, FRC-B19, FRC-B20, RPC-AC1, RPC-AC9 |
| R5 | AC 1, AC 3 | A finding of repeat class `polish` or `undecided` is recorded with that word and files nothing by count or attribution, whatever its judge answered; the pattern rule leaves out earlier findings of those classes and counts a line with no `repeat_class`; an `avoidable` finding files as today's rules allow; a `designed` finding still files nothing | FFD-B11, FFD-B12, FFD-B13, FFD-B15, FFD-B17, FFD-B18, FFD-AC11, FFD-AC15, FFD-AC18 |
| R6 | AC 2, AC 3 | The `loop_result`, `issue_filed` and `issue_commented` records of a finding that holds `repeat_class` hold it and its `signals`, a dry run's `would_file` and `would_comment` included; the evidence line of an issue and of a "seen again" comment shows the class and each signal word with its number | RPC-B12, RPC-AC8, LFF-B12, LFF-AC12 |
| R7 | AC 4 | A cause of the environment (`environmental`, `infra:<cause>` of a side other than the host, `answer_overrode:environment`) is a finding of class `infra` and side of its cause; recorded `local` with `machines` when fewer than `environment.min_machines` machines (default 2) recorded its fingerprint in the window, filed with the reason `recurring` and `machines` when enough did, by recurrence alone, only if it names a failing thing; machines are counted over findings of any class; `proceed` with the operator reason `environment` follows the same rule | ENC-B1, ENC-B2, ENC-B3, ENC-B4, ENC-AC1, ENC-AC2, ENC-AC3, FRC-B7, FRC-B14, FFD-B5, FFD-B17, FFD-AC5, FFD-AC17 |
| R8 | AC 1, AC 5 | A finding recorded with a reason writes no issue, comment, outbox entry or draft, in a dry run too; the loop summary counts the new reasons (`polish`, `undecided`, `local`) in `held_back` and every finding in `recorded`, its other figures unchanged; a polish finding stays class `fault`, so the local backlog and what reads it still see it | FFD-B19, FFD-AC19, SIL-B54, SIL-AC65 |
| R9 | AC 5 | A test reclassifies the causes of the three live issues from records written before `marks` and `changed` existed, with generic ids and no workflow, unit or criterion name of the issues, and shows which findings file: a block repeated at the next judgement files, one that is not and a check that passes are `undecided` and file nothing; a replay and a dry run of it agree | FFD-AC20, RPC-AC6, RPC-AC7 |
| R10 | AC 5 | The specs stay within their byte budgets, each new test carries the id it proves, the engine names no workflow, and the guide that states the old rules says the new ones | FFD-AC12, FFD-AC21 |

## 2. Phases

### Phase 1: The run records the two facts a repeat is read from

Goal: a `judgement` record holds `marks` and a `gate` record holds `changed`, as ids, booleans and no text.
Weight: light

### Phase 2: A finding of a repeat holds its class and signals

Goal: `causes.derive` pairs each failed check and judge block with the next records of its unit and item, counts it under one signal word, gives `check_fail`, `judge_blocked`, `trip_back` and `loop_budget_spent` their `repeat_class`, `signals` and `failed`, and the finding line carries them; the tests that pinned `designed` for a trip back, a spent loop budget and a judge block, and `recovered` for a check, are rewritten to the new rule.
Weight: heavy (many-tests)

### Phase 3: A cause of the environment is local or recurring

Goal: `environmental`, `infra:<cause>` and `answer_overrode:environment` are findings of class `infra` and side of their cause, `environment.min_machines` is a parameter record, and `decide` records one `local` or files it as `recurring` by the machines counted over any class.
Weight: medium

### Phase 4: The decision reads the class

Goal: `filing.decide` records a polish or undecided finding before the count and attribution rules, the pattern rule leaves out those earlier findings and no longer reads `recovered`, the `rate` reasons are `base_rate_unknown`, `base_rate` and `no_failing_thing`, and the records of a decision hold `repeat_class`, `signals` and `machines`.
Weight: medium

### Phase 5: An issue and a comment name the class and signals

Goal: the evidence line of a new issue and of a "seen again" comment shows the class and each signal word with its number, and shows neither for a finding with no `repeat_class`.
Weight: light

### Phase 6: The three live issues are reclassified

Goal: a test builds the records of the three issues as the engine wrote them before the fields, runs them through the loop child in a filing and in a dry run, and shows which findings file, with the summary's other figures unchanged.
Weight: medium

### Phase 7: The guide and the budgets say the new rule

Goal: the guide states the new classes, reasons and recurrence rule, its guide test follows, and the spec budget, form and boundary tests pass.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_repeat_records.py tests/test_judging.py tests/test_events.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_repeat_classes.py tests/test_friction_causes.py tests/test_friction_rate_causes.py tests/test_improve.py tests/test_answer_findings.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_environment_causes.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_friction_causes.py tests/test_friction_replay.py tests/test_friction_base_rate.py tests/test_filing_rule_from_runs.py tests/test_dry_run_matches_filing.py tests/test_loop_summary.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_repeat_classes_live_issues.py tests/test_loop_failure_facts.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_budget.py tests/test_spec_form.py tests/test_engine_workflow_boundary.py tests/test_hold_filing_guide.py`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: it says a trip back, a spent loop budget, a judge block its gate sent back and `answer_overrode:environment` are class `designed` and file nothing, that a check failure its retry repaired is `recovered` and not counted, that `answer_overrode:environment` files nothing, and that the reason `recovered` can be recorded for a steady-rate cause; the change makes each false (lines 7, 11 and 31). It must instead state the classes `polish`, `avoidable` and `undecided` with their signal words, that only `avoidable` findings file, that a cause of the environment is recorded `local` until two machines recorded it and then files with the reason `recurring`, and the new reasons `polish`, `undecided` and `local` in a summary's `held_back`.
