# Review: TASK-15

## Findings

1. `src/deskbot/cli.py:11` blocking: with `send_queued` a person sends, by hand, a reply the bot prepared earlier. The opening line is nevertheless the one for unconfirmed replies, since nobody ever passes an argument to the function that builds it. For exactly this situation criterion 2 prescribes the on-confirmation wording. The docstring says such a mode does not exist, which this command disproves, and the test in the change exercises the line builder alone.
2. `src/deskbot/metrics.py:11` blocking: `post_metrics` is another place where the bot replies on its own tickets. The reply has no opening line, is never checked for `#`, and pastes the queue name and two version strings in unchanged. Criteria 1 and 2 speak of all bot replies, and the spec exempts the pilot reply only.
3. `src/deskbot/replies.py:21` not blocking: `fit_body` shortens the stored text of a ticket that was queued under the old version, and with a body right at the size limit the opening line may fall off the end. An old entry at the limit is not among the tests.
4. `src/deskbot/replies.py:26` not blocking: `refresh_entry` runs on delivery for queued entries of kind `new`. A queued `remark` from an older version skips it and leaves as it was stored: no opening line, `#` characters intact. Untested.
5. `src/deskbot/replies.py:31` not blocking: a single `#` anywhere in the fix text makes `drop_hash` empty the entire `## Suggested fix` section, and the spec requires text under every section. Titles suffer the same when the queue name has the character: only the fixed prefix remains.
6. `src/deskbot/replies.py:36` not blocking: `title_detail` prints `hidden` unless the detail looks like an id: no slash, 48 characters at most. Long but harmless details vanish from the title, and two tickets with such details end up with one and the same title. The spec does not present this as a price being paid.
