# Review: TASK-28

## Findings

1. `tests/conftest.py:6` blocking: `is_skipped_folder` compares a skip pattern with the absolute path of a folder. For a pattern containing a separator, `vendor/old` say, the comparison can never succeed, because nothing is put in front of the pattern; the test runner itself adds a leading `*/` to relative patterns of that sort. Result: a package with a pattern like that ends up with a case for a file which a run over its test folder would leave out. The set of ids across the cases is then larger than what one collection of the folder yields, and criterion 3 demands equality. Patterns with a separator do not occur in any test.
2. `tests/conftest.py:11` not blocking: `write_case_list` has an `import csv` inside its loop. All other imports of the module are at the top of the file, where this one would fit as well.

## Earlier review

1. `tests/conftest.py:16` not blocking: `list_case_files` globs recursively and pays no attention to folders the runner skips (hidden ones, build output, virtual environments). A test file in such a folder becomes a case, and a file named on the command line always runs, whereas collecting the folder would pass it by; criterion 3 would then be off by that file. Today no package has such a file.
2. `tests/test_case_split.py:6` not blocking: `test_the_cases_cover_one_whole_collection` gives its collections an explicit root folder. Real cases are started by a helper that gives none and may therefore settle on a different root. What the comparison proves is equal tests, not equal configuration.
