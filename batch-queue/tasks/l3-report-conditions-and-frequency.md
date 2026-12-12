A loop report states the conditions of the finding and how often its cause occurs by workflow and engine version (issue: #475; related #395, #467, #437, #450, #210, #382, #414, #456; owner direction D46, 2026-12-05)

Ready once `l2-report-shows-what-differed-and-the-requirement` has merged (shared files). Slot 2, third of five (`l1` to `l5`, #473 to #477), after `m7` (the line is in `NEXT-ORDER.md`). ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture workflow that names no workflow. Owner direction of 2026-12-05 (D46, `HANDOVER.md`): reports must give enough to fix, without exposing sensitive details.

Note of 2026-12-12 (start of the run): `l2` has merged (trunk `cfb037726`, engine 0.12.0 unreleased), so the order condition holds. What `l2` and the landings since brought, and this request builds on and does not change: every published value is a field of a declared type that passes the publish boundary and its closed sets; a path of the user's project is published only in a report filed to the run's own repository and reads `withheld` elsewhere, with the line and a digest (owner's decision of 2026-12-10; a new record narrows C2 of the accepted record on loop reports); a digest is shown only for a text of 40 characters or more; a declared text is written on one line with no markup characters. Any value this request adds to a report follows the same rules: no free text of a run, no path or name of the user's project outside the run's own repository, a test with a canary for each new field. Facts under "Measured" date from 2026-12-05 and are measured again at discovery on the base. The change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` with a human `line` of at most 25 words, a `group` and a `kind` the version check accepts; its id is assigned at merge. A change to an existing assertion is listed in the report with its reason; a test about what a report shows is never weakened to pass.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- The table of fields and its types (`l1`): a setting's key is an id, its value a number, an enum or a boolean; a string value has no type and is never published.
- `cause-rates-by-version.spec.md` (CRV-B2 to CRV-B13, landed with `m5`): the rate of a cause per workflow version over runs that reached the unit, counts only under `rate.min_runs` (10). The report reads that figure through the code behind `improve rates` and builds none of its own. #467 (leftovers of `m5`: threads left out, a twin's threads, a unit with an item suffix) changes what that code counts; where it has landed the report shows its counts.
- `killed-commands.spec.md` (KIL-B6 to KIL-B8: `limit_s`, `elapsed_s`, `last_finished_s` in the pause and the detail) and `command-turns.spec.md` (TRN-B5: the seconds waited for the machine's turn). Criterion 4 of `g4a` (landed 2026-12-05) adds to a pause for a command ended at its limit whether another run's command held or waited for the machine's turn and the seconds it waited: those records exist and are published here.
- `i210b-report-fields` (queued): shows the names of the overridden keys with no values, the engine build digest and the mode. This request adds the values of the settings that are numbers, enums or booleans; it does not repeat the names block.
- `security.spec.md` (SEC-B9): a command's arguments, a reference's content and a string setting stay in local evidence.

## Measured

Over the 31 loop-filed issues (#114 to #472), engine 0.11.0, trunk `113c7a51`, read-only:

| Fact | Count |
|---|---|
| Bodies that give engine, workflow version, executor, model, mode, Python, operating system | 31 of 31 |
| Bodies that give settings that differ from the defaults, the workspace mode, task size or input sizes | 0 of 31 |
| Bodies with a frequency | 26 a bare count ("runs N", no denominator), 5 none; with a denominator, versions, first and last seen: 0 |
| Issues the cause rates per version could have given a denominator for | 26 |

Case #414 and #456 (threads `i325`, `h2a`, unit `code`): the pause for a command ended at its limit holds `limit_s` 1,799.84, `elapsed_s` 1,799.87, `last_finished_s` 1,261.6 (70 % of the limit), and neither issue shows any of the three; #456's remedy asks to change the criterion. Case #382 (thread `o3`): 235 of 565 reading findings were over their cap of 1,500 characters and cut before the judge read them; the diagnosis is in a comment only. Whether another run was live while a segment ran is not recorded as a count; `turn_wait` records exist for a command that waited, and the facts of `g4a` for a killed command.

## Acceptance criteria

1. A report states the settings whose value differs from the workflow's default, by key and value where the value is a number, an enum or a boolean, and by key alone otherwise, and the workspace mode; a thread that predates the record shows `not recorded` and still files.
2. For a command ended at its limit a report states the seconds it was given, the seconds it ran, the duration of its last finished run, the command's declared prefix as a tool name, whether another run's command held or waited for the machine's turn while it ran, and the seconds it waited.
3. A report states, by reference key, the size of each input the step and the judge were given and how many values were cut at their declared cap.
4. A report states the cause's rate by workflow version and engine version (runs with the cause, runs that reached the unit) with first and last seen, as counts alone under the engine's minimum of 10 runs; the figures equal what `improve rates` prints for the same cause, workflow and versions. A "seen again" comment carries the same blocks.
5. A canary in a string setting, in a command's arguments or in a reference's content appears nowhere in a body, comment, title or label.

The specs state the behaviour within their byte budgets, each new test carries the id of the criterion it proves, a fixture for each of criteria 1 to 4 shows `not recorded` for a thread that predates its record, nothing in the engine names a workflow, and the engine test files named below, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_issue_context.py tests/test_loop_issues.py tests/test_filing.py tests/test_cause_rates.py tests/test_cause_rates_cli.py tests/test_killed_command_facts.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `improve/rates.py`, `improve/loop_report.py`, `improve/issue_context.py`, `improve/filing.py`, `improve/pause_facts.py`, `settings.py` (the catalog's types), the status row's `settings_digest` and `overridden_keys`. Discovery may choose otherwise and says why.

- Values only of settings the catalog declares as number, enum or boolean; the default comes from the catalog or the workflow's declaration.
- Sizes from the session digests and the cut counts of the step's values.
- The rate through the function `improve rates` calls, with the finding's cause and the workflow's version in force; first and last seen from the cluster's records.
- An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

How many other runs were live on the machine during a segment: no count is recorded today, and `g4a` records only whether another run's command held the turn. A count needs a record of its own; it belongs to a follow-up of #437 (`g2`, which records waits for the turn, not a count), and this request lists it as `not recorded`. Also: the typed table (`l1`); digests, deltas and the requirement's wording (`l2`); the remedy rule and one report per pause (`l4`); the names block of `i210b`; changing what `improve rates` counts (#467); a person's rate page (`ss2`, `ss3`).

Likely files: `improve/issue_context.py`, `improve/filing.py`, `improve/rates.py` or `improve/loop_report.py` (a read, not a second count), `improve/pause_facts.py`, `improve/report_fields.py` (from `l1`), `loop-issues.spec.md`, `cause-rates-by-version.spec.md`, a spec, tests, the version files and one change note.

Must not run beside: `l1`, `l2`, `l4`, `l5`; a request that edits `improve/filing.py`, `improve/issue_context.py` or `improve/rates.py` (`f1a`, `f2a`, `f2b`, `f5`, `i210b`, `i-filing-baserate`, `i-filing-cap`, `i196c`, `i301b`, `i255b`, `i228a`, #466, #467), `cli/improve.py` where it prints rates (#467, `i296`, `i256`), `settings.py` (`i208b`, `e1`); `pause_facts.py` (`h2a2`, `o1b`, `o1c`, `o2`). May run beside a package-only run, `j1b`, `j1c` and `m7`. Expected lane: standard. Cost class: standard.

After it lands: the three cases #414, #456 and #382 are re-read against a rebuilt body, and what a reader can now tell (machine load or workflow, still occurring or not) is stated on #475.

Order: slot 2, after `l2` and `m7`; before #443.
