# Review: r3p

## Findings

1. `plugins/temperspec-tgraph/docs/adr/a-removal-runs-after-the-session-and-before-its-gate.adr.md:17` not blocking: the line says the regeneration unit runs after the code gate and cites RGN-B1, but RGN-B1 (`regeneration.spec.md:27`) now says the regenerations run before the code gate reads the tree; the pass moved into the code step's `after` script and the unit only judges it (RGN-B21)
2. `plugins/temperspec-tgraph/workflow/temperspec/verification.py:85` not blocking: when the code gate's list held more than 19 commands, `compare` names no added command (`complete` is false) and a changed list ends in the generic `BEYOND` row, so the failure does not name the command as criterion 4 asks; the facts keep 19 rows only
3. `plugins/temperspec-tgraph/tests/conftest.py:19` not blocking: `PYTHONPATH` is set for the whole test process through `os.environ`, so every subprocess a test starts, not only the engine's check worker, imports the repository's engine source first
4. `plugins/temperspec-tgraph/workflow/temperspec/checks.py:2704` not blocking: the list facts are recorded whenever the commands passed, even when the code check fails on another criterion (proof, order, lane), so "the list the code gate last passed" is in fact the list of the last check whose commands passed
