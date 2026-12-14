# Review: r3e

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/run/checks.py:241` not blocking: `leave_out` is typed `Sequence[str]` but a bare string is accepted without a check, and `sorted(set("notes.md"))` then names the single characters `n`, `o`, `t`, `e`, ... instead of the path. The call neither leaves out `notes.md` nor stays free of side effects: a file named `e` or `d` would be left out of the key. `python_path_outside` at line 215 handles a bare string explicitly, but `leave_out` does not. The same list is hashed in `reuse_key` at line 567 and written to the row's `left_out`.

## Earlier review

1. `plugins/tempergraph/engine/src/tempergraph/run/checks.py:237` blocking: a command that does not start for lack of time is built as `CommandRun(argv=cmd.argv, not_started=True, python_path=pp)` with no `cwd` and no `prefix` (the same at lines 316, 326 and 329, the at-base paths). `command_entries` (line 885) puts `r.get("cwd")` into `command_digest`, so for a command that has a working folder the digest of a check where it did not start differs from the digest of a check where it ran or was reused. CRR-B7 says the digest is the same for the same list whatever the states. The entry's `prefix` is also empty for these commands. The test (`tests/test_check_record_commands.py:113`) only passes because its commands have no folder, so it does not cover this. Visit: built
