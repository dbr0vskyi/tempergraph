# Review: n6c

## Findings

1. `plugins/temperspec-tgraph/tests/test_repository_own_declaration.py:326` not blocking: criterion 1 also asks that a base run of an added test that imports a module the change adds still counts as proof (PTB-B4). No test in the change shows this against the repository's own file. The tests only check the declared lists and the one-file commands.
2. `plugins/tempergraph/engine/tests/test_commands_declaration_covers_test_folders.py:222` not blocking: the guard test copies the whole `commands` and `long_commands` lists. It fails on any later legitimate edit of those lists, though it only needs to show they did not change in this task.
3. `tempergraph.commands.json:14` not blocking: `plugins/tempergraph/engine/pyproject.toml` holds the engine's pytest settings (`testpaths`) and is not listed under `test_helpers`. Criterion 1 names only `conftest.py` and each package's `pytest.ini`, so this is a possible gap and not a miss.
