# Review: TASK-14

## Findings

1. `tests/test_draft_files.py:6` not blocking: `test_a_draft_never_replaces_a_later_file` is meant to show that a file which turns up after the existence check survives. It patches `Path.exists`, though, and `keep_draft` does not use it; the function relies on an exclusive create. Patching the open call or creating the file up front would make the test bite.
2. `src/remindly/sending.py:26` not blocking: `run_dry` leaves the queue alone. Entries sitting in it therefore add nothing to the counts of the day, whereas a real send delivers them before anything else. On a day with queued entries the dry run can draft a note that the send would drop for the daily limit, and the spec, which says both decide alike, is silent about this.

## Earlier review

1. `src/remindly/sending.py:31` blocking: `decide_dry` looks at open reminders and nothing else. A real send has two more rules: the note limit of the day, and attaching to a closed duplicate (a note goes out, no reminder is created). The dry run thus drafts a fresh reminder in cases where the send merely adds a note, and drafts a note in cases where the send stays silent. Neither criterion 2 nor the spec allows for that. Visit: built
2. `src/remindly/sending.py:36` not blocking: according to criterion 1 a dry-run record contains subject and body, or the note's wording. What `dry_record` stores is the account, a title and where the draft file lies. The spec opted for the file path and does not mention that this departs from the criterion.
3. `src/remindly/drafts.py:11` not blocking: `keep_draft` creates one folder level only. If the account folder does not exist yet the create throws, the draft is lost, and nothing is logged or recorded. Concurrent senders can additionally clobber each other's file. Tests exist for neither.
4. `src/remindly/sending.py:21` not blocking: every group without an open match now triggers `read_closed` in a dry run, even a candidate early match with nothing to create. There is no other way to spot a silenced customer, yet it costs one read per group, and the spec sentence about how many reads happen was left as it was; only a test changed.
5. `docs/specs/dry-run-drafts.spec.md:28` not blocking: criterion 3 wants unchanged figures from whatever reads `would_send`. Customers matching an open reminder used to produce such a record; they now produce `would_note`. Perhaps no figure moves, but nowhere does the change say which readers were looked at.
6. `docs/specs/dry-run-drafts.spec.md:1` not blocking: criterion 4 is about the size budget of specs. This one grew by some 70 lines of dense text. My tools cannot measure the file, and I found no test that enforces the budget, so whether it still fits is open.
