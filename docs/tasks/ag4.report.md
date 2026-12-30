# Code report: ag4

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_optin.py::test_an_operator_layer_registers_the_executor_and_probes_it_once_EXI_AC19` (the `run --check` command, one case for each operator layer); the schedule check is `...::test_a_schedule_check_registers_the_executor_the_operator_chose_EXI_AC19` (`schedule add --set look.executor=antigravity`) |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_executor.py`, a session through the executor against the stand-in `agy` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_admission.py`, preflight against a registry that holds the executor |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_admission.py::test_the_weaker_line_is_in_the_check_output_the_record_and_the_status_EAD_AC4_EAD_AC5_EAM_AC5` (preflight, a whole run and `status --detail`; the never-granted list is also pinned in the command and tools tests of the same folder); a session that changes a file never counts as a success: `plugins/tempergraph/engine/tests/test_antigravity_run.py::test_a_changed_file_fails_the_session_and_the_retry_budget_reruns_it` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_run.py`, whole runs with a unit on `antigravity` and its judge on `claude` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_executor.py` and `test_antigravity_run.py`, the launch path holds no credential |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_antigravity_run.py`, every scenario through a stand-in `agy`; no test starts the real tool |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_antigravity_optin.py::test_the_engines_own_change_notes_carry_one_valid_entry_for_antigravity_EAD_AC1_AC_8` (the engine's own change-note reader and entry check); the commands are below |
| AC 9 | done | No test through a public entry point exists: the criterion asks for the live-check commands and the list of unbuilt behaviours, which are in this report; each changed behaviour has a criterion carried by the tests named in the rows above, and `test_antigravity_optin.py::test_every_criterion_of_the_change_is_carried_by_a_test_of_the_suite_AC_9` (row 7.1) only searches the test files for the 24 criterion ids, so it shows an id is mentioned, not that its test passes. |
| AC 10 | done | `plugins/tempergraph/engine/tests/test_antigravity_admission.py::test_a_model_the_tool_cannot_run_is_refused_EAD_AC3` (preflight refuses a model of another family, an unlisted model and an unlisted effort; the bindings and the family mark are also pinned in the models and detail tests of the same folder) |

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

Phase runs (plain commands, the test files each phase's rows name):

- phase 1: `test_antigravity_tools.py` and `test_antigravity_command.py` passed (17 tests)
- phase 2: `test_antigravity_models.py` passed (9 tests)
- phase 3: `test_antigravity_executor.py` passed (12 tests); `test_antigravity_classify.py` and `test_antigravity_shapes.py` passed in the earlier attempt and were not run again
- phase 4: `test_antigravity_admission.py` and `test_antigravity_detail.py` passed (24 tests); `ruff check` clean on the changed files
- phase 5: `test_antigravity_optin.py` and `test_antigravity_containment.py` passed (20 tests)
- phase 6: `test_antigravity_run.py` and `test_antigravity_gate.py` passed (20 tests)
- phase 7: `test_antigravity_optin.py` passed (17 tests)

The plan's verification commands (`python -m pytest`, `ruff check src tests`, `mypy`, `python .github/check-versions.py --base origin/main --head HEAD`) run once through the engine's preview at the end of this visit; the gate runs them itself.

## Deviations

- The migrate action of the change note (row 7.1 says `migrate`) is `none`: a non-`none` action needs a step with a text that names the entry
  (RLC), and nothing here changes for an existing workflow.
- Test-first order in phase 7: the earlier attempt committed the change note and guide before the test of row 7.1; it is in history and cannot be redone without rewriting commits.
- Phase 3 (open choices): the executor's constructor takes optional `binary`, `bindings`, `stop` and `grace_s`; `last_outcome` holds the class word; the prompt goes in as one JSON user line of `LINE_SHAPE`.
- Phase 4: the `missing` and `signed_out` words come from an optional `probe_refusal` hook on the executor in preflight's probe; `restricts_judge_tools` is added beside the existing judge-executor-unrestricted finding through an optional `judge_refusal` property; `enforce_tools` and `strict_permissions` are read as the confinement requirement; `observe/detail.py` also copies the marks in `_public_session`, because the public entry takes an allow-list; admission and model-listing logic sits in `antigravity_admission.py` and in `AntigravityExecutor.admit` (row 4.5).
- Phase 5: `optin.py` also skips operator-layer cells whose ref starts with `workflow:` (a workflow's own profile), so workflow data cannot opt in; a test proves it. The preflight call near `cli/main.py:1368` has no opt-in because no row names it (the schedule check is settled in the review visit below).
- Phase 6: the changed-file test asserts each session's record (`ok` false, `error_kind` `unknown`, on a clean stream), because the run record does not carry the class word (`test_antigravity_executor.py` asserts `workspace_changed` itself); see the last visit below for why every attempt now fails.
- Phase 3 (usage test): the usage test of row 3.2 also asserts that neither a reported nor an estimated cost is a number, so the cost line counts the session unmeasured and incomplete (EAD-AC9).
- This visit: the rows of AC 1, AC 4 and AC 10 name one test each that carries the criterion's id in a comment (comments added to `test_antigravity_optin.py` and `test_antigravity_admission.py`); no assertion changed.
- This visit (full suite failed): `test_eag_ac19_a_planted_sign_in_is_not_copied_linked_or_carried` in `test_antigravity_command.py` bans the text `shutil` in every `antigravity*.py`, and `antigravity_executor.py` imported it for `shutil.which`. A file no row names changed: `executors/launcher.py` gains `find_program(name)` (a thin `which`), and the executor calls it. No test or assertion changed.
- This visit (full suite failed at the gate on one test): `tests/test_stamp.py::test_executor_compatibility_table` asserted that the `antigravity` row has state `no_table`; this change gives the executor a compatibility table (range `>=1.6.0,<=1.6.0`), so version `1.0` is now `outside`. A file no row names changed: the assertion now states `outside` for `1.0` and `recorded` for `1.6.0`; the claude assertions are unchanged. No spec criterion states that antigravity has no table. `python -m pytest tests/test_stamp.py tests/test_antigravity_models.py -q -n 0` passed.
- This visit (review findings): `AntigravityExecutor` now reads the operator's `bindings.json` row for `antigravity` on first use (tiers and `antigravity:<name>` aliases, as `binding.load` gives them; a `bindings` table given to the constructor still wins, and `home` is new and optional), so the binding table is no longer ignored and `capabilities()` lists the `antigravity:` aliases the table holds. `preflight.py` passes every alias of the step, `antigravity:` ones included, and the step's fallback alias to the executor's `admit`, so a bindings row, an alias or a fallback alias of another first word is refused as `model_family` naming `claude` or `unknown`, and an unlisted Gemini name as `model_unlisted` (EAM-B2). `run_step` refuses an alias that binds no model instead of passing none. Files no row names changed: `preflight.py` and (already named) `antigravity_executor.py`. A fallback alias on `antigravity` is still refused by the existing `option-unsupported` (the executor's `session_options` has no `fallback_alias`), beside `model_family`.
- This visit (review findings, tests): `test_antigravity_admission.py` gains the alias, fallback-alias and bindings-file cases of EAM-AC2 through `preflight`; `test_antigravity_executor.py` gains a session plus its retry (100 and 40 tokens, a total of 140) and a result with no usage (every figure null, none 0) for EAD-AC9.
- Review notes kept as they are: the change note is kind `behaviour` with action `none` (above); `antigravity_executor._without_owned` repeats `run/guard.py:_filter_owned`, left because the guard's function is private to its module and no row names a shared one.
- This visit (review findings of the gate and the owner), files no row names changed:
  - EXI-B33, the schedule check: `cli/schedule_cli.py` `_check_run` now calls `optin.register_chosen(env.registry, settled.options.settings)` before its preflight, as `runner.py`, `rerun.py` and `main.py` do, so `schedule add/edit --set <unit>.executor=antigravity` is probed and accepted as `run --check` accepts it. Test: `test_antigravity_optin.py::test_a_schedule_check_registers_the_executor_the_operator_chose_EXI_AC19` (saved, one probe, the entry's `executors_checked` names `antigravity`; the step's own declaration is still refused, with no new `agy` call).
  - WTR-B25, `extensions.worktreeConfig`: `preflight` takes an optional `workdir`; for a unit whose executor declares the optional `workspace_warning(workdir)` it adds the warning `executor-worktree-config` (a warning, never a refusal). `AntigravityExecutor.workspace_warning` reads `git config --type=bool --get extensions.worktreeConfig` and names probe P-WTR-4; `claude` declares none. The callers pass the working folder: `run/runner.py` (start and resume), `run/rerun.py`, `cli/main.py` (check) and `cli/schedule_cli.py`. Tests: `test_antigravity_optin.py::test_a_repository_with_worktree_config_gets_a_warning_for_a_unit_on_antigravity_WTR_B25` (with and without the setting) and `...::test_a_unit_on_claude_gets_no_worktree_config_warning_WTR_B25`. The clause is built; it is no longer an unbuilt behaviour.
  - EAD-AC10, launcher-owned paths: `AntigravityExecutor` takes an optional `launcher_owned_paths` (default the declaration's, which is empty) used by the workspace compare and by `capabilities()`; `test_antigravity_executor.py::test_a_file_under_a_launcher_owned_path_is_left_out_of_the_comparison` has the executor declare `.agy/`, writes a file there through the stand-in (no workspace change) and another file beside it (`workspace_changed`), with no `if`.
  - EXI-AC20 package manifest: a package's manifest reaches the engine only as the workflow's `default_executor` (the package loader reads no other executor field), so `test_workflow_data_cannot_choose_the_executor_EXI_AC20` now has that case beside the step's own field and a workflow's own profile; each exits 2 as an unknown executor and starts no `agy`.
  - `test_antigravity_optin.py`: the test that searched the plan and the test files for ids and the test that pinned the guide's wording were removed; the change-note test now reads the entry through `package.changelog.entries_between` and `entry_problems`.
- This visit (review finding on BUD-AC17): `test_antigravity_run.py` gains `test_a_session_that_ends_in_a_model_error_is_retried_on_agy_BUD_AC17` (the first session ends not ok with `error_kind` model; the retry runs on `antigravity` and every session of the unit is a process of the stand-in `agy`) and `test_a_session_that_ends_with_a_spent_allowance_is_resumed_on_agy_BUD_AC17` (a `usage_limit` pause, then `resume`; the next session runs on `antigravity`). No setting names another executor in either. `python -m pytest tests/test_antigravity_run.py -n 0` passed (8 tests); `ruff check` clean on the file. No source file changed.
- Review notes kept as they are: the change note is kind `behaviour`, not `added` (the plan's choice, row 7.2, though the request's wording says `added`); the launcher-owned compare has no production path while the declaration's `launcher_owned_paths` is empty, so it is proved through the constructor override only.
- This visit (review findings of the judge and a person):
  - EAG-B12 and EAG-AC24: `antigravity_executor.run_step` now passes `print_timeout=req.timeout_s + 30` (constant `PRINT_TIMEOUT_MARGIN_S`), so `timeout_s=600` gives `--print-timeout 630s` and the engine's own limit fires first. `test_antigravity_executor.py::test_a_clean_read_only_step_runs_with_the_builders_arguments_and_the_prompt_on_stdin` now expects `60s` for `timeout_s=30`; `test_the_engine_stops_a_session_past_its_time_limit_or_idle_limit` asserts the hang case ends by the engine's stop (`timed_out`, class word `engine_stop`) with the session's own duration under the `31s` the argv carried.
  - `test_antigravity_run.py`: removed the duplicate `test_with_no_setting_no_process_of_agy_starts_EXI_AC19` (the same entry point and assertion are in `test_antigravity_optin.py::test_with_no_setting_nothing_starts_or_probes_agy_EXI_AC19`), the wrapper of the private `_launch`, and the `HOME` assertion. `python -m pytest tests/test_antigravity_executor.py tests/test_antigravity_run.py -n 0` passed (21 tests); `ruff check` clean on the three changed files.
  - Related specs read against the opt-in call sites (`optin.register_chosen`), no contradiction, no code change:
    - RST-B16 (one resolver): `runner.py` (start, resume), `rerun.py` and `main.py` (`run --check`) and `schedule_cli.py` all take `settled.options.settings` from the one `resolve` and add no resolver of their own; `config show` calls only `resolve`, never `register_chosen`, so with `--set <unit>.executor=antigravity` it prints the same rows and starts and probes nothing (the registry check belongs to preflight, not to the resolver).
    - RST-B18 (`executor` key, a registered executor): the opt-in only registers the executor in the run's registry when an operator layer holds `antigravity` (a workflow's own profile does not count); the value stays the catalog's `executor` key, and a judge's still must declare `restricts_judge_tools`, which `AntigravityExecutor` does not (refused by preflight).
    - SEC-B7 (sanctioned launch sites): the executor starts `agy` only through `launcher.launch` and `launcher.run_probe` (the session launcher and the model-free probe) and the workspace compare reads through the git reader; `test_antigravity_containment.py` pins that only `antigravity_executor.py` and `optin.py` reach the class.
- This visit (review findings and the owner's decision of 2026-12-30 on issue #88), files no row names changed:
  - EAG-B15: the `model_unlisted` (and every model refusal) detail now begins `alias <name>: ` (`antigravity_admission.py`), so a binding of `large` to an unlisted slug names `large`. Test: `test_antigravity_admission.py::test_an_unlisted_slug_is_refused_naming_the_alias_EAG_AC10` (each of `small`, `medium`, `large`).
  - Default size bindings: `small` is `gemini-helium-low`, `medium` `gemini-4-neon-medium`, `large` `gemini-4-carbon-high` (`antigravity_models.py`), stated in EAM-B1, its scenario and EAM-AC1 of `executor-antigravity-models.spec.md` (the spec changed where the default is stated; no id added or removed). The recorded listing `tests/fixtures/agy/listing/models.txt` is the list of `agy models` on agy 1.6.4 (Gemini and Claude names, no Flash); `test_antigravity_models.py` pins the three defaults, that each is listed and begins with `gemini-`, and that a listed `claude-` name and an unlisted-vendor name are refused as `model_family`. The tests that named `gemini-4-flash-*` or `claude-sonnet-<effort>` names now use listed names (`test_antigravity_admission.py`, `test_antigravity_executor.py`, `test_antigravity_detail.py`, `test_antigravity_models.py`).
  - `test_antigravity_executor.py`: the test `test_a_session_that_changes_no_file_is_no_workspace_change` repeated the entry, input and assertions of the clean-step test and is dropped; the clean-step test now carries EAD-AC10 (class word `success`, no workspace change).
  - `python -m pytest -n 0` on `test_antigravity_models.py`, `_admission.py`, `_executor.py`, `_detail.py`, `_optin.py`, `_run.py`, `_gate.py` and `_containment.py` passed; `ruff check` and `mypy` clean.
- Phase 7 (final visit): row 7.1 names two checks that only read text, and an earlier visit had dropped them as text searches; the plan is the authority, so they are back in `test_antigravity_optin.py`: the guide holds a `##` section on antigravity (AC 8) and each of 24 criterion ids of the change appears in a test file (AC 9). The final visit built no other row; every row was already marked.
- Last visit (review finding 1, blocking; finding 2): `git.fingerprint` is `HEAD` plus the sorted status lines, so a session that edited a file already modified or untracked left the compare equal and was accepted as a success (AC 4, EAD-B14). `antigravity_executor.py` gains `_workspace`, which takes that fingerprint with launcher-owned paths left out and adds a content digest (`store.manifest.file_hash`) of each file `git ls-files --modified --others --exclude-standard` lists (outside git the manifest already holds size and time). `git.py` and the guard's fingerprint are unchanged. Tests: `test_antigravity_executor.py::test_a_session_that_edits_a_file_already_changed_before_it_is_a_workspace_change` (modified tracked file and untracked file, written first to fail: both came back `ok`), carrying AC 4 and EAD-AC10; `test_antigravity_run.py::test_a_changed_file_fails_the_session_and_the_retry_budget_reruns_it` now has the stand-in append instead of rewrite with the same text, so each attempt changes the file again and no attempt is accepted (the run ends not finished). A session that rewrites a file with the content it already held is not a change by this compare. Not changed, with the reason: findings 3 to 6 are marked not blocking and each asks for a file or a behaviour no row names.
- No spec was found false by these changes; the specs read beyond the plan's front matter are none beyond those it lists.
