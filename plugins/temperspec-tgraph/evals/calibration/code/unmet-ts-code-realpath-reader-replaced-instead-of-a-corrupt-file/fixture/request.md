A resume from a damaged checkpoint file stops with a stack trace.

Acceptance criteria:
1. `runner resume` on a corrupt checkpoint file exits with code 4 and prints one line that names the file
