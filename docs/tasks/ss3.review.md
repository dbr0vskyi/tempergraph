# Review: ss3

## Findings

1. `site/assets/site.css:586` not blocking: the events line of a cell uses `--ink-3` (grey) and sits on the tint of `td.heat-3` and `td.heat-4` (`--a-blue` at 38% and 52% opacity, line 591); the contrast of that small text on the darker tints is low in light mode and weaker in dark mode, so the events count is hard to read in the cells that matter most
2. `site/statspage.py:416` not blocking: `_version_key` calls `int(part)` for any part where `str.isdigit()` is true, which also holds for digits such as `²` that `int` refuses, so such an engine version would crash the build with a traceback instead of the message the build owes
3. `site/statspage.py:421` not blocking: the table of engine versions sorts the groups itself, while the disclaimer lists the same versions in the data file's `version_order`; if the file's order ever differs from the page's numeric sort, the two lists on one page disagree
4. `site/statspage.py:486` not blocking: when no kind of the shown groups has words (for example only unknown kinds), `_legend` returns an empty `<ul class="legend">`, which is invalid markup and leaves the section with a bare list
