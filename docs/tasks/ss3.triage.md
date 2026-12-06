# Triage: ss3

## Task

`batch-queue/tasks/ss3-site-friction-and-versions.md` (issue #461): the statistics page of the site shows where friction concentrates by step and kind, and how the headline measures differ per engine version, with n on every figure.

## Acceptance criteria

1. The page shows friction by step and kind, per run that reached the step, for "all runs", "last 20 runs" and one chosen engine version; every cell shows its count and the number of runs that reached the step, and the cell values equal the data file's.
2. The page shows the headline measures (finished without operator stop, operator answers per run, cost per run) per engine version, with n on every figure. A version with fewer than 10 runs shows counts only ("4 of 7"): no rate, no bar length, no colour intensity; a fixture with a version of 7 runs and one of 25 proves both displays. Pooled windows show rates with their interval.
3. No meaning is carried by colour alone: every cell and bar prints its number; a legend or a label states what each kind is; every view has a table behind it with the same numbers; the page reads in light and dark.
4. Every view and table is readable with the site's script switched off: the choice of one version either works by a link or form with no script, or all versions' tables are on the page; no content exists only behind script. No request goes to another host.
5. The build uses the committed data file only, fails with a message when a figure the views need is missing or the `format` is unknown, and passes its existing checks (links, anchors, SEO metadata, the `llms.txt` listing); the views are reachable from the page of `ss2` by an anchor or a link.

## Intent

- Goal: a visitor sees which steps of the project's own runs cause the most friction and whether the headline measures differ between engine versions, without being led to read an effect out of a handful of runs.
- In scope: a friction heatmap (step by kind) for all runs, the last 20 runs and one chosen engine version; per-engine-version headline measures with n; the counts-only rule below 10 runs; tables behind every view; no-script reading; a build that fails on a missing figure; a link from the `ss2` page.
- Out of scope: the aggregate (`ss1`) and the headline page (`ss2`); a per-workflow-version view; a trend over runs; a per-machine split; a per-run table; the engine verb (`ss4`); friction measures the published rows do not hold; a comparison of two versions; editing the data file.
- Assumptions:
  - A1: the data file already holds friction per step and kind for every group, engine-version groups included (`site/data/run-stats.json`, `friction` beside `by_step`), so no `ss1` change is needed. If wrong: a missing figure is a finding for `ss1` and the build fails with a message, as criterion 5 says.
  - A2: the views are added to the page that `site/statspage.py` renders into `stats/` and are not a new page. If wrong: the new page needs its own head metadata, an `llms.txt` line and a sitemap entry.
  - A3: the 10-run threshold is `THRESHOLD` of `site/statspage.py` and RSP-B4 counts it by runs of the group. If wrong: the per-version rule is written twice, with two thresholds.
  - A4: a run counts under the versions of its first segment (ADR `a-run-is-a-thread-counted-under-the-versions-of-its-first-segment`), so a per-version cell counts whole runs. If wrong: the n shown per version would not add up to all runs.
  - A5: the owner decisions of D44 stand (counts only below 10 runs, rates only for pooled windows, thread ids may be shown, a figure that is not improving is shown as prominently as the others). If wrong: the display rules in the specs change.

## Existing documents

- `plugins/tempergraph/docs/specs/run-statistics-page.spec.md` (RSP): the page for all runs and the last 20 runs; five figures with counts only below 10 runs (RSP-B3 to RSP-B6); a table behind every chart (RSP-B16); no meaning by colour alone (RSP-B17); colour tokens (RSP-B18); no request to another host (RSP-B19); no script needed (RSP-B20); data file only (RSP-B21); bad file fails (RSP-B22). It shows friction only as one total (RSP-B3) and shows per-version runs only as numbers in the disclaimer (RSP-B12). It states no friction by step and kind, no per-version headline measures and no way to choose a version.
- `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md` (RSA): the groups of all runs, the last 20 runs and each engine and workflow version (RSA-B8); count and denominator on every figure (RSA-B9); friction per step and kind with runs, denominator and events (RSA-B13); the first segment decides a run's version (RSA-B5).
- `plugins/tempergraph/docs/specs/site-build.spec.md` (SBD): placeholder, link, fragment, third-party resource, search metadata and `llms.txt` checks, and a failed build (SBD-B1 to SBD-B7).
- `plugins/tempergraph/docs/adr/a-run-is-a-thread-counted-under-the-versions-of-its-first-segment.adr.md`: accepted; a per-version cell counts whole runs and the cells add up to all runs. The criteria agree with it, so no decision is needed.
- `.claude/rules/site.md`: how site changes keep metadata, `llms.txt` and anchors true.
- Code: `site/statspage.py` (`check`, `render`, the `THRESHOLD` rule, `_kind`), `site/build.py` (fills the `<!-- stats: page -->` marker), `site/tests/test_stats_page_*.py`, `site/data/run-stats.json`.

## Uncertainties

- U1 scope: does a heatmap cell in a view with 10 or more runs at the step show a per-run rate or colour intensity, or counts only? Criterion 1 asks for count and n on every cell, and the proposed design (not binding) adds a rate only from 10 runs at the step. Shapes which behaviours are written and what a fixture proves. Route: docs
- U2 limits: is the 10-run threshold of a friction cell counted by the runs that reached that step, or by the runs of the view? Criterion 2 states it for versions and the design for steps. A step reached by 4 runs in a group of 81 is the case. Shapes the cell rule. Route: docs
- U3 data: does the data file hold friction per step and kind, and the three headline measures, for every engine-version group with the keys the page would read? Shapes whether a field is missing and criterion 5 fails. Route: code
- U4 terms: "cost per run" and "operator answers per run" below 10 runs. RSP-B3 shows cost as measured runs against runs and answers as a total against runs. Which counts does a version of 7 runs show? Shapes the per-version behaviours. Route: docs
- U5 actors: how is "one chosen engine version" chosen with no script, by a link or form, or by one table or section per version? Criterion 4 allows both. Shapes the markup and the anchors. Route: docs
- U6 existing behaviour: how do the kinds of the file (`retries`, `loops:*`, `command_killed`) appear in columns, given that kinds overlap and a total is a ranking, and does a version's kind set differ from the others'? Shapes the legend and the columns. Route: code
- U7 failures: what does a view show for a step or kind with no cell, for a version with no runs, or for a null measure? RSP-B8 states a null as "not measured" for a group's value. Detail of the empty cases. Route: plan
- U8 names: the anchors and link text by which the views are reached from the `ss2` page. Detail. Route: plan
- U9 existing behaviour: which of the existing `llms.txt` and header checks need a change when views are added to an existing page? Probably none. Detail. Route: plan

## Gaps

- G1 spec update: friction by step and kind per group, with count and runs that reached the step, as a heatmap with a table behind it. Owner spec `plugins/tempergraph/docs/specs/run-statistics-page.spec.md` (the page's views); the aggregate's RSA-B13 states the data. Searched `docs/specs` and the page spec for "friction", "step", "heatmap": the page spec has only the friction total of RSP-B3. Findable
- G2 spec update: the headline measures per engine version with n, counts only below 10 runs, rates with their interval in pooled windows. Owner spec `plugins/tempergraph/docs/specs/run-statistics-page.spec.md`. Searched for "engine version" and "per version": RSP-B12 states per-version run counts in the disclaimer only. Findable
- G3 spec update: the choice of one engine version with no script (link, form or all tables on the page), and reaching the views from the page by an anchor. Owner spec `plugins/tempergraph/docs/specs/run-statistics-page.spec.md`. Searched for "choose", "anchor", "link": RSP-B20 states that figures and tables need no script and nothing about a choice. Findable
- G4 spec update: the cell rule of a view, that a count and the runs that reached the step are shown and that a per-run rate depends on the number of runs. Owner spec `plugins/tempergraph/docs/specs/run-statistics-page.spec.md`, beside RSP-B4 (groups only). Searched for "cell", "fewer than 10": RSP-B4 covers a group's figures. Findable
- G5 existing behaviour: the page names the friction kinds of the file in plain words and shows an unknown kind as the file has it (`_kind` in `site/statspage.py`), and the page's data check lists fields (`_check_group`). No spec states the wording. Owner spec `plugins/tempergraph/docs/specs/run-statistics-page.spec.md`. Searched `docs/specs` for "kinds_summed" and "command_killed": nothing in the page spec. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
