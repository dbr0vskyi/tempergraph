# Review: TASK-41

## Findings

1. `src/patchlint/cli.py:6` not blocking: `print_outcome` adds the hits behind a line break, so with hits a refusal is two lines long, not the single line of criterion 6; the test only reads the output's last line
2. `tests/fixtures/sample_bundle.py:5` not blocking: criterion 7 specifies seven words in double quotes for the section name; `notes kept before the first draft` is six words long
3. `src/patchlint/spans.py:26` not blocking: after cutting the common prefix and suffix `match_words` fills a complete old-by-new table of list cells; memory and time rise with the product of both word counts when a long template is largely rewritten
4. `src/patchlint/spans.py:36` not blocking: `gather_added` creates one entry per step with a changed template; a template used by several steps yields each of its hits several times, and an inline prompt is given an invented file name, which criterion 5 does not allow since it is no path within the package
5. `src/patchlint/spans.py:31` not blocking: `line_of_hit` searches for the entry text of a notes hit and reports line 1 if the file stores that text with escapes; the line of a notes hit is not checked by any test

## Earlier review

1. `src/patchlint/spans.py:16` blocking: `new_spans` lines up the words of the lines changed by the patch against all words of the base file, in sequence, no matter where in the base they occur. Position plays no part. If every word of a new line can be found in that order somewhere in the base, the line is treated as old and the literal in it goes unseen. Criterion 2 fails in the dangerous direction: `pause 45 minutes` can be added undetected as long as the base contains those three words anywhere, pages apart. All test patches add words that are absent from the base. Visit: built
2. `src/patchlint/spans.py:21` blocking: `classify_patch` has started to open the notes file of the patched package itself, once per changed notes unit. Unlike the regular notes loader it does not cope with a file that is gone. A patch deleting a notes file makes `patchlint propose` die with a traceback; a refusal or a draft would be the correct outcome. The crash is new with this change and untested. Visit: built
3. `src/patchlint/cli.py:6` not blocking: `print_outcome` writes the hits after a line break, so a refusal takes two lines, while criterion 6 puts the hits on the single output line. The test looks at the last line and accepts either layout.
4. `src/patchlint/quotes.py:6` not blocking: `quoted_parts` closes a single-quoted part at the first quote character not followed by a letter or digit. A plural possessive before a space meets that condition. The part ends too soon, and a quotation of five or more words escapes. Neither the spec nor a test deals with it.
5. `src/patchlint/spans.py:26` not blocking: `match_words` allocates a table with one row per base word (minus the common start and end) and one column per new word. Rewriting a long file through a patch produces an enormous table of list cells.
6. `src/patchlint/spans.py:31` not blocking: to locate a notes hit, `line_of_hit` searches the file for the entry text in the encoder's default spelling. Files that store escaped characters do not contain that spelling. The hit is then reported on line 1, whereas the spec wants its real line after the patch.
7. `tests/fixtures/sample_bundle.py:5` not blocking: seven words in double quotes is what criterion 7 specifies for the section name. `notes kept before the first draft` comes to six.
