# Run statistics page

## Purpose

The page of the project site, served at `stats/`, that shows how much supervision the project's own runs needed. For all runs and for the last 20 runs it shows five figures, each with its count and its denominator, beside a statement of what the figures are and what they leave out. It is built from the committed data file of the run statistics aggregate and from nothing else.

## Depends on

- `run-statistics-aggregate.spec.md`: the groups, figures, period and source commit the page shows (RSA-B3, RSA-B8 to RSA-B14, RSA-B17)
- `site-build.spec.md`: how a failed build ends (SBD-B7)

## Does not own

- What each figure counts, how the groups are chosen and how the data file is written: `run-statistics-aggregate.spec.md`
- The checks every page of the site passes and how a problem fails the build: `site-build.spec.md`

## Behaviours

### RSP-B1 The disclaimer and the figures come first

WHEN the page is built THE page SHALL open with one section that holds the disclaimer of RSP-B11 to RSP-B13 and, below it, the five figures of RSP-B3, before every chart and every table.

- GIVEN the built page WHEN its parts are read in page order THEN the disclaimer comes first, the five figures next, and no chart or table before them
- GIVEN the built page WHEN the place of the disclaimer is looked up THEN it stands in the page's main text above the figures and not in a footnote

### RSP-B2 Both groups of a figure stand side by side

WHEN the page shows a figure THE page SHALL show it for all runs and for the last 20 runs (RSA-B8) side by side, each in the same markup.

- GIVEN a figure WHEN the page is built THEN the part for all runs and the part for the last 20 runs stand next to each other in one block and differ only in the name of the group and in digits

### RSP-B3 The five figures

WHEN the page shows a group THE page SHALL show five figures of it, each as a count against the group's runs, as the data file holds them: the runs that finished without an operator's stop (RSA-B10), the runs with no operator answer (RSA-B11), the operator answers in total (RSA-B12), the friction events in total (RSA-B13), and the runs with a measured cost and the runs with a measured running time (RSA-B14).

- GIVEN a group of 40 runs of which 31 finished without an operator's stop WHEN the page is built THEN that figure shows 31 against 40
- GIVEN a group of 40 runs whose cost is measured on 22 of them WHEN the page is built THEN the cost shows 22 against 40

### RSP-B4 Counts only below 10 runs

WHEN a group has fewer than 10 runs THE page SHALL show every number of it as a count or a denominator that the data file holds, and no rate, no interval, no per-run value, no mean and no median.

- GIVEN a group of 9 runs of which 6 finished without an operator's stop WHEN the page is built THEN that figure shows 6 against 9 and no percentage
- GIVEN a group of 9 runs with 11 operator answers WHEN the page is built THEN the page shows 11 answers against 9 runs and no answers per run
- GIVEN a group of 10 runs WHEN the page is built THEN its figures carry the rate, the interval and the per-run values of RSP-B5 and RSP-B6

### RSP-B5 A rate and an interval from 10 runs

WHEN a group has 10 runs or more THE page SHALL show, with the count and the denominator of the runs that finished without an operator's stop and of the runs with no operator answer, the rate they give as a whole percent and their Wilson score interval at 90% confidence as whole percents.

- GIVEN a group of 10 runs of which 3 had no operator answer WHEN the page is built THEN the page shows 3 against 10, the rate 30% and the Wilson score interval at 90% confidence of 3 against 10
- GIVEN a group of 9 runs of which 3 had no operator answer WHEN the page is built THEN the page shows 3 against 9 and neither a rate nor an interval

### RSP-B6 Per-run values from 10 runs

WHEN a group has 10 runs or more THE page SHALL show with its counts the values the data file holds for them: the operator answers per run, the friction events per run, and the mean and the median of cost and of running time.

- GIVEN a group of 10 runs whose cost is measured on 8 of them WHEN the page is built THEN the page shows the mean and the median of cost that the file holds, and 8 against 10
- GIVEN a group of 9 runs WHEN the page is built THEN the page shows none of these values

### RSP-B7 A value is the data file's

WHEN the page shows a value that the data file holds THE page SHALL show it as the file holds it, rounded to fewer decimal places or written in a larger unit of the same quantity, and not recomputed from other values.

- GIVEN a file whose answers per run is 3.417 and whose answers divided by its runs would give 3.5 WHEN the page is built THEN the page shows 3.417 or that value rounded to fewer decimal places and does not show 3.5
- GIVEN a file whose mean running time is 3600 seconds WHEN the page is built THEN the page shows 3600 seconds or one hour

