---
task: q6b
complexity: complex
status: in-progress
specs: [plugins/temperspec-tgraph/docs/specs/traceability-matrix.spec.md, plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md, plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md, plugins/temperspec-tgraph/docs/specs/side-by-side-runs.spec.md, plugins/temperspec-tgraph/docs/specs/code.spec.md, plugins/temperspec-tgraph/docs/specs/phase.spec.md, plugins/temperspec-tgraph/docs/specs/overview.spec.md]
---

# Plan: a traceability matrix that the phase, code and outcome checks read

## 0. Hand-off

- Triage note: `docs/tasks/q6b.triage.md`
- Hand-off: `docs/tasks/q6b.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/traceability-matrix.spec.md` (whole), `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md` (RCM-B10, RCM-B11, RCM-AC10, RCM-AC11), `plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md` (CRT-B16, CRT-AC17), `plugins/temperspec-tgraph/docs/specs/code.spec.md` (line 14). The other specs of the reading list (`side-by-side-runs.spec.md`, `phase.spec.md`, `overview.spec.md`, `package-neutrality.spec.md`) are read only at the lines the hand-off names, and I did not read their other behaviours.
- Extra files opened, for what the list does not answer: `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (how `ctx.run` resolves a declared command, applies the check's limit and answers `left_to_gate`); `tempergraph.regenerations.json` (which outputs are regenerated, so no row edits them, and which paths are bookkeeping); `plugins/temperspec-tgraph/changes/0.9.0.json` (the file of the change note); `plugins/temperspec-tgraph/README.md` lines 13 and 116 (whether a sentence becomes false, see section 4); `plugins/temperspec-tgraph/workflow/temperspec/regeneration.py` (the precedent of a document under `.tempergraph/` that is never committed).
- Why this design: the program part is one new module of the package that reads `collect_commands` from the repository's commands file, runs each entry through the check context's resolver, builds the rows, writes the document and records the seconds. The three checks call it where they read an id today and fall back to their present reading when it builds no matrix. No engine change is made (EWB-B6, EWB-B7 ask nothing).
- Owner decisions taken: U2 and G6 answered `a`, with the condition that a test that is no lead is `no lead found` and never `through a public entry point` (TRM-B4, TRM-B5). The open question of the hand-off is taken as `a`: this repository's `tempergraph.commands.json` is not edited, so the matrix is not built on this repository's own runs until it declares `collect_commands`; the code report says so (criterion 4).
- Left to the plan, settled:
  - U5, the document: `.tempergraph/traceability/<check>.md` for `phase`, `code` and `outcome`; the folder is under `.tempergraph/`, which the checks already leave out of changed paths and commits (`IGNORED_BY_LANE`, the regeneration report); no hand-over document of the independent review (IRV-B5, IRV-B6) names it. The time record is `.tempergraph/traceability/time.json`, one entry per check (and per phase item) with its seconds and a `total_s`. A step's file at either place is never read; each build rewrites the document (TRM-B10, TRM-B12, TRM-B13).
  - U6, the limit: a collection command runs through `ctx.run` under the check's own limit and gets no special turn. A command that is refused, does not start, is left to the gate (a preview), times out or exits other than 0 gives no matrix, the seconds it ran are recorded, and the evidence names the reason. The package does not add the command to `long_commands`: the repository decides (TRN-B27).
  - Criteria asked, per check: the phase check the ids of the test rows of its phase, the code check those of the plan's test rows, the outcome check those `_traced` wants today. For the phase and code checks a collected test counts for a criterion only in the row's file (CRT-B1); for the outcome check in any collected test of the workspace.
  - A collected name is found in its test file by the readers the checks use today (`_test_ranges`, `_test_spans`, class parts, bracketed parameters, JavaScript `it(`); a collected test whose text is not found carries a criterion only by its name.
  - Two commands that list one test give one row. An output line whose path is absolute or names no file of the repository is not a collected test.
  - A failed collection gives evidence and no finding, and no `maybe` on `ts-traced`.
  - A check that asks no test of any criterion runs no collection and its evidence says the matrix was not built because no criterion asks a test.
  - `ts-code-named` is unchanged. A `collect_commands` entry that a step adds puts the commands file among the changed paths (RCM-B9); nothing changes there.
  - Tests that pin a pass on an id in a comment: the tests that name the three criteria (`tests/test_criterion_tests.py`, `tests/test_phase_coding.py`, `tests/test_side_by_side_runs.py`, `tests/test_outcome_pause.py`, `tests/test_outcome_pause_run.py`, `tests/test_gate_criteria.py`, `tests/test_temperspec.py`) declare no collection command and keep passing as the proof of criterion 4; any that has to change goes in the code report with its reason.
  - Fixtures of criterion 3 name nothing of a repository (PNT-B1).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | Where the collection can be read, a check builds a matrix with one row for each pair of a criterion it asks a test of and a collected test that carries it, with the criterion's behaviours (none for a task criterion `AC <n>`) and the test with its file; a test with a skip or expected-failure mark is marked skipped | TRM-B1, TRM-B2, TRM-B3, TRM-AC1, TRM-AC2, TRM-AC3 |
| R2 | AC 1, AC 2 | Each row gives its entry as `around the entry` with the replaced name or file when the test is a lead, and as `no lead found` otherwise, never as a public entry point; the code judge's brief tells it to answer each lead the evidence marks as a flag or no flag, and no other test | TRM-B4, TRM-B5, TRM-AC4, TRM-AC5, CRT-B16, CRT-AC17 |
| R3 | AC 2, AC 3 | A criterion counts as proved only by a row that is not skipped; a criterion with no such row is a finding of its check that names it | TRM-B6, TRM-AC6, TRM-AC12 |
| R4 | AC 3 | `ts-phs-proof`, `ts-code-proof` and `ts-traced` read the matrix's fact where the collection can be read: a must-fail fixture for each of the three (an id in a comment of a file that is not a test) fails, and a must-pass fixture (a collected test that carries its criterion) passes | TRM-B6, TRM-AC6 |
| R5 | AC 4 | The collection is read through the `collect_commands` a repository declares, each run only when a declared command covers it, each printed line `path::name` one collected test; with none declared, with a failed command or with no line read, no matrix is built, the three checks give the findings they give today, and the evidence says that the matrix was not built and why; the existing tests of the three criteria prove it, and the code report says it for this repository | RCM-B10, RCM-B11, RCM-AC10, RCM-AC11, TRM-B7, TRM-B9, TRM-AC7, TRM-AC9 |
| R6 | AC 4 | A run on the quick lane runs no collection command and builds no matrix, reads the triage note's test files by id as today, and its evidence says the run is on the quick lane | TRM-B8, TRM-AC8 |
| R7 | AC 5 | The matrix is a text table document of the run (criterion, behaviours, test, entry) written by the check alone, rewritten by each build, kept out of commits and changed paths, with the seconds of each check, a failed collection included, recorded per run with a total | TRM-B10, TRM-B11, TRM-B12, TRM-B13, TRM-AC10, TRM-AC11, TRM-AC12, TRM-AC13 |
| R8 | AC 3 | The declared texts of the three criteria in `outcome.json` equal those of `code.spec.md`, `phase.spec.md` and `overview.spec.md`, and one change note records the behaviour | TRM-B6, TRM-AC6 |

## 2. Phases

### Phase 1: Reading the collection

Goal: a repository's declared collection commands run through the check context and their lines become collected tests, or the check learns why none could be read.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R5, R6 | `plugins/temperspec-tgraph/tests/test_traceability_collection.py` | RCM-AC10, RCM-AC11, TRM-AC7, TRM-AC8 | Stand-in contexts over scratch workspaces: with `commands` listing `python -m pytest` and `collect_commands` listing `python -m pytest --collect-only -q`, the second command is run, `npm run list-tests` is not run, and `cd web && npm test -- --list` runs in `web`; the output lines `tests/test_a.py::test_x` and `2 tests collected` give one test, `tests/test_a.py::TestSession::test_x[1]` gives `test_x` of the same file, and a line printed after `cd web &&` gives `web/tests/test_a.py`; an absolute path or a path naming no file of the repository is no test; a missing `collect_commands`, an exit code 2, no line of the form `path::name`, a refused or left-to-the-gate command give no collection with the reason and the seconds the commands ran; a quick-lane context runs no command and gives no collection with the reason that the run is on the quick lane | ✓ 2026-12-10 |
| 1.2 | code | R5, R6 | `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` | | New module: read `collect_commands` and `commands` of `tempergraph.commands.json` (a missing or invalid file declares none); run each covered entry through `ctx.run` under the check's own limit (the engine's resolver refuses an entry no declared command covers, and applies the leading `cd <folder> &&`); read each output line of the form `path::name` into a collected test (file relative to the command's folder, name without bracketed tail and without any part before a further `::`, no absolute path, no path that is no file of the repository, two commands that list one test give one); return the tests, the seconds spent and, when the collection cannot be read, the reason (no collection command declared, a command's exit code, no line read, command not started, left to the gate, timed out); run nothing and give the quick-lane reason when the run is on the quick lane | ✓ 2026-12-10 |

### Phase 2: Building the matrix and its document

Goal: from the collected tests and the criteria a check asks, the program builds the rows with behaviours, skip marks and entry, writes the document and records the seconds.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 2.1 | test | R1, R2, R7 | `plugins/temperspec-tgraph/tests/test_traceability_matrix.py` | TRM-AC1, TRM-AC2, TRM-AC3, TRM-AC4, TRM-AC5, TRM-AC10, TRM-AC12, TRM-AC13 | Build matrices over scratch workspaces with a given collection: two collected tests whose names hold `CRT-AC1` give two rows with `CRT-B1`, each test and its file, and a function holding the id that is not collected gives none; a skip mark and an expected-failure mark above a test mark its row skipped, none does not; the criterion `CRT-AC15 (CRT-B5, CRT-B6)` gives both behaviours and `AC 2` gives none; a lead of kind function gives `around the entry` naming the replaced name, a lead of kind file names the file, a test that patches a name no source defines or that the change did not edit gives `no lead found`, and no entry anywhere says a test starts at a public entry point; the document is a table with the columns criterion, behaviours, test and entry and a second build leaves the rows of that build; a document a step wrote at the place is never read; the time record holds 2 and 3 seconds with a total of 5 and adds the 4 seconds of a command that exited with code 2; the names of the fixtures name no repository | ✓ 2026-12-10 |
| 2.2 | code | R1, R2 | `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` | | Add the builder: for each asked criterion and each collected test whose text (found by the checks' own readers, passed in as functions) carries the criterion, one row with the criterion, the behaviours (the bracketed ids of a spec criterion, none for `AC <n>`), the test with its file, a skipped flag from the skip or expected-failure mark on or above it, and the entry (`around the entry` plus the replaced name or file for a lead given by the caller, `no lead found` otherwise); a collected test whose text is not found carries a criterion only by its name; a criterion counts as proved only by a row that is not skipped; the builder takes the leads and readers as arguments so the module imports nothing of `checks.py` | ✓ 2026-12-10 |
| 2.3 | code | R7 | `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` | | Add the document and the record: write the matrix as a text table (criterion, behaviours, test, entry) to `.tempergraph/traceability/<check>.md`, rewriting it on each build and never reading a file already there; add the seconds of each build or failed collection to `.tempergraph/traceability/time.json` as one entry per check (and per phase item) with a `total_s`; return the path for the evidence | ✓ 2026-12-10 |

### Phase 3: The three checks read the matrix

Goal: `ts-phs-proof`, `ts-code-proof` and `ts-traced` count a criterion as proved only by a row that is not skipped where the collection can be read, read as today where it cannot or on the quick lane, and the evidence says whether a matrix was built.
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 3.1 | test | R3, R4, R5, R6, R7 | `plugins/temperspec-tgraph/tests/test_traceability_checks.py` | TRM-AC6, TRM-AC7, TRM-AC8, TRM-AC9, TRM-AC11, TRM-AC12, TRM-AC13 | Run the code, phase and outcome checks over stand-in repositories that declare `collect_commands`: a criterion whose id is only in a comment of a file the collection does not list fails `ts-code-proof`, `ts-phs-proof` and `ts-traced` naming it (must-fail); a collected test, not skipped, that carries it passes all three (must-pass); a skipped row proves nothing and the criterion is a finding; with no `collect_commands`, an exit code 2 or no `path::name` line the findings equal those of a repository declaring none and no `maybe` rises on `ts-traced`; a quick-lane run runs no collection, reads the note's test files and says so in its evidence; the evidence says the matrix was built and where, or was not built and why (none declared, exit code 2, no criterion asks a test); `ts-committed`, `ts-code-commit` and the changed paths of the evidence name no path of the document; a document a step wrote does not stand for a collected test; the phase and code seconds and a failed collection's seconds land in the time record | ✓ 2026-12-10 |
| 3.2 | code | R3, R5, R6, R7 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Add one helper that, from the criteria a check asks, runs the collection through `traceability.py` (skipped on the quick lane and when no criterion asks a test), builds the matrix with `_test_ranges`, `_test_spans` and `_leads`, writes the document, records the seconds, and returns the matrix or none, the proved criteria and the evidence line (`matrix built: <path>` or `matrix not built: <reason>`); import `traceability` beside `regeneration` | ✓ 2026-12-10 |
| 3.3 | code | R3, R4, R5, R6 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | `_proof` and `code_check`: where the helper gives a matrix, a criterion a test row proves is proved only by a row of the matrix in the row's file that is not skipped, and a criterion with no such row is a finding naming it; where it gives none the present reading by id stays; the evidence line is added; update the docstring to the declared text. No test of this plan's phases pins `_proof`'s signature by position; every existing test of the three criteria declares no collection command and keeps passing | ✓ 2026-12-10 |
| 3.4 | code | R3, R4, R5, R6 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | `phase_check`: ask the helper for the ids of the test rows of the phase and pass its matrix to `_proof` for `ts-phs-proof`, recording the seconds under the phase item, and add the evidence line | ✓ 2026-12-10 |
| 3.5 | code | R3, R4, R5, R6 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | `_traced` and `outcome_check`: where the helper gives a matrix, a wanted criterion is named only by a row of the matrix in any collected test of the workspace that is not skipped (a criterion named only by a skipped row keeps its skipped message); the existing-gap reading of SBS-B7 and the `maybe` finding stay as they are and rise on no failed collection; where it gives none, and on the quick lane, read the test files by id as today; add the evidence line | ✓ 2026-12-10 |
| 3.6 | code | R7 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | `_result`: keep `.tempergraph/` paths out of the changed paths of the evidence and carry the matrix line and the document path into the evidence of the three checks | ✓ 2026-12-10 |

### Phase 4: Declared texts, the judge's brief and the release note

Goal: the three declared criterion texts, the code judge's brief and the 0.9.0 change note state what the checks now do, and the tests that pin the old reading are named.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 4.1 | test | R2, R8 | `plugins/temperspec-tgraph/tests/test_traceability_brief.py` | CRT-AC17, TRM-AC6 | The code judge's brief tells the judge to answer each lead the evidence marks as a flag or no flag and asks nothing about a test not marked a lead; the declared texts of `ts-phs-proof`, `ts-code-proof` and `ts-traced` in `outcome.json` equal those of `phase.spec.md`, `code.spec.md` and `overview.spec.md`; `changes/0.9.0.json` holds an entry that proves `TRM-AC6` | ✓ 2026-12-10 |
| 4.2 | code | R2 | `plugins/temperspec-tgraph/judges/code.md` | | In the leads bullet, say that the check evidence marks each lead as `around the entry`, that the judge names each such test as a flag or no flag in its grade, and that a test marked `no lead found` is asked nothing; keep the sentences of ABH-B15 and ABH-B22 | ✓ 2026-12-10 |
| 4.3 | code | R8 | `plugins/temperspec-tgraph/outcome.json` | | Set the `text` of `ts-traced`, `ts-code-proof` and `ts-phs-proof` to the texts of `overview.spec.md`, `code.spec.md` and `phase.spec.md` (adding the collection clause and TRM-B6), and reword their `check_method` to say the collection is read where it can be | ✓ 2026-12-10 |
| 4.4 | docs | R8 | `plugins/temperspec-tgraph/changes/0.9.0.json` | | Add one entry (id `E0.9.0-5`, surface `document`, group `Plans`, no migration, proof `TRM-AC1` to `TRM-AC13`) that says the three checks read a traceability matrix built from the repository's declared collection where it can be read, fall back to the id reading otherwise, and add the time recorded per run; add its line to the release highlights | ✓ 2026-12-10 |

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_collection.py`
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_matrix.py`
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_checks.py`
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_brief.py`
- `cd plugins/temperspec-tgraph && ruff check .`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/temperspec-tgraph/tests/test_traceability_matrix.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_matrix.py` |
| AC 2 | `plugins/temperspec-tgraph/tests/test_traceability_brief.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_brief.py` |
| AC 3 | `plugins/temperspec-tgraph/tests/test_traceability_checks.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_checks.py` |
| AC 4 | `plugins/temperspec-tgraph/tests/test_traceability_collection.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_collection.py` |
| AC 5 | `plugins/temperspec-tgraph/tests/test_traceability_matrix.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_matrix.py` |

## 4. Docs to update

- None. The specs this change makes true were edited by discovery (`traceability-matrix.spec.md`, `repository-commands.spec.md`, `criterion-tests.spec.md`, `side-by-side-runs.spec.md`, `code.spec.md`, `phase.spec.md`, `overview.spec.md`), and no sentence of `plugins/temperspec-tgraph/README.md` becomes false: line 116 lists the commands `prepare` writes, and a repository's `collect_commands` is declared by the repository.
