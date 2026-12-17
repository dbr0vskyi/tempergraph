# Review: TASK-18

## Findings

1. `src/alertdigest/excerpt.py:16` blocking: `source_records` puts the deriving records first for four kinds of alert, plus any kind that carries sessions. All remaining kinds get the plain rule "newest 30 records": the further kinds this very change marks as broken, and those for a reading sent back, a used-up budget or an approval. If 31 or more records follow the failing one, it drops out of the excerpt for such a kind. Criterion 3 demands the deriving records in the excerpt, and the spec demands them first, per kind. Not one of the affected kinds appears in a test.
2. `src/alertdigest/excerpt.py:21` not blocking: entries whose id or status is not on the allow-list disappear silently in `reading_states`, and the omitted-count is computed from the survivors alone. Twenty readings, four of them unreadable: the body admits to fewer omissions than happened. With nothing but unreadable entries it prints `unknown`, as if no statuses had existed.
3. `src/alertdigest/tickets.py:10` not blocking: `FACT_ID` is the third copy of one id pattern; two sibling modules have their own. Copies drift. A shared definition, imported by both callers, would do.
4. `docs/specs/overview.spec.md:12` not blocking: this description of the alert-kinds spec got shorter while the spec's behaviour stayed put. Under the writing rule that is an edit beside the task, and the change should have reported it.
