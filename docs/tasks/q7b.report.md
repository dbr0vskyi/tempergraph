# Code report: q7b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_parallel_reading.py::test_retry_runs_the_spent_component_session_alone_with_a_fresh_budget` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_parallel_reading.py::test_a_finished_run_names_its_unread_subject_in_the_hand_off_and_the_description` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_unread_subjects.py::test_a_hand_off_with_no_section_fails_the_unread_gap` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_parallel_reading.py::test_a_second_attempt_the_gate_accepts_gives_no_unread_line` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_unread_subjects.py::test_the_readme_names_the_reading_pause_the_answers_and_the_cost_of_proceed` |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest tests`: the phases ran only the test files their rows name. Phase 1: `tests/test_parallel_reading.py` ran in full, exit 0. Phase 2: `tests/test_unread_subjects.py` passed (22 tests); `tests/test_parallel_reading.py` had 4 failures on its first full run, all fixed, and the unread-related tests passed on the re-run. Phase 3: each new test passed alone. Phase 4: `tests/test_unread_subjects.py` and `tests/test_conversation.py` gave 113 passed and 1 failed (the stale fixture directory). The gate's first run of the whole command gave 3 failed, 1407 passed. In this retry visit I ran `tests/test_unread_subjects.py` (25 passed and the stale-fixture test failing before the fix), then `tests/test_temperspec.py`, `tests/test_outcome_gate.py`, `tests/test_regeneration*.py`, `tests/test_commands_file.py` and `tests/test_spec_budget_and_moved_ids.py` together: 274 passed, 1 failed (`test_the_copy_of_the_rules_installed_beside_the_package_is_the_same`, see Deviations). The one run of the whole command is the gate's, through the check preview.
- `cd plugins/tempergraph/engine && python -m pytest tests/test_workflow_packages.py`: runs the package's own tests, so it fails with the package's failures (the first gate run showed the failures of `test_unread_subjects.py`). Not run by a phase.
- `ruff check plugins/temperspec-tgraph/workflow plugins/temperspec-tgraph/tests`: ruff was clean in phase 2; not run again.

## Deviations

- Q1 (open question of the hand-off, planned under its default a): the engine gives no unit the verdict of a map item (research note `how-a-later-unit-reads-how-a-map-item-ended.rsrch.md`), so the package cannot tell a findings line the judge rejected from an accepted one. The clause of PRL-B19 and PRL-AC21 for a subject let through while its session left a findings line is built by no row. It is a stated need for the owner: the engine would have to give a unit which items of a map were let through. The test of row 1.3 proves the clauses a package can drive and says in its comment which clause waits.
- AC 4 is met for the part a package can drive (a subject whose session left no finding is withheld and named unread, and a second attempt the gate accepts gives no unread line); the clause for a rejected findings line waits for Q1 above.
- Row 2.1 (phase 2): the plan says a brief with no unread subject holds no `unread subjects` text. The criteria injected into the brief name `Unread subjects`, so the tests look for the instruction line (`under unread subjects of`) and not for the whole prompt.
- Row 2.6 (phase 2): the unread line says "led by that id", not "led by G2", because the existing test `second.count("src") == 1` forbids a second mention of the id.
- **The installed copy of the rules is not updated (needs a person or the regeneration).** Row 2.11 edited `plugins/temperspec-tgraph/rules/task-notes.rule.md`. `.claude/rules/temperspec/task-notes.rule.md` must get the same two added lines (the `Unread subjects` bullet after `Open questions` and the one after `Anomalies`; `docs/templates/` is unchanged because only bullets changed). The regeneration `temperspec-rules-copy` (`python plugins/temperspec-tgraph/skills/setup/install_rules.py --update`) does this, but the session may not run it, and the edit of a file under `.claude/` was denied as a sensitive file. Until it runs, `test_the_copy_of_the_rules_installed_beside_the_package_is_the_same` in `tests/test_temperspec.py` fails, and so does the package's run under `tests/test_workflow_packages.py` that includes it. This is the one failure of the gate's two commands that this visit could not remove.
- Row 4.1 (test file `tests/test_unread_subjects.py`): the test `test_the_stale_fixture_and_the_removed_unit_are_gone` asserted that the directory `evals/checks/list_components` does not exist. The workflow's removal of row 4.5 deletes the fixture file and leaves the empty directory, which git does not hold, so the assertion failed at the gate. It now asserts that the directory holds no file (still no `list_components` in `outcome.json`). The criterion, that the stale fixture is gone, is unchanged.
- Phase 2, step 7: the phase did not search the other specs for behaviours made false. Phase 3 found none false among the specs it touched; phase 4 changed no spec and found none false.
- Phase 3: the tests of row 3.1 and 3.2 were written before `summary.py`, but the new tests were not run to watch them fail first. A `handoff` option was added to the `Stand` harness and a `_committed` helper (`git show` of the run's branch) in `tests/test_parallel_reading.py`, because the run writes the hand-off on its own branch.
- Row 4.5 (removal): marked; the workflow removed the file. No file of `evals/checks/list_components` remains in the repository.
- Every row of the plan was already marked by the phases; this visit built no row and marked none. The plan's `status` is `completed`.
