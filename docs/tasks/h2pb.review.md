# Review: h2pb

## Findings

1. `plugins/temperspec-tgraph/workflow/temperspec/continued.py:143` not blocking: the note the early steps get is built in `prepare`, before any triage note exists, so it passes no known criterion numbers. A label such as `c4` on a task of three criteria is then shown as `criterion 4`, although CTD-B1 says a number the note does not hold names no criterion. The hand-off, the pull request text and the judges' evidence do check the note's numbers, so the steps and those documents can disagree about the same label.

## Earlier review

1. `plugins/temperspec-tgraph/tests/test_continued_thread.py:366` blocking: criterion 4 is neither met nor proven. It asks that a reader's `cannot be met` finding reach the pause `cannot_be_met` when the review judge grades MET and states nothing. The change adds no code for this. `review_check` (`workflow/temperspec/checks.py:3843`) only puts the statement into the evidence, and the engine pauses only on a `cannot_be_met` the judge's own row carries (`tempergraph/run/judging.py:413-431`). The new test uses the stand-in review judge of `test_independent_review.py:832-834`, which copies the reader's fact into its own row, so the judge does repeat the statement. No scripted judge grades MET with no statement, and the test would pass on the base. The criterion says to stop and name what the engine would need if the package cannot do this. Nothing in the change does that. Visit: built
