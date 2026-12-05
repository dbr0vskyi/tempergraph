# Review: TASK-26

## Findings

1. `src/draftkeeper/driver.py:21` not blocking: `pop_pause_marker` is evaluated as an argument to the attach call, so the marker file is gone before anyone knows whether attaching works. If it does not (branch deleted, or in use in another checkout), the following resume has nothing to compare with and announces a change. Deleting the marker once the attach has gone through would prevent that.
2. `src/draftkeeper/checkout.py:11` not blocking: `matches_marker` calls the workspace untouched when the head commit and the sorted status lines agree with the marker. Editing a file that the session itself had left modified does not alter its status line, so such an edit slips through. The marker could store a digest of modified files; failing that, the spec should name the limitation.
3. `src/draftkeeper/pause_notes.py:6` not blocking: sessions recorded before this change have rows without a start time. `segment_for` assigns those to segment one, and a pause from a later segment may then appear under the wrong heading. There are few such sessions and no test with one.
4. `src/draftkeeper/pause_notes.py:11` not blocking: `first_reply` picks whichever intervention comes first in the paused segment and calls it the reply to the pause. If the person retried and only then answered, the digest presents the retry as the reply.

## Earlier review

1. `src/draftkeeper/driver.py:21` not blocking: reading the marker in `pop_pause_marker` also removes it, and this happens ahead of the attach. After a refused attach the person repairs the cause and resumes once more; that resume sees no marker, falls back to the old comparison, and may claim a change no one made. The removal could move behind a successful attach.
2. `src/draftkeeper/checkout.py:11` not blocking: only status lines enter the comparison in `matches_marker`. An edit to an already-modified file goes unseen, and so does an edit followed by restoring the status line. Either the marker gains a digest of the modified files or the spec states the gap.
3. `tests/test_checkout.py:6` not blocking: `test_attach_with_a_marker_reports_no_change` writes its marker by hand. The full-path fixture (a committing step, a pause, a resume) lives elsewhere and ends with a clean tree, which sends it down the attach's no-marker branch.
