# Cause rates by workflow version

## Purpose

The rate of a backlog cluster's cause on each workflow version tells a person, from the runs' own records, whether the cause falls after the workflow is changed. This spec states the rate of one cluster's cause at its unit on each workflow version: the occurrences, the denominator they are counted against (the judgements of a criterion for a judge block, the runs that reached the unit for any other cause), the rate, and the first and last run of the version. It owns the verb that prints these rows for one cluster, the row of the workflow's current version that the backlog and the loop report show beside a cluster's all-time count, and the number of runs below which a version has too few to state a rate. Everything is read from run logs and recorded findings: no model is called and nothing is written.

## Depends on

- `promotion-check.spec.md`: real runs (PRO-B12); the current version of a workflow (PRO-B8)
- `run-events.spec.md`: the version a run records (EVT-B10); the records of a unit (EVT-B12, EVT-B13)
- `improvement-proposals.spec.md`: clusters and the ranked backlog (PRP-B12)
- `friction-causes.spec.md`: the judge-block cause (FRC-B19)
- `improvement-data.spec.md`: the loop report (IMD-B22); parameters with provenance (IMD-B23)
- `cause-analysis.spec.md`: an unknown cluster is refused (CAN-B3)
- `version-metadata.spec.md`: the workflow version id (VER-B15)
- `contracts.spec.md`: exit codes (CON-B13)
- `overview.spec.md`: read-only verbs call no model (OVR-B15)
- `runs-without-a-final-exit.spec.md`: the segment a finding was made in (SIL-B51)

## Does not own

- Which clusters exist, how they are ranked and listed, and each cluster's all-time `runs`: `improvement-proposals.spec.md`
- Which runs are real runs: `promotion-check.spec.md`
- How a cause is derived from a run's records: `friction-causes.spec.md`
- The share of a workflow's threads that holds a cause marked `rate`, which decides whether a finding files: `friction-filing-decisions.spec.md`
- The cost, first-try pass rate and outcome mix of two versions: `self-improvement.spec.md`

## Behaviours

### CRV-B1 Only real runs are counted

WHEN a cause is counted for a workflow THE engine SHALL count the workflow's real runs only ([PRO-B12](promotion-check.spec.md)).

- GIVEN ten finished runs of one version and, of the same version, a run of a trial, a dry run and a run at a pause, each of which reached unit `a` WHEN a cause at `a` is counted THEN the denominator counts the ten finished runs only
- GIVEN a run that paused at unit `a` and was resumed to exit 0 WHEN a cause at `a` is counted THEN the run is counted

### CRV-B2 A record counts under the version of its segment

WHEN a real run is counted THE engine SHALL count each record of its log under the version of the segment that holds it, the `content_version` of that segment's `run_started` record ([EVT-B10](run-events.spec.md)), else that record's `workflow_version`, else `?`; count each fault finding under the version of the segment it was made in ([SIL-B51](runs-without-a-final-exit.spec.md)), and under the version of the run's last segment when no segment is found for it; and count the run as one run of every version that one of its segments ran on, so that a run blocked on one version and resumed on a later one is a run of both and its cause is counted on the version it occurred on.

- GIVEN a run whose first segment, on `1.0+aa`, holds a judgement of unit `a` that blocks on `c1` and a finding at `a`, and whose second segment, on `1.0+bb`, holds a judgement of `a` that passes `c1` WHEN it is counted THEN the block and the finding count under `1.0+aa`, the passing judgement under `1.0+bb`, and the run is one run that reached `a` on each
- GIVEN that run and a cluster at unit `b`, of which only the second segment holds a record WHEN it is counted THEN the run is a run of `1.0+bb` only
- GIVEN a log whose `run_started` records hold no `content_version` and the `workflow_version` `0.3.0` WHEN it is counted THEN the run counts under `0.3.0`
- GIVEN a log whose `run_started` records hold neither WHEN it is counted THEN the run counts under `?`

### CRV-B3 A judge block is counted over judgements

WHEN a cluster's cause is `judge_blocked:<criterion id>` ([FRC-B19](friction-causes.spec.md)) THE engine SHALL count, among the `judgement` records ([EVT-B12](run-events.spec.md)) of the cluster's unit in the runs of one version, those that hold a status of the criterion as the denominator and those of them that list the criterion among their blockers as the occurrences.

- GIVEN the runs of one version hold five judgements of unit `a` with a status of criterion `c1`, two of which list `c1` among their blockers WHEN the cluster is counted THEN the occurrences are 2 and the denominator is 5
- GIVEN a judgement of `a` that holds a status of `c2` only and lists `c2` among its blockers WHEN the cluster of `c1` is counted THEN it is in neither figure
- GIVEN a judgement of unit `b` with a status of `c1` WHEN the cluster of `c1` at `a` is counted THEN it is in neither figure

