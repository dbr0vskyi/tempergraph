# Review: TASK-63

## Findings

1. `tests/test_review_spawn_sites.py:6` not blocking: `test_the_audit_request_keeps_no_plugin_folder` takes the request of a normal review, swaps the kind on a copy, and inspects the copy's folder list. The code under test never builds an audit request in this test, which therefore says nothing about audits.
2. `tests/test_review_refused_reads.py:6` not blocking: `test_a_read_root_is_served` refers to behaviour twelve of the reach spec. That behaviour deals with sessions outside all checkpoints; serving a read root is line three of behaviour ten. Criterion 5 wants the id of what is proven.
3. `tests/test_review_spawn_sites.py:11` not blocking: two criterion ids label `test_the_calibration_review_names_no_plugin_folder`. A third criterion is the one stating that calibration reviews name no plugin folder, and it is not among the two.
4. `tests/test_review_refused_reads.py:11` not blocking: `test_a_refused_read_fails_the_review` constructs a refused tool call manually and feeds it to the guard. That the guard reads the flag is shown; that a genuinely refused read gets recorded with the flag set, the fragile half of criterion 4, is not.
5. `docs/specs/review-reach.spec.md:17` not blocking: one behaviour id of the spawn spec was struck from the ids this criterion covers, yet the task leaves that behaviour alone. Removing a cited id that is still true counts as an edit beside the task under the writing rule, and the two specs are now at odds over whether the criterion depends on it.
6. `docs/specs/reporter.spec.md:11` not blocking: four cross-references to other behaviours disappeared from this line. The task called for new wording of "no tools" and nothing else. Space was the reason, and space should come from tightening text, not from deleting references to other specs.
7. `src/sandboxread/spawn.py:6` not blocking: `review_folders` filters out plugin folders and read roots lying strictly above the working folder. A plugin folder identical to the working folder is also excluded by the spec and by criterion 3, yet it is handed on. The tests deal with the strictly-above case exclusively.
