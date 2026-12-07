# Run statistics charts

## Purpose

The charts of the run statistics page (`run-statistics-page.spec.md`), drawn from the committed data file: a heat map of friction by step and kind, bars of operator answers, stacked bars of how runs ended and of the decision mix, and one small chart for each figure that follows the versions from oldest to newest. They are drawn in markup and SVG that the build writes, and every mark is placed from a number the file holds.

## Depends on

- `run-statistics-page.spec.md`: the groups, the 10-run threshold, the disclaimer and the tables that every chart stands beside (RSP-B4, RSP-B5, RSP-B24 to RSP-B27, RSP-B37)

## Does not own

- The numbers themselves and how groups are chosen: `run-statistics-aggregate.spec.md`
- The tables, which stay the text view of each chart: `run-statistics-page.spec.md`

## Behaviours

### RSC-B1 A heat map of friction

WHEN the page is built THE page SHALL draw, for all runs, the last 20 runs and the newest engine version of 10 runs or more, a grid of steps by friction kinds in the order the workflow runs its steps. A cell with 10 runs or more reaching its step shows its share as a whole percent on one of five tints of one colour (0, 1 to 9, 10 to 24, 25 to 49, 50 to 100 percent); a cell with fewer shows `runs/reached` on a hatched cell with no tint; a cell with no counter is empty. A legend shows the scale.

- GIVEN cells of 0, 2, 30 and 15 of 30 runs and a cell of 2 of 9 runs WHEN the page is built THEN the first four carry the tints 0, 1, 4 and 3 and the last carries `2/9` and no tint
- GIVEN steps `outcome`, `code`, `zzz` and `triage` WHEN the page is built THEN the rows stand in the order triage, code, outcome, zzz

### RSC-B2 Answers by step and by cause as bars

WHEN the page is built THE page SHALL draw, for all runs and the last 20 runs, the operator answers by step and by cause as horizontal bars sorted by value, the largest first, each bar as long as its value times one scale and each value written inside the bar when it fits and beside it otherwise.

- GIVEN steps with 2, 120 and 40 answers WHEN the page is built THEN the bars stand in the order 120, 40, 2 with lengths in the ratio of their values

### RSC-B3 How runs ended and the decision mix as stacked bars

WHEN the page is built THE page SHALL draw one stacked bar for all runs, the last 20 runs and each engine version of 10 runs or more by how the last segment ended, and one for all runs and the last 20 runs by decision, with sent-back decisions together. Segment widths shall be in proportion to the counts with a 2-unit gap between drawn segments, each count written under its segment, and each kind shall have a legend entry and a pattern as well as a colour.

- GIVEN counts 0, 5 and 5 WHEN a bar is drawn THEN two segments of equal width stand 2 units apart and the first kind has none

### RSC-B4 One chart for each figure along the versions

WHEN the page is built THE page SHALL draw, for the engine versions and for the workflow versions in version order, one chart for each of the runs with no operator answer, the answers per run, the friction events per run, the runs finished without an operator's stop, the median cost and the median running time, all on the same x positions with an axis from zero. A version of 10 runs or more has a point, and a share has its 90% interval as a whisker; a version of fewer has a hollow marker on the baseline with its count of runs and no figure. A line joins two neighbouring points in the order of the versions, dashed where a version between them has no point. The first and the last point carry their value.

- GIVEN versions of 25, 3 and 30 runs WHEN the page is built THEN the first and last have points at value times scale, the second a hollow marker with `n=3`, and a dashed line joins the points

### RSC-B5 One sentence under each chart

WHEN a chart of RSC-B4 is drawn THE page SHALL state under it, in one template whichever way the figure moved, its value in the first and in the last version of 10 runs or more, and that versions changed together with the tasks.

- GIVEN a share of 70% and one of 20%, in either order WHEN the page is built THEN the sentences differ in digits and version names only

### RSC-B6 Fit and colour

WHEN a chart is drawn THE page SHALL give its SVG a viewBox of at most 360 units, a role of image and a label that gives its figures in words, text of 13 units or more inside the viewBox with no two texts overlapping, and colours only as classes that the stylesheet maps to colour tokens with a value for light and for dark, whose text and marks keep the contrast of 4.5 and 3 against their ground.

- GIVEN the built page WHEN each SVG is read THEN every text lies inside its viewBox and touches no other text of the chart

## Acceptance criteria

- RSC-AC1 (RSC-B1): On a fixture with cells of 0, 2, 9, 15 and 30 of 30 runs and a cell of 2 of 9 runs, each built cell carries the tint of its percent, the last carries its counts and no tint, and the grids stand for all runs, the last 20 runs and the newest version of 10 runs or more
- RSC-AC2 (RSC-B2): On a fixture with answers by step and cause, each built bar is its value times one scale, the bars are sorted, and a value stands inside a bar only where the bar is longer than the text
- RSC-AC3 (RSC-B3): On a fixture, each stacked bar has segment widths in proportion to its counts, 2-unit gaps and its counts under its segments, and the sent-back decisions are one segment
- RSC-AC4 (RSC-B4): On a fixture with a version of fewer than 10 runs between two of more, the built chart has no point and no rate text for the small version, a hollow marker on the baseline with its count, points at value times scale, a whisker at the interval, a dashed line across the gap and the same x positions in every chart
- RSC-AC5 (RSC-B5): Built from fixtures where a figure falls, rises and stays, the sentences differ in digits only and none holds the words better, worse, improving or unchanged
- RSC-AC6 (RSC-B6): In the built page every SVG has a label and a viewBox of at most 360 units, and every text lies inside it and overlaps no other, on a fixture and on the committed data file
- RSC-AC7 (RSC-B1 to RSC-B4): On the committed data file, every number in a chart is a number that the file holds or its documented rounding
- RSC-AC8 (RSC-B6): Every colour of a chart is a token that holds a hex value for light, for dark by the media query and for dark by the switch, and the contrast of text, marks and tints against their ground meets 4.5 and 3
