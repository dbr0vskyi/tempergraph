# Review: n3d

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py:782` not blocking: `_leftover_evals` names every `improve--*.evals` copy in the shared worktrees folder, not only copies left by sessions for the workflow being proposed. The marker it writes holds `package`, but nothing reads it to filter. Criterion 3 says "found at the next `improve propose` for that workflow". Copies of other workflows in the same repository are named too. Over-naming is harmless, since nothing is touched, but the spec and the code do not state this either way.