### RSP-B8 A value of no measured run is not a number

WHEN the data file holds null for a value of a group because none of its runs was measured THE page SHALL say that the value is not measured and show no number for it, never zero.

- GIVEN a group of 10 runs of which none has a measured cost WHEN the page is built THEN the page says that cost is not measured and shows no mean and no median of it

### RSP-B9 A figure's markup does not follow its direction

WHEN the page shows a figure for all runs and for the last 20 runs THE page SHALL build the markup of the figure without regard to which of the two holds the higher number, so that it differs between two data files in digits only.

- GIVEN two data files that differ in which of the two groups holds the higher number of every figure WHEN the page is built from each THEN the markup of every figure differs between the two builds in digits only

### RSP-B10 No difference is stated

WHEN the page shows a figure for all runs and for the last 20 runs THE page SHALL state no difference between them: no signed difference, no arrow and no word that says better, worse, improving or unchanged.

- GIVEN a figure whose number for the last 20 runs is lower than its number for all runs WHEN the page is built THEN both numbers are shown and no difference between them is stated

### RSP-B11 The disclaimer says what the figures are

WHEN the page is built THE page SHALL say in its disclaimer that the figures are real, computed from the published run rows and demonstrative, and that the runs are this project's own development runs.

- GIVEN the built page WHEN its disclaimer is read THEN it says the figures are real and demonstrative, that they are computed from the published run rows, and that the runs are the project's own development runs

### RSP-B12 The disclaimer states how much data there is

WHEN the page is built THE page SHALL state in its disclaimer the number of machines and of runs of all runs and the number of runs of each engine version and of each workflow version that RSA-B8 groups, each as the data file holds it.

- GIVEN a file whose all-runs group holds 40 runs on 2 machines and whose groups for two engine versions hold 12 and 28 runs WHEN the page is built THEN the disclaimer states 40 runs on 2 machines and 12 and 28 runs for those two engine versions
- GIVEN a file whose groups for three workflow versions hold 18, 12 and 10 runs WHEN the page is built THEN the disclaimer states 18, 12 and 10 runs for those three workflow versions

### RSP-B13 The disclaimer says who answered

WHEN the page is built THE page SHALL say in its disclaimer that an orchestrating agent, not a person, answered the pauses of these runs, so that human in the loop is measured as operator answers.

- GIVEN the built page WHEN its disclaimer is read THEN it says that an orchestrating agent, not a person, answered the pauses and that human in the loop is measured as operator answers

### RSP-B14 What is not measured yet

