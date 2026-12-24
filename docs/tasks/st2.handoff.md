# Hand-off: st2

## Problem

A step case can hand its step only start values, cannot say that the right end is a stop and cannot assert on what the step returned; one unit's cases cannot be run alone, and the case reader refuses a unit with no judge. So the steps that read earlier units' files, or whose right result is to stop, cannot be measured on step cases. Every model step must have a judge (WFM-B8, CON-B7), so the only unit with no judge that runs work is a script unit, and a step case covers script units too.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (EVS-B10, EVS-B33, STC-B1, STC-B2)
- G2: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (STC-B3)
- G3: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (STC-B4)
- G4: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (STC-B5, STC-B9, STC-B10, STC-B11, STC-B12, EVS-B31, EVS-B32) and `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B4, EVS-B16)
- G5: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (EVS-B30, STC-B7, STC-B8)
- G6: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (STC-B13, STC-B14)
- G7: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B18, EVS-B34, EVS-B35, EVS-B36) and `plugins/tempergraph/docs/specs/run-options.spec.md` (ROP-B13)
- G8: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B37)
- G9: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (EVS-B10, EVS-B32, STC-AC14, STC-B15, STC-AC13) and `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B8, EVS-B16). A step case is read for model steps and script units, so EVS-B32 and EVS-AC15 are reached through `evals run` with no change to validation
- G10: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B38)
- G11: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B39)

## Uncertainties closed

- U1: answered by the operating agent (option a, not the owner): a step that stops in a case that expects no stop is recorded `paused` and counted in no rate (STC-B12, EVS-B31)
- U2: answered by the operating agent (option a, not the owner): "stop and ask" is met by the step's reply being read as blocked, "send back" by the gate deciding to send the work to the named unit (STC-B5)
- U3: answered by the operating agent (option a, not the owner): code grades how the trial ended; a judge of the claim that is not `accepted` does not defer the trial to a person (STC-B10, EVS-B16)
- U4: answered by the operating agent (option a, not the owner): a returned value is asserted as returned, absent or matching a pattern (STC-B13)
- U5: answered by the operating agent (option a, not the owner): `--unit` with another kind is refused with exit 2 (EVS-B36)
- U6: Answered: the words are `blocked` and `back:<unit>`, the engine's own: the `blocked` escalation cause (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 22-25 and 513-515), the `BLOCKED:` line (`plugins/tempergraph/engine/src/tempergraph/render/output.py`, lines 54-59) and the decision `back:<unit>` (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, lines 939-942)
- U7: Assumed: each of them makes the case invalid (STC-B3). Criterion 1 names a file of the workspace and an earlier unit, the reader refuses a bad case before any spend (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 232-270) and a map's source must come before it (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 614-617). If wrong: a case that could have run is listed invalid
- U8: Assumed: an object of item ids and paths, in the order written (STC-B2); a run holds one artifact for each item and the plain key is the last item's (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 932-936 and 1310-1315; MAP-B9). If wrong: cases are written in another form and the reader changes
- U9: Assumed: such a case is listed invalid (STC-B6). The end cannot be reached: a send-back goes only to a back target (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 557-560) and needs a judge (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1797-1799; `plugins/tempergraph/engine/src/tempergraph/run/judging.py`, lines 511-515) or `on_fail: back` without one, which a script unit declares (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1918-1922; `plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 418-425). If wrong: such a case would run and always be graded `failed`
- U10: Answered: an item that says it is blocked stops at an escalation pause (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 877-880; `plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 513-515), and of the maps only a sequential one with a judge sends back (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 607-611; MAP-B11, MAP-B17), so a mapped step's case may expect `blocked`, and `back:<unit>` only there (STC-B6)
- U11: Assumed: a refused start, an infrastructure failure and the pauses for `usage_limit`, `auth`, `refused`, `tool_access`, `environmental`, `machine_busy`, `command_killed`, `answers_undelivered` and `workflow_fault` are uncounted, while a spent budget and every other pause of a case with `expect_end` are graded (STC-B12, EVS-B31). BUD-B8 and EVS-B31 state the first two and the spent budget; the pause reasons are troubles of the engine, its permissions or its machine, not a verdict on the work (BUD-B11, BUD-B17, ASK-B14, TRN-B11, KIL-B4). If wrong: such stops in expected-stop cases should count as `failed` in the rates
- U12: Answered: in the run document and in every row, as `partial` and `workflow` are (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 722-729); the report groups by kind, unit and role and takes each group's latest run (lines 821-833), so a run of one unit leaves the other units' entries as they are (EVS-B37)

## Changed documents

