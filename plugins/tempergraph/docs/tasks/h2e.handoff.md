# Hand-off: h2e

## Problem

A gate sends the run back for a criterion until its loop budget is spent and keeps no memory of which criterion blocked in an earlier visit, so a run burns budget on a criterion that keeps blocking. A judge has no way to say that a criterion cannot be met as written, and no document says that nothing inside a run can change a criterion. The documents now state a pause once for a repeated block, a judge's statement that pauses the run and changes no grade, and criteria that stay as stated, with a decision record beside the accepted one.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/repeated-block-pause.spec.md` (RBP-B1 to RBP-B5); a spec of its own by capability, as `judge-unopened-places.spec.md` is for its pause, because the rule has a memory, a payload and two displays that `gate-and-human.spec.md` would have to carry; the exceptions it makes are stated in `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B15, HUM-B17, HUM-AC12)
- G2: `plugins/tempergraph/docs/specs/criterion-cannot-be-met.spec.md` (CNM-B1 to CNM-B4); the derivation it adds is pointed to from `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` (JDG-B13)
- G3: the pause, the stop document and `status --detail` are in RBP-B5 to RBP-B7 and CNM-B5 to CNM-B7, each following the pattern of `plugins/tempergraph/docs/specs/judge-unopened-places.spec.md` (JUO-B6, JUO-B7, JUO-B10, JUO-B11); the two new lists are named in `plugins/tempergraph/docs/specs/stop-document-bound.spec.md` (STD-B21). The stop document spec and the detail document spec need no edit: their pause behaviours (STD-B8, RDD-B13, RDD-B22) say what a pause holds and the specs of each pause reason say which facts it adds
- G4: `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md` (CRS-B1 to CRS-B4); `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md` is not edited, because it owns what an operator may override (RST-B5) and the new rule concerns the parts of a run, which no setting reaches
- G5: `plugins/tempergraph/docs/adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md`, standing beside `plugins/tempergraph/docs/adr/overrides-never-change-what-verifies-the-work.adr.md`, each with a pointer line to the other

## Uncertainties closed

- U1: Assumed: a criterion is identified by the unit whose gate declares it and its id, or its number when it has none as JDG-B25 gives it; the items of a map share it, and a blocker the engine makes for a failure that names no declared criterion (`output`, `answers`, `writer-branches`, `script`, `check`, `step`, `upstream`, `council-dissent`; `run/nodes.py` lines 140, 1105, 1362, 1749, 1769, 1814, 1951 and `run/judging.py` lines 64 and 73-78) counts as no criterion. A blocker's criterion is `c.id or str(f.n)` (`run/judging.py` line 414). If wrong: RBP-B1 and RBP-B2 change which blocks count, and a map's items are counted apart
- U2: Answered: the loop budget counts only trips back per target (`run/gate.py` lines 496-509) and `on_budget_spent` applies only where a budget is spent (`run/gate.py` lines 420-430), so a repeat that pauses before the trip back charges no loop count and meets neither. RBP-B1 puts the pause first, HUM-B15 and HUM-B17 say so, and the scenario and criterion of HUM-B17 that pinned two failures of one criterion at a spent budget now name two criteria (`plugins/tempergraph/docs/specs/gate-and-human.spec.md`)
- U3: Answered: the `judgement` record holds the blockers and the statuses of an attempt and the `check` record the failed criterion ids, each with unit, item and attempt but no visit (`run/nodes.py` lines 2480-2501 and 1797); the `gate` record holds the verdict and the route (`run/nodes.py` lines 2644-2648); the visit comes from the `unit_entered` record (`run/nodes.py` lines 624, 957 and 1182). A retry stays in its visit (`run/gate.py` lines 463-491) and only a trip back starts the next one (`run/gate.py` lines 498-509). A visit's cost is the sum over its sessions as `observe/detail.py` lines 469-483 give a unit's cost; RBP-B5 states it so
- U4: Assumed: no file names the mark or the new pause, so the names are chosen here: the answer key `cannot_be_met` on a criterion's row, the record key `cannot_be_met`, the reasons `cannot_be_met` and `block_repeat`, and the payload keys `cannot_be_met`, `question` and `block_repeat`, copied in shape from `gap`, `gap_statement` and `repeated` (`run/judging.py` lines 38-60, `run/nodes.py` line 2497, `run/gate.py` lines 325-329). If wrong: the names change in CNM-B1 to CNM-B7 and RBP-B1 to RBP-B7 and the tests that carry their ids
- U5: Assumed: both pauses are escalations like `check_repeat` (BUD-B16): they pause with exit 3 whatever `on_budget_spent` says, so a gate that declares `stop` still pauses at a repeat, and an unattended run waits for a person as any escalation does (TCK-B4 in `plugins/tempergraph/docs/specs/schedule-ticks-and-unattended-fires.spec.md`; `run/gate.py` lines 448-450 for an escalation that pauses without a budget). If wrong: RBP-B1 routes through `on_budget_spent` and its third scenario and RBP-AC1 change
- U6: Assumed: the memory is the thread's own history of its visits that ended BACK; no answer clears it (`proceed`, `retry`, `back`, `rewind`, `stop` keep it) and only a visit that grades the criterion MET forgets it. A trip back and a rewind clear judgements, verdicts and facts (`clear_from`, `run/gate.py` lines 35-50), so the plan keeps the memory apart from them. If wrong: RBP-B4 changes, for example a `retry` starts a count
- U7: Assumed: "every way" is the closed set of what a session produces (it writes a file, says something in its answer, stores a value, claims by a line), the three things the engine does alone (retry, trip back, re-open) and the five answers; CRS-B1 to CRS-B3 name them. Read: a judge's answer is read for grades and marks only (`run/judging.py` lines 228-266), a person's answers set routes, counters, visits and feedback (`run/gate.py` lines 704-780), and the criteria are replaced only on a copy for one attempt (`run/nodes.py` lines 2257-2261, `run/judging.py` line 135). If wrong: a route that the fixture finds is closed by a behaviour of CRS
- U8: Answered: the verdict derivation puts an UNVERIFIABLE blocker first as `unresolved_gap` and BACK only after it (`run/judging.py` lines 389-442), so a repeat, which needs the verdict BACK, never meets an unresolved gap or a statement: those verdicts are ESCALATE already, and a visit that ended in them adds nothing (RBP-B2). Assumed: a statement outranks `unresolved_gap` when one judgement holds both (CNM-B3). If wrong: the reason of that pause is `unresolved_gap` and CNM-B3's third scenario changes

