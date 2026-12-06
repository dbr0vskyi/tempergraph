# Review: TASK-33

## Findings

1. `sitegen.rebuilds.json:4` blocking: every command declared here is `sitegen validate <path>`, and none carries `--json`. The verb answers in prose unless that flag is present. The findings reader looks for a JSON line, finds none, and returns its fallback: a single finding containing the final 25 lines of whatever was printed. For this repository's packages, criterion 5 therefore never holds; a failed rebuild cannot return one numbered finding per reported problem. The unit tests hand the reader JSON themselves, and the full-path test calls the verb without the flag and merely expects success, so the declaration as committed is tested nowhere.
2. `tests/test_schema_sizes.py:6` blocking: `test_the_build_info_follows_the_schema` used to assert that the schema revision in the build info matches the schema. That assertion is deleted in this change. At the same time the schema moves to revision 31 and the committed build info stays at 30. An existing test was weakened to let a stale generated file through; the digests in that file are out of date as well, and the change includes no regenerated build info, which criterion 6 requires.
3. `src/sitegen/rebuilds.py:16` not blocking: if no base commit can be determined, `touched_files` answers with an empty list. Every rebuild is then skipped and the step reports success, with no hint that the base was missing. A branch with unusual commit subjects would run into this unnoticed.
4. `src/sitegen/verifier.py:11` not blocking: the parameter `limits` of `label_of` is unused.
