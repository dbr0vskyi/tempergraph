# Triage: ss4

## Task

`batch-queue/tasks/ss4-engine-verb-exports-run-aggregate.md` (issue #462): an engine verb that reads published run rows and writes the aggregate as JSON, replacing the script of `ss1`.

## Acceptance criteria

1. One verb reads rows of the published format (a rows file or a folder) and writes the aggregate as JSON with a `format` field, to a file or standard output. Steps, friction kinds, causes and versions in the output come from the rows; the engine's code and the engine fixtures name no workflow; a fixture with two different workflows' rows (neither one named in the engine) gives both aggregates.
2. For the rows of the `ss1` fixture the verb gives the same figures as the committed expected file of `ss1`; a test compares the two over every figure (counts, denominators, windows, versions), so equality is proved and not stated.
3. The output is the same bytes on a second run; the verb reads no field outside the published ones, no run store and no network; a row with an unknown schema version or a missing field is reported by its key and field with a non-zero exit and no file written; the output holds ids, enums and numbers only, proved by the same walk as `ss1`.
4. The script of `ss1` is removed in this run, and the committed data file is regenerated through the verb with unchanged figures; the pipeline document and the operator's landing step name the verb in its place.
5. The spec states each behaviour with an id and the verb is listed in `engine-cli.spec.md`; the spec says which figures `report --supervision` (SUP-B12) already computes and which the verb reuses from it, and the verb does not compute a second, different value for the same figure; each new test carries the id it proves.

## Intent

- Goal: anyone who publishes run rows of the published format can build the same aggregate for their own site or report with an engine verb, with no script of their own and nothing tied to one workflow.
- In scope: the verb and its reader of rows; its spec behaviours and criteria; its entry in `engine-cli.spec.md`; engine tests and a two-workflow fixture; removing the `ss1` script (`site/tools/run_stats.py`) and regenerating the committed data file through the verb; naming the verb in the pipeline document and the operator's landing step; the statement of which figures are shared with `report --supervision`; one change note and the version file as the repository's process requires.
- Out of scope: the page and its views (`ss2`, `ss3`); publishing rows; reading a stats branch over the network; an aggregate over a run store's local ledger (`report`, #246); formats other than JSON; any change to the published row schema or the publisher's allow-list; hand-edited stamps or generated files.
- Assumptions:
  - A1: the existing specs `run-statistics-aggregate.spec.md` (RSA) and `published-run-rows.spec.md` (PRR) already state the counting rules and the refusals, so they are extended and the verb's behaviours are added to them, not a duplicate spec. If wrong: a second spec duplicates RSA rules and the structure check or the next reader finds two owners.
  - A2: format version stays `1` and the figures stay unchanged, because criteria 2 and 4 require equal figures. If wrong: the committed file and RSA-B16 change.
  - A3: the verb takes the commit id as an option the way the script does, because RSA-B17/B18 make the file state it. If wrong: RSA-B17 and criterion 3 (same bytes) are measured differently.
  - A4: the split the task suggests (verb first, swap of the script second) is not taken unless discovery finds the run too large. If wrong: the run needs a second task.
  - A5: the task's "Ready once ss1 has landed" is met, because `docs/tasks/ss1.report.md` and `site/tools/run_stats.py` exist on this branch. If wrong: criterion 4 has nothing to remove.

## Existing documents

- `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md`: RSA-B1 to RSA-B18, RSA-AC1 to RSA-AC12; states every counting rule, determinism, no run store, no network, no clock, the `format` field, the strings walk (RSA-AC11), the commit id. It names "the aggregator", not a verb, and does not say that it is an engine verb.
- `plugins/tempergraph/docs/specs/published-run-rows.spec.md`: PRR-B1 to PRR-B11; rows from a file or a checkout, the facts, fields outside them not read, an unknown schema version or a missing fact refused, a refused row reported, a refusal writes nothing.
- `plugins/tempergraph/docs/specs/supervision-metrics.spec.md`: SUP-B12 workflow aggregates over the engine's own ledger (unattended rate, touches, person wait); the RSA spec says it does not own those.
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: CLI-B13 and CLI-B14 (reports, verbs owned by other specs); no verb that exports published rows.
- `plugins/tempergraph/docs/specs/cli-help.spec.md`: CLI-B28, CLI-B31, CLI-B32; the verb's help and its place in the grouped list.
- `plugins/tempergraph/docs/specs/central-run-stats.spec.md`: CST-B14 aggregate reader, CST-B15 projection; reads sink rows for `stats`, not published rows to a file.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: EWB-B1 to EWB-B7; the engine names no workflow, fixtures included.
- `plugins/tempergraph/docs/specs/run-statistics-page.spec.md`: the page that reads the data file (RSP-B7); its figures must not change.
- `docs/tasks/ss1.report.md`, `site/tools/run_stats.py`, `site/tools/run-stats-counting-rules.md`, `site/data/run-stats.json`: the script, its rules and the committed file the verb must reproduce.
- `plugins/tempergraph/engine/src/tempergraph/observe/supervision_report.py`: the code behind `report --supervision`; the shared reader is looked for here.

## Uncertainties

- U1 names: what is the verb's form (a `stats aggregate` form beside `report`, a verb of its own) and its options (rows path, commit id, output file)? Shapes which `engine-cli.spec.md` behaviour and help text are written. Route: docs
- U2 existing behaviour: does `report --supervision` (SUP-B12) compute any figure the aggregate also holds, and does a shared reader of rows exist? Shapes whether the verb sits beside `report` and which figures criterion 5 lists as shared. Route: code
- U3 dependencies: whose rows count when the verb reads rows another machine published, and does that need a decision record beside or replacing a record whole? Shapes whether a new record is written. Route: docs
- U4 existing behaviour: what does the `ss1` script do that RSA and PRR do not state (field mapping, how a folder is read, a row that gives a step twice, exit codes and messages of a refusal)? Shapes which behaviours are extracted. Route: code
- U5 dependencies: where does the `ss1` fixture and its expected file live (under `site/`), and may an engine test read them, since criterion 2 compares the verb with that file and the engine's tests live in the engine? Shapes where the fixture is copied or moved. Route: code
- U6 failures: criterion 3 says a bad row is "reported by its key and field"; PRR-B10 says a refused row is reported. Are the two the same format of report, and what exit code does the verb give? Detail of the refusal text and exit code. Route: plan
- U7 limits: the task names a possible split into two runs; does the size of the work (spec, verb, tests, removal, regeneration) fit one run? Detail of sequencing. Route: plan

## Gaps

- G1 spec gap: an engine verb that exports the aggregate of published rows (form, options, output to file or standard output, exit codes). The owner is `engine-cli.spec.md`, with the aggregate's rules staying in `run-statistics-aggregate.spec.md`. Searched `plugins/tempergraph/docs/specs/` for "aggregate", "published rows", "stats aggregate": RSA names only "the aggregator" and no verb. Findable
- G2 spec update: the aggregator of RSA runs as an engine verb that reads a rows file or a folder, for any workflow, and its fixture of two workflows' rows. The owner is `run-statistics-aggregate.spec.md` (RSA-B2, RSA-B15; PRR-B1 for the rows). Searched RSA and PRR for "folder", "two workflows": a rows file or checkout only, no scenario with two workflows. Findable
- G3 existing behaviour: which figures `report --supervision` already computes and which the verb reuses, with one value for one figure. The owner is `supervision-metrics.spec.md` (SUP-B12) for its figures and `run-statistics-aggregate.spec.md` for the boundary. Searched both specs for the shared figures: RSA "Does not own" names SUP only as a different aggregate; `supervision_report.py` is not read by the specs. Findable
- G4 existing behaviour: what the `ss1` script does with a folder, with output to standard output and with refusals beyond what PRR states. The owner is `published-run-rows.spec.md`. Searched `site/tools/run_stats.py` and PRR for "folder", "stdout": to be read in code. Findable
- G5 decision needed: whose rows count when the verb reads rows another machine published. The owner is `published-run-rows.spec.md`; a decision record only if discovery finds one is needed. Searched `plugins/tempergraph/docs/adr/` for "published", "machine": `a-run-is-a-thread-counted-under-the-versions-of-its-first-segment` covers counting a run, not whose rows count. Findable
- G6 spec update: the same bytes on a second run, no run store, no network, no clock, strings of the file. Covered by RSA-B1 and RSA-AC1
- G7 spec gap: the removal of the `ss1` script and the pipeline document's and the landing step's naming of the verb. The owner is `run-statistics-aggregate.spec.md` only if it says how the data file is produced; otherwise it is a document edit with no behaviour. Searched `plugins/tempergraph/docs/specs/` for "run_stats", "landing": nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