### CRV-B4 Any other cause is counted over runs

WHEN a cluster's cause is not a judge block THE engine SHALL count, among the runs of one version, those that recorded a member finding of the cluster ([PRP-B12](improvement-proposals.spec.md)) as the occurrences and those that reached the cluster's unit as the denominator, each run once. A run reached a unit on a version when a segment of that version (CRV-B2) holds a `unit_entered`, `script`, `check`, `judgement` or `gate` record of it ([EVT-B12](run-events.spec.md)): a unit of any kind writes `gate`, and a script, route or switch unit writes no `unit_entered`.

- GIVEN ten runs of one version that reached unit `a`, three of which recorded findings of the cluster, one of the three recording two WHEN the cluster is counted THEN the occurrences are 3 and the denominator is 10
- GIVEN a run that entered `a` in two visits WHEN the cluster is counted THEN the run adds 1 to the denominator
- GIVEN a run whose log holds a `script` and a `gate` record of script unit `s` and no `unit_entered` record of it WHEN a cluster at `s` is counted THEN the run is in the denominator

### CRV-B5 The row of a version

WHEN the runs of one version have been counted for a cluster THE engine SHALL give the version one row holding `version`, `current` (whether it is the workflow's current version), `per` (`judgements` for a judge block, else `runs`), `runs` (the runs of the version that reached the unit), `engine_versions` (the `engine_version` values, sorted, of the `run_started` records of those runs' segments of the version; the engine version is listed and never divides a row), `occurrences`, `denominator` and `rate` (the occurrences over the denominator, rounded to three places, and null when the denominator is 0 or the row has too few runs (CRV-B7), so that no rate is stated from fewer runs than the limit; the counts stay).

- GIVEN 3 occurrences against a denominator of 40 in a version of 40 runs WHEN the row is read THEN `rate` is 0.075
- GIVEN no occurrence against a denominator of 12 in a version of 12 runs WHEN the row is read THEN `rate` is 0 and `denominator` is 12
- GIVEN a denominator of 0 WHEN the row is read THEN `rate` is null
- GIVEN 2 occurrences against a denominator of 3 in a version of 3 runs WHEN the row is read THEN `rate` is null, `occurrences` is 2, `denominator` is 3 and `too_few_runs` is true

### CRV-B6 The first and the last run of a row

WHEN a row is given THE engine SHALL give it `first_run` and `last_run`, the earliest and the latest of the runs that its `runs` counts, by the time of the last `run_exit` record of each run's segments of the version (the time of the last record there when they hold none), a tie going to the thread name in alphabetical order, each holding `thread` and the exit's time as `ended_at`, and null for both when `runs` is 0.

- GIVEN three runs of one version, `w/t1`, `w/t2` and `w/t3`, that ended in that order WHEN the row is read THEN `first_run` holds `w/t1` and `last_run` holds `w/t3`
- GIVEN a row that counts one run WHEN it is read THEN `first_run` and `last_run` hold that run
- GIVEN a row that counts no run WHEN it is read THEN `first_run` and `last_run` are null

### CRV-B7 Too few runs

WHEN a row's `runs` is below the parameter `rate.min_runs` (10, [IMD-B23](improvement-data.spec.md)) THE engine SHALL set its `too_few_runs` to true, and to false otherwise.

- GIVEN a version of which 9 runs reached the unit WHEN its row is read THEN `too_few_runs` is true
- GIVEN a version of which 10 runs reached the unit WHEN its row is read THEN `too_few_runs` is false

### CRV-B8 A row as text

WHEN a row is printed as text THE engine SHALL print its version, its `occurrences` of its `denominator` followed by its `per`, and its rate as a percentage to one decimal place, and in place of the rate `no runs` when its `runs` is 0, else `too few runs` with its `runs` and the limit (`too few runs (4, needs 10)`) when `too_few_runs` is true, else `rate n/a` when its `denominator` is 0.

- GIVEN a row of 3 occurrences against 40 runs WHEN it is printed THEN the text holds `3 of 40 runs` and `7.5%`
- GIVEN a row of which 4 runs reached the unit WHEN it is printed THEN the text says `too few runs` and holds no percentage
- GIVEN a row of which no run reached the unit WHEN it is printed THEN the text says `no runs`
- GIVEN a judge-block row of 10 runs none of which holds a judgement of the criterion WHEN it is printed THEN the text says `rate n/a`

