# Review: TASK-36

## Findings

1. `packages/core/build-info.json:3` blocking: three places in the change move the tool to 2.4.0. The build info regenerated alongside still says `"tool_version": "2.3.0"`, and the build infos of both sibling packages say the same. The writer records the version constant of whichever code executes it, so all three files came out of the 2.3.0 copy installed on the machine, not out of this repository's source. Removing exactly that failure is the purpose of `import_dirs`, and the committed files prove it persists. They are out of date relative to the tool shipped with them and will change again on the next rebuild from source; in this change just a date and one digest differ.
2. `src/bundler/runs.py:16` not blocking: `command_env` adds the `import_dirs` folders of the live workspace to the import path even for a command that is started in the base checkout. Head code is then imported while base files are being processed. Which tree applies to a base run is not stated in the spec, and there is no test.
3. `src/bundler/rebuilds.py:21` not blocking: `check_declaration` lets an empty or all-blank `import_dirs` entry through. Later the runner rejects it as lying outside the workspace, and the job pauses with an environment failure where a declaration error was due. By the spec, anything but a list of folders is refused at declaration time.
