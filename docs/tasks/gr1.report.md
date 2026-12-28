# Code report: gr1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py::test_grd_ac15_a_judge_in_a_folder_that_holds_the_state_root_is_denied_the_rest_of_it` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py::test_grd_ac12_every_launch_site_names_no_path_inside_the_state_root_but_its_held_content` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_claude_executor.py::test_ecc_ac4_judge_argv_sends_deny_rules_in_the_one_disallowed_value` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py::test_grd_ac18_a_version_the_reach_was_not_recorded_on_is_flagged_in_place` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py::test_grd_ac17_a_run_in_place_with_a_judge_that_cannot_deny_is_refused_before_any_call` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_claude_executor.py::test_wsp_ac36_a_step_in_place_keeps_its_read_of_the_state_root` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py::test_grd_ac12_a_root_inside_the_state_root_is_left_out_unless_it_is_held_content` |
| AC 8 | done | No test runs through a public entry point for a spec's length and ids; the four specs were edited by the discovery step, and the engine's suite holds the tests that read the spec files. |

## Verification

The phases' own test runs (plain commands, one process):

- Phase 1: `tests/test_judge_launch_sites.py`, `tests/test_claude_executor.py`, `tests/test_judge_denied_reads.py`: passed. The new tests were not seen failing before the change.
- Phase 2: `tests/test_judge_reach_preflight.py`: 7 passed; 6 of them failed first because the field was missing.
- Phase 3: `tests/test_judge_reach_preflight.py`: 9 passed; the new GRD-AC18 test failed first for the right reason.
- Phase 4: `tests/live/test_probes.py --collect-only`: 16 tests collected; the live probe was not run (it runs once at the landing, by the owner). The module carries `pytestmark = pytest.mark.live`, and the model is `TEMPERGRAPH_LIVE_MODEL`, default `haiku`.

The plan's commands, as this visit saw them:

- `cd plugins/tempergraph/engine && python -m pytest`, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`: run once through the preview after this report was written; the gate runs them itself and its result is the evidence.
- `python .github/check-versions.py --base origin/main --head HEAD`: the plan's command now carries the arguments (the earlier form had none and exited 2 with a usage message). The gate runs it. Earlier visit's notes: run with `--base 8d0f9241f --head HEAD` it fails for plugins/tempergraph: the check reads 0.14.0 as released at that base because the base is a branch commit, and the notes of a released version take no new entry. Run against the local `main` (manifest version 0.2.0, so 0.14.0 is a raised version) it passes the plugin `tempergraph` and fails only `doc-refresh-tgraph`, `release-notes-tgraph` and `tempergraph-monitor`, whose files this change does not touch (the local `main` is far behind). Whether 0.14.0 is tagged on `main` could not be read here, so the owner or the gate decides whether `E0.14.0-9` stays in 0.14.0 or moves to a raised version.

## Deviations

- `tests/test_criterion_selection.py::test_csl_ac7_...` ran `agent-sdk` as a judge in place, which the new refusal `judge-executor-reaches-state-root` stops; the executor loop of that test now sets `workspace="worktree"` on its spec, so the run's judge working folder holds no state root. What the test proves about criteria selection is unchanged. Other tests that start runs with a non-`claude` executor (`test_antigravity_gate.py`, `test_audit_judge.py`, `test_calibration.py`, `test_session_record.py`, `test_loop_own_proposals.py`, `test_cli.py`, `test_preflight.py`) pass unchanged.
- The plan's fourth verification command was changed to `python .github/check-versions.py --base origin/main --head HEAD`, as the owner's feedback asked.

- This visit (after the review of the previous attempt): `test_grd_ac17_a_run_in_place_with_a_judge_that_cannot_deny_is_refused_before_any_call` now asserts that the refusal names the unit (`draft`) as well as the executor; the new `test_grd_ac18_the_warning_reaches_the_outcome_of_a_start_in_place` runs `start` in place on a `claude` stand-in probed at version 9.9.9 and asserts the outcome's warnings hold the `executor-version-untested` judge-reach warning (and none for the same version in a worktree). It cannot assert "no calls": a run that finishes calls the stand-in; the no-call property is asserted by the refusal test and by the `judge_reach_findings` test. `tests/test_judge_reach_preflight.py`: 10 passed.
- Not surfaced on resume: `resume` adds the `executor-version-untested` judge-reach warning to `rep.warnings` (`runner.py:1297`), but no outcome of a resume carries `rep.warnings` (the observer warning added beside it is the same), so GRD-B18 shows on a start only. The plan's rows 3.4 and 2.6 ask for the call, not for a resume outcome field; left as built.
- PLAN AT FAULT, owner decision open (EXI-B25, EXI-AC15 of `executor-interface.spec.md`, and `plugins/tempergraph/docs/adr/judge-isolation-per-executor.adr.md` against row 2.4 and the edited SSN-B18/SSN-AC15): row 2.4 declares `claude` `denies_judge_paths=True` while `judge_reach_recorded` is empty (L-46 not yet run), and EXI-B25/EXI-AC15 say a capability resting on an unrun probe is declared false. The plan's own default (2) takes true from the landing and GRD-B18 warns each version not recorded. I did not edit the specs or the record and did not bend the code. The owner decides: keep `claude` true and amend EXI-B25/EXI-AC15 or the record, or declare it false until L-46 passes (then every run in place with `claude` as judge is refused until the owner's L-46 run).
- Existing test `test_ecc_ac7_run_judge_with_mcp_views_through_the_stand_in` launched with a working folder that holds the state root, so it now gets deny rules; its working folder is a separate `ws` folder.
- A file entry of the state root gets `Read(/<abs>)`, a folder `Read(/<abs>/**)`.
- The state root comes from `session_dir` shaped `<root>/runs/<wf>/<task>/sessions/<key>`; another shape gets no deny rule.
- The stand-in `claude` writes the files a Grep or Glob listed to the call's `save` path, so a test reads what a search returned.
- The plan's marks of phase 1 were written as eight separate edits, not one.
- Other preflight callers (`cli/main.py:873`, `schedule_cli.py:741`, `rerun.py:189`) are pre-checks that lead into `start` and `resume`, so no start path skips the refusal.
- The probe `test_p_cc_15_judge_reach_excludes_the_state_root` assumes `run_judge` writes `<session_dir>/raw.jsonl` like `run_step`, and prints `probe.version` if it exists. It is live and was not run.
- The argv size with several hundred run folders (named in the plan's design note) was not measured; no row asks for a test of it.
- The first-form rules cover only the entries the state root held at launch (a folder made after it has no rule); live row L-46 shows what the CLI does.
- The plan's three defaults of the hand-off (a request's root inside a run's folder is left out and the launch goes on; `claude` declares `denies_judge_paths` true from the landing with each version not recorded warned; a step in place keeps its read) were taken as written.
- Specs read for step 7 beyond the plan's four: `engine-cli.spec.md`, `executor-interface.spec.md` (EXI-B1, EXI-B10, EXI-B24 on `restricts_judge_tools`) and `executor-antigravity.spec.md` (EAG-B8). None is made false: they name `restricts_judge_tools`, which is unchanged. EXI-B25 and `plugins/tempergraph/docs/adr/judge-isolation-per-executor.adr.md` would have `claude` false until L-46 passes; the default above takes true from the landing, so the plan's own choice differs from them.
