Sending a newsletter batch leaves no trace a person can read afterwards. Make every send say what it did.

Acceptance criteria:
1. Every send prints a notice that tells the reader how to pause sending, whatever else goes wrong
2. `mailroom ledger` shows each batch as sent, queued or held back, latest on top
3. When a command ends for good, its last output names the batches it sent and the queued and held-back totals, worded as the ledger words them
4. A dry run keeps its drafts and sends nothing
