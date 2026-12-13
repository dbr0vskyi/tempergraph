# Review: n3b

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/cli/improve.py:180` not blocking: the line `tr =isub.add_parser("trial",` lost the space before `=` (the base had `tr = isub...`), and the continuation line below it no longer lines up with the opening bracket. The change needs no edit to this line, so this is a collateral edit that the `E` rules of ruff could flag.
2. `plugins/tempergraph/engine/tests/test_cause_analysis.py:370` not blocking: the existing assertion `req.workdir == pkg` of `test_session_is_read_only_can_ac3` was rewritten. Criterion 3 allows a changed existing test only when it drives `improve analyse` with a session that reads `evals/`. This test does not read `evals/`, so the report must list it with its reason, and a reader could count it as a change to another assertion.
