# Run statistics page

## Purpose

The page of the project site, served at `stats/`, that shows how much supervision the project's own runs needed. For all runs and for the last 20 runs it shows five figures, each with its count and its denominator, beside a statement of what the figures are and what they leave out. It shows the same five figures for each engine version, and for each of these groups where friction falls by step and kind. It is built from the committed data file of the run statistics aggregate and from nothing else.

## Depends on

- `run-statistics-aggregate.spec.md`: the groups, figures, period and source commit the page shows (RSA-B3, RSA-B8 to RSA-B14, RSA-B17)
- `site-build.spec.md`: how a failed build ends and a link to a fragment that matches nothing (SBD-B3, SBD-B7)

## Does not own

- What each figure counts, how the groups are chosen and how the data file is written: `run-statistics-aggregate.spec.md`
- The checks every page of the site passes and how a problem fails the build: `site-build.spec.md`
- What a retry counter and a loop counter count: `budgets-and-failures.spec.md`
- What the killed-command counter counts: `killed-commands.spec.md`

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

### RSP-B24 Friction by step and kind for each group

WHEN the page is built THE page SHALL show friction by step and kind for all runs, for the last 20 runs and for each engine version that RSA-B8 groups, each in a table of its own under a heading that names the group, with a row for each step and a column for each kind that the data file gives for the group, and no total row or column.

- GIVEN a file whose groups are all runs, the last 20 runs and two engine versions WHEN the page is built THEN the page holds four tables of friction, one for each of the four groups
- GIVEN a group whose friction holds step `a` with kind `k1` and step `b` with kind `k2` WHEN the page is built THEN its table has rows `a` and `b`, columns `k1` and `k2`, and no row or column that adds cells together

### RSP-B25 A cell shows its counts

WHEN the page shows a cell of friction THE page SHALL show in it the runs that had an event of its kind against the runs that reached its step, and the events of the cell on their own, each as the data file holds them for that step and kind (RSA-B13).

- GIVEN a cell for which the file holds 4 runs with an event, 12 runs that reached the step and 6 events WHEN the page is built THEN the cell shows 4 of 12 runs and 6 events
- GIVEN a group of 40 runs of which 30 reached step `a` and 15 reached step `b` WHEN the page is built THEN the cells of `a` show 30 as the runs that reached the step, the cells of `b` show 15, and none shows 40

### RSP-B26 A share and a tint from 10 runs at a step

WHEN 10 runs or more reached a step in a group THE page SHALL show with each cell of that step, beside its counts, the share of those runs that had an event of the cell's kind as a whole percent, and give the cell a background tint in one of a fixed set of steps that rise with that share, the same set in every table of the page.

- GIVEN a step that 10 runs reached, 3 of which had an event of one kind WHEN the page is built THEN the cell of that kind shows 3 of 10 runs, 30% and a tint
- GIVEN cells in two tables whose shares are 30%, 30% and 60% WHEN the page is built THEN the two cells of 30% have the same tint and the cell of 60% has a step no lower

### RSP-B27 Counts only below 10 runs at a step

WHEN fewer than 10 runs reached a step in a group THE page SHALL show each cell of that step as counts only, as RSP-B4 states for a group of fewer than 10 runs, with no percentage, no tint and no bar, however many runs the group holds.

- GIVEN a step that 9 runs reached in a group of 40 runs WHEN the page is built THEN each cell of that step shows its counts and no percentage, no tint and no bar
- GIVEN a group of 9 runs WHEN the page is built THEN every cell of its table shows counts only

### RSP-B28 The five figures for each engine version

WHEN the page is built THE page SHALL show the five figures of RSP-B3 for each engine version that RSA-B8 groups, each as RSP-B3 to RSP-B8 give it for a group, in one table with a row for each version, in version order, oldest first, with the numbers of a version compared as numbers.

- GIVEN a file with the engine versions `1.9.0`, `1.10.0` and `1.2.0` WHEN the page is built THEN the rows of the table follow in the order `1.2.0`, `1.9.0`, `1.10.0`
- GIVEN an engine version of 12 runs whose cost is measured on 8 of them WHEN the page is built THEN its row shows 8 against 12 and the mean and the median of cost that the file holds for it

### RSP-B29 No bar and no tint for a version of fewer than 10 runs

WHEN an engine version has fewer than 10 runs THE page SHALL draw no bar and no tint for any of its figures.

