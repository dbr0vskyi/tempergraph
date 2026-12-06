# Hand-off: ss2

## Problem

The project site has no page that shows how much supervision the project's own runs needed, and no spec describes such a page or the checks the site build puts on every page. This discovery states the page (what it shows from the committed data file of the run statistics aggregate, when it shows counts only, how it treats both windows alike, what its disclaimer says, how a bad data file fails the build) and the build checks the page must pass, so that the plan can design the builder, the page and its tests from them.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/run-statistics-page.spec.md` (RSP-B1 to RSP-B23, RSP-AC1 to RSP-AC23). The counts-only rule is RSP-B4, equal treatment of every direction RSP-B9 and RSP-B10, the disclaimer RSP-B11 to RSP-B13, the not-measured list RSP-B14 and the build failure on a bad data file RSP-B22.
- G2: `plugins/tempergraph/docs/specs/site-build.spec.md` (SBD-B1 to SBD-B7, SBD-AC1 to SBD-AC7): the checks of `check()` and `seo()` and the exit status of `main()` in `site/build.py`, extracted with evidence `read` (no test exists for them). Criterion 5's "the existing checks pass" and "listed in `llms.txt`" are cases of SBD-B1 to SBD-B6 for the new page, so no behaviour of the page repeats them.

## Uncertainties closed