## Changed documents

- `plugins/tempergraph/docs/specs/repeated-block-pause.spec.md`: new
- `plugins/tempergraph/docs/specs/criterion-cannot-be-met.spec.md`: new
- `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md`: new
- `plugins/tempergraph/docs/adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md`: new
- `plugins/tempergraph/docs/adr/overrides-never-change-what-verifies-the-work.adr.md`: one pointer line under the title
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md`: HUM-B15, HUM-B17 and HUM-AC12 say that a repeated block pauses first and that the budget scenarios use two criteria, and a `Depends on` row
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md`: JDG-B13 says that a statement derives ESCALATE, and a `Depends on` row; the sentence of JDG-B13 was over 500 characters before and only one clause is added to it
- `plugins/tempergraph/docs/specs/stop-document-bound.spec.md`: STD-B21 names the lists `block_repeat` and `cannot_be_met`
- `plugins/tempergraph/docs/specs/README.md`: three lines for the new specs

## Decisions

- None of the triage note: it lists no owner decision (its section holds `None`) and the run has no owner answer
- A1 to A5 of the triage note are taken as written; A3 is taken as one key `cannot_be_met` beside `gap` in the `judgement` record that holds a statement for each criterion, since the task says the judge speaks of a criterion
- The new record stands beside the accepted one, since it draws a boundary the accepted record did not address, so each carries a pointer line to the other and no spec names a replaced record
- A repeat pauses with kind `escalation` and reason `block_repeat`, and a statement with reason `cannot_be_met`, in the manner of `check_repeat` (U5)
- The pairs that the check lists as leads between the accepted record `overrides-never-change-what-verifies-the-work` and three older records that cite it (`a-person-may-grant-a-step-tools-for-a-run`, `graduate-a-workflow-from-local-to-pipeline-by-measured-criteria`, `independent-judge-engine-verdict`) are left as they are: those records name it as a source and no decision of theirs can disagree with this one, so a pointer line in each would be an edit of three accepted records for no change of decision

## Inferred behaviours

