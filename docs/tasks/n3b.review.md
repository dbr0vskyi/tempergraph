# Review: n3b

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/improve/analysis.py:407` not blocking: `src.resolve(strict=True)` on a symlink loop raises `RuntimeError` on Python 3.11 and 3.12 (an `OSError` only from 3.13), and only `OSError` and `ValueError` are caught. A package that holds such a link would end `improve analyse` with an uncaught error and not with a `session_failed` record. The copy test covers a link to a case and one to outside the package, not a loop.
2. `plugins/tempergraph/engine/tests/test_cause_analysis.py:370` not blocking: the existing assertion `req.workdir == pkg` is replaced. Criterion 3 allows a changed existing test only when it drives `improve analyse` with a session that reads `evals/`, and this test does not read `evals/`. The change follows from the new working folder, but the report has to list it with that reason, and it also adds a `# AC 3` comment to the test's `def` line.
3. `plugins/tempergraph/engine/tests/test_propose_caller_kind.py:734` not blocking: PCI-AC7 (spec line 228) names "a CI job with no terminal", but the parametrised cases are only a host marker, `--as-agent`, no terminal with no marker, and `--relayed` with and without a marker. No case sets a CI marker, so the `pipeline` kind of criterion 2 is not driven through the real command.
4. `plugins/tempergraph/engine/src/tempergraph/cli/improve.py:724` not blocking: `--rule` is checked before the caller is read. A call with `--patch` and no `--rule` that also has a conflicting declaration (`--caller person` with a host marker) exits 2 with the usage error about `--rule` and not with `caller_conflict`. PCI-B8 says the caller is read before anything is written, so nothing is written either way, but the refusal code depends on the order.

## Earlier review

1. `plugins/tempergraph/engine/src/tempergraph/cli/improve.py:180` not blocking: the line `tr =isub.add_parser("trial",` lost the space before `=` (the base had `tr = isub...`), and the continuation line below it no longer lines up with the opening bracket. The change needs no edit to this line, so this is a collateral edit that the `E` rules of ruff could flag.
2. `plugins/tempergraph/engine/tests/test_cause_analysis.py:370` not blocking: the existing assertion `req.workdir == pkg` of `test_session_is_read_only_can_ac3` was rewritten. Criterion 3 allows a changed existing test only when it drives `improve analyse` with a session that reads `evals/`. This test does not read `evals/`, so the report must list it with its reason, and a reader could count it as a change to another assertion.
