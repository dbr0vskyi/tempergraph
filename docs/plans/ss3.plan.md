---
task: ss3
complexity: simple
status: completed
specs: [plugins/tempergraph/docs/specs/run-statistics-page.spec.md, plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md, plugins/tempergraph/docs/specs/site-build.spec.md]
---

# Plan: friction by step and kind, and the five figures per engine version, on the statistics page

## 0. Hand-off

- Triage note: `docs/tasks/ss3.triage.md`; hand-off: `docs/tasks/ss3.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/run-statistics-page.spec.md` (RSP-B3 to RSP-B8, RSP-B16 to RSP-B22, RSP-B24 to RSP-B34, RSP-AC24 to RSP-AC35), `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md` (RSA-B13, by way of the hand-off and `site/tools/run-stats-counting-rules.md` line 45), `plugins/tempergraph/docs/specs/site-build.spec.md` (SBD-B3, SBD-B5, SBD-B6 by way of the hand-off); `budgets-and-failures.spec.md` (BUD-B8) and `killed-commands.spec.md` (KIL-B14) for the legend wording.
- Extra files opened beyond the reading list: `.claude/rules/temperspec/*.rule.md` (the rules this step follows), `site/tests/test_stats_page_figures.py` and `site/tests/test_stats_page_text.py` in full (to find every test the new markup could break), `site/tests/test_stats_page_site.py` in full (its table count and inline-style tests), `docs/plans/ss2.plan.md` (grep only, for the repository's verification commands) and `tempergraph.commands.json`.
- Why this design: the views are sections of the page that `site/statspage.py` already renders, so the head metadata, the sitemap and `llms.txt` entries exist and only their wording changes. Every group's table is on the page and a list of links reaches each one, so no content hides behind script, a form or `:target` (RSP-B32, hand-off U5). A cell and a version row reuse the rules of the five figures (`THRESHOLD`, `_share`, `_per_run`, `_measured`) so the 10-run rule is written once.
- Open question Q1 of the hand-off (does a version of 10 runs or more show its interval): the plan follows its default, option a: rate and interval, as RSP-B28 says. Another answer changes RSP-B28 and RSP-AC29 only.
- Left to the plan, each line settled:
  - U7 (empty cases): R1 and row 2.2. A pair of step and kind with no cell reads "no counter" with no number and no tint; a group with no friction step has its table with one row that reads "No friction counters in this group"; a null measure of a version row reads "not measured" through the existing figure functions (RSP-B8).
  - U8 (anchors): R7, R9 and row 2.2. Section ids `stats-versions` and `stats-friction`; table headings `friction-all-runs`, `friction-last-20-runs` and `friction-engine-<version>`; the list of links stands under the friction heading and the two opening links stand after the five figures, inside the opening section.
  - U9 (head text and `llms.txt`): R9 and rows 3.1 to 3.3. Both descriptions and the `llms.txt` line name the friction tables and the engine versions; no new page, no new sitemap entry.
  - Data check: R8 and rows 1.2, 1.3. Every shown group (the two windows and each engine version) needs its `friction` (steps, kinds, whole `denominator`, `events`, `runs`) and the fields of the five figures; the per-run values and the mean and median are required from 10 runs, as `_check_group` does today. `machines` and `period` stay required for the two windows only.
  - Order of rows and columns: R1, R10 and row 2.2. Steps and kinds sort as text on the page, versions by their numbers, so one file gives one set of bytes.
  - Tint: R2, R6 and rows 2.2, 2.3. Four steps by the whole percent shown: 0 to 9, 10 to 24, 25 to 49, 50 to 100, as classes `heat-1` to `heat-4`, each a fixed opacity of a token colour over the cell's surface (no inline style, so `test_the_styles_set_colours_by_tokens_only` keeps its rule).
  - Layout: R6 and rows 2.2, 2.3. Each table has a caption that names the group and its runs, `scope` on its heads and a row head for the step or the version; the page's tables already scroll sideways.
  - Window of fewer than 20 runs: R1. The caption of every table names its runs, so two tables with equal numbers read as such.
  - Legend: R5 and row 2.2. One entry for each kind of any table that RSP-B30 puts in words (retries, killed commands, each loops kind), from BUD-B8 and KIL-B14; a kind with no words has no entry.
  - The test at `site/tests/test_stats_page_text.py` lines 236 to 242 carries RSP-AC30: row 1.2.
  - Existing tests that count the old page: `page_tiles` and the figure-block counts keep passing because the new markup uses other classes and no `<figure`; `test_every_figure_and_table_is_in_the_markup_with_no_script` counts tables and is changed by row 3.1; the fixtures hold no friction and are changed by row 1.1.
  - The two existing charts draw a bar for a window of fewer than 10 runs: not changed here (a candidate issue for the owner); no requirement.
  - A comparison of versions, a per-workflow-version view, a trend and a per-machine split: out of scope, no requirement beyond RSP-B34.
  - Determinism (two builds, same bytes, no clock): R10 and row 2.1.
- Reach items checked: `site/build.py` needs no change (it fills the marker, turns a `StatsError` into a problem and checks fragments); `site/tools/run_stats.py` is not edited.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The page shows friction by step and kind for all runs, the last 20 runs and each engine version, each group in a table of its own under a heading that names it and its runs, a row for each step and a column for each kind the file gives for the group, no total row or column; each cell shows the runs with an event of its kind against the runs that reached its step, and its events, as the file holds them; an empty pair shows no number | RSP-B24, RSP-B25, RSP-B7 |
| R2 | AC 1 | A cell of a step that 10 runs or more reached also shows the share as a whole percent and a tint in one of four steps, the same in every table; a cell of a step that fewer reached shows counts only, with no percent, no tint and no bar, whatever the group's runs | RSP-B26, RSP-B27 |
| R3 | AC 2 | The page shows the five figures for each engine version in one table, a row for each version in version order, oldest first, every figure with its count and n; a version of fewer than 10 runs shows counts only and no bar or tint; a version of 10 runs or more shows its rate with its interval and its per-run values; the two pooled windows keep RSP-B4 to RSP-B6 | RSP-B28, RSP-B29, RSP-B3, RSP-B4, RSP-B5, RSP-B6, RSP-B8 |
| R4 | AC 2 | No engine version is marked better or worse than another: no mark on a highest or lowest number, no arrow, no signed difference, none of the words | RSP-B34 |
| R5 | AC 3 | The page names each kind in words and states beside the tables what each such kind counts and that a run with events of several kinds counts in the cell of each | RSP-B30, RSP-B31 |
| R6 | AC 3 | Every cell and every row prints its numbers, so no meaning is carried by colour alone; every colour the new styles set is a reference to a site token, so the page reads in light and dark; the tables have captions and scoped heads | RSP-B17, RSP-B18, RSP-B26 |
| R7 | AC 4 | Every view is a table in the markup, and a list of links reaches the table of each group by the id of its heading; the page holds no script, form, hidden content or request to another host | RSP-B32, RSP-B19, RSP-B20 |
| R8 | AC 5 | The build reads the committed file alone and fails with a message that names the file and the field when a figure a view needs is missing from a shown group (a friction cell, a figure of an engine version) or the format is unknown | RSP-B22, RSP-B21 |
| R9 | AC 5 | The opening section links to the section of the friction tables and to the section of the table of engine versions by anchors that match ids; the head description, the Open Graph description and the `llms.txt` line name the new views; the build's existing checks pass | RSP-B33, SBD-B3, SBD-B5, SBD-B6 |
| R10 | AC 5 | Steps and kinds sort as text and versions by their numbers, so the same file gives the same bytes whatever the order of its keys | RSP-B21, RSP-B28 |

## 2. Phases

### Phase 1: The data check and the fixtures

Goal: a build on a file whose shown group lacks a friction cell or an engine version lacks a figure fails with a message that names the file and the field, and the fixtures hold friction and versions.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1, R2, R3, R8 | `site/tests/conftest.py` | AC 1 | Give `_group` an optional keyword `friction` (a map of step to kind to the tuple runs, denominator, events) that writes the group's `friction` in the committed file's shape, with a default of one step `code` and one kind `retries` so every fixture group holds a cell; let each value of the `engines` map of `_data` be a run count or a ready group, so a test can give a version its own friction and figures, keeping the order of the map as the file's `version_order`. Every existing caller passes `_group` and `_data` keywords or the two groups first, so no test pins the signature by position; the fixtures stay valid for `load` | ✓ 2026-12-05 |
| 1.2 | test | R8 | `site/tests/test_stats_page_text.py` | RSP-AC35 | Add `load` cases that each fail with the message `data/run-stats.json: lacks field <path>`: a friction cell of an engine version without `runs`, a step of an engine version whose kinds are not an object, a window without `friction`, an engine version without `finished_without_operator_stop`, and a version of 10 runs or more without `answers_per_run`, while a version of 7 runs without that value loads; add `RSP-AC30` to the comment of `test_the_friction_headline_names_the_kinds_the_file_sums`, beside RSP-AC16 | ✓ 2026-12-05 |
| 1.3 | code | R8 | `site/statspage.py` | | Split `_check_group` so that the fields of the five figures and the group's `friction` (every step an object, every kind an object with whole `denominator`, `events` and `runs`) are required of the two windows and of each engine version, and `machines` and `period` of the two windows only; keep the per-run values, the mean and the median required from 10 runs; call it for each engine version in `check` after the listed-version test, so the existing messages and their order stay; each message is `lacks field <path>` as today. The docstring of the module names the new views | ✓ 2026-12-05 |

### Phase 2: The tables of friction and of engine versions

Goal: the page holds the table of the five figures per engine version, the friction table of every group with its legend and list of links, and the styles for them.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 2.1 | test | R1, R2, R3, R4, R5, R6, R7, R10 | `site/tests/test_stats_page_friction.py` | RSP-AC24, RSP-AC25, RSP-AC26, RSP-AC27, RSP-AC28, RSP-AC29, RSP-AC30, RSP-AC31, RSP-AC32, RSP-AC34 | New file, each test naming its criterion and the `AC <n>` of the task: four friction tables for all runs, the last 20 runs and two versions, with rows and columns as the fixture gives them and no total (AC 1); every cell of the committed file's friction shows its runs, denominator and events as the file holds them, and two steps of one group show their own denominators (AC 1); a step of 10 runs shows a whole percent and a `heat-` class, equal shares in two tables share the class and 60% is no lower than 30% (AC 1); a step of 9 runs in a group of 40, and a group of 9 runs, show counts only with no percent, no `heat-` class and no bar (AC 1, AC 2); a missing pair reads "no counter" and shows no zero, and a group with no friction keeps its table with its one row (AC 1); the version table's rows follow `1.2.0`, `1.9.0`, `1.10.0` and show 8 of 12 with mean and median (AC 2); a version of 7 runs shows "4 of 7" and no percent, interval, bar or tint, and a version of 25 shows its rate and interval, as do 9 and 10 runs, and the pooled windows keep RSP-B5 (AC 2); two files that swap which version is higher differ in digits only in the version table, which holds none of the words better, worse, improving or unchanged and no arrow (AC 2); kind names and the legend's text for retries, killed commands, loops in plan, the sentence on several kinds and no legend entry for an unknown kind (AC 3); every friction cell and version cell prints a number, each table has a caption and `scope` heads, and the markup holds no inline style, script, form, `hidden` or `<details` (AC 3, AC 4); the list of links holds one link per group whose fragment is the id of that group's heading, and two renders of one file, one with its dicts rebuilt in reverse key order, give the same bytes (AC 4) | ✓ 2026-12-05 |
| 2.2 | code | R1, R2, R3, R4, R5, R6, R7, R9, R10 | `site/statspage.py` | | Add: a version key that compares the numbers of a version as numbers (text for a non-numeric part); the table of the five figures per engine version, one row per version in that order, each cell the lines of the existing figure function for that group (`group["runs"] >= THRESHOLD` as `big`), so counts only below 10 runs and the rate, interval and per-run values from 10, with no bar and no class; one friction table for each group in the order all runs, last 20 runs, versions oldest first, under an `h3` with the ids `friction-all-runs`, `friction-last-20-runs`, `friction-engine-<version>`, a caption naming the group and its runs, steps as rows and kinds as columns each sorted as text, a cell holding "<runs> of <denominator> runs" and "<events> events" and, when the denominator is 10 or more, the whole percent and the class `heat-1` to `heat-4` (0 to 9, 10 to 24, 25 to 49, 50 to 100), a missing pair reading "no counter", and an empty group reading "No friction counters in this group"; a legend that gives each kind of the tables that `_kind` puts in words what it counts (BUD-B8, KIL-B14) and says a run with events of several kinds counts in each, a list of links to the group headings above the tables, and the section headings `stats-versions` and `stats-friction`; after the five figures a paragraph with links to those two headings; the new sections after the charts. The existing figure, chart and disclaimer markup, the class names `figure-block` and `stat` and the `<figure` count do not change | ✓ 2026-12-05 |
| 2.3 | code | R2, R6, R7 | `site/assets/site.css` | | Inside the block "Run statistics page": styles for the legend, the list of links, the opening links, a cell's counts and share, the `no counter` cell, and `heat-1` to `heat-4` as a layer of `var(--a-blue)` at a fixed opacity of 0.12, 0.24, 0.38 and 0.52 behind the cell's text; every colour is a `var(--…)` reference and no value is a literal colour, so `test_the_styles_set_colours_by_tokens_only` passes and the page reads in light and dark | ✓ 2026-12-05 |

### Phase 3: The page inside the site build

Goal: the built site passes its checks with the new anchors, the head text and the `llms.txt` line name the new views, and the page's site tests count them.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 3.1 | test | R8, R9, R7 | `site/tests/test_stats_page_site.py` | RSP-AC33, RSP-AC35 | Change `test_every_figure_and_table_is_in_the_markup_with_no_script` to count tables from the committed file (the two charts' tables, one friction table for each of the two windows and each engine version, and the table of engine versions) and keep its `<figure`, `figure-block`, `hidden` and `<details` checks; add tests that carry the `AC <n>`: every `href="#…"` of the built page matches an id of the page and the opening section links to `stats-friction` and `stats-versions` (AC 5); the description, the Open Graph description of `stats/index.html` and the `llms.txt` line name friction by step and kind and the engine versions (AC 5); a build whose data file lacks the friction of an engine version, or a figure of one, exits with status 1 and prints `site: data/run-stats.json: lacks field <path>` (AC 5); the built page's inline styles are still only `--n:<int>;--d:<int>` with the new tables present (AC 3) | ✓ 2026-12-05 |
| 3.2 | docs | R9 | `site/stats/index.html` | | Make the description and the Open Graph description say that the page also shows friction by step and kind and the five figures for each engine version, with n on every figure and counts only below 10 runs | ✓ 2026-12-05 |
| 3.3 | docs | R9 | `site/llms.txt` | | Make the line of the statistics page say that an agent finds, besides all runs and the last 20 runs, friction by step and kind and the five figures per engine version, with counts and denominators | ✓ 2026-12-05 |

## 3. Verification

- `python -m pytest site/tests`
- `ruff check site/statspage.py site/build.py site/tests`
- `mypy site/statspage.py`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `site/tests/test_stats_page_friction.py` | `python -m pytest site/tests` |
| AC 2 | `site/tests/test_stats_page_friction.py` | `python -m pytest site/tests` |
| AC 3 | `site/tests/test_stats_page_friction.py` | `python -m pytest site/tests` |
| AC 4 | `site/tests/test_stats_page_friction.py` | `python -m pytest site/tests` |
| AC 5 | `site/tests/test_stats_page_site.py` | `python -m pytest site/tests` |

## 4. Docs to update

- `site/stats/index.html`: its description and Open Graph description say the page covers "all runs and the last 20 runs" only; the page now also shows friction by step and kind and the five figures per engine version.
- `site/llms.txt`: the line that lists the page says the same and must name the new views (`.claude/rules/site.md`).
