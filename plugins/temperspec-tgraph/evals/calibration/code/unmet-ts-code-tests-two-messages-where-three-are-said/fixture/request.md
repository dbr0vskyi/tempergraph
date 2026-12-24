One failing message stops the rest of the outbox from being sent.

Acceptance criteria:
1. When the second of three queued messages fails to send, the first is marked sent and the third is still sent
