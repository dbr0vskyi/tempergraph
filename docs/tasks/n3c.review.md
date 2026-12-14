# Review: n3c

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/improve/trials.py:441` not blocking: a case with several labels, of which the patch makes only some stale, is not listed and stays in a pair, but arm A is graded on all its labels and arm B on the remaining ones (`labels` is read per arm), so the two arms' agreement shares for that case rest on different label sets. Neither the spec (PCI-B9) nor the tests (`test_grader_trial_case_set.py` uses one label per case) say what happens to such a case.
