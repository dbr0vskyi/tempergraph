ENGINE (generic): a user of any workflow exports the aggregate of published run rows with one verb, for a site or a report (issue: #462; needs #459; related #246, #99, #95)

Ready once `ss1` has landed (2026-12-05); later in the order, among the engine requests. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, unit or criterion of a package (rule 18, `HANDOVER.md`; record `the-engine-names-no-workflow`). Owner decision of 2026-12-05 (D44, decision 2): a script first, an engine verb later; the verb replaces the script of `ss1`.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

## The need

The aggregate of published run rows is produced by a script that belongs to one repository. Anyone who runs a workflow and publishes rows of the published format (a stats branch, a shared folder) needs the same aggregate for their own site or report, without a script of their own and without anything specific to one workflow.

## Measured

On 2026-12-05, trunk, engine 0.11.0 (help text and specs read, no verb run):

- `report [window] [--by unit|executor|version|workflow|host|level|schedule] [--supervision] [--loop] [--switch] [--risk] [--json]` reads the local ledger of one machine. `report --supervision` (SUP-B12, `supervision-metrics.spec.md`) computes a 95% Wilson interval for the unattended rate, undesigned touches per run and the median and 90th percentile of `person_wait_s`; it does not read published rows.
- `improve rates <workflow> <cluster> [--json]` gives the rate of one cause per workflow version over the local records (`cause-rates-by-version.spec.md`: 10 runs minimum, no rate under it).
- `central-run-stats.spec.md` (CST) describes the machine index and `stats forget`; `telemetry-export.spec.md` exports traces. No verb exports an aggregate of published rows. Open issue #246 asks `stats` for more totals over the local rows; it does not read published rows.
- Published rows (stats branch `29c99b76`, 266 rows, 76 threads, 1 machine, schema version 1) key a segment by machine, thread id and segment; the script of `ss1` turns them into one data file.
- Verbs added to `engine-cli.spec.md` by queued requests: `a1`, `a3`, `a3b`, `o1b`, `o1c`, `o2`, `o2b`, `o4`, `i277c`, `j1a`, `j1b`, `j1c` (HANDOVER, limit lines of `j1`).

## Acceptance criteria

1. One verb reads rows of the published format (a rows file or a folder) and writes the aggregate as JSON with a `format` field, to a file or standard output. Steps, friction kinds, causes and versions in the output come from the rows; the engine's code and the engine fixtures name no workflow; a fixture with two different workflows' rows (neither one named in the engine) gives both aggregates.
2. For the rows of the `ss1` fixture the verb gives the same figures as the committed expected file of `ss1`; a test compares the two over every figure (counts, denominators, windows, versions), so equality is proved and not stated.
3. The output is the same bytes on a second run; the verb reads no field outside the published ones, no run store and no network; a row with an unknown schema version or a missing field is reported by its key and field with a non-zero exit and no file written; the output holds ids, enums and numbers only, proved by the same walk as `ss1`.
4. The script of `ss1` is removed in this run, and the committed data file is regenerated through the verb with unchanged figures; the pipeline document and the operator's landing step name the verb in its place.
5. The spec states each behaviour with an id and the verb is listed in `engine-cli.spec.md`; the spec says which figures `report --supervision` (SUP-B12) already computes and which the verb reuses from it, and the verb does not compute a second, different value for the same figure; each new test carries the id it proves.

Version numbers and change-note ids are assigned at merge; stamps and generated files are not edited by hand. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest` over the test files the run creates and `tests/test_reports.py`, `ruff check src tests` and `mypy` in the same folder; the full engine suite is not a command of this run.

## Proposed design (not binding)

- Whether `report --supervision` already computes part of it is settled in discovery: if a shared reader of rows exists or can be extracted, the verb sits beside `report` (for example a `stats aggregate` form); if not, the verb is new and its spec says why. Discovery may choose otherwise and says why.
- The counting rules of `ss1` become the spec's behaviours; the format version stays `1` if the output is unchanged.
- A decision record, if discovery finds one is needed (the verb reads rows another machine published: whose rows count); it stands beside or replaces whole (D38), and the run says which.

## Out of scope

The page and its views (`ss2`, `ss3`); publishing rows; reading a stats branch over the network; an aggregate over a run store's local ledger (that is `report` and #246); other formats than JSON; a change to the published row schema or the publisher's allow-list.

Likely files: `cli/` (a new verb module and its entry in `cli/main.py`), a new reader module under `observe/`, `engine-cli.spec.md`, a new spec, possibly an engine decision record and `docs/adr/README.md`, `supervision-metrics.spec.md` if figures are shared, engine tests and fixtures, the script and the pipeline document of `ss1`, the committed data file, the version file and one change note.

Must not run beside: a request that adds a verb to `engine-cli.spec.md` or edits `cli/main.py` (`a1`, `a3`, `a3b`, `o1b`, `o1c`, `o2`, `o2b`, `o4`, `i277c`, `j1a`, `j1b`, `j1c`), a request that edits `cli/report.py`, `observe/` readers or `supervision-metrics.spec.md` (`f4b`, `i210b`, `i280`, `i277c`, `i246` if drafted), a request that adds an engine decision record or edits `docs/adr/README.md` (`h2a2`, `g2`, `p1`, `j1a` if it writes one), and `ss1`, `ss2`, `ss3` (it removes the script and regenerates the file they use). So it starts after the queued `j1` set and the verb-adding requests named above have landed. It may run beside a package-only run and beside an engine request that touches none of these files. Expected lane: standard; if triage finds it too large, split before launch (rule 16): the verb with equality to the fixture (criteria 1 to 3 and 5), then the swap of the script (criterion 4).

After it lands:

- The operator regenerates the committed data file through the verb once and compares it with the file made by the script: they must agree byte for byte; a difference is stated on the issue.
- Whether `report --supervision` and the verb now agree on the figures they share is stated on the issue.

Order: slot 1, among the engine requests, after `i295b` (that is, after `i277c` and the queued `j1` set of slot 2), ahead of `i296`.
