# Code report: gr1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py::test_grd_ac15_a_judge_in_a_folder_that_holds_the_state_root_is_denied_the_rest_of_it` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py::test_grd_ac12_every_launch_site_names_no_path_inside_the_state_root_but_its_held_content` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py::test_grd_ac15_a_judge_in_a_folder_that_holds_the_state_root_is_denied_the_rest_of_it` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py::test_grd_ac18_the_warning_reaches_the_outcome_of_a_start_in_place` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py::test_grd_ac17_a_run_in_place_with_a_judge_that_cannot_deny_is_refused_before_any_call` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_claude_executor.py::test_wsp_ac36_a_step_in_place_that_reads_is_denied_the_state_root_and_reads_its_plugin_from_a_copy` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py::test_grd_ac12_a_root_inside_the_state_root_is_left_out_unless_it_is_held_content` |
| AC 8 | done | No test starts at a public entry point for a spec's length and ids; the specs were edited by the discovery step, and the engine's suite holds the tests that read the spec files. |

## Verification

Every row of the plan carries its mark and the plan's status is `completed`. This visit is the join on a change built by four phase visits; it built no row.

- Phase 1 (from the phase's notes): `tests/test_judge_launch_sites.py` and `tests/test_claude_executor.py` passed; `tests/test_judge_denied_reads.py` and `tests/test_judge_reach_preflight.py` passed as a spot check; `ruff check` passed on the changed files.
- Phase 2: `tests/test_judge_reach_preflight.py`, `tests/test_cli.py`, `tests/test_subworkflow_gate.py` and `tests/test_stop_now_reaches_sessions.py` (with `-n 0`) passed; the two `run --check` tests of row 2.12 were written first and seen failing.
- Phase 3: `tests/test_judge_reach_preflight.py` passed (14 tests).
- Phase 4: `tests/live/test_probes.py` collected 16 tests, all skipped without `TEMPERGRAPH_LIVE` (the owner runs the probe once at the landing; it was not run); `tests/test_release_content.py` passed. `python .github/check-versions.py --base main --head HEAD` failed only for the change notes of three other plugins (`doc-refresh-tgraph`, `release-notes-tgraph`, `tempergraph-monitor`: no release object or group), nothing in the engine.
- The plan's four commands (`cd plugins/tempergraph/engine && python -m pytest`, `ruff check src tests`, `mypy`, and the check-versions command) were run once through the preview at the end of this visit; the gate runs them itself and its result is the evidence.

## Deviations

- Row 1.8 has no test of its own: the launch-site test was extended and a no-session-folder test added (`test_grd_ac15_a_request_with_no_session_folder_gets_the_same_rule_from_its_working_folder`), which cover the re-read, the audit, the calibration judge and the proposal judge launched from a working folder that holds the state root.
- The copy (GRD-B19) is made only for the plugin folder, as row 1.7 says. A read root under `content/` is still named in argv, but the one rule for the whole state root refuses it. No launch site names such a root: the search the plan asked of `run/nodes.py`, `run/council_run.py` and `improve/analysis.py` was done this visit. `nodes.py` and `council_run.py` name no `read_roots`. `analysis.py` passes `read_roots` (the source folder and the cluster judgement folders under the analyses folder), but its step's working folder is a copy inside the state root, not above it, so `state_deny_rules` sends no rule and the step keeps those reads.
- Two older GRD-AC10 tests now pass a working folder that does not hold the state root, so that they keep asserting the held-folder rule.
- Row 2.6: the other start paths (`cli/main.py`, `run/rerun.py`, `cli/schedule_cli.py`) are pre-checks that lead into `start` and `resume`, and `run --check` now applies the refusal itself (row 2.13); no start path skips it.
- `resume` adds the `executor-version-untested` reach warning to `rep.warnings`, but no resume outcome carries `rep.warnings`, so GRD-B18's warning shows on a start and on `run --check` only. Rows 2.6 and 3.4 ask for the call, not for an outcome field; left as built.
- Earlier visits repaired tests no plan row names, which broke under the new default `denies_judge_paths` false: `tests/test_criterion_selection.py` (its executor loop sets `workspace="worktree"`), `tests/test_claude_executor.py::test_ecc_ac7_run_judge_with_mcp_views_through_the_stand_in` (a separate `ws` working folder), `tests/test_conformance.py::test_scripted_standin_carries_the_declared_set`, and `tests/test_stop_now_claude.py` and `tests/test_stop_now_cost.py` (an autouse fixture that makes `executor_compat.judge_reach_recorded` list a version). What they prove is unchanged.
- A step of a workflow that reads its own files under `.tempergraph/` and runs with `--in-place` and declares `read` loses that read, since the whole state root is denied (WSP-B25, the person's ruling). No behaviour is written and no row; it is a need of the package that has it (EWB-B2).
- The limit of the step rule, stated in WSP-B25: a step that is granted a shell command can still open files through it; the engine sends no rule on the shell tool.
- The live probe (row 4.1) was not run; L-46's result row is left empty for the owner, who also lists the passing version under `judge_reach_recorded` in `executor_compat.json`. Until then `claude` declares `denies_judge_paths` false and a run in place with `claude` as a gate's judge is refused with `judge-executor-reaches-state-root`.
- `check-versions.py` against `main` fails only for other plugins' notes (see Verification). Whether 0.14.0 is tagged on `main`, and so whether `E0.14.0-9` stays in 0.14.0, is for the owner or the gate.
- Step 7, specs read beyond the plan's five: `engine-cli.spec.md`, `executor-antigravity.spec.md` (EAG-B8), `lifecycle-and-evals.spec.md` (LIF-B18, LIF-AC13), `worktree-mode.spec.md` (the `--disallowedTools` line of a step in a worktree) and `workflow-package.spec.md` (the skill rule), and EXI-B1, EXI-B10, EXI-B24 on `restricts_judge_tools`. None is made false: `preflight()` is unchanged, so LIF-AC13 still holds for it; the reach warning is added only by `judge_reach_findings` for a run in place. A step in a worktree still holds both worktree tools in `--disallowedTools`, and a skill step still gets `--plugin-dir` of its package. Not read in full: the long lines of `windows-support.spec.md`, `workflow-audit.spec.md` and `worktree-mode.spec.md` that the search omitted.
