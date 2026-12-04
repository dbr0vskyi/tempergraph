# Review: TASK-15

## Findings

1. `src/deskbot/replies.py:41` not blocking: `deliver_queue` passes a `remark` entry from before the change straight through, opening line and `#` check both missing. Updating on delivery happens for new tickets only, and the tests never send a bare old remark automatically.
2. `src/deskbot/suggest.py:21` not blocking: `open_draft` writes a draft change request: title from the queue name, body from the pilot report, no opening line, no `#` check. Since criterion 1 lists replies and tickets, either the criterion has a hole or the change does.
3. `docs/specs/overview.spec.md:10` not blocking: adding the new entry did not require touching this entry and one more, yet both were shortened. Those are edits of a spec beside the task.
4. `docs/specs/bot-tickets.spec.md:16` not blocking: some words that were still true went missing from this sentence in the edit ("any further" turned into "other"). Criterion 4 limits spec edits to what would be false.
5. `src/deskbot/replies.py:46` not blocking: `summary_line` omits a queue name that has `#` in it, so `## Summary` says `queue .` and nothing more. Step commands lose the ticket id the same way. No `#` gets through, as demanded, but the text looks damaged.

## Earlier review

1. `src/deskbot/replies.py:51` blocking: during a send by hand, `redeliver` runs `refresh_entry` over each entry first and finds out afterwards whether the host accepts it. A refused entry returns to the queue already carrying the on-confirmation line. The next automatic delivery sends it like that, and no person confirmed that later send, so criterion 2 is violated for the reply. Rewriting should wait until the host has accepted, and anything that stays queued should keep its old text. Visit: built
2. `src/deskbot/pilots.py:16` blocking: `post_outcome` writes the pilot's outcome reply with neither the opening line (criterion 2) nor the `#` check (criterion 1). These replies go to tickets in foreign queues. Note that the bot finds its own replies by their first characters, so adding the line also means moving that marker. Visit: built
3. `src/deskbot/replies.py:26` not blocking: for an old queued ticket `refresh_entry` removes `#` from title and body and stops there; `title_detail` is not applied, and the free-text detail survives in the title. A pattern then lifts it from the title into the first sentence unchecked.
4. `docs/specs/overview.spec.md:20` not blocking: two component entries, this one included, lost text in the same change. The new behaviour does not concern them, so the edit sits beside the task.
5. `config/tags.yml:5` not blocking: a second tag, `bot-sent`, is now applied but not declared here beside the first. The host creates unknown tags when asked, so nothing fails, but the tag list and its sync job no longer cover everything the bot applies.