- GIVEN a version of 6 runs of which 3 finished without an operator's stop and a version of 24 runs of which 18 did WHEN the page is built THEN the first shows 3 of 6 with no percentage, no interval, no bar and no tint, and the second shows 18 of 24 with its percentage and its interval
- GIVEN a version of 9 runs and a version of 10 runs WHEN the page is built THEN the 9-run version has no bar and no tint, and the 10-run version's figures follow RSP-B5 and RSP-B6

### RSP-B30 Kinds of friction are named in words

WHEN the page names a kind of friction THE page SHALL name `retries` as retries, `command_killed` as killed commands, a kind `loops:x` as loops in x, and any other kind as the data file has it.

- GIVEN the kind `command_killed` WHEN the page names it THEN it reads killed commands
- GIVEN the kind `loops:plan` WHEN the page names it THEN it reads loops in plan
- GIVEN a kind `k9` that the page has no words for WHEN the page names it THEN it reads `k9`

### RSP-B31 A legend says what each kind counts

WHEN the page shows friction by step and kind THE page SHALL state beside the tables what each kind that RSP-B30 names in words counts, and that a run with events of several kinds counts in the cell of each.

- GIVEN tables whose kinds are `retries` and `loops:plan` WHEN the page is built THEN the text beside the tables says what retries count and what loops in plan count
- GIVEN the text beside the tables WHEN it is read THEN it says that a run with events of two kinds counts in the cell of each

### RSP-B32 A group's table is reached by a link

WHEN the page shows friction by step and kind THE page SHALL give above the tables a list of links, one for each group, each to the heading of that group's table on the page.

- GIVEN a file with two engine versions WHEN the page is built THEN the list holds a link for all runs, one for the last 20 runs and one for each version, and the fragment of each link is the id of the heading of that group's table
- GIVEN a link of the list WHEN the build checks the site THEN it reports no fragment that matches nothing (SBD-B3)

### RSP-B33 The opening section links the tables

WHEN the page is built THE page SHALL link from its opening section to the section that holds the friction tables and to the section that holds the table of engine versions, each by an anchor to the heading of that section.

- GIVEN the built page WHEN the links of its opening section are read THEN one names the id of the heading of the section with the friction tables and one the id of the heading of the section with the table of engine versions
- GIVEN these links WHEN the build checks the site THEN it reports no fragment that matches nothing (SBD-B3)

### RSP-B34 No version is marked better or worse

WHEN the page shows the five figures of several engine versions in one table THE page SHALL mark no version as better or worse than another: no mark that sets the highest or the lowest number of a figure apart from the others, no arrow, no signed difference and none of the words better, worse, improving or unchanged.

- GIVEN two data files that differ in which of two versions holds the higher number of every figure WHEN the page is built from each THEN the markup of the table of engine versions differs between the two builds in digits only
- GIVEN versions whose figures differ WHEN the page is built THEN each row shows its own numbers and the table states no difference between rows

### RSP-B35 A headline row of plain figures

WHEN the page is built THE page SHALL show, under a heading of its own after the source line and before the five figures, the runs measured of all runs with their machines and period, the runs with no operator answer, the operator answers and the answers per run, and the cost and the running time of a run, each with its denominator, with one sentence that says what the row does not tell. A share, an answers-per-run value and a median shall show only for 10 runs or more, and a cost or a running time shall name the runs measured out of all runs.

- GIVEN all runs of 40 with 30 of no operator answer and a cost measured on 25 WHEN the page is built THEN the row shows 30 of 40, its percentage, and the median of the 25 measured runs against 40
- GIVEN all runs of 7 WHEN the page is built THEN the row shows counts and denominators only, with no percentage, no per-run value and no median

### RSP-B36 What an operator answer was

WHEN the page is built THE page SHALL show for all runs and the last 20 runs two charts with the table of RSP-B16 after each: the runs by the decision of an operator answer and the runs by the step at which it was given, each bar a count of runs against the runs of its group with the answers of that decision or step in the table, and every decision and step that the file holds for either group. A decision of the form `back:<step>` shall read as sent back to that step, and any other decision as the file has it.

- GIVEN a file with the decisions `proceed`, `retry` and `back:plan` WHEN the page is built THEN the decision chart has a bar for each, the last read as sent back to plan, and a group without that decision shows 0

### RSP-B37 The figures by version