- RBP-B2: a visit counts only when its gate decided BACK; read in `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 463-509: a retry stays in the visit, a trip back starts the next); the task asks that other pauses and retries add nothing but not that rule's form
- RBP-B3: a criterion graded N/A, or not graded because its conditions do not hold, does not forget; the task says only that a criterion that passed later is forgotten, and the spec reads passed as the status MET; `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 406-407) treats MET and N/A alike as no blocker, so this is a choice and the third open question below asks for it
- RBP-B1, third scenario: exit 3 under `on_budget_spent: stop` (U5); read in `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 420-430 and 448-450)
- CNM-B2: the fact is kept as one scrubbed line cut to 300 characters; neighbouring spec JDG-B27
- CNM-B3: the statement derives ESCALATE whatever the grades and leaves the counters as they are; neighbouring spec JDG-B8 (an escalation that spends no retry) and read in `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (line 528)
- CNM-B4: a judgement that sets `gap` beside a statement keeps both records; neighbouring spec JDG-B26 to JDG-B27
- CNM-B5 and CNM-B6: the fixed `question` sentence; the task names a question without its words; neighbouring spec JUO-B6
- CRS-B1 to CRS-B4: extracted from the code for G4, evidence `read` in `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 91-110, 188-203), `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 2257-2261), `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 135 and 228-266) and `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 704-780), and `tested` for the override refusal in `plugins/tempergraph/engine/tests/test_settings.py` (lines 72-73); no test drives a session or the engine to change a criterion, so none of the four is tested today
- STD-B21: the two new list names; the lists of the stop document are bounded whichever spec defines them (the Purpose of `plugins/tempergraph/docs/specs/stop-document-bound.spec.md`)

## Open questions

- Should a gate that declares `on_budget_spent: stop` still stop with exit 5 at a repeated block? Options: a) pause with exit 3 whatever the gate declares; b) apply the gate's `on_budget_spent`. Until answered: a
- What does "what they cost" cover? Options: a) the sessions of the gate's own unit in each blocked visit; b) also the units that ran between two blocked visits. Until answered: a
- Does a criterion that a later visit grades N/A, or does not grade, forget its earlier blocks? Options: a) no, only MET forgets; b) N/A forgets too. Until answered: a
- Which reason does a pause carry when one judgement holds a statement and an UNVERIFIABLE grade? Options: a) `cannot_be_met`; b) `unresolved_gap` with the statement shown. Until answered: a

## Left to the plan

