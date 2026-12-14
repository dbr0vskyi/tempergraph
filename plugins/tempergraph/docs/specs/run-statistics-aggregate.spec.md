# Run statistics aggregate

## Purpose

The figures on how much supervision runs need, counted from published rows ([PRR](published-run-rows.spec.md)) alone and written as one data file, the aggregate, that anyone can rebuild from the same rows: how many runs finished without an operator's stop, how many had no operator answer, how many answers a run took and of what cause, decision and step, where friction fell, and what a run cost and took, each figure with its count and its denominator. The aggregator is the engine's verb `aggregate`: whoever publishes rows of the published format builds the aggregate of their runs with it, whatever workflow the runs belong to. A run is one thread, counted once under the versions of its first segment ([ADR `a-run-is-a-thread-counted-under-the-versions-of-its-first-segment`](../adr/a-run-is-a-thread-counted-under-the-versions-of-its-first-segment.adr.md)). An operator is whoever answers a run's pauses, a person or an agent; the engine answering on its own account is not one. The aggregate's format has words of its own: the names of its fields and the fixed names the aggregator writes. The published format says, for each figure of a row, whether the row gives it for the thread so far or for its segment alone.

## Depends on

- `published-run-rows.spec.md`: where the rows come from, the facts of a row, its segment and what is refused (PRR-B1, PRR-B2, PRR-B4, PRR-B11)
- `contracts.spec.md`: exit codes (CON-B13)
- `supervision-metrics.spec.md`: the figures of the supervision report (SUP-B12)
- `runs-without-a-final-exit.spec.md`: a stop at a pause (SIL-B27)
- `run-control.spec.md`: a stop by request (RCT-B7)
- `caller-provenance.spec.md`: caller kinds (PRV-B11)
- `central-run-stats.spec.md`: the cost of a run (CST-B15)

## Does not own

- The unattended rate, undesigned touches and the other supervision aggregates over the engine's own ledger: `supervision-metrics.spec.md`
- The rate of a cause per workflow version over the engine's own run records, counted per segment: `cause-rates-by-version.spec.md`
- How the engine's `stats` verb totals the rows of sinks: `central-run-stats.spec.md`
- The list of the engine's verb words: `engine-cli.spec.md`
- What `--help` prints for the verb and its place in the grouped list: `cli-help.spec.md`

## Behaviours

### RSA-B1 The same rows give the same bytes

WHEN the aggregator builds the aggregate from the same rows more than once, in whatever order the rows are given, THE aggregator SHALL write the same bytes each time.

- GIVEN a rows file WHEN the aggregator runs twice THEN the two files hold the same bytes
- GIVEN the same rows in the reverse order WHEN the aggregator runs THEN the file holds the same bytes
- GIVEN one row more WHEN the aggregator runs THEN the file differs

### RSA-B2 Only the rows are read

WHEN the aggregator builds the aggregate THE aggregator SHALL read nothing but the rows it is given and the commit id it is told (RSA-B17), using no run store, no network and no clock.

- GIVEN the run store's location and the network made unreachable WHEN the aggregator runs THEN it writes the bytes it writes with them reachable
- GIVEN the clock set to another day WHEN the aggregator runs THEN the file holds the same bytes

### RSA-B3 The file holds no time of the build

WHEN the aggregator writes a time THE aggregator SHALL write the end time of a row, so that a group's period runs from the earliest to the latest end time among the rows of its runs and no time of the build is in the file.

- GIVEN rows that ended at three instants WHEN the aggregator runs THEN the period of the group of all runs starts at the earliest and ends at the latest
- GIVEN a group of one segment WHEN the aggregator runs THEN its period starts and ends at that segment's end time

### RSA-B4 A thread is a run

WHEN the aggregator counts runs THE aggregator SHALL count the rows of one machine and one thread id as one run, however many segments they hold, so that one thread id on two machines is two runs.

- GIVEN three segments of one thread on one machine ([PRR-B4](published-run-rows.spec.md)) WHEN the aggregator counts runs THEN it counts one run of three segments
- GIVEN one thread id on two machines WHEN the aggregator counts runs THEN it counts two runs

