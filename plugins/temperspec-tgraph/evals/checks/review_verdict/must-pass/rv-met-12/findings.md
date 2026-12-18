# Review: TASK-31

## Findings

1. `docs/guides/boards.guide.md:11` not blocking: according to this paragraph a close "as a duplicate or as not planned" keeps the cause quiet for three weeks. For duplicates the change replaces that with pinning, and a paragraph further down was updated accordingly. The two paragraphs of the guide now disagree.
2. `src/pingboard/sender.py:16` not blocking: `send_clock` was placed among the module-level constants: the plain clock is above it, the sleep function and two text constants below. The block of constants is now interrupted, which invites misreading.
3. `tests/test_pins_texts.py:6` not blocking: `test_the_guide_names_the_pin` and the tests after it are annotated with numbers of the task's criteria. The spec has a dozen criteria of its own, and by criterion 6 a new test should cite the one it proves; none is cited.
4. `docs/decisions/a-duplicate-close-pins-a-cause.md:11` not blocking: the paragraph on the current state points into two modules by line range. Those lines shift with this change, and the ranges now land on other code.

## Earlier review

1. `docs/guides/boards.guide.md:11` not blocking: this paragraph has both kinds of close keeping a cause quiet for three weeks. Since the change, a duplicate close that names a board pins the cause, as only the lower paragraph says. The guide contradicts itself as a result.
2. `src/pingboard/sender.py:16` not blocking: the definition of `send_clock` interrupts the constants at the top of the module; it stands right between the plain clock and the sleep function, where a reader does not expect a function.
3. `tests/test_pins_texts.py:6` not blocking: from `test_the_guide_names_the_pin` onward the tests in this file bear task criterion numbers. Criterion 6 calls for the spec criterion each one proves, and not one of the spec's twelve is cited.
4. `docs/decisions/a-duplicate-close-pins-a-cause.md:11` not blocking: two line ranges are quoted in the current-state paragraph (212-219 and 88-97). The change moves the code underneath them, and the ranges were left as they were.
