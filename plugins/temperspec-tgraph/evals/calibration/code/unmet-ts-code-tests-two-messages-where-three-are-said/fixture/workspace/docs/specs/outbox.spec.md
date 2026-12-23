# Outbox

## Purpose

How queued messages are sent. People who rely on the outbox depend on one bad message not blocking the others.

## Behaviours

### SND-B1 A failed message does not stop the outbox

WHEN a queued message fails to send THE tool SHALL mark that message failed and go on to send each message after it.

- GIVEN three queued messages whose second fails WHEN `send` runs THEN the first is `sent`, the second `failed` and the third `sent`

## Acceptance criteria

- SND-AC1 (SND-B1): With three queued messages whose second fails, `send` marks the first sent, the second failed and the third sent
