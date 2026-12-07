# Review: TASK-41

## Findings

1. `src/patchlint/spans.py:16` blocking: `new_spans` lines up the words of the lines changed by the patch against all words of the base file, in sequence, no matter where in the base they occur. Position plays no part. If every word of a new line can be found in that order somewhere in the base, the line is treated as old and the literal in it goes unseen. Criterion 2 fails in the dangerous direction: `pause 45 minutes` can be added undetected as long as the base contains those three words anywhere, pages apart. All test patches add words that are absent from the base.
2. `src/patchlint/spans.py:21` blocking: `classify_patch` has started to open the notes file of the patched package itself, once per changed notes unit. Unlike the regular notes loader it does not cope with a file that is gone. A patch deleting a notes file makes `patchlint propose` die with a traceback; a refusal or a draft would be the correct outcome. The crash is new with this change and untested.
3. `src/patchlint/cli.py:6` not blocking: `print_outcome` writes the hits after a line break, so a refusal takes two lines, while criterion 6 puts the hits on the single output line. The test looks at the last line and accepts either layout.
4. `src/patchlint/quotes.py:6` not blocking: `quoted_parts` closes a single-quoted part at the first quote character not followed by a letter or digit. A plural possessive before a space meets that condition. The part ends too soon, and a quotation of five or more words escapes. Neither the spec nor a test deals with it.
5. `src/patchlint/spans.py:26` not blocking: `match_words` allocates a table with one row per base word (minus the common start and end) and one column per new word. Rewriting a long file through a patch produces an enormous table of list cells.
6. `src/patchlint/spans.py:31` not blocking: to locate a notes hit, `line_of_hit` searches the file for the entry text in the encoder's default spelling. Files that store escaped characters do not contain that spelling. The hit is then reported on line 1, whereas the spec wants its real line after the patch.
7. `tests/fixtures/sample_bundle.py:5` not blocking: seven words in double quotes is what criterion 7 specifies for the section name. `notes kept before the first draft` comes to six.

## Earlier review

1. `src/patchlint/spans.py:16` blocking: `new_spans` computes a single longest common subsequence between the changed lines' words and the entire base file. Lines present verbatim in the base are removed from the new side only, their words remain on the old side, and so the matching is blind to where a line was inserted. Any new line built from words the base has, in order, is classed as unchanged along with the literal it carries. These are precisely the patches criterion 2 exists for, and the tests contain none of them. Visit: built
2. `src/patchlint/cli.py:6` not blocking: the hits end up on a second line in `print_outcome`; criterion 6 describes a single line. Since the test reads the final line only, it cannot distinguish the two.
3. `src/patchlint/spans.py:26` not blocking: `match_words` builds its table as nested lists covering everything between the shared prefix and suffix. For a patch that replaces most of a big template the table is correspondingly big, limited by the file budgets alone.
4. `src/patchlint/quotes.py:6` not blocking: `quoted_parts` mistakes the apostrophe of a plural possessive, when a space follows, for the end of a single-quoted part. A long quotation is cut and missed. Criterion 4's test has no such input.