- U9: the wording of the lines of `pause.lines` and of the text form of the stop document for the two new pauses; the specs give what each line holds and not its words
- Where the memory of blocked visits is kept, so that it survives `clear_from` (`run/gate.py` lines 35-50), a resume, a `rewind` and a trip back; whether a `rerun` that forks a checkpoint carries it (RBP says "in the thread")
- A criterion without an id is counted by its number among the gate's criteria, which the selection of CSL-B9 could shift between two visits; a map's items share the memory of their unit
- A thread that started before the engine kept the memory holds no blocked visit, so its next block is a first block unless the plan reads the run log; no setting switches the rule off, because what verifies the work is no setting (RST-B5)
- Two criteria that repeat in one decision give two entries of `block_repeat`, and two gates of a parallel block that repeat pause one each (HUM-B3); the specs state neither case apart
- A visit that has no session (a script unit) has a cost with no completeness (RDD-B9 gives it null): the plan decides how the pause shows it
- A statement on a row that names a criterion the judge was not shown; the number of statements in one pause is bounded by the gate's criteria and by STD-B21
- A repeated block on the gate of the outcome unit (back targets and `loop_budget: 1`, `run/outcome.py` lines 215-217) is a block like any other; the plan checks that the outcome gate's fixtures that block twice on one criterion change as the criterion says
- A trip back for a confirmed upstream claim has no failing blocker (JDG-B9), so RBP-B1 does not apply and the loop budget alone bounds it
- Consumers keyed by a pause reason need a class for `block_repeat` and `cannot_be_met`: `improve/causes.py` (lines 52, 123, 221, 527-557), `improve/report_sets.py` (lines 73-79, the closed list of pause reasons that the loop's reports show as written, LRF-B4), the report's count of gap flags by pause reason (OBS-B19 in `plugins/tempergraph/docs/specs/observability-and-cost.spec.md`), the troubleshoot skill's `plugins/tempergraph/skills/troubleshoot/references/judge-and-gate.md` and the guide `plugins/tempergraph/docs/guides/running-workflows.guide.md`
- Existing tests that pin two failures of one criterion at a spent loop budget change by the one rule of the task, each listed in the code report with its reason: `tests/test_gate_back.py` (the HUM-AC12 fixture, lines 137-151), `tests/test_friction_causes.py` (lines 185-211 and 221), `tests/test_repeat_classes.py` (lines 117-132 and 168-170), `tests/test_filing_rule_from_runs.py` (lines 188-194) and `tests/test_attempt_cap.py` (lines 83 and 114, which set `loop_budget=10`); the tests that read recorded `loop_budget` pauses (`tests/test_improve.py` line 54, `tests/test_loop_failure_facts.py` line 395, `tests/test_friction_replay.py` line 96) stay as they are
- The fixture of CRS-AC1 includes the engine acting alone through a switch re-arm: a criterion that declares a condition on the route of that switch is then selected as CSL-B3 says, which is no adjustment, and the test expects it
- The index `plugins/tempergraph/docs/adr/README.md` has 130 rows for 154 records, so a row for the new record is the plan's call and not written here, and the engine's changelog gets one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`; neither is written by discovery
- A pause of either reason in a run with no person (a schedule, conversation `never`) is exit 3 as any escalation is (TCK-B4); no further behaviour is written

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 35-50, 265-340, 366-528, 704-780): `clear_from`, the pause payload, `decide` and a person's decisions, where a trip back is made and where a repeat would pause
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 624, 957, 1182, 2257-2261, 2440-2513, 2638-2702): the visit records, the judge's criteria for one attempt, the `judgement` record, the `gate` and `pause` records and the `budget` records of the loop counters
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 38-60, 135, 228-266, 269-286, 389-442): the answer format, the parse of a row, the outcome and the derivation that a statement would join
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 845-866): the finding of a row and the judgement, which hold the fields a statement would add
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 469-483, 740-814) and `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` (lines 82-137, 483, 566-610): the cost of a unit, the pause block of the detail document and the pause of the stop document, each with a fixed list of the keys it copies
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` and `plugins/tempergraph/engine/src/tempergraph/improve/report_sets.py`: read a pause's reason as a cause and as a word of a closed list
- `plugins/tempergraph/engine/src/tempergraph/run/outcome.py` (lines 192-227): the outcome unit's gate sends back on a judge's blocker with `loop_budget` 1

## Reading list

- `plugins/tempergraph/docs/specs/repeated-block-pause.spec.md` (RBP-B1 to RBP-B7, RBP-AC1 to RBP-AC6): the behaviours of the repeat pause the plan builds
- `plugins/tempergraph/docs/specs/criterion-cannot-be-met.spec.md` (CNM-B1 to CNM-B7, CNM-AC1 to CNM-AC7): the behaviours of the judge's statement
- `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md` (CRS-B1 to CRS-B4, CRS-AC1 to CRS-AC3): the absence the fixtures prove
- `plugins/tempergraph/docs/adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md` (C1 to C4, F1 to F4, A1 to A3): why a run only flags, and the pointer line it shares with the accepted record
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B12, HUM-B15 to HUM-B17, HUM-B22, HUM-AC12): the trip back, the loop budget and the payload the repeat pause joins, and the edited scenarios
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` (JDG-B13, JDG-B19, JDG-B25 to JDG-B28): the derivation, the marks of a record and the gap flag the new mark sits beside
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md` (BUD-B8, BUD-B16): the counters and the repeat inside one visit, which this work leaves as it is
- `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B8, STD-B18, STD-B20, STD-B25) and `plugins/tempergraph/docs/specs/stop-document-bound.spec.md` (STD-B21, STD-B22): how a pause is shown and bounded
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B9, RDD-B13, RDD-B22, RDD-B24): the visits, the cost of a unit and the pause block
- `plugins/tempergraph/docs/specs/judge-unopened-places.spec.md` (JUO-B6, JUO-B7, JUO-B10, JUO-B11): the pattern the two new pauses copy
- `plugins/tempergraph/docs/specs/criterion-selection.spec.md` (CSL-B3, CSL-B9, CSL-B10): the selection that stays the one way a recorded fact changes what is graded
- `plugins/tempergraph/docs/specs/thread-package-content.spec.md` (TPC-B2): the content a thread keeps
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 35-50, 366-528, 704-780): where the memory is read, the repeat pauses and a person's answers apply
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 2257-2261, 2440-2513, 2638-2702): the judgement record to extend, the gate and pause records, the budget records
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 38-60, 228-266, 389-442): the answer format, the row parse and `derive`
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 469-483, 740-814) and `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` (lines 82-137, 483, 566-610): the cost, the pause block and the text form to extend
- `plugins/tempergraph/engine/src/tempergraph/improve/report_sets.py` (lines 73-79): the closed list of pause reasons that needs the two new words
- `plugins/tempergraph/engine/tests/test_gate_back.py` (lines 137-151): the fixture of HUM-AC12 that the rule changes
