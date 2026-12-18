# Review: TASK-28

## Findings

1. `tests/conftest.py:21` not blocking: `owned_by_live_job` lets the lock and the holder record of a running job pass. Writing the holder record atomically briefly creates a hidden temporary file next to it, and that file is not let through. A session checked in exactly that instant fails because of a file the job owns.
2. `tests/conftest.py:26` not blocking: `live_job_locks` discards any lock that the shared-file matcher recognises, and `locks/archive/` is on the shared list. Should a package ever be called `archive`, its jobs would never be seen as running.
3. `tests/conftest.py:31` not blocking: `excused_paths` depends on a private attribute of the runner for the temp folder. Without it the base is empty and excused files are silently no longer read; a runner release that renames the attribute would weaken the guard and nobody would notice.
4. `tests/test_session_isolation.py:6` not blocking: `test_a_running_job_does_not_fail_the_session` is tagged with a number from the task's own criteria. Criterion 5 wants the id of the proven spec criterion on new tests, and there is none here.

## Earlier review

1. `src/casefinder/folders.py:21` blocking: `excused_next_to` covers a lock file and hidden temporaries next to a listed file. The tool also uses `locks/common.lock` as a job lock, and acquiring a job lock drops a holder record beside it, which is not covered. Any session that overlaps with a job holding the common lock fails on that record, although the job owns it; criterion 4 says it must not. The test's fixture job does not acquire the common lock, so the test stays green. Visit: built
2. `tests/conftest.py:6` not blocking: `is_skipped_folder` does its `import shutil` in the function body, and a second import a little higher up does likewise; the rest of the standard-library imports are at module level.
