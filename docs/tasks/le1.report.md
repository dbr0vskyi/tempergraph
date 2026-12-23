# Code report: le1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_defect_records_write.py::test_ppd_ac1_one_call_stores_one_record_and_starts_no_session` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_defect_records_write.py::test_ppd_ac2_the_writer_is_person_only_for_a_person_and_no_option_sets_it` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_defect_records_note.py::test_ppd_ac4_a_canary_in_a_note_is_in_the_local_listing_and_nowhere_else` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_defect_records_write.py::test_ppd_ac5_a_bad_line_refuses_the_whole_file_naming_its_number` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_defect_records_finding.py::test_ppd_ac8_a_record_gives_its_thread_one_finding_that_a_withdrawal_removes` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_defect_records_loop.py::test_ppd_ac11_an_agents_record_files_only_when_the_parameter_is_one` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_defect_records_read.py::test_ppd_ac7_the_per_run_figure_counts_records_of_runs_inside_the_window` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_defect_records_finding.py::test_ppd_ac10_the_fix_verb_follows_the_finding_and_filed_counts_since` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_shell_skills.py::test_operator_records_a_defect_found_after_a_pass` |

## Verification

The phases built the rows in five visits; this visit was the join. All 36 rows of the plan carry their marks and the plan's status is `completed`.