WHEN the page is built THE page SHALL list hand fixes at landing (changes a person makes by hand when a run's work is merged), a person's share of answers and lines changed as not measured yet, each with the reason it is not measured and with no number.

- GIVEN the built page WHEN the list of what is not measured yet is read THEN each of the three items stands with its reason and with no number

### RSP-B15 The page names its source

WHEN the page is built THE page SHALL name the commit that the data file states as its source (RSA-B17) and the period of all runs (RSA-B3).

- GIVEN a file that states a source commit and a period WHEN the page is built THEN the page names that commit and that period

### RSP-B16 A table behind every chart

WHEN the page shows a chart THE page SHALL give directly after it a table that holds every number the chart shows.

- GIVEN a chart WHEN the page is built THEN the next element after it is a table whose cells hold every number the chart shows

### RSP-B17 No meaning by colour alone

WHEN the page shows a chart THE page SHALL give each mark of the chart its number or a text label, so that no meaning depends on colour.

- GIVEN a chart of bars WHEN the page is built THEN each bar carries its number or a text label

### RSP-B18 Light and dark through the site's tokens

WHEN the page is built THE page SHALL take every colour it sets from the site's colour tokens, each of which holds a light and a dark value.

- GIVEN the built page and the styles added for it WHEN every colour they set is read THEN each is a reference to a colour token and none is a literal colour value

### RSP-B19 No request to another host

WHEN a visitor opens the page THE page SHALL cause no request to another host: its markup and the styles added for it load no script, style, font, image, frame or media from outside the site.

- GIVEN the built page and the styles added for it WHEN every address they load is read THEN each is on the site

### RSP-B20 Figures and tables need no script

WHEN a visitor's browser runs no script THE page SHALL still hold every figure and every table in its markup, none of them added or opened by a script.

- GIVEN the built page WHEN it is read with no script run THEN every figure and every table is in its markup

### RSP-B21 Built from the data file alone

WHEN the page is built THE build SHALL read its figures from the committed data file and from nothing else, using no network and no run store.

- GIVEN the network made unreachable and no run store WHEN the site is built THEN the page holds the bytes it holds with the network reachable

### RSP-B22 A bad data file fails the build

WHEN the data file is missing, names a format the page does not read, or lacks a field the page shows THE build SHALL fail as SBD-B7 states, with a message that names the file and the fault.

- GIVEN no data file WHEN the site is built THEN the build fails and its message names the file and says it is missing
- GIVEN a data file whose format version is one the page does not read WHEN the site is built THEN the build fails and its message names the file and the format
- GIVEN a data file without the runs of all runs WHEN the site is built THEN the build fails and its message names the file and the missing field

### RSP-B23 The header links the page

WHEN any page of the site is built THE header navigation SHALL link to the page at `stats/`.

- GIVEN the home page WHEN the site is built THEN its header navigation holds a link to `stats/`
- GIVEN the statistics page WHEN the site is built THEN its own header link to `stats/` is marked as the current page

## Acceptance criteria

- RSP-AC1 (RSP-B1): In the built page the disclaimer comes before the five figures, and the five figures before the first chart or table
- RSP-AC2 (RSP-B2): In the built page the part of each figure for all runs and its part for the last 20 runs stand in one block and differ only in the name of the group and in digits
- RSP-AC3 (RSP-B3): On a fixture, the built page shows for each of the five figures of each group the count and the denominator that the fixture holds
- RSP-AC4 (RSP-B4): On a fixture whose group holds fewer than 10 runs, the built page shows that group's numbers as counts and denominators only, with no percentage, no interval, no per-run value, no mean and no median
- RSP-AC5 (RSP-B5): On a fixture whose group holds 10 runs, the built page shows for the two shares the whole-percent rate and the Wilson score interval at 90% confidence that their count and denominator give
- RSP-AC6 (RSP-B6): On a fixture whose group holds 10 runs, the built page shows the answers per run, the events per run and the mean and the median of cost and of running time that the fixture holds
- RSP-AC7 (RSP-B7): On a fixture whose answers per run differs from its answers divided by its runs, the built page shows the fixture's value, or that value rounded to fewer decimal places
- RSP-AC8 (RSP-B8): On a fixture in which no run of a group has a measured cost, the built page says that cost is not measured and shows no mean and no median of it
- RSP-AC9 (RSP-B9): Built from one fixture in which the last 20 runs hold the higher number of every figure and one in which they hold the lower, the page differs in digits only for every figure
- RSP-AC10 (RSP-B10): On a fixture in which the two groups differ, the built page shows no signed difference, no arrow and none of the words better, worse, improving or unchanged between them
- RSP-AC11 (RSP-B11): The disclaimer of the built page says that the figures are real, computed from the published run rows and demonstrative, and that the runs are the project's own development runs
- RSP-AC12 (RSP-B12): The disclaimer of the built page states the machines and runs of all runs, and the runs of each engine version and each workflow version, that the fixture holds
- RSP-AC13 (RSP-B13): The disclaimer of the built page says that an orchestrating agent, not a person, answered the pauses and that human in the loop is measured as operator answers
- RSP-AC14 (RSP-B14): The built page lists hand fixes at landing, a person's share of answers and lines changed as not measured yet, each with a reason and with no number
- RSP-AC15 (RSP-B15): The built page names the source commit and the period of all runs that the fixture states
- RSP-AC16 (RSP-B16): In the built page the element after each chart is a table that holds every number of the chart
- RSP-AC17 (RSP-B17): In the built page each bar, segment or point of each chart carries its number or a text label
- RSP-AC18 (RSP-B18): The built page and the styles added for it set no colour except by a reference to a colour token of the site
- RSP-AC19 (RSP-B19): The built page and the styles added for it hold no address outside the site that a browser would load
- RSP-AC20 (RSP-B20): In the built page every figure and every table is in its markup, and none is added or opened by a script
- RSP-AC21 (RSP-B21): With the network made unreachable and no run store, the build writes the page with the bytes it writes when they are reachable
- RSP-AC22 (RSP-B22): A build with no data file, with a data file of an unknown format version, or with a data file without a field the page shows, exits with status 1 and prints a message that names the file and the fault
- RSP-AC23 (RSP-B23): In the built home page the header navigation holds a link to `stats/`, and in the built statistics page the same link is marked as the current page
