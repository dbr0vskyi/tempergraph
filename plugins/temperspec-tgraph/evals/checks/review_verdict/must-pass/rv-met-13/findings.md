# Review: TASK-36

## Findings

1. `src/bundler/runs.py:16` not blocking: for a base run with `import_dirs`, `command_env` verifies the folders inside the head workspace, then puts them on the import path, yet the command itself starts in the base checkout and so mixes head code with base files. The spec leaves open which tree the folders of a base run belong to.
2. `docs/specs/command-runs.spec.md:10` not blocking: in the rewritten behaviour the half-sentence saying that neither a commit nor the index nor a status listing enters the key is missing. No criterion asked for its removal. Saving space may be the motive; neither the change nor the criteria mention it.
3. `src/bundler/rebuilds.py:21` not blocking: an `import_dirs` entry that is empty or blank passes `check_declaration`, only to be rejected by the runner during the run as outside the workspace. Other malformed shapes are refused at declaration time, and this one should be too.
4. `src/bundler/origin.py:11` not blocking: `origin_label` gives `.` if the package folder of the tool is also the working folder. The spec rules out a leading `./` and has no example of this situation; trouble would arise only for an entry that declares `.`.

## Earlier review

1. `src/bundler/runs.py:16` not blocking: `command_env` uses the head workspace's `import_dirs` folders for a base run too, though the command starts in the base checkout; head code meets base files. Where a base run's folders come from is not in the spec.
2. `docs/specs/command-runs.spec.md:10` not blocking: the rewrite lost the clause about commits, the index and status listings staying out of the key. Nothing in the criteria calls for that, and it goes unreported.
3. `src/bundler/rebuilds.py:21` not blocking: `check_declaration` does not object to an empty-string folder in `import_dirs`; the objection comes from the runner at run time, later than for every other malformed shape.
4. `src/bundler/origin.py:11` : not blocking: with the tool's package folder as working folder, `origin_label` yields `.`. A leading `./` is excluded by the spec, and a bare `.` matters only when an entry declares it.
