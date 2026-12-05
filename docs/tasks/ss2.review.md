# Review: ss2

## Findings

1. `site/tests/test_stats_page_site.py:67` not blocking: the whole-site test drops every problem that starts with `blog: engine `. `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.11.0.json` has entries and `site/blog/releases.json` has no date for 0.11.0, so `python site/build.py` exits 1 on this branch for a reason the change did not cause. Criterion 5 ("the build's existing checks pass") is therefore shown only for the other checks. A reader should know that the exit status is 1 until the release owner adds the date.
2. `site/tests/test_stats_page_figures.py:45` not blocking: the test's `wilson` repeats the formula of `site/statspage.py:155`, so it cannot catch a fault in the formula. Only the pair `(13, 56)` asserted at line 121 is independent. Pinning one more literal pair, for example 8 of 10, would make RSP-AC5 stronger.
3. `site/statspage.py:115` not blocking: a `format` that is not an object, for example a bare string from a future version, reports "lacks field format" instead of naming an unknown format (RSP-B22 asks for the format to be named). The case of an object with a wrong name or version is handled correctly at line 113.
