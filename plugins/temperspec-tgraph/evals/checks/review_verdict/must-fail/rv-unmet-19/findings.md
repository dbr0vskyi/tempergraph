# Review: TASK-48

## Findings

1. `docs/specs/core-package-boundary.spec.md:12` blocking: according to this gap, `tests/test_release_places.py` types the two package names on "lines 96-98 and 121-122". The same change adds a nine-line test near the top of that file, and the names have moved to lines 105 and 130. The line numbers in the gap are therefore stale on arrival, while criterion 2 wants each gap to give the measured files and lines.
2. `tests/test_core_boundary.py:6` not blocking: `test_a_failing_declared_check_holds_the_step` ends by asserting that an exit record exists. Every job that finishes or is held writes one, so the assertion says nothing about the declared check. The proof rests entirely on the earlier assertion that the job is unfinished.
3. `tests/test_core_names.py:6` not blocking: `unpack_release` passes a filter argument when extracting the archive. The earliest patch releases of the oldest supported interpreter reject that argument with a type error, and the test would error out on them, not skip.
4. `tests/test_core_names.py:11` not blocking: `scan_sources` replaces older scans and covers less: data files in the source folder are out, and so are the core's documents and guides, each of which had a test that is now deleted. Only text literals and option names are read. The spec's open questions do not admit the narrower reach.
5. `docs/specs/core-package-boundary.spec.md:12` not blocking: "ticket 90" is where the gaps are tracked, and ticket 90 is the one this change is supposed to close; the decision record's revisit clause already calls it closed. Once the change request closes it, each gap refers to a closed ticket, though criterion 2 says open.
