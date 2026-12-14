# Review: h2e

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py:94` not blocking: when the stop document falls back to the last `pause` record (no pending payload and no checkpoint entry), the record's keys copied here include `block_repeat` and `cannot_be_met` but not `question`, so a `cannot_be_met` pause in that path gives the question as not recorded in the stop document. `detail.py` adds `question` for the same fallback path, so the two documents differ there.
2. `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py:130` not blocking: the entry's `cost` is the sum of the known visit figures, whatever the entry's `completeness`. When a visit has no cost figure, the stop document shows an understated partial total with no sign that it is incomplete. `detail.py` prints "cost unknown" in the same case.
3. `plugins/tempergraph/engine/src/tempergraph/run/gate.py:33` not blocking: `UNREAD_PLACE_QUESTION =` lost the space before the string literal. The edit was not needed for this change and is a style slip.