- `cd plugins/tempergraph/engine && python -m pytest`: not run by hand; run once through the preview (`tempergraph self-check`), see the gate's result. Phase runs: phase 1 `test_defect_records_write.py` (15 passed); phase 2 `test_defect_records_finding.py` and `test_defect_records_write.py` passed; phase 3 `test_defect_records_note.py` and `test_defect_records_loop.py` (7 passed); phase 4 `test_defect_records_read.py`, `test_autonomy.py` and `test_defect_records_write.py` (45 passed); phase 5 `test_shell_skills.py` passed (re-run in this visit, 40 tests, `-n 0`).
- `cd plugins/tempergraph/engine && ruff check src tests`: clean at the end of phases 3 and 4.
- `cd plugins/tempergraph/engine && mypy`: the first preview of this visit failed with 2 errors in `improve/defect_figures.py` (phase 4's `table` sorted rows typed `dict[str, object]`); fixed by typing `rows` as `list[dict[str, Any]]`; mypy then showed no issues in 272 source files, and `tests/test_defect_records_read.py` passed (6 tests, `-n 0`).
- `cd plugins/temperspec-tgraph && python -m pytest`, `cd plugins/doc-refresh-tgraph && python -m pytest`, `cd plugins/release-notes-tgraph && python -m pytest`: not run by hand; run through the preview or left to the gate.

## Deviations

- Phase 2, row 2.2: the `improve analyse` check runs as its own test on a fixture package, because the `demo` fixture has no package folder.
- Phase 2, row 2.3: the test moves the first record's finding and the fix back in time so that only the second thread's record counts as a sighting since the fix.
- Phase 2, row 2.6: the finding's `workflow_version` is `None`, because the record holds no version.
- Phase 2: the order of test then source was shown for SRC-B6 by removing the source changes of rows 2.4, 2.5 and 2.7 and seeing `test_ppd_ac8` fail, then restoring them. The search of other specs (procedure step 7) was made in the join visit; see below.
- Phase 3, row 3.2: the listing clause (canary in the text and `--json` listing of a thread's records; a record given no note lists none) moved to phase 4 and is built with row 4.5 and its test; the listing test was removed from `test_defect_records_note.py`.
- Phase 3, row 3.7: `hand_to_loop` takes one thread, and an import can span several, so `cmd_defect` calls it once per thread (inline, one drain per thread).
- Phase 4: `cmd_defects` refuses a selector whose `run.jsonl` is absent with exit 2 naming the thread, because `_one` accepts a nonexistent workflow/task. In the not-enough-runs case the figure holds `runs` 0 (not null) with `value` null and `not_derived` `not enough runs`. The no-host test patches `child.GhCodeHost` to raise, since the reading verb and the report have no host injection point.
- Phase 5: the skill's step 4 adds a pointer to `improve defect --help` for the closed words; the changelog entry `E0.13.0-4` uses the surface `cli` (the first attempt wrote `verb`, which the change-note schema refuses; `test_the_running_engine_versions_change_note_exists_and_its_rise_is_right` failed at the gate on it and passes now).
- Specs read for step 7 (join visit, by search of `plugins/tempergraph/docs/specs/` for the lens words, `report --loop`, `lens`/`lenses`/`watch_only`, `pattern_not_met`/`agent_record`, `outcome_escape`, the parameter registry (IMD-B23) and the friction judge's input), beyond the five specs the plan names. None is made false:
  - `improvement-data.spec.md` IMD-B22, IMD-B27, IMD-B29, IMD-B30 and IMD-B23: the new `defect_records` member and parameter `defects.agent_may_file` are added beside the listed members and parameters; the member gives `value` null with `not_derived` `not enough runs` and never zero; it prints ids, numbers and names only and calls no host.
  - `self-improvement.spec.md` SIL-B1 and SIL-B10: both describe what a final exit does; the defect pass writes a ticket whose summary holds no `lenses`, so it is no final exit and no lens of SIL-B10 runs on it.
  - `artifact-lens.spec.md` ALN-B24: `hand_off(..., defect=True)` is not a final exit, so it leaves no `artifact_review_skipped` record and starts no reviewer session.
  - `loop-held-findings.spec.md` HLF-B1 to HLF-B3, HLF-B7, HLF-B11: a `defect` finding is a fault of side `workflow`, so it is held `one_run` on its first sighting and counted by thread as any fault finding is; the new decision reason `agent_record` is a reason of `record`, not a hold reason.
  - `loop-issues.spec.md` ISS-B1 and ISS-B7 (labels, body, cause line): a defect finding has a side, a cause code and a unit like any other and carries no note text.
  - `friction-filing-decisions.spec.md`, `friction-causes.spec.md` and `runs-without-a-final-exit.spec.md` (what the friction judge's prompt lists): a `defect` finding is left out of the judge's list, as an outcome or review finding is, so no behaviour of those specs about listed findings changes.
  - `cause-rates-by-version.spec.md` CRV-B11 to CRV-B17 and `proposal-case-isolation.spec.md` PCI-B17 (other members of `report --loop` and `improve backlog`): unchanged members.
  - `decision-reasons.spec.md`, `loop-report-fields.spec.md`, `run-events.spec.md`: name no lens list or reason list that the change touches.
- Join visit: `tests/test_defect_records_loop.py` (PPD-AC11): the closing assertion of the person's-record case was `>=`; it now asserts that the new loop results of that thread hold no `agent_record` reason and that the issue count is unchanged (the cause has an open issue). The test file passes (`-n 0`, 4 tests).
- The finding of a record has `workflow_version` None because the record holds no version (see row 2.6 above).
- Join visit: one annotation in `improve/defect_figures.py` (row 4.3's file) to make mypy pass; no other file changed beside the plan's status and this report.
- Gate fix (`test_every_built_option_is_documented`, CLI-AC7): `--severity`, `--decidable`, `--fix-commit` and `--note` of `improve defect` appeared in no spec. The plan named no row for it, so I added one scenario to PPD-B1 in `plugins/tempergraph/docs/specs/post-pass-defect-records.spec.md` that gives the call with those options. No behaviour or criterion id was added or changed. `tests/test_contract_tables.py` and `tests/test_spec_form.py` pass (`-n 0`).
- Review fix (finding 1 of `le1.review.md`, blocking): `validate` in `improve/defects.py` read the unit and criterion ids from the registered catalog spec, not from the version the thread ran on. `_Names.of` now reads the package content the thread holds (`held.load_held` of the thread's run folder) and falls back to the registered workflow only for a thread that holds none; a held copy that cannot be loaded refuses with exit 2 naming `--thread`. The test `test_ppd_ac1_the_names_are_those_of_the_version_the_thread_holds` (`test_defect_records_write.py`, PPD-AC1, AC 1) holds a package copy under `demo/T-1` that declares other names than the registered `demo`: it failed first (the registered unit `draft` was accepted), and now the registered names are refused with exit 2 and the held ones accepted, while `demo/T-2`, which holds no copy, keeps the registered names. `test_defect_records_write.py` (16 tests), the other four `test_defect_records_*.py` files (17 tests), `ruff check src tests` and `mypy` pass. A sub-workflow child's units, which `child.declared_names` reads from the registered child, are not read from a held copy of the child.
- Not addressed in this visit (non-blocking findings 2 to 5 of `le1.review.md`): the finding's `workflow_version` stays `None` (finding 2), `_write` still appends the store, the findings and the notes as separate steps (finding 3), `_drop_finding` still rewrites the findings file under the defects lock only (finding 4), and the thread listing's header still holds only the record count while each row shows its writer (finding 5).
- No row is left unmarked.
