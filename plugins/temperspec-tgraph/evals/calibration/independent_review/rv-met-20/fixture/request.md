A long job dies when the terminal that started it closes. Add a way to start a job in the background.

Acceptance criteria:
1. `start --background` returns when the job has started, and the job keeps running after the command ends
2. Whatever the foreground command would refuse, `--background` refuses identically: exit code 3 and no process left behind
3. Given `--json`, the report is JSON on standard output
4. Two simultaneous starts of one job result in one job
5. Text written by the process is kept, scrubbed, in `background.log`
6. The guides match the command line
