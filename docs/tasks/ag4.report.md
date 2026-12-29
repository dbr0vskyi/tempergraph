# Code report: ag4

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_optin.py::test_an_operator_layer_registers_the_executor_and_probes_it_once_EXI_AC19` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_executor.py`, a session through the executor against the stand-in `agy` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_admission.py`, preflight against a registry that holds the executor |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py`, `test_antigravity_tools.py` and `test_antigravity_executor.py` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_run.py`, whole runs with a unit on `antigravity` and its judge on `claude` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_executor.py` and `test_antigravity_run.py`, the launch path holds no credential |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_antigravity_run.py`, every scenario through a stand-in `agy`; no test starts the real tool |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_antigravity_optin.py::test_the_change_note_and_the_guide_section_say_how_to_choose_antigravity_EAD_AC1_AC_8`; the commands are below |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_antigravity_optin.py::test_every_criterion_the_plan_lists_is_carried_by_a_test_AC_9`; the unbuilt behaviours are below |
| AC 10 | done | `plugins/tempergraph/engine/tests/test_antigravity_models.py` and `test_antigravity_detail.py` |

## Live check (for the owner; no part of it ran here)

Needs a signed-in `agy` 1.6.0 and a scratch git repository with one workflow whose unit declares only `read`. Use any
workflow package you have installed; `<workflow>` and `<unit>` stand for it.

1. `tempergraph run <workflow> "<a request that reads one file>" --check --set <unit>.executor=antigravity`
   Expect exit 0 and the weaker line (executor name and every unenforced tool). A signed-out tool or a missing tool
   must give exit 2 with the word `signed_out` or `missing`.
2. `tempergraph run <workflow> "<the same request>" --set <unit>.executor=antigravity --json`
3. `tempergraph status <workflow>/<task id> --detail --unit <unit>`
4. `tempergraph logs <workflow>/<task id> --kind check` and `tempergraph events <workflow>/<task id>`

What to compare:

- the session entry of step 3 holds `not_shipped`, the weaker line, `ran_model` and no `family_mismatch` when the model
  is a Gemini one;
- the model the stream reports against the one the engine asked for (`small`, `medium`, `large` bind to listed `gemini-` names);
- usage is that of one session and an unreported cost reads null, with the run's cost line incomplete;
- `git status` of the scratch repository is unchanged after the run (a changed file must give `workspace_changed`);
- the tool's own `models` listing against the names in the check output, and the version it reports against 1.6.0
  (1.6.1 and 1.6.4 must warn and start);
- whether the model reached for a tool outside the step's reading tools (`run_workflow`, `invoke_subagent`) and what
  the tool's stream shows when it was denied.

## What a writing step still needs

- the gatekeeper hook wired into the launch (the hook exists, issue #340) so that `enforces_step_tools` can be true;
- an isolated session home for the tool, so the launch reads no user sign-in or config of the person's own;
- the record `isolation = user` made into a setting with a check;
- confinement to the workspace for reads (a read-only step on `agy` can still read outside it);
- admission of `edit`, `write` and `shell` capabilities and of a judge, reader or re-read, all refused today.

## Behaviours of the specs this change does not build

- the gatekeeper wiring into a launch (AGK behaviours);
- use of `read_decision_log`;
- EAG-B10 and EAG-B16;
- the record `isolation = user`.

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_optin.py -n 0`: passed (11 tests, run in phase 7 only; the code step runs the rest)

## Deviations

- The migrate action of the change note is `none`: a non-`none` action needs a step with a text that names the entry
  (RLC), and nothing here changes for an existing workflow.
