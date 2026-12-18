---
task: lr1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/filed-finding-recurrence.spec.md, plugins/tempergraph/docs/specs/improvement-data.spec.md]
---

# Plan: the engine says per filed finding whether a fix was recorded and whether it was seen again

## 0. Hand-off

- Triage note: `docs/tasks/lr1.triage.md`; hand-off: `docs/tasks/lr1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/filed-finding-recurrence.spec.md` (FFR-B1 to FFR-B15, FFR-AC1 to FFR-AC7), `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B3, IMD-B22, IMD-B23, IMD-B25 to IMD-B30, IMD-AC4, IMD-AC6 to IMD-AC8, the `Depends on` rows and the Purpose). Both are within the spec budget (the new spec is 151 lines; the edited one is about 225 lines).
- Extra files opened beyond the reading list, and why: `plugins/tempergraph/engine/src/tempergraph/durability/lock.py` (the `exclusive` lock the fix write uses), `plugins/tempergraph/engine/tests/conftest.py` and `tests/test_cli.py` (`hash_tree`, `repo`, `cli`), `tempergraph.commands.json` and `tempergraph.regenerations.json` (the allowed commands; the changelog folder is bookkeeping, no regenerated output is a row), and the tests that read an edited file or glob the specs.
- Why this design: the fix store and the per-fingerprint view live in one new module beside `improve/held.py`, which both new verbs and `report --loop` call, so the verb and the report give one figure. The two verbs' parsers and dispatch go in a new `cli/improve_filed.py` (the shape of `cli/improve_review.py`), because `cli/improve.py` is 974 lines. No code host, session or decision record is involved.
- Size fallback of the task (A4): not applied. The work is three phases and about ten rows; precision and the median stay in this change.
- Settled from the hand-off's `Left to the plan`:
  - U7: a fingerprint with an `issue_filed` row and no finding on this machine has `first_seen` null, `sightings` 0 and `threads` 0; an unreadable fix record, loop log, findings file or run log is skipped (as `held.py` and `loop_report.py` do). Covered by R1.
  - The fix records are one append-only file `improve/fixes.jsonl` in the state root (`improve/` is already on `SHARED_STATE_ROOT_FILES`, LOS-B19), one JSON row each with `kind` `fix_recorded`, `schema_version` 1, `workflow`, `fingerprint`, `recorded_at`, `commit` and `version`. `improve fix` validates and looks for the fingerprint before it takes `improve/fixes.lock` (`durability.lock.exclusive`), then reads the file, adds nothing for the same fix and appends one line under that lock, so two calls at once give one record. Covered by R2.
  - The workflow of a fingerprint is the `workflow` member of its findings, else the name of the run folder that holds it; with findings under two workflows the earliest finding (then the workflow name) decides, for `improve fix` and for the listing. Covered by R1 and R2.
  - The issue number (FFR-B8; an `issue_filed` row holds `repo` and `url` and no number) is read from the end of the `url` of the earliest `issue_filed` row (`.../issues/<n>`); `repo` is the row's `repo`, else read from the url; a url with no number gives a null `number`. Covered by R1.
  - A `grouped` `loop_result` and a create redelivered from the outbox write no `issue_filed` row and are not listed (criterion 1 defines the list); no behaviour widens it. Covered by R1.
  - Times are parsed as UTC datetimes and never compared as strings; "after" is strict; of two fix records written in the same second, the one on the later line is the fingerprint's fix. Covered by R3 and R5.
  - A fix recorded before its first filing keeps its state, is out of the median (IMD-B26) and counts in precision. Covered by R5.
  - The real runs of a workflow are read once for all its fingerprints, not once per fingerprint. Covered by R3.
  - `effect.window_runs` (10, `default_no_data`, source IMD-B25) joins `params.PARAMS` and `FIGURE_PARAMS`. Covered by R5.
  - `test_autonomy.py` lines 327 to 349 hold unchanged: precision `value` is None with a truthy `not_derived` (`not enough runs`) when nothing is filed, and `not derived` stays in the text for held after release and estimated saving; the rows list any assertion that must change. Covered by R5.
  - The text lines, the JSON member order and the help lines (which say which verb writes) are the coding session's, within FFR-B2, FFR-B7, FFR-B8 and IMD-B29. The `--commit`, `--version` and `--json` options are named in FFR; the caller options come with FFR-B2's caller block. Covered by R1, R2 and R5.
  - A fix recorded long after its commit counts only the runs after the record; an earlier fix that failed leaves the effect when a later one is recorded (FFR-B6). They need no row.
- The change note is one entry `E0.12.1-15` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`: audience `operator`, kind `behaviour`, group `Improvement loop`, surface `cli`, a `line` of at most 25 words, proof ids from FFR and IMD. No package version changes. It serves R2 and R5.
- Why `complex`: phase 1 is the heavy phase, `Weight: heavy (large-context)`. It needs a large reading set: the new spec, `improve/held.py`, `improve/rates.py`, `improve/record.py`, `improve/promotion.py`, `durability/lock.py`, `cli/improve.py` (974 lines), `cli/main.py` and the fixtures of `tests/conftest.py` and `tests/test_improve_held.py`. The rows are not measured in a `complex` plan; I expect them to name more than 10 files, so the expand step writes them.
- Tests left out of the verification list: none that carries an id of IMD or names an edited file is left out. The suites of the other specs that the task keeps unchanged (ISS, SAC, HLF) are listed to prove FFR-AC7.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | `improve filed [--json]` prints the count of fingerprints with an `issue_filed` row and one record each (workflow, fingerprint, issue, first seen, first filed, sightings, threads, state), newest first filed, with a state of `no_fix_recorded`, `fix_recorded` or `seen_again_after_fix`, `designed` findings uncounted and a rerun a thread of its own, with a code host unreachable | FFR-B7, FFR-B8, FFR-B9, FFR-B10, FFR-AC4 |
| R2 | AC 2 | `improve fix <fingerprint> [--commit] [--version]` appends one record (workflow, fingerprint, time, commit, version, no text), prints it with `added` and the caller block, adds nothing for the same fix, makes the last record the fix, and refuses a missing option, a form that is not a full commit id or a workflow version, and a fingerprint no finding holds, with exit 2, the state root unchanged and no value echoed | FFR-B1, FFR-B2, FFR-B3, FFR-B4, FFR-B5, FFR-B6, FFR-AC1, FFR-AC2, FFR-AC3 |
| R3 | AC 3 | For a fingerprint with a fix, the record gives `fix` and `runs_since` (real runs that finished after `recorded_at`, strictly, by their last `run_exit`; `no run since` in text), and `sightings_since` and `threads_since` from real runs and sightings recorded after the fix | FFR-B11, FFR-B12, FFR-AC5 |
| R4 | AC 4 | A fingerprint seen again after its fix is `seen_again_after_fix` with its sightings after the fix, and the loop files, comments, holds or mutes it as with no fix record, with the same `loop.jsonl` rows | FFR-B10, FFR-B12, FFR-B15, FFR-AC5, FFR-AC7 |
| R5 | AC 5 | `report --loop` replaces the not-derived lines of precision and time to fix with the figures of IMD-B3 and IMD-B26, adds the effect of fixes (IMD-B25) with `effect.window_runs` printed with its provenance, prints `not enough runs` with the counts and no rate where a figure has nothing to state, keeps held after release and estimated saving not derived, and keeps `schema_version` 1 and every existing member | IMD-B3, IMD-B22, IMD-B23, IMD-B25, IMD-B26, IMD-B27, IMD-B28, IMD-B29, IMD-AC4, IMD-AC6, IMD-AC7 |
| R6 | AC 6 | `improve filed` and `report --loop` leave every file of a fixture state root unchanged, build no code host and start no session; only `improve fix` writes | FFR-B14, IMD-B30, FFR-AC6 |
| R7 | AC 7 | The fix record and what both verbs and the report print hold only ids, times, numbers, state words, commit ids, versions, repository names and the caller block: no canary of a run's request, feedback or notes, and no call to a code host that raises on any call | FFR-B13, IMD-B30, FFR-AC6, IMD-AC8 |
| R8 | AC 8 | Every criterion is proven through `improve filed`, `improve fix` and `report --loop` on fixture state roots with the engine's own fixtures, which name no package workflow, unit or criterion | FFR-AC1 to FFR-AC7, IMD-AC6 to IMD-AC8 |