### RSA-B5 A run counts under the versions of its first segment

WHEN a run's segments ran on several engine versions or workflow versions THE aggregator SHALL count the run, with every one of its figures, under the engine version and the workflow version of its first segment, the segment with the lowest number among its rows, and under no other version.

- GIVEN a run whose first segment ran on engine version `e1` and whose second ran on `e2` WHEN the aggregator counts it THEN the run, with its answers, friction, cost and running time, is in the group of `e1` and in none of `e2`
- GIVEN a run whose rows hold segments 2 and 3 only WHEN the aggregator counts it THEN its versions are those of segment 2
- GIVEN the runs of two engine versions WHEN the aggregator counts them THEN the runs of the two groups add up to the runs of all runs

### RSA-B6 A run's value of a figure

WHEN a run has several rows THE aggregator SHALL take the run's value of a counter that its rows give for the thread so far as the largest of their values, and its value of a figure that its rows give for one segment alone as the sum of their values.

- GIVEN rows that give a step's counter as 1 and then 3 WHEN the aggregator counts the run THEN its value is 3
- GIVEN rows that give the running time of their segments as 10 and 20 seconds WHEN the aggregator counts the run THEN its value is 30 seconds
- GIVEN a step's counter that the first row gives as 2 and the next row does not give WHEN the aggregator counts the run THEN its value is 2

### RSA-B7 The last 20 runs

WHEN the aggregator builds the window of the last 20 runs THE aggregator SHALL take from all runs the 20 whose first segments started latest, ordered by that start time, then by thread id and then by machine, or every run when there are fewer than 20.

- GIVEN 25 runs WHEN the aggregator builds the window THEN it holds the 20 whose first segments started latest, a tie in the start time going by thread id
- GIVEN 12 runs WHEN the aggregator builds the window THEN it holds all 12
- GIVEN a run whose first segment started early and whose last segment ended after every other row WHEN the aggregator builds the window THEN the run's place is the one its first segment gives

### RSA-B8 The groups of the aggregate

WHEN the aggregator writes the aggregate THE aggregator SHALL write a group for all runs, a group for the last 20 runs, and a group for each engine version and each workflow version that a run's first segment ran on, each stating its number of machines, runs and segments and its period, and the figures of RSA-B10 to RSA-B14. Each group also states `counts_only`, true when the group holds fewer runs than `min_runs_for_rate`, a number the file states at its top level (10); `by_last_exit`, its runs counted by the exit code of the last row of each run as `finished` (0), `paused` (3), `stopped` (4), `ended_on_budget_or_failure` (5) and `other`, whole numbers that add up to the group's runs; and the file states `version_order`, the engine versions and the workflow versions that occur, in version order with numbers compared as numbers. These are counts and lists of the rows, not figures of RSA-B10 to RSA-B14, and none is a share.

- GIVEN rows of two machines that hold three runs and five segments WHEN the aggregator runs THEN the group of all runs states 2 machines, 3 runs and 5 segments
- GIVEN a group of 9 runs and a group of 12 runs WHEN the aggregator runs THEN `counts_only` is true for the first and false for the second
- GIVEN runs whose last rows ended with exit codes 0, 0, 4 and 7 WHEN the aggregator runs THEN `by_last_exit` holds 2 finished, 1 stopped, 1 other and the others 0
- GIVEN versions `0.9.0` and `0.10.0` WHEN the aggregator runs THEN `version_order` lists `0.9.0` before `0.10.0`
- GIVEN runs whose first segments ran on two engine versions WHEN the aggregator runs THEN the aggregate has a group for each of the two and no other group of an engine version

### RSA-B9 Every figure has its count and its denominator

WHEN the aggregator writes a figure THE aggregator SHALL write with it the count it rests on and the denominator it is counted against.

- GIVEN a group of 7 runs of which 4 finished without an operator's stop WHEN the aggregator runs THEN that figure holds 4 and 7
- GIVEN a group of 7 runs of which 5 have a measured cost WHEN the aggregator runs THEN the cost figure holds 5 measured and 7 runs

