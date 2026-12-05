# Run statistics: the counting rules

`run_stats.py` rebuilds `site/data/run-stats.json` from the rows published on the stats branch and from nothing else. The rule set is named `thread-first-segment-v1`; the file names it in `rule_set` and names this document in `rules_document`. The behaviours behind each rule are the specs `plugins/tempergraph/docs/specs/published-run-rows.spec.md` (PRR) and `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md` (RSA).

## The command

```
python site/tools/run_stats.py SOURCE [--out PATH] [--commit HEX]
```

- `SOURCE` is a rows file (one JSON row to a line) or a checkout of the stats branch, whose `accumulated/runs.jsonl` is read. `--out` defaults to `site/data/run-stats.json`. `--commit` is the stats-branch commit id the rows were taken from: the command runs no git, so the caller says it; it must be hexadecimal (RSA-B17, RSA-B18).
- The command reads the rows and nothing else: no run store, no network, no clock. The file holds no time of the build; every time in it is the end time of a row (RSA-B1 to RSA-B3). The same rows, in any order, give the same bytes.
- A row it cannot read is refused, never guessed: an unknown schema version, a missing or null needed fact, copies of one segment that differ, a value outside its type (a text of more than 80 characters, a text beginning with a slash, a character other than letters, digits, space and `<>_.:+=/-`, a count that is not a whole number, a number that is not a number, a time that is not ISO 8601). Each refused row is reported on the error stream by `<machine>/<thread>/<segment>` (or `line <n>` when the row lacks one of them) and the fact at fault, the exit code is 2, and no file is written; a file already at the output path keeps its bytes (PRR-B5 to PRR-B11). An empty source, a source that does not exist and a checkout with no `accumulated/runs.jsonl` are refused the same way.
- A time with no offset is read as UTC and compared as an instant.

## What a row gives

A row is one segment of a thread. Only the facts below are read; every other field of a row is not read and its value reaches no figure and no string of the file (PRR-B3). A null counter, cost or running time is unmeasured, not zero (PRR-B8).

| Fact | Row field | Reads as |
|---|---|---|
| schema version (must be 1) | `schema_version` | |
| machine, thread id, segment number | `machine`, `thread_id`, `segment` | |
| engine version, workflow version | `engine_version`, `workflow_version` | |
| end time | `ended_at` | |
| exit code | `exit_code` | |
| exit reason, read only when the code is 4 | `reason` | |
| the decision that started the segment | `answered.decision`, `.cause`, `.unit`, `.caller_kind`; no `answered` means no decision | |
| steps the segment reached | keys of `by_unit` and `budgets[].unit` | |
| friction counters of a step | `budgets[].used` of `budgets[].counter` | thread so far |
| cost | `estimated_cost_usd`, else `reported_cost_usd` | segment alone |
| running time in seconds | `wall_s` | segment alone |

## Rules

- **A thread is one run (RSA-B4).** The rows of one machine and one thread id are one run, however many segments they hold; one thread id on two machines is two runs. A segment published twice (same machine, thread id and segment number and the same facts) counts once.
- **The first segment decides the versions (RSA-B5).** A run is counted, with every one of its figures, under the engine version and the workflow version of its first published segment, the one with the lowest segment number among its rows, and under no other version. A thread is in one group of each kind, so the groups of the versions add up to all runs. A thread whose first segment was never published counts under its earliest published segment; the rows cannot say otherwise.
- **A cause is counted per thread, not per segment (RSA-B5, RSA-B12).** The answers of a cause are counted per run, against the group's runs. The reason is the decision record `a-run-is-a-thread-counted-under-the-versions-of-its-first-segment`: a cell then holds whole runs, "4 of 7" reads as runs, the cells of a kind of group add up to all runs, and a run does not move to another cell when a later segment is published. The price: the friction of a later segment on a newer version counts against the version the run started on. The engine's own cause rates for its improvement loop stay per segment (`cause-rates-by-version.spec.md`), so the two can differ for a thread that changed version.
- **A run's value of a figure (RSA-B6).** A counter the rows give for the thread so far (the friction counters) takes the largest value among the run's rows; a counter a later row does not give keeps its earlier value. A figure the rows give for one segment alone (cost, running time) is the sum over the run's rows, taken over sorted values with `math.fsum`.
- **The last 20 runs (RSA-B7).** From all runs, the 20 whose first segments ended latest, ordered by that end time and then by machine and thread id; every run when there are fewer than 20. A run's place is its first segment's end, not its last. Versions are never windowed.
- **Groups (RSA-B8, RSA-B9).** `all_runs`, `last_20_runs`, and one group for each engine version and each workflow version a first segment ran on. Each states `machines`, `runs`, `segments` and its `period` (the earliest and latest end time among its runs' rows), and every figure states its `count` and its `denominator`. The file holds counts, denominators, means and medians; it holds no rate and no interval. The page owns the threshold of 10 runs below which a figure shows counts only, and the interval.
- **Finished without an operator's stop (RSA-B10).** A run whose last segment ended with exit code 0 and none of whose segments ended with exit code 4 for the reason `person` or `stopped_by_request`, against all the group's runs. A run that paused and was resumed to exit code 0 counts; a run that ended with exit code 5 does not.
- **No operator answer (RSA-B11).** A run none of whose rows records a decision at a pause (`answered`) from a caller whose kind is not `engine`. An operator is a person or an agent; the engine re-opening a run on its own is not one.
- **Answers (RSA-B12).** The decision that started a segment is one answer. The file gives answers in total and for each cause, each decision (the full word as the row holds it, for example `back:a`) and each step, each against the group's runs.
- **Friction (RSA-B13).** For each step and each kind of counter the rows give for it (`budgets[].counter`), the sum of the runs' values (largest value of a run, RSA-B6) against the number of the group's runs that reached the step. A run reached a step when one of its rows gives the step, in `by_unit` or in `budgets`. Kinds overlap, so a total over kinds is a ranking, not a count of events, and the file never sums them. If one row gives one step and one kind twice, the larger value is taken.
- **Cost and running time (RSA-B14).** Mean and median over the runs none of whose rows gives null for it, each with the number of those runs (`measured`) and the number of the group's runs (`denominator`). A run's cost is the estimated cost its rows give, else the reported cost; a run with null in some row for both is unmeasured. A group with none measured gives null and 0. Cost is rounded to 6 places and seconds to 3.
- **The strings of the file (RSA-B15, RSA-B16).** A word of the file's format, the commit id the command was told, or a value the rows hold (a version, step, cause, decision, counter kind, time). No machine name, no thread name, no path, no free text. `source` states the rows read, the segments counted and the commit id, or `null` when none was given.

## What the rows do not hold

Hand fixes, lines changed and a person's share of answers are not in the rows, so no figure of the file says them. The rows say who answered only as a caller's kind.

## The pipeline

1. The operator publishes the stats branch.
2. The operator regenerates the file with this command from the rows of that branch, giving its commit id with `--commit`, and commits it with the landing. The file is never edited by hand.
3. The stage merge deploys the site.
4. The site build reads only the committed file.
