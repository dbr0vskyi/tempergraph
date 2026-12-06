# Review: TASK-12

## Findings

1. `src/mailroom/pilot.py:6` blocking: pilot mode has its own send: `post_outcome` writes an outcome note to every list of a group, lists of other accounts included, and parks the note in the queue if the mail host says no. The change never reaches this path. Nothing lands in the ledger, the summary stays silent about it and no notice is printed, yet criterion 1 speaks of every send. A reader of the ledger cannot learn that these notes went out.
2. `src/mailroom/sentlog.py:15` not blocking: by criterion 1 the notice explains how to move to `manual` or to `off`. `NOTICE` mentions `--dry-run` and the off switch; a manual mode is named nowhere, and both the spec and the guide follow the code here. It looks as if the spec was fitted to the change and the criterion left behind.
3. `src/mailroom/cli.py:16` not blocking: `closing_lines` yields nothing while the sender runs in the background, which is the default, so the closing output of `send` and of `resume` stays as it was; inline mode alone prints the batches. Spec and guide say as much. Criterion 3 has no such exception.
4. `src/mailroom/sentlog.py:18` not blocking: `order_rows` compares the `at` field as text. Ledger rows write it with an offset and fractions of a second, queue rows copy the queue's own format. If those two formats ever disagree, text order stops being time order; `--all-folders` and the latest-on-top rule are where it would show.

## Earlier review

1. `src/mailroom/sentlog.py:23` blocking: whether a dry run kept its drafts is guessed by `note_send` from the results it is given, because the sender leaves the `drafts` argument out. Take a dry run with a single candidate batch that a closed list silences: no result has a draft, the guess comes out false, and the batch is written down as sent to nobody when it was held back. Criterion 2 lists held-back batches, and this one is missing from the table. Visit: built
2. `src/mailroom/cli.py:16` not blocking: `closing_lines` prints batch names in inline mode only. By default the sender starts once the closing output is already on screen, which leaves the progress view and `mailroom ledger` as the only places that satisfy criterion 3. The guide admits it; the spec quietly narrows the criterion.
3. `src/mailroom/sentlog.py:28` not blocking: for a queue entry `queued_rows` prints the stored list name when there is one and otherwise a 16-character key taken from the entry's hidden line. Sent and held-back rows always print the name, so the table can mix hashes and names until some ledger row with that key fills the name in.
