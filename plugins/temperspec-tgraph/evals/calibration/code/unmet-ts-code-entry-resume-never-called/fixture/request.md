After a job is resumed, `jobq status` still says it is paused until the next minute.

Acceptance criteria:
1. After `jobq resume J` has returned, `jobq status J` prints `running`
