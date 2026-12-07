When a command is killed for running too long, the pause does not say how long the command usually takes.

Acceptance criteria:
1. The pause lists every killed command
2. The pause states the limit that was hit
3. For each killed command the pause states how long its most recent completed run in this job took
4. On retry each killed command is run on its own