### RSA-B10 Runs that finished without an operator's stop

WHEN the aggregator counts the runs of a group that finished without an operator's stop THE aggregator SHALL count each run whose last segment ended with exit code 0 and none of whose segments ended with exit code 4 for the reason `person` or `stopped_by_request`, against all the group's runs.

- GIVEN a run whose earlier segments ended paused (exit code 3, [CON-B13](contracts.spec.md)) and whose last ended with exit code 0 WHEN the aggregator counts it THEN it finished without an operator's stop
- GIVEN a run stopped at a pause by a person ([SIL-B27](runs-without-a-final-exit.spec.md)) or by request ([RCT-B7](run-control.spec.md)) and resumed to exit code 0 WHEN the aggregator counts it THEN it did not
- GIVEN a run whose last segment ended with exit code 5 WHEN the aggregator counts it THEN it did not

### RSA-B11 Runs with no operator answer

WHEN the aggregator counts the runs of a group with no operator answer THE aggregator SHALL count each run none of whose rows records a decision at a pause that started its segment from a caller other than the engine, against all the group's runs.

- GIVEN a run of one segment WHEN the aggregator counts it THEN it has no operator answer
- GIVEN a run whose second segment a decision at a pause from an agent started WHEN the aggregator counts it THEN it has an operator answer
- GIVEN a run whose second segment a re-open whose caller's kind is `engine` ([PRV-B11](caller-provenance.spec.md)) started WHEN the aggregator counts it THEN it has no operator answer

### RSA-B12 Answers per run

WHEN the aggregator counts answers THE aggregator SHALL give, for a group, the operator answers in total and for each cause, each decision and each step, counting the decision that started a segment as one answer. A cell of a cause, a decision or a step holds the runs with at least one such answer against the group's runs, and the number of its answers on its own; the group holds the answers in total and per run as plain numbers.

- GIVEN a run whose second and third segments a decision at a pause each started WHEN the aggregator counts answers THEN the run adds 2 answers
- GIVEN a run with two answers of one cause WHEN the aggregator counts answers THEN the cell of the cause holds 1 run and 2 answers, and its count never exceeds the group's runs
- GIVEN answers of two causes WHEN the aggregator counts answers THEN the answers of the causes add up to the answers in total
- GIVEN a segment that no decision started WHEN the aggregator counts answers THEN it adds none

### RSA-B13 Friction per step and kind

WHEN the aggregator counts friction THE aggregator SHALL give, for a group, for each step and each kind of counter its rows give for the step, the runs that reached the step and had an event of that kind, the runs that reached the step, and the sum of its runs' values of that counter (RSA-B6) as events on its own, a run having reached a step when one of its rows gives the step, and for the group the sum of all events, its runs and the kinds summed as one headline figure that is not a share.

- GIVEN a run whose rows give a step's counter of kind `k1` as 1 and then 2 WHEN the aggregator counts friction THEN the run adds 2 to the cell of that step and `k1`
- GIVEN three runs of which two reached step `a` WHEN the aggregator counts friction THEN the denominator of the cells of `a` is 2, and a cell holds `events` apart from its runs
- GIVEN a step whose rows give a counter of kind `k1` as 2 and one of kind `k2` as 1 WHEN the aggregator counts friction THEN its cells hold 2 and 1 and no cell holds their sum

### RSA-B14 Cost and running time per run

WHEN the aggregator counts cost and running time THE aggregator SHALL give, for a group, the mean and the median of a run's cost and of its running time over the runs none of whose rows gives null for it, each with the number of those runs and the number of the group's runs, a run's cost being the estimated cost its rows give, else the reported cost.

- GIVEN a run whose rows give a reported cost and no estimated cost, the choice [CST-B15](central-run-stats.spec.md) makes for a run's cost, WHEN the aggregator counts cost THEN the run's cost is the reported cost
- GIVEN a run one of whose rows gives null for the cost WHEN the aggregator counts cost THEN the run is in no mean or median of cost and the denominator counts it
- GIVEN a group in which no run is measured WHEN the aggregator counts cost THEN the mean and the median are null and the number of measured runs is 0

