# Review: flens

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/improve/artifact.py:322` not blocking: when both commits are readable but the diff read still fails, the `no_commit` record says `unknown` is `["base", "end"]`. Neither commit is unknown by ALN-B31, so ALN-B32 ("the commits that are unknown") does not describe this record, and no spec line covers this path. Only a test pins it.
2. `plugins/tempergraph/engine/src/tempergraph/cli/improve_review.py:56` not blocking: if a hand-edited or damaged record holds `unknown` as a string, the comprehension splits it into single characters, so `show` prints `(unknown: b, a, s, e)`. A list check would avoid this.
3. `plugins/tempergraph/engine/src/tempergraph/improve/pr_later.py:118` not blocking: with no recorded end commit, the end is the branch head as it is when the review runs. Commits added to the branch after the run (a person's follow-ups on a pushed branch) enter the reviewed diff. The spec states this ("when the review starts"), but the evidence file records only the commit and not that the end was taken from the branch.
