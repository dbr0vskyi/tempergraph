# Review: ss2

## Findings

1. `site/tests/test_stats_page_site.py:67` not blocking: the whole-site test drops every problem that starts with `blog: engine `, so criterion 5 ("the build's existing checks pass") is shown for the new page but not for the whole build. `site/blog/releases.json` has no entry for 0.11.0 while `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.11.0.json` exists, so `python site/build.py` may exit 1 for a reason outside this change. That would be the release owner's to fix, and the test comment says as much.
2. `site/assets/site.css:576` not blocking: `.stats-page table { display: block; overflow-x: auto; … }` takes the table role away from some browser and screen-reader pairs. That weakens the "table behind every chart" for those readers. A wrapper `div` with the overflow would keep the table semantics.
3. `site/statspage.py:361` not blocking: when a cause is absent from one group, the chart and its table show a made-up entry (`count` 0, `denominator` the group's runs, `answers` 0) instead of a value the data file holds. RSP-B7 says values are shown as the file holds them.

## Earlier review

1. `site/tests/test_stats_page_site.py:67` not blocking: the whole-site test drops every problem that starts with `blog: engine `. `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.11.0.json` has entries and `site/blog/releases.json` has no date for 0.11.0, so `python site/build.py` exits 1 on this branch for a reason the change did not cause. Criterion 5 ("the build's existing checks pass") is therefore shown only for the other checks. A reader should know that the exit status is 1 until the release owner adds the date.
2. `site/tests/test_stats_page_figures.py:45` not blocking: the test's `wilson` repeats the formula of `site/statspage.py:155`, so it cannot catch a fault in the formula. Only the pair `(13, 56)` asserted at line 121 is independent. Pinning one more literal pair, for example 8 of 10, would make RSP-AC5 stronger.
3. `site/statspage.py:115` not blocking: a `format` that is not an object, for example a bare string from a future version, reports "lacks field format" instead of naming an unknown format (RSP-B22 asks for the format to be named). The case of an object with a wrong name or version is handled correctly at line 113.
