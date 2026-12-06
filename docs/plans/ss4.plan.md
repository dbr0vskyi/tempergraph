---
task: ss4
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md, plugins/tempergraph/docs/specs/published-run-rows.spec.md, plugins/tempergraph/docs/specs/engine-cli.spec.md, plugins/tempergraph/docs/specs/cli-help.spec.md, plugins/tempergraph/docs/specs/supervision-metrics.spec.md, plugins/tempergraph/docs/specs/contracts.spec.md, plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md, plugins/tempergraph/docs/specs/version-metadata.spec.md]
---

# Plan: the engine verb `aggregate` replaces the script of ss1

## 0. Hand-off

- Triage note: `docs/tasks/ss4.triage.md`; hand-off: `docs/tasks/ss4.handoff.md`.
- Specs read: `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md` (RSA-B1 to RSA-B20, RSA-AC1 to RSA-AC16), `plugins/tempergraph/docs/specs/published-run-rows.spec.md` (PRR-B1 to PRR-B14, PRR-AC1 to PRR-AC9), `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B7, CLI-B14, CLI-B15, CLI-AC8; CLI-AC3 and CLI-AC7 through their drift tests), `plugins/tempergraph/docs/specs/cli-help.spec.md` (CLI-B28, CLI-B31, CLI-B32), `plugins/tempergraph/docs/specs/supervision-metrics.spec.md` (SUP-B12), `plugins/tempergraph/docs/specs/contracts.spec.md` (CON-B13), `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` (EWB-B2, EWB-B3).
- Extra files opened beyond the hand-off's list, each for what the list did not answer: `.claude/rules/temperspec/plan.rule.md` and `documents.rule.md` (the format); `tempergraph.commands.json` and `tempergraph.regenerations.json` (which verification commands are allowed, and which files a regeneration writes: none of the files below is an output); `plugins/tempergraph/engine/tests/test_operator_surface.py` (lines 55-68, the test of CLI-AC17 that every verb is grouped once); `plugins/tempergraph/engine/tests/test_engine_workflow_boundary.py` (how the engine suite checks that no workflow is named); `plugins/tempergraph/engine/tests/test_cli.py` (line 36, the `cli` helper that tests call); `plugins/tempergraph/engine/tests/fixtures/` (the folder where an engine fixture lives); `CONTRIBUTING.md` (lines 201-212, the version and change-note rule), `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.11.0.json` and `plugins/tempergraph/engine/src/tempergraph/data/release.json` (the shape of a change note and the version places); `site/tests/test_stats_page_site.py` and `site/tests/test_stats_page_text.py` (they read the committed data file and never the script, so they stay).
- Why this design: the verb is a module pair of its own (a reader of rows under `observe/`, the counting beside it) and a command module under `cli/`, ported from the script `site/tools/run_stats.py` so that the same rows give the same bytes (RSA-AC16). No shared reader of rows exists in the engine (hand-off U2), so nothing is extracted from `report --supervision`; RSA-B20 states that no figure is shared. The ported tests of `site/tests/test_run_stats.py` move to the engine with their ids; the engine reads nothing under `site/`.
- Limits the plan states and does not hide:
  - AC 4, regeneration: the rows of the stats branch behind `site/data/run-stats.json` are not in the repository, so the verb cannot rebuild that file in this run. The file stays as committed (its bytes unchanged), and what proves that the verb gives the script's bytes is the equality test of R2 over the rows fixture with the expected aggregate that the script gives for it. The operator's regeneration through the verb and the byte comparison after landing stay the owner's after-landing step in the task (lines 47-50 of the task file). The code report says so.
  - AC 3, "reported by its key and field": PRR-B10 (accepted by `ss1` for the same wording) reports a refused row by its line and the field and never by machine or thread name, because RSA-B15 and PRR-B10 keep those names out of every output. The plan keeps PRR-B10; the code report names this reading.
  - The task says version numbers and change-note ids are assigned at merge, and `CONTRIBUTING.md` requires a raised version with a change note for shipped engine content. R6 builds the note and the version places with the next minor number (a verb is kind `added`, VER-B32) as a working number that the merge may renumber.
- Settled lines of the hand-off's `Left to the plan`, each by the requirement that covers it:
  - U6: PRR-B10 kept, exit 2 (R3). U7: one run, four phases, verb first and swap last, so a halt after phase 3 leaves a working verb and the script still in place (A4 of the triage note).
  - No committed expected file exists for the fixture rows: phase 2 captures it by running the script once on the fixture rows, before phase 4 removes the script (R2).
  - Format words of the file (`format`, `rule_set`, `rules_document`, `min_runs_for_rate`, `version_order`, `source`, the fields of a group): ported with their values from the script, version 2, rule set `thread-first-segment-v2` (R2, R4).
  - Field names of a row: taken from the script's table (R1).
  - RSA-B2 and RSA-AC2: `aggregate` is a light verb in `main()` so no registry or catalog is built, and its test makes the home and the state root unreachable (R3).
  - Registration in `VERBS`, `RESERVED_VERBS`, `HELP_GROUPS`, the dispatch table, help text of the verb and its three arguments (R5).
  - Standard output text against file bytes (RSA-B19): the test compares the JSON text (R1).
  - An output path that cannot be written: no behaviour is written; the error reaches the engine's own handler of an unforeseen error (CLI-B19, exit 1), so no row is needed beyond the refusal tests of R3.
  - The same version strings from two workflows fall into one group: the two-workflow fixture uses different version strings (R1).
  - Temporary file and move into place: kept in the port so that a reader never sees a half-written file (R3).
  - A pair given twice in one row, equal copies keeping the smaller `ended_at` text, the file mode: ported as the script has them; no behaviour is stated and no test pins them (no row).
  - The remaining site test `test_ac5_committed_file_names_its_source_and_its_document` reads `FORMAT_WORDS` from the script; its walk needs no list because every format word already fits the text pattern it also checks, so it moves to a site test file of its own with a local walk (R4).
  - `report --supervision` and the verb: no shared figure and no second value (R5).
  - Reach leads checked: `observe_cli.py`, `supervision_cost.py` (an unknown verb is class `other`, no change), `supervision_report.py` (read only, no change), `site/statspage.py`, `site/build.py` and `site/tests/conftest.py` (read the committed file only, no change). `author.py` is the precedent for `--out` and needs no change.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | One verb, `aggregate <source> [--out <file>] [--commit <hex>]`, reads a rows file or a folder holding `accumulated/runs.jsonl` and writes the aggregate as JSON with a `format` field to the file `--out` names (its folder made) or to standard output; steps, kinds of counter, causes, decisions and versions come from the rows only; no engine source or fixture names a workflow; a fixture of rows from two workflows gives both aggregates | RSA-B19, RSA-B12, RSA-B13, RSA-B15, RSA-B16, PRR-B1, PRR-B2, RSA-AC13, RSA-AC14, PRR-AC1, CLI-B15, CLI-AC8, EWB-B2, EWB-B3 |
| R2 | AC 2 | For the rows of the `ss1` fixture the verb gives the same figures as the expected aggregate the script gives for them, kept with the engine's copy of the fixture; a test compares every count, denominator, period, version and figure of every group | RSA-AC16, RSA-B1, RSA-B3 to RSA-B14, RSA-B16, RSA-B17, RSA-AC3 to RSA-AC10 |
| R3 | AC 3 | The same rows in any order give the same bytes; only the rows and the commit id are read (no run store, network or clock); a row with an unknown schema version or a missing fact, a line that is not a row, a source that gives no row and a commit id that is empty or not hexadecimal are each refused with exit 2, reported by line and field (never by text of the row), and no file written, an existing file kept; every string of the output is a word of the format, the commit id or a value the rows hold | RSA-B1, RSA-B2, RSA-B15, RSA-B17, RSA-B18, PRR-B3 to PRR-B14, RSA-AC1, RSA-AC2, RSA-AC11, RSA-AC12, PRR-AC2 to PRR-AC9 |
| R4 | AC 4 | The script `site/tools/run_stats.py` and its test file leave the repository; the committed data file keeps its bytes and its test of format, rule set, commit and strings stays on the site side without the script; the pipeline document and the operator's landing step name the verb in the script's place | RSA-B16, RSA-B19, RSA-AC16 |
| R5 | AC 5 | `aggregate` is registered as a verb (verb list, reserved words, help group, dispatch, help text of the verb and its options) and listed in `engine-cli.spec.md`; the aggregate holds none of the figures `report --supervision` computes, so no figure has a second value; every new test carries the id it proves | RSA-B19, RSA-B20, RSA-AC14, RSA-AC15, CLI-B7, CLI-B14, CLI-B15, CLI-B28, CLI-B31, CLI-B32, CLI-AC3, CLI-AC7, CLI-AC8, CLI-AC17, SUP-B12 |
| R6 | AC 5 | The change is carried by one engine change note and the raised version in each of the engine's version places, as the repository's process requires for a new verb | VER-B32, VER-AC18 |

## 2. Phases

### Phase 1: The reader of published rows

Goal: a rows file or a folder is read into segments by an engine module that takes exactly the facts of PRR-B2, refuses every row and source the PRR behaviours name, and reports each refused row by its line and field with nothing of the row's text.
Weight: medium

### Phase 2: The counting and the equality with the script

Goal: the aggregate document and its JSON text are built from the segments by the rules of RSA-B4 to RSA-B17, and equal, for the engine's copy of the `ss1` fixture rows, the expected aggregate captured from the script for the same rows; a second fixture of two workflows' rows gives both aggregates.
Weight: heavy (many-tests)

### Phase 3: The verb

Goal: `aggregate <source> [--out <file>] [--commit <hex>]` is a registered, grouped and helped verb that writes the aggregate to a file or to standard output with exit 0, refuses with exit 2 and no output, and reads nothing but its rows and commit id.
Weight: medium

### Phase 4: The swap, the records and the version

Goal: the script and its test file are removed, the site's remaining test of the committed data file runs without the script, the pipeline document and the landing step name the verb, and the engine's change note and version places carry the new verb.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_published_rows.py tests/test_run_aggregate.py tests/test_aggregate_verb.py tests/test_contract_tables.py tests/test_operator_surface.py tests/test_cli_help.py tests/test_engine_workflow_boundary.py tests/test_version_places.py tests/test_repository_versions.py tests/test_reports.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python -m pytest site/tests/test_run_stats_data.py site/tests/test_stats_page_site.py site/tests/test_stats_page_text.py`

## 4. Docs to update

- `site/tools/run-stats-counting-rules.md`: names the script `run_stats.py` and its command line (the first paragraph, the section "The command" and step 2 of "The pipeline"); after the change the verb `aggregate` produces the file, so the sentences name the verb with `--out site/data/run-stats.json` and `--commit`; the rules, the field table and the file stay because the committed data file names this document and a site test opens it.
- `batch-queue/HANDOVER.md`: the pipeline order (line 363) says "the aggregate script of `ss1`; later the verb of `ss4`" and the landing step (line 707) says "until `ss4` lands the script of `ss1`, afterwards its verb"; after the change the verb is the only way and both lines name `tempergraph aggregate <rows> --out site/data/run-stats.json --commit <hex>`.
