# Hand-off: st2

## Problem

A step case can hand its step only start values, cannot say that the right end is a stop and cannot assert on what the step returned; one unit's cases cannot be run alone, and the case reader refuses a unit with no judge. So the steps that read earlier units' files, or whose right result is to stop, cannot be measured on step cases.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (EVS-B10, EVS-B33, STC-B1, STC-B2)
- G2: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (STC-B3)
- G3: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (STC-B4)
- G4: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (STC-B5, STC-B9, STC-B10, STC-B11, STC-B12, EVS-B31, EVS-B32) and `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B4, EVS-B16)
- G5: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (EVS-B30, STC-B7, STC-B8)
- G6: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (STC-B13, STC-B14)
- G7: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B18, EVS-B34, EVS-B35, EVS-B36) and `plugins/tempergraph/docs/specs/run-options.spec.md` (ROP-B13)
- G8: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B37)
- G9: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (EVS-B10, EVS-B32, EVS-AC15): the rule is specified, only the code lags
- G10: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B38)
- G11: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B39)

## Uncertainties closed

- U1: Owner: a, a step that stops in a case that expects no stop is recorded `paused` and counted in no rate (STC-B12, EVS-B31)
- U2: Owner: a, "stop and ask" is met by the step's reply being read as blocked, "send back" by the gate deciding to send the work to the named unit (STC-B5)
- U3: Owner: a, code grades how the trial ended; a judge of the claim that is not `accepted` does not defer the trial to a person (STC-B10, EVS-B16)
- U4: Owner: a, a returned value is asserted as returned, absent or matching a pattern (STC-B13)
- U5: Owner: a, `--unit` with another kind is refused with exit 2 (EVS-B36)
- U6: Answered: the words are `blocked` and `back:<unit>`, the engine's own: the `blocked` escalation cause (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 22-25 and 513-515), the `BLOCKED:` line (`plugins/tempergraph/engine/src/tempergraph/render/output.py`, lines 54-59) and the decision `back:<unit>` (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, lines 939-942)
- U7: Assumed: each of them makes the case invalid (STC-B3). Criterion 1 names a file of the workspace and an earlier unit, the reader already refuses a bad case before any spend (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 154-165) and a map's source must come before it (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 612-619). If wrong: a case that could have run is listed invalid
- U8: Assumed: an object of item ids and paths, in the order written (STC-B2); a run holds one artifact for each item and the plain key is the last item's (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 908-917 and 1282-1288; MAP-B9). If wrong: cases are written in another form and the reader changes
- U9: Assumed: such a case is listed invalid (STC-B6). The end cannot be reached: a send-back goes only to a back target (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 557-560) and needs a judge (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1754-1758; `plugins/tempergraph/engine/src/tempergraph/run/judging.py`, lines 511-515) or `on_fail: back` without one (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1875-1885; `plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 416-423). If wrong: such a case would run and always be graded `failed`
- U10: Answered: an item that says it is blocked stops at an escalation pause (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 854-859; `plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 513-515), and of the maps only a sequential one with a judge sends back (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 605-609; MAP-B11, MAP-B17), so a mapped step's case may expect `blocked`, and `back:<unit>` only there (STC-B6)
- U11: Assumed: a refused start, an infrastructure failure and the pauses for `usage_limit`, `auth`, `refused`, `tool_access`, `environmental`, `machine_busy`, `command_killed`, `answers_undelivered` and `workflow_fault` are uncounted, while a spent budget and every other pause of a case with `expect_end` are graded (STC-B12, EVS-B31). BUD-B8 and EVS-B31 state the first two and the spent budget; the pause reasons are troubles of the engine, its permissions or its machine, not a verdict on the work (BUD-B11, BUD-B17, ASK-B14, TRN-B11, KIL-B4). If wrong: such stops in expected-stop cases should count as `failed` in the rates
- U12: Answered: in the run document and in every row, as `partial` and `workflow` are (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 513-519); the report groups by kind, unit and role and takes each group's latest run (lines 611-631), so a run of one unit leaves the other units' entries as they are (EVS-B37)

## Changed documents

- `plugins/tempergraph/docs/specs/eval-step-cases.spec.md`: new; holds the step-case behaviours split out of the eval-suites spec (EVS-B10, EVS-B30 to EVS-B33, ids kept) and STC-B1 to STC-B14
- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: step-case behaviours moved out, EVS-B4, EVS-B16 and EVS-B18 changed, EVS-B34 to EVS-B39 added, two dependency rows that nothing links any more removed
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
- EVS-B39: read in `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 73-104)
- STC-B2: read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 908-917, 1282-1288, 1407-1429); MAP-B9, VAL-B9
- STC-B3 (its cases beyond an unknown unit or key): read in `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 154-165) and `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 612-619)
- STC-B6: read in `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 557-560), `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 416-423) and `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 511-515)
- STC-B9: EVS-B30 (no other unit runs); read in `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 576-580)
- STC-B11: EVS-B17, applied to criterion 3's "counted in the rates like any trial that reached its end"
- STC-B12 (the pause reasons it lists): BUD-B11, BUD-B17, ASK-B14, TRN-B11, KIL-B4; `workflow_fault` read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 693-701)

