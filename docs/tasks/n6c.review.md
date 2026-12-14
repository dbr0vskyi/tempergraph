# Review: n6c

## Findings

1. `plugins/temperspec-tgraph/tests/test_repository_own_declaration.py:98` not blocking: criterion 1 ends with "a base run of an added test that imports a module the change adds still counts as proof (PTB-B4, as on trunk)". No test in the change shows that against this repository's own declaration. The declared exit codes `[1]` agree with RCM-B15 and PTB-AC4, because an import error exits 2 and so is not read as a failed test. The change's tests only check that exit code 1 is listed.
2. `plugins/tempergraph/engine/tests/test_commands_declaration_covers_test_folders.py:216` not blocking: the guard test copies the whole `commands` and `long_commands` lists, so any later legitimate edit to them fails it. A comparison with the base's lists, or a check that the keys are present, would not break on such an edit.
3. `plugins/tempergraph/engine/tests/test_commands_declaration_covers_test_folders.py:21` not blocking: the `EXEMPT` entry for the monitor is never checked against the tree, so a stale exemption stays silent after the monitor's `tests` folder goes. The must-fail checks cover only declared commands, helpers and source folders.
4. `tempergraph.commands.json:17` not blocking: the `site` tests import `build` and `statspage` from `site/` (found through `site/tests/conftest.py`), and `site` is not in `python_path`. Nothing in the change says why that folder is not listed, and the file cannot hold a reason. Criterion 1 asks for the listing or the reason.