WHEN the page is built THE page SHALL show for each engine version and for each workflow version, in version order, oldest first, with the numbers of a version compared as numbers, a bar of the runs with no operator answer against the runs of the version and a table that holds, for the version, its runs, its runs with no operator answer, its operator answers, its measured cost and running time and how its runs last ended. A version of fewer than 10 runs shall show counts only, with no bar, percentage, per-run value or median. The markup shall not depend on which version holds the higher number and the section shall state no better, worse, improving or unchanged.

- GIVEN versions of 6 and 24 runs WHEN the page is built THEN the 6-run version shows counts and the words counts only, and the 24-run version a bar, its percentage, its answers per run and its medians
- GIVEN two files that differ in which version holds the higher number WHEN the page is built from each THEN the section differs in digits only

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
- RSP-AC24 (RSP-B24): On a fixture with the groups of all runs, the last 20 runs and two engine versions, the built page holds one table of friction under a heading for each of the four groups, with a row for each step and a column for each kind that the fixture gives for that group, and no total row or column
- RSP-AC25 (RSP-B25): On a fixture in which two steps of one group were reached by different numbers of runs, each built cell shows the runs with an event, the runs that reached its own step and the events that the fixture holds for its step and kind
- RSP-AC26 (RSP-B26): On a fixture with a step that 10 runs reached, the built page shows each cell of that step with its share as a whole percent and a tint, and two cells of equal share have the same tint in whatever table they stand
- RSP-AC27 (RSP-B27): On a fixture with a step that 9 runs reached in a group of 40 runs, and on a fixture of a group of 9 runs, the built page shows each cell of such a step as counts only, with no percentage, no tint and no bar
- RSP-AC28 (RSP-B28): On a fixture with the engine versions `1.9.0`, `1.10.0` and `1.2.0`, the built page holds one table whose rows follow in the order `1.2.0`, `1.9.0`, `1.10.0`, each row holding the five figures that RSP-B3 to RSP-B8 give for a group of its runs
- RSP-AC29 (RSP-B29): On a fixture with an engine version of fewer than 10 runs and one of 10 runs or more, the built page shows the first version's figures as counts against its runs with no percentage, no interval, no bar and no tint, and the second version's with the percentages and intervals of RSP-B5
- RSP-AC30 (RSP-B30): The built page names the kinds `command_killed` and `loops:plan` of a fixture as killed commands and loops in plan, and a kind of the fixture that it has no words for as the fixture has it
- RSP-AC31 (RSP-B31): The built page states beside its friction tables what each kind that RSP-B30 names in words counts, and that a run with events of several kinds counts in the cell of each
- RSP-AC32 (RSP-B32): In the built page the list above the friction tables holds a link for each group, and the fragment of each link is the id of the heading of that group's table
- RSP-AC33 (RSP-B33): In the built page the opening section holds a link to the heading of the section with the friction tables and one to the heading of the section with the table of engine versions, and the build reports no fragment that matches nothing
- RSP-AC34 (RSP-B34): Built from two fixtures that differ in which of two engine versions holds the higher number of every figure, the table of engine versions differs in digits only and states no difference between rows
- RSP-AC35 (RSP-B22, RSP-B24, RSP-B28): A build on a fixture whose engine version group lacks a figure that the page shows for it, such as the friction of a step or the runs that finished without an operator's stop, exits with status 1 and prints a message that names the file and the missing field
- RSP-AC36 (RSP-B35): On a fixture of 40 runs with a measured cost on 25, the built headline row shows the runs, share, answers per run and the median cost against 25 of 40 that the fixture holds
- RSP-AC37 (RSP-B35): On a fixture of 7 runs the built headline row shows counts and denominators with no percentage, no per-run value and no median
- RSP-AC38 (RSP-B36): On a fixture with the decisions `proceed`, `retry` and `back:plan` and two steps, the built charts and their tables hold each decision and step with the counts and answers of both groups, and `back:plan` reads as sent back to plan
- RSP-AC39 (RSP-B37): On a fixture with the engine versions `0.10.0`, `0.9.0` and `0.2.0`, the built section holds their rows in that numeric order, a table of workflow versions, a bar for a version of 10 runs or more and counts only for one of fewer
- RSP-AC40 (RSP-B37): Built from two fixtures that differ in which version holds the higher number, the section differs in digits only and holds none of the words better, worse, improving or unchanged
- RSP-AC41 (RSP-B7, RSP-B35, RSP-B36): On the committed data file, every count and median of the headline row and every count of the decision and step charts is a number that the file holds
