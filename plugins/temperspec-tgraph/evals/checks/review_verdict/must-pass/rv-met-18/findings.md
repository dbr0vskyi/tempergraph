# Review: TASK-48

## Findings

1. `docs/specs/core-package-boundary.spec.md:20` not blocking: each of the four open questions gives ticket 90 as its tracker, and this change closes ticket 90. By criterion 2 a known gap has an open ticket. Opening a follow-up for the gaps would satisfy it.
2. `docs/specs/core-package-boundary.spec.md:27` not blocking: source files, guides and tests are all named in this behaviour. The criterion attached to it, and that criterion's test, stop at source files and guides; names in tests are filed as a known gap. The sentence claims more than is checked.
3. `tests/test_core_boundary.py:11` not blocking: `test_a_declared_value_reaches_the_package` gives its values directly to the start function. Criterion 4 says they are set through `--set`, and parsing of that flag is outside this proof; a single other test goes through the flag, for a single package.
4. `tests/test_core_boundary.py:6` not blocking: two facts are asserted by `test_a_failing_declared_check_holds_the_step`: the job with the package check is unfinished, and it has an exit record. Any stopped job fits. That the declared check caused the stop is not demonstrated, so the criterion has only weak support.
5. `tests/test_core_names.py:11` not blocking: earlier scans searched data files, documents and guides for the setting's name, and `scan_sources` no longer does; code is all it reads. Criterion 3 as worded is satisfied, with less protection than there used to be.
6. `docs/specs/package-model.spec.md:17` not blocking: of the two boundary criteria referenced from here, the second deals with the scan reading a single package and has nothing to say about names. The reference is misdirected.

## Earlier review

1. `docs/specs/core-package-boundary.spec.md:20` not blocking: ticket 90 tracks all known gaps and is closed by this very change. After merging, no open ticket carries them, contrary to criterion 2. A new ticket for the remaining gaps would settle that.
2. `docs/specs/core-package-boundary.spec.md:27` not blocking: the behaviour mentions tests alongside source files and guides. Its criterion and the matching test omit tests, which appear among the known gaps. The criterion's wording used to include tests, so what is covered has shrunk.
3. `docs/specs/package-model.spec.md:17` not blocking: the fifth boundary criterion is cited here as the check on package names. In fact it concerns the scan reading one package, so a different criterion was meant.
4. `tests/test_core_names.py:11` not blocking: next to `scan_sources`, two tests were deleted: one for data files below the source folder, one for the core's documents. A narrower scan is consistent with criterion 3 and still guards less than the old tests did.
5. `tests/test_core_boundary.py:11` not blocking: by the spec, values are set through `--set`. In `test_a_declared_value_reaches_the_package` they go directly into the start function and the flag is bypassed; the flag appears in one further test, for one package.
6. `tests/test_core_boundary.py:6` not blocking: `test_a_failing_declared_check_holds_the_step` shows an unfinished job and the presence of an exit record, both of which hold for any job. What held the step is left unproven, and the criterion is weakly supported at best.
