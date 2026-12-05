Two build jobs on one machine start their long commands at the same time and one of them is killed for memory.

Acceptance criteria:
1. No long command of a job starts while another job's long command is running on the machine
2. A job waiting for its turn shows that on `progress`
3. A dead holder does not keep others waiting
4. On a machine with a single job, the long command starts immediately
5. Every new test names the spec criterion it proves
