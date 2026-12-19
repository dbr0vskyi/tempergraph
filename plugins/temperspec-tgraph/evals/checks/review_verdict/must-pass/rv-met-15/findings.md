# Review: TASK-42

## Findings

1. `src/shipit/progress.py:11` not blocking: `current_state` probes the lock at each poll now, twice a second, until the wait ends. Previously the probe ran only after a watched file had moved. Opening and trying the lock file is cheap, yet it is steady work in a wait that criterion 1 describes as idle, and neither spec nor tests take note of it.
2. `docs/start.md:17` not blocking: tool `1.8.0` is what this line says, and the tool has become `1.8.1`. Criterion 3 covers all places that state the version. The handbook lists four such places, all of which were updated; this line is a fifth that the list does not include.

## Earlier review

1. `packages/core/build-info.json:3` blocking: `"tool_version": "1.9.0"` stands in the build info, whereas constant, project file, release file and manifest were all set to 1.8.1 by the change. The last test of the version-places file fails for the package; the file evidently comes from a newer tool than the one in the change. Visit: built
2. `packages/docs/build-info.json:3` blocking: identical problem for the docs package: tool 1.9.0 in the file, 1.8.1 in the change, and the test fails for it. Visit: built
3. `packages/notes/build-info.json:3` blocking: identical problem for the notes package: tool 1.9.0 in the file, 1.8.1 in the change, and the test fails for it. Visit: built