### CRV-B9 The current version

WHEN the current version of a workflow is needed THE engine SHALL take the content version that the package's files give at that moment ([VER-B15](version-metadata.spec.md)), or for a workflow that is not a package its declared version, as [PRO-B8](promotion-check.spec.md) takes it.

- GIVEN a package that a run recorded as `0.2.0+aa` and a file inside its content digest edited since WHEN the current version is read THEN it is the version that the edited files give, not `0.2.0+aa`
- GIVEN a workflow that is not a package and declares version `0.2.0` WHEN the current version is read THEN it is `0.2.0`

### CRV-B10 The current version always has a row

WHEN no real run of the workflow's current version reached the cluster's unit THE engine SHALL give that version a row with `runs`, `occurrences` and `denominator` 0, `rate`, `first_run` and `last_run` null and `current` true.

- GIVEN a package whose files differ from those of its last run WHEN a cluster's rows are read THEN the current version's row has `runs` 0 and `rate` null, and the row of the version of that last run holds that run's figures
- GIVEN a current version of which one run reached the unit WHEN the rows are read THEN its row has `runs` 1 and `rate` null

### CRV-B11 The verb prints the rows of a cluster

WHEN `improve rates <workflow> <cluster> [--json]` runs THE engine SHALL print one row for each version in which a real run reached the cluster's unit and for the current version, ordered by the time of each version's first run, a current version with no run last, print in text after each row's text (CRV-B8) the thread and the end time of its first and of its last run (CRV-B6) and its `engine_versions`, and be read-only ([OVR-B15](overview.spec.md)).

- GIVEN runs of two versions that reached unit `a`, a cause that occurs in the first and in none of the second WHEN `improve rates` runs on its cluster THEN it prints two rows, the second with rate 0 and its denominator
- GIVEN a version whose runs `w/t1` and `w/t3` ended first and last WHEN `improve rates` prints its row as text THEN the line holds `first w/t1` and `last w/t3`, each with the time the run ended
- GIVEN a workflow whose current version has no run that reached the unit WHEN `improve rates` runs THEN the current version's row says `no runs` and names no first or last run
- GIVEN a state root WHEN `improve rates` runs THEN no file of the state root is created or changed

### CRV-B12 The verb's JSON document

WHEN `improve rates --json` runs THE engine SHALL print one JSON document holding `schema_version` (1), `workflow`, `cluster_id`, `unit`, `cause`, `versions` (the rows, in the order of CRV-B11) and `params` (CRV-B17).

- GIVEN a cluster with rows on two versions WHEN `improve rates --json` runs THEN the document holds those keys and each member of `versions` holds the keys of CRV-B5, CRV-B6 and CRV-B7

### CRV-B13 An unknown cluster is refused

WHEN `improve rates` names a cluster that is not in the workflow's backlog, a twin that a listed cluster links in `twin_of` counting as listed, THE engine SHALL refuse it as `improve analyse` does ([CAN-B3](cause-analysis.spec.md)), before it reads a run log.

- GIVEN an id that no cluster of the workflow has WHEN `improve rates` runs THEN it exits 2 with the message `improve analyse` gives for it and writes nothing
- GIVEN the id that a listed cluster holds in `twin_of` WHEN `improve rates` runs THEN it prints the rows

### CRV-B14 No rate without a unit and a current version

WHEN a cluster names no unit, or its workflow has no current version, THE engine SHALL state no rate for it: `improve rates` exits 2 ([CON-B13](contracts.spec.md)) saying which, and `current_rate` is null in the backlog and the loop report.

- GIVEN a cluster whose cause names no unit WHEN `improve rates` runs on it THEN it exits 2 and says the cluster names no unit
- GIVEN that cluster WHEN `improve backlog --json` lists it THEN its `current_rate` is null
- GIVEN a workflow that has runs on disk and no definition in the catalog WHEN `report --loop` lists its clusters THEN their `current_rate` is null

### CRV-B15 The backlog shows the current version's rate

WHEN `improve backlog` lists a cluster THE engine SHALL show, beside its all-time `runs` ([PRP-B12](improvement-proposals.spec.md)), the row of its workflow's current version: as `current_rate` with `--json`, and in text on the cluster's line as CRV-B8 prints it.

- GIVEN a cluster of 23 runs whose workflow's current version has 3 occurrences against 40 runs WHEN the backlog is printed THEN its line holds `23 runs` and `3 of 40 runs`
- GIVEN a cluster whose workflow's current version has 4 runs that reached its unit WHEN the backlog is printed THEN its line says `too few runs`
- GIVEN that cluster WHEN `improve backlog --json` runs THEN its `current_rate` holds the counts of the row, `rate` null and `too_few_runs` true

