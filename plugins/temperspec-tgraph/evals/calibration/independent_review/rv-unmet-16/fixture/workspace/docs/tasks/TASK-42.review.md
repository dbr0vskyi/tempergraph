# Review: TASK-42

## Findings

1. `packages/core/build-info.json:3` blocking: this regenerated file carries `"tool_version": "1.9.0"`. The change itself sets 1.8.1, consistently in the constant, the project file, the release file and the manifest. Some other version of the tool must have produced the file. `test_a_package_is_built_on_the_new_tool` compares the two values and fails for this package, which leaves the change with a red suite and criterion 4 unmet.
2. `packages/notes/build-info.json:3` blocking: here too: `"tool_version": "1.9.0"` with the tool at 1.8.1, and one more failing case of that test.
3. `packages/docs/build-info.json:3` blocking: here too: `"tool_version": "1.9.0"` with the tool at 1.8.1, and one more failing case of that test.
4. `src/shipit/progress.py:1` not blocking: a new sentence about when a wait rebuilds its row was pasted inside the second sentence of the module docstring. Three sentences now run into each other on a single over-long line; the new one deserves a line to itself.