## 2. Phases

### Phase 1: The fix record and the two verbs

Goal: `improve fix` records a fix for a fingerprint a finding holds and `improve filed` lists every filed fingerprint with its issue, sightings, threads, state, runs since and sightings since, reading only the state root; the filing rules decide as before.
Weight: heavy (large-context)

### Phase 2: The loop report's three figures

Goal: `report --loop` prints and gives in JSON issue precision, the effect of fixes and time to fix from the view of phase 1, with `effect.window_runs` and its provenance and the `not enough runs` print, and keeps what it had.
Weight: medium

### Phase 3: Documents and the change note

Goal: the improving-workflows guide and the root README name the two verbs and the three figures, and the change note E0.12.1-15 is in the changelog.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_improve_filed.py tests/test_filed_filing_unchanged.py tests/test_loop_report_fixes.py tests/test_improve_held.py tests/test_loop_report_rates.py tests/test_cause_rates.py tests/test_cause_rates_cli.py tests/test_seen_again_comment.py tests/test_loop_hold.py tests/test_loop_report_types.py tests/test_loop_report_ids.py tests/test_report_withheld.py tests/test_loop_text_matrix.py tests/test_autonomy.py tests/test_filing.py tests/test_identity.py tests/test_improve.py tests/test_loop_cost_rules.py tests/test_loop_issues.py tests/test_pr_state.py tests/test_route_arm_share.py tests/test_supervision_report.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_cause_bindings_documents.py tests/test_check_back_target_documents.py tests/test_shared_files.py tests/test_engine_names_no_workflow_setting.py tests/test_blueprint.py tests/test_answer_docs.py tests/test_hold_filing_guide.py tests/test_improving_guide_reports.py tests/test_loop_issue_cap_guide.py tests/test_pause_findings_at_final_exit.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: it names `improve held` and `report --loop` (lines 140 to 142 and 185) and says nothing of recording a fix, `improve filed`, or the precision, effect and time to fix figures that replace the not-derived lines of the report
- `README.md`: its verb lists (lines 107 and 145) name `improve held` and `report --loop` and lack `improve filed` and `improve fix`
