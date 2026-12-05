# Review: TASK-66

## Findings

1. `src/tweakdraft/suggest.py:21` not blocking: `save_suggestion` stores the proposal in state `draft` ahead of the reviewer's run. If creating the new folder then fails with a file-system error, the proposal remains a `draft` without review and without any trace of the failure. Read literally, criterion 2 holds (the state equals the one after drafting), but a listing later presents a draft that appears ready for review. Storing after the verdict, or noting the failure, would be cleaner.
2. `docs/specs/overview.spec.md:10` not blocking: two overview entries unrelated to the reviewer's folder were shortened along the way: this one and the entry about reading change requests. Both edits should be undone or reported.
