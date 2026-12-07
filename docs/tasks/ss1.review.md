# Review: ss1

## Findings

1. `plugins/tempergraph/docs/specs/overview.spec.md:129` not blocking: the change rewrites the one-line descriptions of six unrelated specs (review-repeats, loop-filing-state, cause-prebinding, loop-issue-cap, artifact-lens, artifact-review-view) in the same hunk that adds the two new rows. No behaviour of those specs changes, so under the spec rule these are collateral edits and the change does not report them.
2. `site/tools/run_stats.py:464` not blocking: a run's cost falls back from estimated to reported for the whole run, and only when no segment gives a null estimate. A run whose first segment has only an estimated cost and whose second has only a reported cost is counted as unmeasured, although each of its rows gives a cost. The counting-rules document at `site/tools/run-stats-counting-rules.md:46` says "null in some row for both", which can be read either way, and no test pins the mixed case.
3. `site/tools/run_stats.py:140` not blocking: `schema_version` 1.0 passes the check because `1.0 == 1` in the tuple test. Only a bool is excluded. PRR-B6 says the version must be 1.
4. `plugins/tempergraph/docs/adr/a-run-is-a-thread-counted-under-the-versions-of-its-first-segment.adr.md:76` not blocking: the `Revisit when` line ("More than a quarter of the threads...") is not one of the forms the audit can watch, so `tempergraph audit decisions` lists it as not machine-readable. The decision record rule allows this, but assumption A2 and this line are then checked by nothing.