- U1: Assumed: the page shows each statistic the data file holds for a figure, so cost and running time each show their mean and their median with the runs measured against the runs (RSA-B14), friction shows its events per run beside the events and the runs they come from (`site/tools/run-stats-counting-rules.md` line 46, `site/data/run-stats.json` lines 335-349) and answers show their per-run value beside the total and the runs (RSA-B12); no file says which statistic leads, and RSP-B4 decides when per-run values are shown at all. If wrong: the owner wants one statistic for a figure (the median alone, for example): RSP-B6 and RSP-AC6 lose a number and the tile of that figure changes in every group alike, with no other behaviour moved.
- U2: Answered: criterion 2 (`batch-queue/tasks/ss2-site-run-statistics-page.md` line 23) requires the disclaimer to say that an orchestrating agent, not a person, answered the pauses, and the data file holds no field for who answered (the top-level and group keys of `site/data/run-stats.json`, lines 2-4443, hold no caller, `decided_by` or person count; `site/tools/run_stats.py` line 459 reads a caller's kind only to drop the engine's answers; `site/tools/run-stats-counting-rules.md` lines 50-52), so RSP-B13 states the sentence as the project's own words about its runs and not as a figure of the file, and RSP-B14 keeps a person's share of answers on the not-measured list. Assumed: the sentence is true of the runs the page shows (the prototype's measurement of 2026-12-04, task line 18, found an agent on every answer). If wrong: a person answered some pauses and the page asserts what its data cannot confirm; the owner softens RSP-B13 or asks for a caller-kind split in the aggregate, which this task rules out.
- U3: Answered: decision 1 of D44 (`batch-queue/HANDOVER.md` line 350) allows rates and intervals for pooled windows only, and `batch-queue/tasks/ss1-aggregate-from-published-rows.md` line 39 names the interval, a 90% Wilson interval, and leaves the display rule to the page, while the data file holds neither a rate nor an interval (`site/tools/run-stats-counting-rules.md` line 41, `site/tools/run_stats.py` lines 538-600), so the page computes both from a count and a denominator for a group of 10 runs or more (RSP-B5) and shows counts only below 10 (RSP-B4). Assumed: only the two shares (runs that finished without an operator's stop, runs with no operator answer) carry a rate and an interval, because no file gives an interval method for a per-run figure, and the interval is the Wilson score interval at 90% confidence in whole percents. If wrong: the owner wants no interval, or one on more figures: RSP-B5 and RSP-AC5 lose it or gain figures, and neither the data file nor any other behaviour changes.
- U4: Owner: a) both windows are shown side by side with the same markup, with no delta and no verdict word. This attempt could not open the answers file of the pause (it lies in the main checkout, outside this working directory, and its read was denied), so the option is the one the previous attempt's hand-off recorded as the owner's answer (an agent caller, the reason `request`); the triage note's default for U4 is also a (`docs/tasks/ss2.triage.md` lines 51-54, `.tempergraph/question_list.json` lines 2-13), so the specs are the same whichever of the two holds. The reason recorded for it is that the last 20 runs are part of all runs and the samples are small, so a stated difference or a verdict would claim more than the figures support, and the reader sees both numbers with their counts and denominators. RSP-B2, RSP-B9 and RSP-B10 state it.

## Changed documents

- `plugins/tempergraph/docs/specs/site-build.spec.md`: new
- `plugins/tempergraph/docs/specs/run-statistics-page.spec.md`: new
- `plugins/tempergraph/docs/specs/overview.spec.md`: two component lines added (SBD, RSP), which the spec rule and the engine suite's test that the overview names every spec require; the file stood within 3 bytes of its 30,720-byte budget, so the tails of four other entries (the workflow change report, the review repeats, the engine identity and the cause bindings) were cut to pay for them, a collateral edit reported here

## Decisions

- U4: answered a (both windows side by side with the same markup, no delta and no verdict word), as the previous attempt recorded it; the default is a as well, and the provenance is under Uncertainties closed
- Both new specs sit in `plugins/tempergraph/docs/specs/` beside the aggregate's, as the triage note advised; the engine suite requires the overview to name each spec of that folder by path
- The page is served at `stats/` and its header link is part of every page's navigation (RSP-B23), as the task's scope states
- The 10-run threshold is written once, in RSP-B4, as the page's own rule (the earlier hand-off for the aggregate left it to the page); the file's own flag and constant are left to the plan (U5)

## Inferred behaviours

- SBD-B1 to SBD-B7: read in `site/build.py` (lines 482-484 for the placeholders, 486-514 for links, fragments and other hosts, 424-455 for the metadata and the `llms.txt` listing, 552-563 for the exit status); no test pins them, and the task asks only that the page pass them
- RSP-B4 (no per-run value, mean or median below 10 runs): counts only read literally from criterion 1; the file flags such a group in `counts_only` (`site/tools/run_stats.py` lines 357 and 580, `site/tests/test_run_stats.py` lines 682-689)
- RSP-B5 (the rate and the Wilson score interval from 10 runs): decision 1 of D44 (`batch-queue/HANDOVER.md` line 350) and `batch-queue/tasks/ss1-aggregate-from-published-rows.md` line 39; the criteria forbid both below 10 runs and say no more
- RSP-B6 (per-run values from 10 runs): the values the data file holds (`site/tools/run-stats-counting-rules.md` lines 44-47), shown beside the counts of criterion 1
- RSP-B8 (a value of no measured run is not a number): the scenario of RSA-B14 for a group with no measured run, and the rule of the overview that unmeasured is never zero

## Open questions

- None

## Left to the plan

- U5 (Detail): which of the file's `counts_only` flag, its `min_runs_for_rate` and the group's `runs` the builder reads for RSP-B4, and what it does when they disagree; the generator writes both from one constant (`site/tools/run_stats.py` lines 357, 580, 625), so only a hand-edited or foreign file can differ. The spec states the rule as fewer than 10 runs.
- U6 (Detail): the wording and layout of the runs per version in the disclaimer; RSP-B12 asks for each engine version and each workflow version that the data file groups (11 and 8 in the committed file), counted under the versions of a run's first segment (`plugins/tempergraph/docs/adr/a-run-is-a-thread-counted-under-the-versions-of-its-first-segment.adr.md`).
- U7 (Detail): the fields the builder reads and so requires (RSP-B22 says "a field the page shows"), what it does with a file that is not valid JSON or whose field has the wrong type, and the wording of each message; a problem of the build is a line it prints with the prefix `site:` (`site/build.py` lines 138 and 559).
- U8 (Detail): which figures get a chart and of what kind, and whether the first-section tiles are the only place of the five figures; RSP-B16 to RSP-B20 hold for any chart the plan picks, and the spec requires none.
- The display precision and units of every number (per-run values, cost in dollars, running time in hours and minutes) and the rounding of a rate and of the interval's ends to a whole percent; RSP-B7 only bounds them.
- A file the generator would not write can hold a null `period` (an empty group, `site/tools/run_stats.py` line 583) or no source commit (RSA-B17): whether the page then fails the build or says so.
- A window of fewer than 20 runs is every run (RSA-B7), so both groups then hold the same numbers: how the page labels it.
- The head of the page: the order of its meta attributes must match the regexes of the SEO check (`site/build.py` lines 419-421 and 439), `<!-- include: head -->` is required by the site rules and checked by no code, and a `tg-section` key that equals a `data-key` of the header marks the current page; also the key and label of the header link, the line in `site/llms.txt`, and whether the footer lists the page (RSP-B23 asks only for the header).
- The build reads HTML only (`site/build.py` lines 474-515): an addition to `site/assets/site.css` that loads another host passes the build and breaks RSP-B19, so the page's tests read the added styles too; and any text with `{{` (a code sample, a script) fails SBD-B1.
- A protocol-relative address (`//host/file.js`) is not seen as another host by SBD-B4: the build reads it as the site path `/file.js` (`site/build.py` lines 489-502), so it fails only as a link to no file, or passes when that path exists on the site. RSP-B19 still forbids it, so a test of the page reads its addresses itself. A link on the page also takes `{root}` or `{site}` in its address, as the other pages write it, so that the page builds under any site URL.
- Charts need accessible names; the home page uses `role="img"` with `aria-labelledby` (`site/index.html` lines 58 and 228).
- Tests: builder tests over fixture data files (one with a window of 7 runs for RSP-B4, which is the fixture the task's criterion 1 names; the scenario values of the specs are illustrative and copy neither that fixture nor the committed data file; two files for RSP-B9, one with an unmeasured cost for RSP-B8, bad files for RSP-B22) carry the ids of their criteria. SBD-B1 to SBD-B7 have no test today, and the plan decides which of SBD-AC1 to SBD-AC7 it proves.
- Two builds from one data file give the same bytes and the page holds no time of the build; no criterion asks for it, and the plan decides.
- The aggregate spec lags its file: it does not define `counts_only`, `min_runs_for_rate`, `by_last_exit`, `version_order`, the friction events per run or `runs_with_events` (the counting rules document does); the generator's tests cite criteria 13 to 15 of the aggregate spec, which it does not hold; and RSA-AC5 says the window holds the runs whose first segments ended latest while RSA-B7 and the counting rules say started latest. None is changed here; each is a candidate issue for the owner.
- `site/tools/run-stats-counting-rules.md` line 41 says a page shows no rate for a counts-only group; it stays true beside RSP-B5, and the plan decides whether it also says that the page computes the rate and the interval for the other groups.

## Reach

- `site/tools/run_stats.py` (lines 357, 494-509, 538-630): writes the data file the page reads, including where a null mean, median or period comes from.
- `site/tests/test_run_stats.py` (lines 895-914): reads the committed data file and asserts its format, rule set, source commit and rules document, so a change of the file's shape fails it.
- `site/docsgen.py` (called at `site/build.py` line 525): writes the docs pages that the same `check()` and `seo()` read.
- `.github/workflows/pages.yml` (lines 7-13 and 32-33): runs `python site/build.py` on a pull request or a push under `site/`; the exit status of SBD-B7 fails that job.
- `site/_partials/footer.html` (lines 10-20): lists the site's pages; the page may be added there.
- `site/index.html` (lines 540-548): the `.stats` and `.stat` tiles the page may reuse.

## Reading list

- `plugins/tempergraph/docs/specs/run-statistics-page.spec.md` (RSP-B1 to RSP-B23): the behaviours the plan implements and the criteria its tests carry
- `plugins/tempergraph/docs/specs/site-build.spec.md` (SBD-B1 to SBD-B7): the checks the page must pass and how a problem fails the build
- `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md` (RSA-B3, RSA-B7 to RSA-B14, RSA-B16, RSA-B17): what each figure counts and what the file states about itself
- `site/data/run-stats.json` (lines 1-6, 7-367, 2467-2771, 4410-4443): the shape of a group, of the two windows and of the top level, and real values to build fixtures from
- `site/tools/run-stats-counting-rules.md` (lines 41-52): what each field of the file means, that it holds no rate and no interval, and what the rows do not hold
- `site/tools/run_stats.py` (lines 357, 494-509, 538-630): which fields are written, when a mean or a period is null, and the threshold constant
- `site/tests/test_run_stats.py` (lines 39, 316-326, 450, 682-689, 895-914): the helpers and assertions that fixtures for the page can reuse
- `site/build.py` (lines 64-88, 396-416, 424-567): the page renderer, the placeholder filler, the SEO check, the link check, `build()` and `main()`, where the page's filler and its failure messages go
- `.claude/rules/site.md` (lines 15-23, 53-56): the rules for a new page and the rule against third-party resources
- `site/_partials/header.html` (lines 8-12): the navigation links and their keys
- `site/_partials/head.html` (lines 1-15): the head every page includes, with the stylesheet and the script
- `site/temperspec/index.html` (lines 1-16): a page head in the attribute order the SEO check reads
- `site/llms.txt` (lines 5-10): the form of a line the listing check finds
- `site/assets/site.css` (lines 14-96, 358-377): the colour tokens for light and dark, and the existing `.stats`, `.stat`, `.status` and `.table-wrap` rules
- `site/assets/site.js` (lines 1-5): the script is optional and every page loads it
- `batch-queue/tasks/ss2-site-run-statistics-page.md` (lines 20-35): the criteria and the non-binding design
- `batch-queue/HANDOVER.md` (lines 344-355): decision D44 and the order of the pipeline
- `plugins/tempergraph/docs/adr/a-run-is-a-thread-counted-under-the-versions-of-its-first-segment.adr.md` (lines 9-22): why the runs of the versions add up to all runs, which the disclaimer's runs per version rest on
