---
task: st2
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/eval-step-cases.spec.md, plugins/tempergraph/docs/specs/eval-suites.spec.md, plugins/tempergraph/docs/specs/run-options.spec.md, plugins/tempergraph/docs/specs/map-unit.spec.md]
---

# Plan: a step case gives earlier units' files, expects a stop and runs by unit

## 0. Hand-off

- Triage note: `docs/tasks/st2.triage.md`; discovery hand-off: `docs/tasks/st2.handoff.md`.
- Specs read: `plugins/tempergraph/docs/specs/eval-step-cases.spec.md`, `plugins/tempergraph/docs/specs/eval-suites.spec.md`, `plugins/tempergraph/docs/specs/run-options.spec.md` (ROP-B13), `plugins/tempergraph/docs/specs/map-unit.spec.md` (MAP-B20).
- Why this design: a trial stays a run of the engine's own nodes on a small workflow, so prompt, check and judge read artifacts by the run's own code. Each earlier unit the case needs becomes one script unit of the same name that publishes the given files and stands for the real unit; a mapped case already builds one such unit for its list. A send-back ends the trial through a small observer object the run is given.

Paths below are under `plugins/tempergraph/engine/`; `suites` is `src/tempergraph/improve/suites.py`.

**Design, phase 1**

- `StepCase` gains `artifacts` (as `case.json` writes it: unit, then key, then a path or an object of item ids and paths) and, in phase 2, `expect_end` (string, empty when none).
- The reader in `suites` lists a case invalid, with a reason holding no file text, when: `artifacts` or a unit's entry is not an object; the unit is not before the case's unit in `order`; the key is not a file key of that unit; a mapped unit is given a path, or another unit an object; an item id does not match `mapping.ITEM_ID` (MAP-B20); a path is absolute, resolves outside `workspace/`, is no file, or there is no `workspace/`. An empty object gives no artifact.
- File keys of a unit: `validate._produced_files` (step, `before`, `after` and script keys), plus `answers` of an ask, plus, for a sub-workflow, its `exposed_keys` that are file keys of a unit of the child (`subworkflow.read_child`, same rule, recursive). Council artifacts are values.
- `_step_spec` builds one script unit for each owner: the units `artifacts` names and the map's source (phase 2 adds back targets). They stand in workflow order before the case's unit (a check takes the latest unit's key), carry `extra={"stands_for": <real unit>}`, and publish the given relative paths; an ask's `answers` is published as the absolute path in the trial repository, as a run stores it. For a mapped owner it publishes `key[item]` in the order written and `key` as the last item's path. `produces` lists exactly the published keys as `file`. The trial workflow sets `flow={}`, so no `next` of a real unit points outside it.
- The map's source publishes the list key from `artifacts` when given there, else as today (the `inputs` file, else the written list file).
- `src/tempergraph/model/validate.py`: `stands_for` joins `RESOLVED_EXTRA`, and `_exposed` reads the unit stood for, so `{<unit>.<key>}` validates.
- `src/tempergraph/run/nodes.py`: one helper gives the unit a name stands for (the unit itself without `stands_for`). `_answers_source`, the dotted keys of `_fields`, `_map_lines` and the judge's `back_units` (a back target and its branches) use it. For a stand-in of a mapped unit `_map_lines` takes the item ids from its `key[item]` artifacts, in order, and writes a line only for a key that has one, so a value given in `inputs` is not overwritten by `none`.
- Row: every step row has `artifacts`, a list of `{"unit", "key"}` with `"item"` for an item's file, `[]` when the case gave none.

**Design, phase 2**

- Reader: a unit with any `step` is accepted (the refusal for a unit with no judge goes; the reason reads "not a step of the workflow"). `expect_end`, when present, is `blocked` or `back:<unit>` with `<unit>` in the gate's `back_targets` and the gate holding a judge or `on_fail: back`; anything else is listed invalid.
- `step_binding` uses an empty judge part for a unit with no judge (`calibration.current_binding` raises for one); a judged unit's binding is unchanged.
- Trial gate: `fallback` is removed always; `back_targets` are kept only with `expect_end`; `on_budget_spent: fallback` becomes `stop` as today; `on_fail: fallback` becomes `stop` (no retry, as in a run); `on_fail: back` becomes `retry` when there is no `expect_end`. With `expect_end` each back target, and each branch of a back target that is a parallel join, is a stand-in unit even when nothing is given for it.
- Observer: a dataclass in `run/nodes.py` (`unit`, `returned`, `sent_to`), held by `RunSettings` and `RunContext` (`src/tempergraph/run/runner.py`), both defaulting to none. When a step attempt of its unit starts, the step node empties `returned`, and after each session of that attempt it sets it to the parsed artifacts and values of that session, so a last attempt with no session leaves nothing returned (STC-B13). When the gate node's route token is `BACK` (not a re-arm), it records `sent_to` and replaces the route with `STOP` and `run.stopped` reason `sent_back`, so no other session starts.
- Order of the outcome of a trial: `invalid` (refused at start, as today); `infra_failed` (the run's reason is `infra`); `paused` (it stopped at a pause that is no end of the step); otherwise graded. `suite_status` reads `infra_failed` as `incomplete` (EVS-B8: every case must pass).
- Which pause ends the step (STC-B12) is read from the last pause record's kind and reason, not from the kind alone. It is an end when a budget is spent (kind `budget` with a reason other than `escalation_offer`), or when the case has an `expect_end` and the reason is not in the STC-B12 list; in no other case. An escalation offer is a `budget` pause with no budget spent and no retry charged (`run/gate.py`): it is `paused` for a case with no `expect_end`, and graded `failed` for a case with one. A run stopped by `on_budget_spent: stop` has no pause and is graded.
- With `expect_end`: met means the last pause's reason is `blocked` (for `blocked`) or `sent_to` is the named unit; `passed` if met and no assertion fails, else `failed`, graded by `code`; `judge_state` is not called; assertions are read for every graded end; `first_attempt` is met with one attempt. With no judge and no `expect_end`: `passed` if finished and no assertion fails, else `failed`, by `code`. Otherwise `grade()` as today, its signature unchanged.
- `assertion_failures` gains optional `returned` and `task_id`: a `value` assertion is read only when `returned` is given (a step trial; in a workflow case it stays unknown and fails), as returned, `absent`, or `pattern` searched with `re.M`, failing as `<i>:value`; `{task_id}` is replaced in `path` when `task_id` is given.

**Design, phase 3**

- `suites.run` takes `unit`; with another kind than `step` it raises `SuiteRefused` before anything runs. A unit has a step case when it is a step of the workflow with a case folder, valid or not; otherwise the refusal names those units. Cases and the invalid list are both filtered to the unit. The document and each row carry `selected_unit`, left out with no `--unit`. `src/tempergraph/cli/improve.py` adds `--unit` to `evals run` and passes it.
- Change note: `E0.13.0-15` in `src/tempergraph/data/changelog/0.13.0.json`, `audience` `operator`, `kind` `added`, `breaking` false, `surface` `cli`, `group` `Evals`, `migrate.action` `none` with a reason, `proof` STC and EVS criterion ids of the new behaviour, `line`: "A step case can hand a step the files earlier steps wrote and expect a stop, and one step's cases can be run alone."

**Tests** (new files in `tests/`; fixtures and stand-ins as in `test_eval_suites.py`, `test_step_case_mapped_item.py` and the sub-workflow tests):

- `test_step_case_artifacts.py`: STC-AC1 to STC-AC4, with a sub-workflow key and a non-slug item id.
- `test_step_case_expected_end.py`: STC-AC5 to STC-AC10 and EVS-AC16, with an unexpected stop, a mapped step that is blocked and a judge's `defect_in` send-back. Also an escalation offer (STC-B12), set up as in `test_escalation.py` (an effort ladder, an `escalation`, an `accepted` judge naming the same blocker until the gate offers): `paused` with no `expect_end`, `failed` with `blocked`.
- `test_step_case_assertions.py`: STC-AC11; EVS-AC21 is a guard (kept behaviour).
- `test_step_case_no_judge.py`: EVS-AC15 (both EVS-B32 scenarios and a mapped case), and STC-AC12, which compares the whole set of row members, `first_attempt` among them, and the binding.
- `test_eval_unit_filter.py`: EVS-AC18, EVS-AC19; EVS-AC20 is a guard (kept behaviour).

**Settled from the hand-off and the review notes**

- U13: the names above (R1, R3, R4, R7, R8). U14: R8's rule above. U15: done by discovery.
- A map's list file in `artifacts` is allowed and wins over `inputs`, since STC-B1 makes the file given there the artifact under that key; the row names only what `artifacts` gave (R1, R3).
- An `inputs` name equal to a given artifact key needs none: the input stays a start value and the artifact is read as a run reads it, over the input in a prompt and a judge reference.
- Item ids that are no slug: R2. A send-back with `loop_budget` 0 needs none: the gate spends the budget, an end that is not the expected one (R6).
- `on_fail: back` or `fallback` refused today: the trial gate above (R10, EVS-B30).
- A `value` key the unit never returns needs none (STC-B13 reads it as not returned). `{task_id}` outside `path` needs none (STC-B14). A changed case file marking results stale needs none (no spec asks it; R10 keeps the binding). The text output naming the unit needs none (EVS-B37 names the `--json` document and the rows).
- EVS-B16 and EVS-B32: the rule for a unit with no judge is the narrower one and applies (R9). EVS-B30 reads as two clauses: fallback always removed, back targets removed unless STC-B7 applies. STC-B10's passing scenarios include that the assertions hold.
- The hand-off's open questions keep their stated answers: a case only listed invalid does not change the exit code (R10); step-level trial specs are not touched.

**Files opened beyond the reading list**: `run/runner.py` and more of `run/nodes.py` (how a run is started and observed, and who reads an artifact's owner); `model/subworkflow.py`, `run/mapping.py`, `check_helpers.py`, `improve/calibration.py`, `contracts.py` (the hand-off's Reach and the unit and gate fields); `map-unit.spec.md` and `run-options.spec.md` (item ids, the synopsis); the batch task file (the criteria's source); `plugins/temperspec-tgraph/tests/test_step_cases.py` and `test_package_neutrality.py` (they use the case loader and glob the engine's specs, so they are in Verification); `test_shell_skills.py` and `test_outside_neutral.py` (they pin the skill and the change note file); `run/gate.py`, `run/ladder.py` and `tests/test_escalation.py` (which pauses a budget raises).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A case's `artifacts` gives a workspace file as an earlier unit's artifact, read by the step's prompt, check and judge as in a run: a mapped unit by item, an ask's answers as text, a sub-workflow's key also dotted, a mapped step's other artifacts beside its list. `inputs` values stay values | STC-B1, STC-B2, EVS-B10, EVS-B33 |
| R2 | AC 1 | An artifact no run could hold lists the case invalid with a reason before any session, and the other cases run | STC-B3, MAP-B20 |
| R3 | AC 2 | Every step result row names the artifacts given, by unit, key and item id, with no path and no text; a fixture whose second unit's check reads the first unit's file passes with `artifacts` and fails with the path in `inputs` only | STC-B4, STC-B1 |
| R4 | AC 3 | A case's `expect_end` is `blocked` or `back:<unit>`; another word, or an end the step cannot reach, lists the case invalid before any session | STC-B5, STC-B6 |
| R5 | AC 3 | A trial of a case with `expect_end` offers the step, its check and its judge the gate's back targets, puts nothing of the expectation in a prompt and ends at a send-back with no further session | STC-B7, STC-B8, STC-B9, EVS-B30 |
| R6 | AC 3 | Code grades an expected end; a pause that ends no step (an escalation offer in a case with no `expect_end` among them) is `paused`, a failed infrastructure is `infra_failed`, both counted in no rate, and a regression suite holding either is not `passed`; the attempt that met the expected end is the one that passed the gate | STC-B10, STC-B11, STC-B12, EVS-B31, EVS-B16, EVS-B8 |
| R7 | AC 4 | An assertion reads a value the step returned (returned, absent, pattern) and a path holding `{task_id}`, by code only; an assertion that cannot be checked still fails | STC-B13, STC-B14, EVS-B11, EVS-B39 |
| R8 | AC 5 | `evals run --kind step --unit` runs one unit's cases under `--role` and `--trials`, refuses an unknown unit and another kind with exit 2, and names the selected unit in its document and rows | EVS-B34, EVS-B35, EVS-B36, EVS-B37, ROP-B13 |
| R9 | AC 6 | A step case of a unit with no judge is read, and its trial is graded by code with no judge state read | EVS-B32, EVS-B10 |
| R10 | AC 7 | A case with no `artifacts` and no `expect_end` runs as one step with no back target and no fallback, is graded in the same order with the same figures, cap, exit code and binding, and its row differs only by the new member, save that a trial failed for infrastructure or stopped at an escalation offer is recorded as R6 says (`infra_failed` or `paused`), so neither makes the command exit 1 | EVS-B30, EVS-B16, EVS-B31, EVS-B38 |
| R11 | AC 8 | The tests are model-free, use stand-in executors, make their own generic fixtures, name no package and each fail at the base except those that guard kept behaviour | EVS-B13 |
| R12 | AC 9 | Each new or changed criterion of the two eval specs is proven by a test that carries its id, and the specs keep their ids and budget | STC-B1, EVS-B34 |
| R13 | AC 1, AC 3, AC 5 | The evals skill, the guide and one change note tell a user what a step case can now do and how one unit's cases run | STC-B1, STC-B5, EVS-B18 |

## 2. Phases

### Phase 1: Earlier units' files in a step trial

Goal: a step trial reads the files a case names as earlier units' artifacts as a run reads them, lists a wrong name invalid and names what it gave in its row.
Weight: heavy (large-context)

### Phase 2: Expected ends, assertions on what was said, no judge

Goal: a step trial grades the end its case expects, asserts on what the step returned and on a task-id path, and grades a unit with no judge by code.
Weight: heavy (many-tests)

### Phase 3: One unit's cases, documents and change note

Goal: one unit's step cases run alone with the selection recorded, and the user documents and the change note say what changed.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_package_neutrality.py tests/test_step_cases.py`
- `cd site && python -m pytest`
- `python .github/check-versions.py --base origin/main --head HEAD`

## 4. Docs to update

- `plugins/tempergraph/skills/evals/SKILL.md`: its step on running step suites does not give `--unit`.
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: its section on suites does not say what a step case holds, how one unit's cases run or how a unit with no judge is graded.