## Open questions

- Should a step case that is only listed invalid make `evals run` exit 1? Options: a) no, as today (EVS-B38); b) yes. Until answered: a
- A trial of a proposal on a step target grades by the check alone (STT-B9, STT-B10), so for a case that expects a stop an arm whose step goes on and passes the check scores better than one that stops. Options: a) leave it as it is (triage A4); b) add a rule to the step-level trials spec. Until answered: a

## Left to the plan

- U13: the specs state `artifacts`, `expect_end` and `{task_id}`; the names of the new row members, and whether an empty one is written or left out, are the plan's
- U14: whether, with `--unit`, a unit whose cases are all invalid counts as having cases, and whether other units' invalid cases are listed (`--role` does not filter the invalid list today)
- U15: settled by the split into `plugins/tempergraph/docs/specs/eval-step-cases.spec.md`, ids kept
- Whether a map's list file may also be named in `artifacts`, and whether the row names it when `inputs` gives it
- An `inputs` name equal to an artifact key that `artifacts` gives
- Item ids in `artifacts` that are no slug
- A send-back that a case expects while the gate's `loop_budget` is 0 (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 567-568)
- A unit with `on_fail: back` or `on_fail: fallback` is refused `invalid` today, because the trial drops the targets and keeps `on_fail` (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 296-297; `plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 405-423), against the retry scenario of EVS-B30
- A `value` key that the unit never returns is not refused when the case is read
- `{task_id}` is replaced in `path` only, not in `changed_within` or `pattern`
- Changing a file that a case gives does not mark its results stale (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 203-220)
- The text output of `evals run` does not name the selected unit (`plugins/tempergraph/engine/src/tempergraph/cli/improve.py`, lines 296-298)
- `plugins/tempergraph/skills/evals/SKILL.md` and `plugins/tempergraph/docs/guides/improving-workflows.guide.md` describe `evals run` and step cases
- The change note is of kind `added`, with the next free id of `0.13.0.json` (`E0.13.0-15` at this base) and a `line` within 25 words and 200 characters

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 750-762, 849-917, 1359-1429): offers back targets, reads blocked and upstream claims, and renders an artifact by the kind of the unit that owns it, so `answers`, sub-workflow keys and map lines need more than a script unit that publishes a file
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 22-25, 486-580): decides which pause or send-back ends an attempt
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 511-515): a judge's findings name the send-back
- `plugins/tempergraph/engine/src/tempergraph/run/mapping.py` (lines 26, 133): the item ids and item keys a mapped unit's artifacts use
- `plugins/tempergraph/engine/src/tempergraph/check_helpers.py` (lines 17-23): a check reads an artifact by key, the latest unit winning
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 416-423, 605-619, 1143-1147, 1192-1218): the trial's workflow must validate (back targets and a map's source are units before it), and its lists of produced keys leave out an ask's `answers` as a file and a sub-workflow's exposed keys
- `plugins/tempergraph/engine/src/tempergraph/executors/preflight.py` (lines 79-87): a validation error refuses the trial, which is then recorded `invalid`
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 916-922): the start of a trial refuses on the same errors
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 104-113, 436-449, 1059-1070): the binding of a step trial, which `evals report` reads again, raises for a unit with no judge, and the judge-state read answers `unscored` for one, which today's grading turns into `needs_person`
- `plugins/tempergraph/engine/src/tempergraph/render/output.py` (lines 44-67): how a reply is read as blocked
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 939-942): the grammar of a `back:<unit>` decision

## Reading list

- `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (all): the behaviours the plan implements
- `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B4, EVS-B16, EVS-B18, EVS-B34 to EVS-B39): the grading and verb behaviours that change
- `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 73-104, 109-172, 203-260, 291-385, 449-519, 563-650): assertions, the case reader, the trial's workflow, grading, rows, the run and the report
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 54-64, 286-307): the parser, the run call and the exit code
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 750-762, 849-917, 1282-1288, 1359-1429): how a run offers back targets and stores and renders artifacts
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 486-580): which end an attempt reaches
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 416-423, 1143-1147, 1192-1218): what the trial's workflow must satisfy
- `plugins/tempergraph/engine/tests/test_eval_suites.py` (lines 30-91, 147-163, 259-263, 315-337): fixtures and stand-ins to reuse, and the invalid-case and exit-code tests
- `plugins/tempergraph/engine/tests/test_step_case_mapped_item.py` (lines 20-131): mapped-item case fixtures
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (entry E0.13.0-14): the form of an entry and the next id
- `tempergraph.commands.json` (all): the verification commands
- `plugins/tempergraph/skills/evals/SKILL.md` (lines 62-63): text that names `evals run`
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 202-203): text that names `evals run` and step cases
