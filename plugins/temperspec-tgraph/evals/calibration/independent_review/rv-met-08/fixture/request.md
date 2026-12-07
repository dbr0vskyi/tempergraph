Resuming a paused editing session reports that the workspace changed when nobody touched it.

Acceptance criteria:
1. Resuming continues without a question when no person changed anything
2. Resuming never reports a change that did not take place
3. An edit a person made during the pause is reported
4. The digest of a paused session states why it paused