### RSA-B15 The strings of the file

WHEN the aggregator writes a string THE aggregator SHALL write only a word of the aggregate's format, the commit id it was told, or a step, version, cause, decision, counter kind, exit reason or time that the rows hold, and no machine's or thread's name, so that no path, user name or free text is in the file.

- GIVEN rows of the machine `m1` and the thread `t1` WHEN the aggregator runs THEN the file holds their numbers and neither name
- GIVEN a built file WHEN every string of it is looked up THEN each is a word of the aggregate's format, the commit id or a value the rows hold

### RSA-B16 The file names its format and its rules

WHEN the aggregator writes the aggregate THE aggregator SHALL state in a field named `format` the name and the version of the aggregate's format, and name the rule set it counted by.

- GIVEN a built file WHEN it is read THEN `format` holds the format's name and version and the file names its rule set
- GIVEN two files built from different rows WHEN they are read THEN both name the same format and the same rule set

### RSA-B17 The file states what it was built from

WHEN the aggregator writes the aggregate THE aggregator SHALL state the number of rows it read, the number of segments it counted and the commit id it was told, or that it was told none.

- GIVEN five rows of which two repeat one segment, and a commit id WHEN the aggregator runs THEN the file states 5 rows, 4 segments and that commit id
- GIVEN no commit id WHEN the aggregator runs THEN the file states that none was given

### RSA-B18 A commit id that is not hexadecimal is refused

WHEN the commit id the aggregator is told is empty or holds a character other than a hexadecimal digit THE aggregator SHALL refuse the build.

- GIVEN the commit id `main` WHEN the aggregator runs THEN it refuses and writes no file ([PRR-B11](published-run-rows.spec.md))
- GIVEN an empty commit id WHEN the aggregator runs THEN it refuses and writes no file
- GIVEN a commit id of hexadecimal digits only WHEN the aggregator runs THEN the file states it

### RSA-B19 The verb writes the aggregate to a file or to standard output

WHEN `aggregate <source> [--out <file>] [--commit <hex>]` builds the aggregate from a rows file or a folder ([PRR-B1](published-run-rows.spec.md)) THE aggregator SHALL write the aggregate as JSON, and nothing else, to the file `--out` names, or to standard output when it names none, and exit 0.

- GIVEN rows and `--out` naming a file in a folder that does not exist WHEN `aggregate` runs THEN the folder is made, the file holds the aggregate and standard output holds nothing
- GIVEN the same rows and no `--out` WHEN `aggregate` runs THEN standard output holds the same JSON text the file held
- GIVEN a run store WHEN `aggregate` runs THEN no file of the run store changes

### RSA-B20 The aggregate holds no figure of the supervision report

WHEN the aggregator writes the figures of a group THE aggregator SHALL write none of the figures that `report --supervision` computes ([SUP-B12](supervision-metrics.spec.md)), so that no figure has two values.

- GIVEN rows of runs that finished without an operator's stop WHEN `aggregate` runs THEN the file holds the count and denominator of RSA-B10 and no unattended rate
- GIVEN a built file WHEN its figures are listed THEN none is the undesigned touches of a run, the agent's own rescue share, the relay quality, a person's wait or the supervision cost of a run

### RSA-B21 A file that cannot be written is refused

WHEN the file `--out` names cannot be written, whatever the cause, THE aggregator SHALL refuse the build ([PRR-B11](published-run-rows.spec.md)) with one line on the error stream, and nothing else on it, that begins `tempergraph: refused:` and names the file and the type name of the error.

- GIVEN `--out` naming a file below a path that is a file WHEN `aggregate` runs THEN it exits with code 2, the error stream holds that one line, standard output holds nothing and no file exists at the path
- GIVEN `--out` naming a folder that exists WHEN `aggregate` runs THEN it refuses in the same way and the folder holds the files it held
- GIVEN `--out` naming a file in a folder that can be written WHEN `aggregate` runs THEN it writes the aggregate and exits 0

