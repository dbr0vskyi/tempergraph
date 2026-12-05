A visitor sees where friction concentrates by step and kind and how the headline measures differ per engine version, with n on every figure (issue: #461; needs #459 and #460)

Ready once `ss1` and `ss2` have landed (2026-12-05). Slot 1, right after `ss2`, ahead of `q5`. Site work only. Owner decisions of 2026-12-05 (D44, `HANDOVER.md`): a version with fewer than 10 runs shows counts only, never a rate; rates and intervals only for pooled windows; thread ids may be shown; a figure that is not improving is shown as prominently as the others.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

## The need

The owner asked for "heatmap of where friction is, metrics per version". A visitor of the statistics page (`ss2`) needs to see which steps of a run cause the most friction, and whether the headline measures differ between engine versions, without being led to read an effect out of a handful of runs. The figures come from the committed data file of `ss1`.

## Measured

On 2026-12-05, stats branch `29c99b76` and the prototype of 2026-12-04:

- 266 rows, 76 threads; 12 engine versions and 8 workflow versions occur; most versions hold 2 to 7 threads; one engine version with one workflow version holds 30 of 65 prototype threads. Engine and workflow versions moved together, so their effects cannot be separated.
- The prototype's friction kinds: failed checks, retries, trips back out of a step, escalations, pauses and killed commands, over 18 steps; the kinds overlap, so a total is a ranking and not an event count. Trips back into a step and the split of retries by cause are lower bounds (61 of 82 trips back are known).
- The prototype's per-version view prints a bar per version with its n; 8 of its threads changed version between segments and count under the version of their first segment.
- The statistics page of `ss2` shows five headline figures for "all runs" and "last 20 runs"; the data file of `ss1` holds friction per step and kind and each headline measure per engine version, per workflow version and per window.

## Acceptance criteria

1. The page shows friction by step and kind, per run that reached the step, for "all runs", "last 20 runs" and one chosen engine version; every cell shows its count and the number of runs that reached the step, and the cell values equal the data file's.
2. The page shows the headline measures (finished without operator stop, operator answers per run, cost per run) per engine version, with n on every figure. A version with fewer than 10 runs shows counts only ("4 of 7"): no rate, no bar length, no colour intensity; a fixture with a version of 7 runs and one of 25 proves both displays. Pooled windows show rates with their interval.
3. No meaning is carried by colour alone: every cell and bar prints its number; a legend or a label states what each kind is; every view has a table behind it with the same numbers; the page reads in light and dark.
4. Every view and table is readable with the site's script switched off: the choice of one version either works by a link or form with no script, or all versions' tables are on the page; no content exists only behind script. No request goes to another host.
5. The build uses the committed data file only, fails with a message when a figure the views need is missing or the `format` is unknown, and passes its existing checks (links, anchors, SEO metadata, the `llms.txt` listing); the views are reachable from the page of `ss2` by an anchor or a link.

Version numbers and change-note ids are assigned at merge; stamps and generated files are not edited by hand. Verification is the site build and the tests the run adds over fixture data files. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. The full engine suite is not a verification command of this run.

## Proposed design (not binding)

- A heatmap as a table whose cells carry the number and one accent in steps of tint (the site's `--t-*` tokens), steps in rows and kinds in columns, drawn at build time; small multiples per version as inline SVG with the n printed; the version choice as one section per version, or links to anchors.
- A cell shows a per-run rate only where 10 or more runs reached the step in that view, and counts otherwise (the same rule as the versions).
- A comparison of two versions is left out: most versions hold 2 to 7 runs and a comparison would mostly show noise.

## Out of scope

The aggregate (`ss1`) and the headline page (`ss2`); a per-workflow-version view; a trend over runs; a per-machine split; a per-run table; the engine verb (`ss4`); friction measures the published rows do not hold.

Likely files: `site/build.py`, `site/stats/index.html` (or a section of it), `site/assets/site.css` (additions only), the test file of the page's builder and fixture data files; the data file is read, not edited (a missing figure is a finding for `ss1`, not edited here).

Must not run beside: the same files as `ss2`: a request that edits `site/` or the stats pipeline document (only `ss1` and `ss2`, which run before it, one at a time). `rel1` leaves the site alone; the operator's release step edits `site/blog/releases.json` at merge: not while this run is live. May run beside an engine-only request in slot 2 and beside a package-only run, by files. Expected lane: standard.

After it lands:

- The first deploy is read once by the operator (heatmap, per-version views, light and dark, script off) and what is seen is stated on the issue.
- Whether the views invite a reading the data does not support (a per-version difference at fewer than 10 runs) is stated on the issue after the next 10 runs.

Order: slot 1, after `ss2`, ahead of `q5`.