### CRV-B16 The loop report lists each cluster with its rate

WHEN `report --loop` lists a workflow THE engine SHALL give its entry `clusters`, each cluster `improve backlog` lists for it in the backlog's order, each holding `cluster_id`, `side`, `unit`, `cause`, `runs` and `current_rate` and each printed as a line in text, whatever the report's window ([IMD-B22](improvement-data.spec.md)).

- GIVEN a workflow with two clusters in its backlog WHEN `report --loop --json` runs THEN its entry's `clusters` holds the two in the backlog's order, each with `current_rate`
- GIVEN a window that starts after every run WHEN `report --loop` runs THEN each cluster's `current_rate` counts every real run of the version

### CRV-B17 The parameter that decides is printed with its provenance

WHEN a document holds a row THE engine SHALL carry in it the parameter `rate.min_runs` with its value and provenance ([IMD-B23](improvement-data.spec.md)): under `params` in JSON and as a last line in text, in the form `report --loop` prints its parameters.

- GIVEN `improve rates --json`, `improve backlog --json` and `report --loop --json` on a state root with rows WHEN they run THEN each document's `params` holds `rate.min_runs` with the value 10 and its provenance

## Acceptance criteria

- CRV-AC1 (CRV-B1): Fixture run logs of one workflow that hold ten finished runs on one version, and a run of a trial, a dry run and a run at a pause of that version, give rows that count the ten finished runs only
- CRV-AC2 (CRV-B2): A fixture run whose segments ran on two versions, blocked by a judge and holding a finding in the first and passing in the second, gives a row for each version with the block and the finding in the first only and the run counted in both, a segment that holds no record of a unit makes the run no run of its version at that unit, and a log with no `content_version` counts under its `workflow_version` and one with neither under `?`
- CRV-AC3 (CRV-B3): Fixture judgements of one unit in which a criterion is a blocker in 2 of 5 on one version and in none of 6 on a later one give, in versions of enough runs, rows of 2 against 5 judgements (rate 0.4) and 0 against 6 (rate 0), and a judgement of another criterion or another unit is in neither figure
- CRV-AC4 (CRV-B4): Fixture runs in which a cause occurs in 3 of the 10 runs that reached its unit on one version and in none of the 10 on a later one give rows of 3 against 10 runs (rate 0.3) and 0 against 10 runs (rate 0), a run that entered the unit twice counts once, and a fixture run whose script unit wrote `script`, `check` and `gate` records and no `unit_entered` record counts as a run that reached it
- CRV-AC5 (CRV-B5, CRV-B6): Every row of a fixture holds `version`, `current`, `per`, `runs`, `engine_versions`, `occurrences`, `denominator`, `rate`, `first_run` and `last_run`, a denominator of 0 and a version of too few runs give a null rate with their counts kept, and the first and last run are the runs that ended earliest and latest
- CRV-AC6 (CRV-B7, CRV-B8): A fixture version of which 9 runs reached the unit has `too_few_runs` true, a null `rate` and a text that says `too few runs` with no percentage, one of which 10 did has it false and its text holds its percentage, one of which none did says `no runs`, and one of 10 runs with a denominator of 0 says `rate n/a`
- CRV-AC7 (CRV-B9, CRV-B10): A fixture package that changed since its last run has the changed version as its current version and a row of 0 runs for it, and a workflow that is not a package has its declared version
- CRV-AC8 (CRV-B11, CRV-B12, CRV-B17): `improve rates` on a fixture cluster prints the rows in order, in text each with the thread and end time of its first and last run, and, with `--json`, the document of CRV-B12 with `rate.min_runs` in `params`, and creates and changes no file of the state root
- CRV-AC9 (CRV-B13, CRV-B14): `improve rates` on an id that no fixture cluster has exits 2 with the message `improve analyse` gives and on a cluster that names no unit exits 2 saying so, and the backlog and the loop report give that cluster, and a cluster of a workflow the catalog lacks, a null `current_rate`
- CRV-AC10 (CRV-B15, CRV-B17): `improve backlog` on fixture clusters shows beside each cluster's `runs` the row of its workflow's current version, as `current_rate` in JSON and on the cluster's line in text, with `rate.min_runs` in `params`
- CRV-AC11 (CRV-B16, CRV-B17): `report --loop` on a fixture state root lists under each workflow the clusters of its backlog with `current_rate`, in text and in JSON, counts the runs of a version outside the report's window too, and holds `rate.min_runs` in `params`
