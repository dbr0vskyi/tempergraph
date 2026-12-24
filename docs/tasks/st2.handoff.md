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
- G9: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (EVS-B10, EVS-B32, STC-AC14, STC-B15, STC-AC13) and `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B8). A step case is read for model steps and script units, so EVS-B32 and STC-AC14 are reached through `evals run` with no change to validation
- G10: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B38)
- G11: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B39)

## Uncertainties closed

- U1: Owner: a, a step that stops in a case that expects no stop is recorded `paused` and counted in no rate (STC-B12, EVS-B31)
- U2: Owner: a, "stop and ask" is met by the step's reply being read as blocked, "send back" by the gate deciding to send the work to the named unit (STC-B5)
- U3: Owner: a, code grades how the trial ended; a judge of the claim that is not `accepted` does not defer the trial to a person (STC-B10, EVS-B16)
- U4: Owner: a, a returned value is asserted as returned, absent or matching a pattern (STC-B13)
- U5: Owner: a, `--unit` with another kind is refused with exit 2 (EVS-B36)
- U6: Answered: the words are `blocked` and `back:<unit>`, the engine's own: the `blocked` escalation cause (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 22-25 and 513-515), the `BLOCKED:` line (`plugins/tempergraph/engine/src/tempergraph/render/output.py`, lines 54-59) and the decision `back:<unit>` (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, lines 939-942)
- U7: Assumed: each of them makes the case invalid (STC-B3). Criterion 1 names a file of the workspace and an earlier unit, the reader refuses a bad case before any spend (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 232-270) and a map's source must come before it (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 614-617). If wrong: a case that could have run is listed invalid
- U8: Assumed: an object of item ids and paths, in the order written (STC-B2); a run holds one artifact for each item and the plain key is the last item's (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 924-933 and 1299-1304; MAP-B9). If wrong: cases are written in another form and the reader changes
- U9: Assumed: such a case is listed invalid (STC-B6). The end cannot be reached: a send-back goes only to a back target (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 557-560) and needs a judge (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1781-1783; `plugins/tempergraph/engine/src/tempergraph/run/judging.py`, lines 511-515) or `on_fail: back` without one, which a script unit declares (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1896-1908; `plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 418-425). If wrong: such a case would run and always be graded `failed`
- U10: Answered: an item that says it is blocked stops at an escalation pause (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 870-875; `plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 513-515), and of the maps only a sequential one with a judge sends back (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 607-611; MAP-B11, MAP-B17), so a mapped step's case may expect `blocked`, and `back:<unit>` only there (STC-B6)
- U11: Assumed: a refused start, an infrastructure failure and the pauses for `usage_limit`, `auth`, `refused`, `tool_access`, `environmental`, `machine_busy`, `command_killed`, `answers_undelivered` and `workflow_fault` are uncounted, while a spent budget and every other pause of a case with `expect_end` are graded (STC-B12, EVS-B31). BUD-B8 and EVS-B31 state the first two and the spent budget; the pause reasons are troubles of the engine, its permissions or its machine, not a verdict on the work (BUD-B11, BUD-B17, ASK-B14, TRN-B11, KIL-B4). If wrong: such stops in expected-stop cases should count as `failed` in the rates
- U12: Answered: in the run document and in every row, as `partial` and `workflow` are (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 697-703); the report groups by kind, unit and role and takes each group's latest run (lines 792-816), so a run of one unit leaves the other units' entries as they are (EVS-B37)

## Changed documents

- `plugins/tempergraph/docs/specs/eval-step-cases.spec.md`: new; holds the step-case behaviours split out of the eval-suites spec (EVS-B10, EVS-B30 to EVS-B33, ids kept) and STC-B1 to STC-B15. Cases are read for model steps and script units (EVS-B10, EVS-B30, STC-AC14); `blocked` on a script unit and a script that declares `side_effects: external` make a case invalid (STC-B6, STC-B15, STC-AC8, STC-AC13)
- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: step-case behaviours moved out, EVS-B4, EVS-B8, EVS-B16 and EVS-B18 changed, EVS-B34 to EVS-B39 added, two dependency rows that nothing links any more removed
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

- EVS-B38: exit 1 for a failed row and 0 for `needs_person` tested in `plugins/tempergraph/engine/tests/test_eval_suites.py` (lines 325 and 337), the rest read in `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 305-307)
- EVS-B39: read in `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 73-115)
- STC-B2: read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 924-933, 1299-1304, 1428-1456); MAP-B9, VAL-B9
- STC-B3 (its cases beyond an unknown unit or key): read in `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 232-270) and `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 614-617)
- STC-B6: read in `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 557-560), `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 418-425) and `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 511-515); that a script unit is never read as blocked in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1584-1600)
- STC-B9: EVS-B30 (no other unit runs); read in `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 576-580)
- STC-B11: EVS-B17, applied to criterion 3's "counted in the rates like any trial that reached its end"
- STC-B12 (the pause reasons it lists): BUD-B11, BUD-B17, ASK-B14, TRN-B11, KIL-B4; `workflow_fault` read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 707-715)
- STC-B15: SCR-B5 (what `external` declares); no run skips such a script, a trial included (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1478-1547), and every script unit's case is invalid at the base, so nothing that runs there stops running

## Open questions

- Should a step case that is only listed invalid make `evals run` exit 1? Options: a) no, as today (EVS-B38); b) yes. Until answered: a
- A trial of a proposal on a step target grades by the check alone (STT-B9, STT-B10), so for a case that expects a stop an arm whose step goes on and passes the check scores better than one that stops. Options: a) leave it as it is (triage A4); b) add a rule to the step-level trials spec. Until answered: a
- May a model step go without a judge, so that EVS-B32 would also cover one? Options: a) no, WFM-B8 and CON-B7 stand and script units are the cases with no judge (as written); b) yes, validation changes by a task of its own. Until answered: a

## Left to the plan

- U13: the specs state `artifacts`, `expect_end` and `{task_id}`; the names of the new row members, and whether an empty one is written or left out, are the plan's
- U14: whether, with `--unit`, a unit whose cases are all invalid counts as having cases, and whether other units' invalid cases are listed (`--role` does not filter the invalid list today)
- U15: settled by the split into `plugins/tempergraph/docs/specs/eval-step-cases.spec.md`, ids kept
- No step trial needs an exception to validation: no loadable workflow holds a model step with no judge (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 859-863). STC-AC14 names a script unit, while `plugins/tempergraph/engine/tests/test_step_case_no_judge.py` builds model steps with no judge in memory
- A script unit's case is listed as no step by the reader today (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 246-249)
- A script unit's row needs a binding: `step_binding` asserts a model step (`suites.py`, lines 301-319) and `evals report` reads it again (lines 800-809)
- A script unit writes no `attempt_start` record (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 525 and 1584-1600), so `_unit_end` (`suites.py`, lines 342-350) counts no attempt and `first_attempt_pass` and `mean_attempts` (EVS-B17) would miss it
- A `value` assertion reads what a session returned (`nodes.py`, lines 678-680 and 844-845); a script unit's outputs come from `_script_unit` (lines 1584-1600) and reach no observer yet (STC-B13)
- A hybrid step's `after` script with `side_effects: external` runs in a step trial as in a run (SCR-B6 only warns where the gate has no approval); STC-B15 covers script units
- `improve trial` on a step target counts reviewed step cases (TCR-B5), so a script unit's cases count towards it; the step-level specs are untouched (A4)
- Whether a map's list file may also be named in `artifacts`, and whether the row names it when `inputs` gives it
- An `inputs` name equal to an artifact key that `artifacts` gives
- Item ids in `artifacts` that are no slug
- A send-back that a case expects while the gate's `loop_budget` is 0 (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 567-568)
- `on_fail: back` and `on_fail: fallback` once a trial drops their targets (`suites.py`, lines 427-432), against the retry scenario of EVS-B30
- A `value` key that the unit never returns is not refused when the case is read
- `{task_id}` is replaced in `path` only, not in `changed_within` or `pattern`
- Changing a file that a case gives does not mark its results stale (`suites.py`, lines 301-319)
- The text output of `evals run` does not name the selected unit (`plugins/tempergraph/engine/src/tempergraph/cli/improve.py`, lines 296-298)
- `plugins/tempergraph/skills/evals/SKILL.md` and `plugins/tempergraph/docs/guides/improving-workflows.guide.md` describe `evals run` and step cases
- The change note is of kind `added`, with the next free id of `0.13.0.json` (`E0.13.0-15` at this base) and a `line` within 25 words and 200 characters

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 678-680, 776, 843-875, 924-933, 1299-1304, 1375-1456, 1478-1600, 2779-2785): offers back targets, reads blocked and upstream claims, stores and renders artifacts by the unit a stand-in stands for (map lines and `answers` among them), runs a script unit and ends a trial at a send-back
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 22-25, 486-580): decides which pause or send-back ends an attempt
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 511-515): a judge's findings name the send-back
- `plugins/tempergraph/engine/src/tempergraph/run/mapping.py` (lines 26, 133): the item ids and item keys a mapped unit's artifacts use
- `plugins/tempergraph/engine/src/tempergraph/check_helpers.py` (lines 17-23): a check reads an artifact by key, the latest unit winning
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 418-425, 853-863, 1077-1085, 1145-1149, 1194-1220): which units need a judge, what a script unit's gate may hold, back targets come before, and which keys are produced files (an ask's `answers` and a sub-workflow's exposed keys are not)
- `plugins/tempergraph/engine/src/tempergraph/executors/preflight.py` (lines 79-87): a validation error refuses the trial, which is then recorded `invalid`
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 917-923): the start of a trial refuses on the same errors
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 104-113, 436-449, 1059-1070): the binding of a step trial, which `evals report` reads again, raises for a unit with no judge, and the judge-state read answers `unscored` for one
- `plugins/tempergraph/engine/src/tempergraph/render/output.py` (lines 44-67): how a reply is read as blocked
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 939-942): the grammar of a `back:<unit>` decision

## Reading list

- `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (all): the behaviours the plan implements
- `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B4, EVS-B8, EVS-B16, EVS-B18, EVS-B34 to EVS-B39): the grading and verb behaviours that change
- `plugins/tempergraph/docs/specs/script-units-and-hybrid-steps.spec.md` (SCR-B5, SCR-B6, SCR-B7): what a script declares and how a script unit attempt is graded
- `plugins/tempergraph/docs/specs/workflow-model.spec.md` (WFM-B8): why no model step is without a judge
- `plugins/tempergraph/docs/specs/contracts.spec.md` (CON-B7): the same rule for a gate's fields
- `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 73-115, 120-270, 301-350, 355-501, 505-569, 633-703, 747-830): assertions, the case reader, the binding and grading, the trial's workflow, the trial, the run and the report
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 54-64, 286-307): the parser, the run call and the exit code
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 678-680, 843-875, 924-933, 1428-1456, 1584-1600, 2779-2785): how a trial reads what a unit returned, the map lines, a script unit's attempt and the send-back
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 486-580): which end an attempt reaches
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 853-863, 1077-1085, 1194-1220): the judge rule, a script unit's validation and the produced files
- `plugins/tempergraph/engine/tests/test_step_case_no_judge.py` (all): the fixture that builds judge-less model steps
- `plugins/tempergraph/engine/tests/test_eval_suites.py` (lines 30-91, 147-163, 259-263, 315-337): fixtures and stand-ins to reuse, and the invalid-case and exit-code tests
- `plugins/tempergraph/engine/tests/test_step_case_mapped_item.py` (lines 20-131): mapped-item case fixtures
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (entry E0.13.0-14): the form of an entry and the next id
- `tempergraph.commands.json` (all): the verification commands
- `plugins/tempergraph/skills/evals/SKILL.md` (lines 62-63): text that names `evals run`
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 202-203): text that names `evals run` and step cases
