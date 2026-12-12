# Review: r3p

## Findings

1. `plugins/temperspec-tgraph/docs/adr/a-removal-runs-after-the-session-and-before-its-gate.adr.md:17` not blocking: the decision record still says the regeneration unit runs after the code gate and cites RGN-B1, but RGN-B1 now says the regenerations run before the code gate reads the tree (only RGN-B21 puts the unit's judging after the gate), so a document the change makes false was not updated
2. `plugins/temperspec-tgraph/workflow/temperspec/verification.py:85` not blocking: for a code-gate list of more than 19 commands only 19 rows are kept, so `complete` is false and no command is reported as `added`; VCG-B4 says each command in one list and not the other is named, and only the generic "beyond the 19 recorded" removal line is given
3. `plugins/temperspec-tgraph/tests/conftest.py:394` not blocking: the conftest now sets `PYTHONPATH` for the whole test process at import time, so every subprocess of every package test inherits the engine source path, not only the check worker the comment names
