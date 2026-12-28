# Code report: gr1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py::test_grd_ac15_a_judge_in_a_folder_that_holds_the_state_root_is_denied_the_rest_of_it` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py::test_grd_ac12_every_launch_site_names_no_path_inside_the_state_root_but_its_held_content` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_claude_executor.py::test_ecc_ac4_judge_argv_sends_deny_rules_in_the_one_disallowed_value` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py::test_grd_ac18_the_warning_reaches_the_outcome_of_a_start_in_place` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py::test_grd_ac17_a_run_in_place_with_a_judge_that_cannot_deny_is_refused_before_any_call` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_claude_executor.py::test_wsp_ac36_a_step_in_place_keeps_its_read_of_the_state_root` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py::test_grd_ac12_a_root_inside_the_state_root_is_left_out_unless_it_is_held_content` |
| AC 8 | done | No test runs through a public entry point for a spec's length and ids; the four specs were edited by the discovery step, and the engine's suite holds the tests that read the spec files. |

## Verification

The phases' own test runs (plain commands, one process), from the notes of the phases:

- Phase 1: `tests/test_judge_launch_sites.py` and `tests/test_claude_executor.py`: passed. This visit extended the row 1.5 test to pin the proposal judge, the gate re-read and the audit request (plugin folder, read roots, no deny rule with no state root in the working folder). The audit has no launch site of its own, so that test builds it as the gate judge's request with kind `judge_audit`. No source file changed.
- Phase 2: `tests/test_judge_reach_preflight.py`: 12 passed; earlier visits also ran `tests/test_subworkflow_gate.py`, `tests/test_stop_now_reaches_sessions.py`, `tests/test_claude_executor.py` (passed) and `ruff check src tests` (clean). This visit added the start-in-place test of a real `ClaudeExecutor` on the shipped table (probe stubbed in a subclass because no signed-in `claude` exists): exit 2 with `judge-executor-reaches-state-root`, no calls.
- Phase 3: `tests/test_judge_reach_preflight.py`: 12 passed. Rows 3.1 and 3.3 already held their change; they were only marked.
- After the gate refused the earlier attempt (the suite exited 1 in every share, with no failing test read): `tests/test_conformance.py`, `tests/test_stop_now_claude.py` and `tests/test_stop_now_cost.py` passed after the repair named under Deviations; `ruff check src tests` was clean and `mypy` found no issue in 301 source files.
- Phase 4: `tests/live/test_probes.py` is live-only and was not run (the owner runs it once at the landing). `python .github/check-versions.py --base origin/main --head HEAD`: passed for 5 plugins.
- The plan's commands (`cd plugins/tempergraph/engine && python -m pytest`, `ruff check src tests`, `mypy`, and the check-versions command): run once through the preview after this report was written; the gate runs them itself and its result is the evidence.

## Deviations

- Rows 1.1 to 1.7, 2.5 and the rows of phases 2 and 3 already carried their change from earlier visits (their marks had been emptied by later commits of the run); they were marked, not rebuilt. In phase 2 the new tests were not seen failing against the old code on this visit, and the spec search of step 7 was skipped for rows 2.4 to 2.9.
- Phase 4: row 4.1 kept its mark. The L-46 row, the `denies_judge_paths` bullet of the author skill's reference and the entry `E0.14.0-9` existed from an earlier visit; this visit edited them so that each says `claude` declares the capability false until a pass of L-46 is recorded under `judge_reach_recorded`, and is refused as a run-in-place judge until then (the plan's trip-back reading of EXI-B25 and the record `judge-isolation-per-executor`).
- Marks of the phases were written in one edit each only for the later visits; an earlier visit wrote the phase 1 marks as eight edits.
- `tests/test_criterion_selection.py::test_csl_ac7_...` ran `agent-sdk` as a judge in place, which the new refusal stops; its executor loop now sets `workspace="worktree"`. What it proves about criteria selection is unchanged.
- `test_ecc_ac7_run_judge_with_mcp_views_through_the_stand_in` launched with a working folder that holds the state root, so it got deny rules; its working folder is now a separate `ws` folder.
- Three test files that no plan row names broke under the new default and are repaired, found by searching `tests/` for runs in place on an executor that lacks `denies_judge_paths` and for tests that compare a stand-in's set with the declared set (the plan's search covered `caps=CLAUDE` and `DECLARED["claude"]` only): `tests/test_conformance.py::test_scripted_standin_carries_the_declared_set` expects `denies_judge_paths` true for the `claude` stand-in and the declared value for the other three; `tests/test_stop_now_claude.py` and `tests/test_stop_now_cost.py` start a gated run in place on a real `ClaudeExecutor` over the stand-in CLI, so each gets an autouse fixture that makes `executor_compat.judge_reach_recorded` list a version, as an owner's recorded pass of L-46 would. What these tests prove is unchanged. The earlier attempt's gate failure had no failing test read, so this search is the only evidence that these are all of them; the plan's search missed them, so the plan's list of tests to adjust (rows 2.10, 2.11) was incomplete.
- Not surfaced on resume: `resume` adds the `executor-version-untested` judge-reach warning to `rep.warnings`, but no resume outcome carries `rep.warnings`, so GRD-B18 shows on a start only. Rows 2.6 and 3.4 ask for the call, not for an outcome field; left as built.
- A file entry of the state root gets `Read(/<abs>)`, a folder `Read(/<abs>/**)`. The state root is found from a `session_dir` shaped `<root>/runs/<wf>/<task>/sessions/<key>`; another shape gets no deny rule. The first-form rules cover only the entries the state root held at launch; L-46 shows what the CLI does with a folder made later.
- The stand-in `claude` writes the files a Grep or Glob listed to the call's `save` path, so a test reads what a search returned.
- The probe `test_p_cc_15_judge_reach_excludes_the_state_root` reads `<session_dir>/raw.jsonl`, which the launcher writes for every launch (`executors/launcher.py:132`); it prints `probe.version` if it exists. It is live and was not run.
- The argv size with several hundred run folders (named in the plan's design note) was not measured; no row asks for a test of it.
- The other preflight callers (`cli/main.py:873`, `schedule_cli.py:741`, `rerun.py:189`) are pre-checks that lead into `start` and `resume`, so no start path skips the refusal.
- `check-versions.py` was run earlier with a branch commit as base and failed for plugin `tempergraph` because the check reads 0.14.0 as released there; against `origin/main` it passes. Whether 0.14.0 is tagged on `main` could not be read here, so the owner or the gate decides whether `E0.14.0-9` stays in 0.14.0.
- Specs read for step 7 beyond the plan's five: `engine-cli.spec.md`, `executor-antigravity.spec.md` (EAG-B8), and EXI-B1, EXI-B10, EXI-B24 on `restricts_judge_tools`. None is made false.
- The owner-decision of the earlier report (PLAN AT FAULT on `claude` declared true before L-46) is closed: the plan was changed to declare it false until a pass is recorded, and the code follows it.
