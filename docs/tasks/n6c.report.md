# Code report: n6c

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | No test starts at the package's readers (`traceability.py`), because the engine's tests may not import a workflow package (EWB-B2); the engine test of the same file reads the real declaration and `git ls-files` and checks the rule those readers apply (RCM-B12 to RCM-B15), and the package's own `test_repository_commands.py` proves the readers on scratch repositories. |
| AC 2 | done | The criterion is about a repository test, so its only entry point is that test's own check of the tree, `declaration_problems` in `plugins/tempergraph/engine/tests/test_commands_declaration_covers_test_folders.py`, which no command or caller of the system runs. |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_commands_declaration_covers_test_folders.py::test_ac3_the_command_lists_stay_as_they_were` |

## Verification

- Phase 1 run (plain): `cd plugins/tempergraph/engine && python -m pytest tests/test_commands_declaration_covers_test_folders.py -n 0 -q`: before the declaration, 5 of the 10 tests failed (the repository's own declaration had five uncovered test folders, and the `python_path`, `test_helpers` and `test_file_failures` keys were missing). After row 1.4, 10 passed.
- The plan's three verification commands are run through the preview (`tempergraph self-check`), once, after this report; the result is the gate's evidence.

Per test folder, the declared command and how the run checked it. The real-file test resolves a command for every tracked `test_*.py` of each folder, checks that its last word is the file's path from the `cd` folder and that the file exists there:

| Test folder | Declared command | `test_helpers` | Failure exit codes |
|---|---|---|---|
| `plugins/tempergraph/engine/tests` | `cd plugins/tempergraph/engine && python -m pytest` | `plugins/tempergraph/engine/conftest.py` | `[1]` |
| `plugins/temperspec-tgraph/tests` | `cd plugins/temperspec-tgraph && python -m pytest` | `plugins/temperspec-tgraph/pytest.ini` | `[1]` |
| `plugins/doc-refresh-tgraph/tests` | `cd plugins/doc-refresh-tgraph && python -m pytest` | none | `[1]` |
| `plugins/release-notes-tgraph/tests` | `cd plugins/release-notes-tgraph && python -m pytest` | none | `[1]` |
| `site/tests` | `cd site && python -m pytest` | none (its `conftest.py` puts `site/` on the path from the test's own location) | `[1]` |
| `plugins/tempergraph-monitor/tests` | none: TypeScript tests, no runner tracked; it is the one entry of `EXEMPT` in the new test | none | none |

`python_path`: the engine's `src` and the `workflow` folder of each of the three packages.

Why each new test fails at the base: the base `tempergraph.commands.json` holds none of the four keys, so the AC 1 tests fail on the missing keys and the AC 2 test of the repository's own file reports five uncovered test folders. The AC 3 test is a guard (the base holds the same lists) and the file fails at the base through the others.

Existing tests changed: none. The one reader of the repository's own file, `test_long_commands_declaration.py::test_trn_ac14_the_repositorys_own_file_marks_its_test_suites`, pins `long_commands`, which is unchanged.

Specs read for the check of step 7 (the plan's three are not repeated): `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`, `command-run-overlay.spec.md`, `command-run-reuse.spec.md` and `engine-identity.spec.md` (engine), and `plugins/temperspec-tgraph/docs/specs/regeneration.spec.md` and `regeneration-failures.spec.md`. Their tests read `tempergraph.commands.json` or name `python_path`, so I read each behaviour that names `python_path`, the key of a command run and of an entry of `tempergraph.regenerations.json`. None reads the keys this change adds to the commands file, and no source file changed, so none is made false.

The test of AC 1 builds the command text it compares with from the declaration, so it holds the declaration to the rule of RCM-B12 and does not run the package's reader; that is the limit named in the AC 1 row.

## Deviations

- None. A change note is not written (no file of a package changed, A3).
