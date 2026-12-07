`shipit wait` uses a full processor core while it waits for a job. Make the wait idle, and release the fix as 1.8.1.

Acceptance criteria:
1. While waiting, the row is rebuilt only after a file or the lock has changed
2. Waiting on a job that has ended returns immediately
3. All places stating the tool's version say 1.8.1
4. Each package's generated build info is written by the new version
