# Review: TASK-47

## Findings

1. `src/briefcut/storage.py:16` not blocking: stored step prompts are still cut to `STORE_LIMIT` (24,000) by `store_prompt`, which keeps a longer step prompt from ever appearing whole in the view, new cap or not; the tests create prompts via a different helper and never reach this cut
2. `docs/research/how-sessions-get-their-material.md:18` not blocking: according to the note the request is shortened to 9,000 characters, and some lines later each turn to a fixed length; the change removed both constants, which makes the note untrue
3. `docs/specs/session-view.spec.md:10` not blocking: the label of the link went from the record's name to plain "decision record" in the same edit, and the changed behaviour has no need of that

## Earlier review

1. `src/briefcut/view.py:11` blocking: `fit_under_cap` decides how many turns to drop from an estimate, not from the finished text: fixed overhead is taken to be 3,000 characters plus the request, and the request is shortened only after the last turn is gone. Missing from that estimate are the marker prefixed to each line, the fences, the header, the digest and the retry context. For a conversation slightly below the cap (175,000 out of 180,000 characters, say) the estimate keeps every turn, the finished view comes out longer than the cap, and the session is refused, which is the original complaint. Criterion 1 speaks of the assembled view, and that is what must be measured. Visit: built
2. `tests/test_view_cap.py:6` not blocking: `test_a_long_conversation_fits` and its siblings feed 2,500 lines, well over 200,000 characters and nowhere near the cap from below. The situation of finding 1, turns present and size just short of the cap, has no test.
3. `docs/specs/session-view.spec.md:10` not blocking: besides the behaviour itself, the link label changed: the record's name was replaced by the words "decision record". No behaviour depends on the label, the spec rule treats such an edit as beside the task, and the task did not ask for it.
4. `src/briefcut/viewparts.py:11` not blocking: `build_view` leaves the `[trimmed]` marker inside the shortened request. The request field of the view thus has a line the real request never had, visible to every check that reads the field; the true amount cut is available from the kept and total counts only.
