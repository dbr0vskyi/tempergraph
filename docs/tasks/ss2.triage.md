# Triage: ss2

## Task

`batch-queue/tasks/ss2-site-run-statistics-page.md` (issue #460, needs #459, related #461): a statistics page on the project site that shows, from the committed data file `site/data/run-stats.json`, how often runs finished without operator answers and whether that is improving, marked as real but demonstrative. Site work only.

## Acceptance criteria

1. The page's first section, before any chart or table, shows five figures, each with its count and its denominator, for "all runs" and for "last 20 runs": finished without operator stop; runs with no operator answer; operator answers per run; friction events per run; cost and time per run. Every value equals the one in the data file. A window or a version with fewer than 10 runs shows counts only ("4 of 7"), never a rate or an interval; a fixture with a window of 7 runs proves it.
2. A disclaimer is in the same first section, above the figures and not in a footnote: the figures are real, computed from the published run records, and demonstrative; they are this project's own development runs; the number of machines, runs and runs per version are stated from the data; and an orchestrating agent, not a person, answered the pauses, so "human in the loop" is measured as operator answers. A "not measured yet" list names, each with its reason, hand fixes at landing, a person's share of answers and lines changed. The page names the stats-branch commit and period it was built from.
3. A figure that is not improving is shown like the others: two fixture data files, one where the last 20 runs are better than all runs and one where they are worse, produce the same markup and the same emphasis for every figure; no figure is hidden, softened or reordered because of its direction.
4. Behind every chart is a table of the same numbers; no meaning is carried by colour alone (each mark also carries its number or a label); the page reads in light and dark through the site's tokens; it makes no request to another host and every figure and table is readable with the site's script switched off.
5. The page is built offline from the committed data file only and fails the build, with a message, when the file is missing, has an unknown `format`, or lacks a field the page needs. The build's existing checks (links, anchors, SEO metadata, the `llms.txt` listing) pass; the page is linked from the site's navigation and listed in `llms.txt`.

## Intent

- Goal: a visitor sees in one screen how much supervision tempergraph's own runs need and whether that falls, with an honest statement of how little data stands behind it.
- In scope: a new site page `site/stats/` built by `site/build.py` from `site/data/run-stats.json`; first-section disclaimer and five figures for two windows; charts with tables behind them; a "not measured yet" list; navigation link and `llms.txt` line; builder tests over fixture data files.
- Out of scope: the aggregate itself (`ss1`); friction by step and kind and per-version views (`ss3`); an engine verb (`ss4`); estimating hand fixes, a person's share of answers or lines changed; trend over runs; per-machine split; the announcing blog post; a per-run table; a home page tile (optional, left to a later request); any engine or package change; editing `site/data/run-stats.json`.
- Assumptions:
  - A1: the data file (`format` name `tempergraph-run-stats`, version 2) already holds every figure the page needs for `all_runs` and `last_20_runs`, with `counts_only` and `min_runs_for_rate` giving the threshold. If wrong: an `ss1` change is needed, which the task rules out, and the run stops for the owner.
  - A2: the page is a new top-level site page with its own nav key, in the way of `temperspec/` and `build-a-workflow/`. If wrong: the nav and `llms.txt` placement are redone.
  - A3: the rules for the site are those of `.claude/rules/site.md` (head tags, `llms.txt` line, no third-party resources). If wrong: the page may miss an SEO or agent-facing requirement the build does not check.
  - A4: the "improving" question is answered by showing the two windows side by side, without a verdict word (see U4). If wrong: the page needs a comparison element and criterion 3 is measured on it too.

## Existing documents

- `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md`: defines the data file the page reads: the last-20 window (RSA-B7), groups (RSA-B8), count and denominator of every figure (RSA-B9), the three headline figures (RSA-B10 to RSA-B12), cost and running time (RSA-B14), format and source commit (RSA-B16, RSA-B17). It says nothing about how a site page shows them.
- `.claude/rules/site.md`: the site's rules for a new page (head, `llms.txt`, no third-party resources); not a spec.
- `docs/plans/ss1.plan.md`: the plan of the aggregate and its pipeline; `site/tools/run_stats.py` and `site/tests/test_run_stats.py` hold the generator and its tests.
- No spec or decision record covers `site/build.py`, the site's build checks or any site page. No spec is marked `Kind: architecture`, so there is no Architectural behaviours section.

## Uncertainties

- U1 terms: "friction events per run" and "cost and time per run" are shown as which statistic (mean, median, or both), with which count? The data holds `per_run` with `runs_with_events`, and `mean`, `median` and `measured` for cost and running time (cost measured on 50 of 79 runs). Shapes which figures and denominators the page states. Route: docs
- U2 data: the disclaimer says an orchestrating agent answered every pause, but the aggregate's fields read so far (`by_last_exit`, `answers`, `friction`, `source`) show no `decided_by` or caller split. Is the claim stated from a field of the file, or fixed text? Shapes whether the page asserts a fact the data does not hold, against "from the data". Route: code
- U3 limits: criterion 1 says "never a rate or an interval", yet the data holds no interval that was found. Does the page show any interval for a pooled window of 10 or more runs, or only rates? Shapes which figures carry an interval and what fields the page needs. Route: code
- U4 goal: the goal asks "whether that is improving", while criterion 3 forbids emphasis by direction. Does the page state a difference between "last 20" and "all runs" (a delta or a word such as better, worse), or only show both windows side by side? Shapes the first section's markup. Route: owner
- U5 limits: is the threshold taken from the file's `counts_only` flag, from `min_runs_for_rate` (10), or both, and which wins when they disagree? Detail: both are in the file and the plan can settle it. Route: plan
- U6 data: "runs per version" in the disclaimer: engine versions, workflow versions, or both (the file holds both groups and a `version_order`)? Detail of the disclaimer wording. Route: plan
- U7 failures: which fields count as "a field the page needs" for the build failure, and what the message says. Detail of the builder. Route: plan
- U8 limits: charts: which figures get a chart and of what kind, and whether the first-section tiles are the only place the five figures appear. Detail of the page layout. Route: plan

## Gaps

- G1 spec gap: a site statistics page: which figures it shows from the aggregate, the counts-only rule below 10 runs, equal treatment of every direction, the disclaimer and "not measured yet" content, the build failures on a bad data file. No site spec exists; searched `docs/specs/`, `plugins/*/docs/specs/` and `.tempergraph/capabilities.md` for "site", "page", "statistics page": only `run-statistics-aggregate.spec.md` (the file, not its page) and `cli-help.spec.md` (a mention of the CLI reference). Owner of the mechanism: none yet; a new spec for the site's pages, next to `run-statistics-aggregate.spec.md`'s RSA-B7, RSA-B9 and RSA-B16. Findable
- G2 existing behaviour: the site build's checks (placeholders, links and fragments, no third-party resource, SEO metadata, `llms.txt` listing) in `site/build.py` (`check()`, `seo()`) that the new page must pass. Searched specs and decisions for "site/build.py", "llms.txt", "canonical": only plans `ss1.plan.md` and `g1.plan.md`; `.claude/rules/site.md` states them as a rule, not a spec. Owner: the same site spec as G1. Findable

## Owner decisions

- U4: Does the page state a difference between the last 20 runs and all runs, or only show both side by side?
  - Options: a) show both windows side by side with the same markup and no verdict or delta word; b) add a neutral delta (for example "+0.6 answers per run") for every figure, in the same markup whatever its sign; c) add a verdict word (better, same, worse) for every figure
  - Default: a
  - If wrong: the page does not answer "is it improving" in words, and a later request adds a delta; the first-section markup then changes

## Route

- Deliver: code
- Route: discovery