- `plugins/tempergraph/docs/specs/eval-step-cases.spec.md`: new; holds the step-case behaviours split out of the eval-suites spec (EVS-B10, EVS-B30 to EVS-B33, ids kept) and STC-B1 to STC-B15, with STC-B16, STC-AC17 and STC-AC18 added by the code step. Cases are read for model steps and script units (EVS-B10, EVS-B30, STC-AC14); `blocked` on a script unit and a script that declares `side_effects: external` make a case invalid (STC-B6, STC-B15, STC-AC8, STC-AC13). STC-B10 and EVS-B32 grade suite runs. EVS-AC15, EVS-AC16 and EVS-AC17 keep their ids through the split, each holding its part of what STC-AC14 to STC-AC16 said (no id is renumbered); EVS-AC15 names EVS-B16
- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: step-case behaviours moved out, EVS-B4, EVS-B8, EVS-B16 and EVS-B18 changed, EVS-B34 to EVS-B39 added (EVS-B40 and EVS-AC22 by the code step), two dependency rows that nothing links any more removed. EVS-B16 orders the graders of a suite run and names the unit with no judge (EVS-B32)
- `plugins/tempergraph/docs/specs/run-options.spec.md`: ROP-B13 names `--unit`
- `plugins/tempergraph/docs/specs/README.md`: lists the new spec
- `plugins/tempergraph/docs/specs/step-level-trials.spec.md`: links follow the moved ids, forced by the split
- `plugins/tempergraph/docs/specs/step-trial-evidence.spec.md`: links follow the moved ids, forced by the split
- `plugins/tempergraph/docs/specs/trial-case-intake-and-review.spec.md`: links follow the moved ids, forced by the split

## Decisions

- U1: answered a (paused and uncounted)
- U2: answered a (the step saying it is blocked; the gate deciding to send back)
- U3: answered a (code grades)
- U4: answered a (returned, absent, pattern)
- U5: answered a (refused with exit 2)
- The answers to U1 to U5 were given by the operating agent from the task and the existing specification; the owner reviews them at the landing

## Architectural behaviours

- EWB-B1: met. Units, artifact keys and back targets are read from the workflow's declarations (STC-B3, STC-B6)
- EWB-B2: met. No behaviour names a package's workflow, unit or criterion
- EWB-B6: met. Each addition is a general form any package's case can use

## Inferred behaviours

- EVS-B38: exit 1 for a failed row and 0 for `needs_person` tested in `plugins/tempergraph/engine/tests/test_eval_suites.py` (lines 325 and 337), the rest read in `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 306-308)
- EVS-B39: read in `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 73-115)
- STC-B2: read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 932-936, 1310-1315, 1439-1468); MAP-B9, VAL-B9
- STC-B3 (its cases beyond an unknown unit or key): read in `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 232-270) and `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 614-617)
- STC-B6: read in `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 557-560), `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 418-425) and `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 511-515); that a script unit is never read as blocked in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1595-1610)
- STC-B9: EVS-B30 (no other unit runs); read in `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 576-580)
- STC-B11: EVS-B17, applied to criterion 3's "counted in the rates like any trial that reached its end"
- STC-B12 (the pause reasons it lists): BUD-B11, BUD-B17, ASK-B14, TRN-B11, KIL-B4; `workflow_fault` read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 707-715)
- STC-B15: SCR-B5 (what `external` declares); no run skips such a script, a trial included (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1489-1595), and every script unit's case is invalid at the base, so nothing that runs there stops running
- STC-B10, EVS-B32, EVS-B16 (the words "a suite run"): a neighbouring spec, STT-B9 to STT-B11, grades a trial on a step target by the unit's check alone, and triage A4 leaves it so; the code of the expected end is in the suite run only, `improve trial` having no step target (`plugins/tempergraph/engine/src/tempergraph/improve/trials.py`, lines 31-32)

## Open questions

- Should a step case that is only listed invalid make `evals run` exit 1? Options: a) no, as today (EVS-B38); b) yes. Until answered: a
- A trial on a step target grades by the unit's check alone and reads no expected end (STT-B9 to STT-B11; STC-B10 and EVS-B32 grade suite runs only), so for a case that expects a stop an arm whose step goes on and passes the check scores better than one that stops. No such trial is built yet. Options: a) leave it as it is (triage A4); b) a rule in the step-level trials spec that leaves such cases out of the trial; c) a rule that grades them by the end they expect. Until answered: a
- May a model step go without a judge, so that EVS-B32 would also cover one? Options: a) no, WFM-B8 and CON-B7 stand and script units are the cases with no judge (as written); b) yes, validation changes by a task of its own. Until answered: a

## Left to the plan