## Acceptance criteria

- RSA-AC1 (RSA-B1, RSA-B3): Built twice from one fixture, the second time with the rows in the reverse order, the aggregate holds the same bytes, and each time in it is the end time of a row of the fixture
- RSA-AC2 (RSA-B2): With the run store's location and the network made unreachable, and with the clock set to another day, the build writes the bytes it writes without them
- RSA-AC3 (RSA-B4, RSA-B5): On a fixture with one thread id on two machines and a run whose segments ran on two engine versions, the aggregate counts two runs for the shared id and counts the run of two versions in the group of its first segment's versions only
- RSA-AC4 (RSA-B6): On a fixture whose run has rows that give a step's counter as 1 and then 3 and the running time of their segments as 10 and 20 seconds, the run's counter is 3 and its running time 30 seconds
- RSA-AC5 (RSA-B7): On a fixture of 25 runs the window of the last 20 runs holds the 20 whose first segments started latest, and on a fixture of 12 runs it holds all 12
- RSA-AC6 (RSA-B8, RSA-B9): The groups of all runs, of the last 20 runs and of each version of a first segment state machines, runs, segments and period, and each figure holds its count and its denominator
- RSA-AC7 (RSA-B10, RSA-B11): On a fixture with a run that finished after pauses, a run stopped by request and resumed to exit code 0, a run that ended with exit code 5 and a run resumed by a caller of kind `engine`, the two figures count the runs that the scenarios of RSA-B10 and RSA-B11 name
- RSA-AC8 (RSA-B12): On a fixture of answers of two causes, a cell of a cause, decision or step holds runs against the group's runs and its answers apart, and no count exceeds its denominator
- RSA-AC9 (RSA-B13): On a fixture of three runs of which two reached step `a`, the cells of `a` have the denominator 2, and a counter given as 1 and then 2 adds 2
- RSA-AC10 (RSA-B14): On a fixture with a measured run, a run with a null cost and a run with a reported cost only, the mean and the median of cost are over the runs measured and the figure states how many
- RSA-AC11 (RSA-B15): A test that walks every string of a built file, whose rows hold a marker in an unread field, a machine and a thread, finds each string to be a word of the aggregate's format, the commit id or a value the rows hold, and finds neither name nor marker
- RSA-AC12 (RSA-B16, RSA-B17, RSA-B18): A built file holds `format`, its rule set's name, the rows read, the segments counted and the commit id given, and a commit id that is empty or not hexadecimal is refused with no file written
- RSA-AC13 (RSA-B12, RSA-B13, RSA-B15): On a fixture of rows from two workflows that give different steps, kinds of counter, causes and decisions, the file holds each of those names with cells of its own, counted as RSA-B12 and RSA-B13 give, and holds no name that the rows do not give
- RSA-AC14 (RSA-B19): `aggregate` on a fixture of rows writes the file `--out` names in a folder it makes and nothing to standard output, writes the same JSON text to standard output when `--out` is absent, and leaves the files of a fixture run store unchanged
- RSA-AC15 (RSA-B20): The figures of every group of a built file are those of RSA-B10 to RSA-B14, and none of them is a figure that `report --supervision` computes
- RSA-AC16 (RSA-B1, RSA-B3, RSA-B4, RSA-B5, RSA-B6, RSA-B7, RSA-B8, RSA-B9, RSA-B10, RSA-B11, RSA-B12, RSA-B13, RSA-B14, RSA-B16, RSA-B17): A build over a fixture of rows gives, for every count, denominator, period, version and figure of every group, what the expected aggregate kept with the fixture holds
- RSA-AC17 (RSA-B21): `aggregate` on a fixture of rows with `--out` naming a file below a file, and with `--out` naming an existing folder, exits with code 2 each time; the error stream holds one line, `tempergraph: refused:` with the file and the type name of the error, and no traceback; standard output holds nothing; and every file of the fixture, a run store included, is as it was
