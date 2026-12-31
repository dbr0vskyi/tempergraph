# Code report: ur1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_thread_package_content.py::test_a_move_reads_the_rules_file_from_the_registered_folder` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_thread_package_content.py::test_a_started_and_a_moved_thread_read_a_checks_fixtures_from_the_registered_folder` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_thread_package_content.py::test_a_move_refused_for_a_missing_rules_file_names_it_in_the_registered_folder` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_thread_package_content.py::test_a_thread_that_is_not_moved_keeps_its_content_and_reads_the_registered_rules_file` |
| AC 5 | done | No test enters here: the criterion is about the spec's form and the changelog, which `tests/test_spec_form.py`, `tests/test_spec_budget.py` and `tests/test_release_content.py` check as they stand. |

## Verification

- Phase 1 and 2 runs: `tests/test_thread_package_content.py` and `tests/test_complexity.py` passed together. The new tests failed first, with `rules file: the rules file is missing` for the reproduction.
- Phase 3 run: `tests/test_release_content.py` and `tests/test_version_places.py` passed.
- The plan's verification commands (the two `pytest` lists, `ruff check src tests`, `mypy`) were run once through `tempergraph self-check`; the result is in the gate's evidence.

## Deviations

- The fixture's `deep` arm runs the `deep` unit and then falls through to the `quick` unit, because the public api has no FlowSpec to end the arm. `via_cli` gained a `name` keyword.
- Row 2.3 names the findings `text-ref` and `skill-not-installed`. A deleted prompt file refuses as `template-unreadable` (`deep: prompts/deep.md: FileNotFoundError`), so `run/runner.py` also prefixes the registered folder for `template-unreadable`.
- Spec search (step 7): searched `plugins/` for the staged copy, the scratch folder name and the missing-rules-file message. No spec outside the plan's front matter states them, so no behaviour is made false. Specs read: the matches in `lifecycle-and-evals.spec.md` and `engine-update.spec.md` are about the engine update's staged copy, which is unrelated.
- The first preview failed `mypy` at `run/runner.py:1309`: the name `at` was already typed `dict[str, Any] | None` in `resume`. The variable is now `registered_at`; `mypy`, `ruff check src tests` and `tests/test_thread_package_content.py` (41 tests) pass.
- Candidate issue for the owner, not built (named in the plan): for a `stable` workflow, `docs_check` and `check_cases` read `docs/` and `evals/` of the staged folder, which holds neither. The reproduction did not show a second refusal, so this is unconfirmed.