`docs/plans/st2.plan.md` is completed: its section "Settled from the hand-off and the review notes" and its rows settle the lines below. This visit asks no behaviour change of code or docs: `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 341-351 and 564-579) already grades as STC-B10, EVS-B32 and EVS-B16 read. It does ask ids: the tests that prove the restored criteria carry them in their comments, EVS-AC15 (`plugins/tempergraph/engine/tests/test_step_case_no_judge.py`, line 81), EVS-AC16 (`plugins/tempergraph/engine/tests/test_step_case_expected_end.py`, lines 191, 200 and 219) and EVS-AC17 (`plugins/tempergraph/engine/tests/test_step_case_mapped_item.py`, line 67), and the change note `E0.13.0-13` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (line 278), whose `proof` names STC-AC16 where this run renamed EVS-AC17 (review finding 5), takes EVS-AC17 back beside it.

- U13: the specs state `artifacts`, `expect_end` and `{task_id}`; the plan names the new row members (`artifacts` on every step row, `selected_unit` only with `--unit`)
- U14: the plan counts a unit whose cases are all invalid as having cases and lists no other unit's invalid cases
- U15: settled by the split into `plugins/tempergraph/docs/specs/eval-step-cases.spec.md`, ids kept
- A hybrid step's `after` script with `side_effects: external` runs in a step trial as in a run (SCR-B6 only warns where the gate has no approval); STC-B15 covers script units
- Cases with no behaviour of their own: a map's list file named in `artifacts`; an `inputs` name equal to a given artifact key; item ids that are no slug; a send-back expected while `loop_budget` is 0; `on_fail: back` and `on_fail: fallback` once a trial drops their targets; a `value` key the unit never returns; `{task_id}` outside `path`; a changed case file not marking results stale; the text output of `evals run` not naming the unit; a script unit's cases counting toward the minimum of TCR-B5

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 679-681, 777, 848-880, 932-936, 1310-1315, 1386-1468, 1489-1610, 2794-2801): offers back targets, reads blocked and upstream claims, stores and renders artifacts by the unit a stand-in stands for (map lines and `answers` among them), runs a script unit and ends a trial at a send-back
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 22-25, 486-580): decides which pause or send-back ends an attempt
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 511-515): a judge's findings name the send-back
- `plugins/tempergraph/engine/src/tempergraph/run/mapping.py` (lines 26, 133): the item ids and item keys a mapped unit's artifacts use
- `plugins/tempergraph/engine/src/tempergraph/check_helpers.py` (lines 17-23): a check reads an artifact by key, the latest unit winning
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 64, 390-398, 409-425, 853-863, 1077-1085, 1145-1149, 1194-1220): which units need a judge, what a script unit's gate may hold, back targets come before, and which keys are produced files (an ask's `answers` and a sub-workflow's exposed keys are not)
- `plugins/tempergraph/engine/src/tempergraph/executors/preflight.py` (lines 79-87): a validation error refuses the trial, which is then recorded `invalid`
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 917-923): the start of a trial refuses on the same errors
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 104-113, 436-449, 1059-1070): the binding of a step trial, which `evals report` reads again, raises for a unit with no judge, and the judge-state read answers `unscored` for one
- `plugins/tempergraph/engine/src/tempergraph/render/output.py` (lines 44-67): how a reply is read as blocked
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 939-942): the grammar of a `back:<unit>` decision

## Reading list

- `docs/plans/st2.plan.md` (all): the completed plan and how each case left to the plan was settled
- `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (all): the behaviours the plan implements
- `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B4, EVS-B8, EVS-B16, EVS-B18, EVS-B34 to EVS-B40): the grading and verb behaviours that change
- `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B9 to STT-B11): the grading of a trial on a step target, which STC-B10 and EVS-B32 do not reach
- `plugins/tempergraph/docs/specs/script-units-and-hybrid-steps.spec.md` (SCR-B5, SCR-B6, SCR-B7): what a script declares and how a script unit attempt is graded
- `plugins/tempergraph/docs/specs/workflow-model.spec.md` (WFM-B8): why no model step is without a judge
- `plugins/tempergraph/docs/specs/contracts.spec.md` (CON-B7): the same rule for a gate's fields
- `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 73-116, 121-299, 306-366, 404-500, 518-583, 647-730, 773-863): assertions, the case reader, the binding and grading, the trial's workflow, the trial, the run and the report
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 54-64, 286-308): the parser, the run call and the exit code
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 679-681, 848-880, 932-936, 1439-1468, 1595-1610, 2794-2801): how a trial reads what a unit returned, the map lines, a script unit's attempt and the send-back
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 486-580): which end an attempt reaches
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 853-863, 1077-1085, 1194-1220): the judge rule, a script unit's validation and the produced files
- `plugins/tempergraph/engine/tests/test_step_case_no_judge.py` (all): the script units with no judge and the judged cases graded as before
- `plugins/tempergraph/engine/tests/test_step_case_expected_end.py` (lines 110-245): the grading of expected ends and the tests that take EVS-AC16
- `plugins/tempergraph/engine/tests/test_eval_suites.py` (lines 30-91, 147-163, 259-263, 315-337): fixtures and stand-ins to reuse, and the invalid-case and exit-code tests
- `plugins/tempergraph/engine/tests/test_step_case_mapped_item.py` (lines 20-131): mapped-item case fixtures
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (entries E0.13.0-13 and E0.13.0-15): the change note whose proof takes EVS-AC17 back, and the task's change note
- `tempergraph.commands.json` (all): the verification commands
- `plugins/tempergraph/skills/evals/SKILL.md` (lines 62-67): text that names `evals run` and step cases
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 202-240): text that names `evals run` and step cases
