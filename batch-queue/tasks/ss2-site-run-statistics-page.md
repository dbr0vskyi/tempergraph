A visitor of the site sees in one screen how often runs finished without operator answers and whether that is improving, with the figures marked as real but demonstrative (issue: #460; needs #459; related #461)

Ready once `ss1` has landed (2026-12-05). Slot 1, right after `ss1`, ahead of `q5`. Site work only; no change to the engine or a package. Owner decisions of 2026-12-05 (D44, `HANDOVER.md`): a version with fewer than 10 runs shows counts only (for example "4 of 7"), never a rate; rates and intervals only for pooled windows ("last 20 runs", "all runs"); thread ids may be shown; a figure that is not improving is shown as prominently as the others.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

## The need

Visitors of the site cannot see whether tempergraph's own runs need less supervision over time. The owner's goal (2026-12-05): "show users of tempergraph that improvement is real or at least we have all the stats to see how much orchestration/babysitting/human in the loop rate we have, also maybe heatmap of where friction is, metrics per version etc. But with disclaimer that number is real but demonstrative as number of runs per session is still low". The figures come from the committed data file of `ss1`; the site build reads nothing else.

## Measured

On 2026-12-05, trunk `site/build.py` (567 lines, standard library only), stats branch `29c99b76`:

- The site has no statistics page; its only counts are the build-time `{stat:...}` tiles on the home page (engine, releases, specs, ADRs, tests, packages). Nav links are in `site/_partials/header.html` (keys build, temperspec, docs, blog).
- The build's checks (`check()` and `seo()`): no unfilled placeholder; every local link and fragment resolves; no script, image, link, iframe or source from another host; every indexable page has title, description, canonical, `og:title`, `og:description`, `og:url`; every page outside blog posts and CLI verb pages is listed in `site/llms.txt`. The pages job builds on pull requests and deploys on a push to `main` for paths under `site/`.
- Tokens for light and dark exist (`--surface`, `--ink`, `--line`, four accents, tints `--t-*`) with `.stats/.stat` tiles, `.status` tables and `.table-wrap`. `site/assets/site.js` is 7,812 bytes and its first line says the pages read fully without it. Inline SVG with `role="img"` and `aria-labelledby` is already used on the home page.
- The prototype's headline numbers (65 threads, built 2026-12-04): finished without operator stop 47 of 65 (all runs), 13 of the first 20, 17 of the last 20; no operator answer 15 of 65, 2 of the first 20, 5 of the last 20; answers per run 2.2 over all, 2.2 for the first 20, 2.8 for the last 20 (not improving); 142 answers, all from an orchestrating agent (`decided_by` agent on every one); `person_wait_s` null on all rows.

## Acceptance criteria

1. The page's first section, before any chart or table, shows five figures, each with its count and its denominator, for "all runs" and for "last 20 runs": finished without operator stop; runs with no operator answer; operator answers per run; friction events per run; cost and time per run. Every value equals the one in the data file. A window or a version with fewer than 10 runs shows counts only ("4 of 7"), never a rate or an interval; a fixture with a window of 7 runs proves it.
2. A disclaimer is in the same first section, above the figures and not in a footnote: the figures are real, computed from the published run records, and demonstrative; they are this project's own development runs; the number of machines, runs and runs per version are stated from the data; and an orchestrating agent, not a person, answered the pauses, so "human in the loop" is measured as operator answers. A "not measured yet" list names, each with its reason, hand fixes at landing, a person's share of answers and lines changed. The page names the stats-branch commit and period it was built from.
3. A figure that is not improving is shown like the others: two fixture data files, one where the last 20 runs are better than all runs and one where they are worse, produce the same markup and the same emphasis for every figure; no figure is hidden, softened or reordered because of its direction.
4. Behind every chart is a table of the same numbers; no meaning is carried by colour alone (each mark also carries its number or a label); the page reads in light and dark through the site's tokens; it makes no request to another host and every figure and table is readable with the site's script switched off.
5. The page is built offline from the committed data file only and fails the build, with a message, when the file is missing, has an unknown `format`, or lacks a field the page needs. The build's existing checks (links, anchors, SEO metadata, the `llms.txt` listing) pass; the page is linked from the site's navigation and listed in `llms.txt`.

Version numbers and change-note ids are assigned at merge; stamps and generated files are not edited by hand. Verification is the site build itself (`python site/build.py --out <folder>`) and the tests the run adds for the page's builder over fixture data files. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. The full engine suite is not a verification command of this run.

## Proposed design (not binding)

- A new page `site/stats/index.html` with its own section key; one filler in `site/build.py` that reads `site/data/run-stats.json` and writes the figures, inline SVG for the charts and a `<details>` table under each; no change to `site.js` (a page-specific enhancement may be added later, the page reads without it).
- Tiles from the existing `.stats/.stat` component, one pair (all, last 20) per figure; the first section holds the disclaimer and the tiles; the "not measured yet" list and a short "how to read this" follow.
- Thread ids are not needed on this page (aggregates carry none); a per-run table, if wanted, is a later request.
- A home page tile linking to the page is optional and may be left to a later request.

## Out of scope

The aggregate itself (`ss1`); friction by step and kind and the per-version views (`ss3`); an engine verb (`ss4`); the measures that no published row holds (hand fixes at landing, a person's share of answers, lines changed): the page lists them as not measured and does not estimate them; a trend over runs (rolling windows); a per-machine split; the blog post that announces the page.

Likely files: `site/build.py`, `site/stats/index.html` (new), `site/_partials/header.html`, `site/llms.txt`, `site/assets/site.css` (additions only), the test file of the page's builder and its fixture data files, the stats pipeline document of `ss1`; `site/data/run-stats.json` is read, not edited.

Must not run beside: a request that edits `site/` (`site/build.py`, `site/_partials/`, `site/assets/site.css`, `site/llms.txt`), the stats pipeline document or the script of `ss1`: of the queued requests only `ss1` and `ss3`, which run one at a time in the order `ss1`, `ss2`, `ss3`. `rel1` edits `.github/` and leaves the site alone, but this run does not run beside it if it has to edit `.github/workflows/pages.yml`. The operator's release step edits `site/blog/releases.json` at merge: not while this run is live. May run beside an engine-only request in slot 2 and beside a package-only run, by files. Expected lane: standard.

After it lands:

- The stage merge to `main` is what deploys the page; the page's first deploy is read once by the operator (the first screen, light and dark, with the script off) and what is seen is stated on the issue.
- The operator's landing steps (publish the stats branch, then regenerate and commit the aggregate with the landing) are followed; the page's "built from" line names the commit.

Order: slot 1, after `ss1`, ahead of `q5`; then `ss3`.
