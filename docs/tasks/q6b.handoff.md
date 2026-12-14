# Hand-off: q6b

## Problem

The gates `ts-phs-proof`, `ts-code-proof` and `ts-traced` accept a criterion as proved when its id stands on any line of a file (`specfmt.py` lines 1059-1065, `checks.py` lines 2306-2320 and 2760-2763), so an id in a comment of a file that holds no test passes. The task asks for a table built by a program from the tests the repository's own runner collects, which says which collected test proves which criterion and what the program read of how the test enters the code; the three gates read it where the collection can be read, and it is a readable artifact of the run with the time it adds recorded. Discovery wrote the matrix as a capability of its own, the declaration of the collection commands, the code judge's answer for each lead and the edits of the three gate criteria; no engine change is needed.

## Gaps closed

- G1: `plugins/temperspec-tgraph/docs/specs/traceability-matrix.spec.md` (TRM-B1 to TRM-B5, TRM-B10): a new spec. The triage note named `criterion-tests.spec.md` as owner. The matrix is one mechanism of three gates (the phase check, the code check, the outcome check) and `criterion-tests.spec.md` is the code gate's spec, about 25 KB of its 30 KB, so the matrix has its own spec and `criterion-tests.spec.md` links it in its Purpose.
- G2: `plugins/temperspec-tgraph/docs/specs/traceability-matrix.spec.md` (TRM-B6, TRM-AC6): a criterion counts as proved only by a collected test that is not skipped, where the collection can be read. `plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md` (Purpose) points to it, `plugins/temperspec-tgraph/docs/specs/side-by-side-runs.spec.md` (SBS-B7) reads the head of the run's branch as TRM-B6 says and the own base from the test files, and the criteria texts of `ts-code-proof` (`code.spec.md`), `ts-phs-proof` (`phase.spec.md`) and `ts-traced` (`overview.spec.md`) name TRM-B6.
- G3: `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md` (RCM-B10, RCM-B11, RCM-AC10, RCM-AC11): the commands a repository lists under `collect_commands` and the lines they print; `plugins/temperspec-tgraph/docs/specs/traceability-matrix.spec.md` (TRM-B7, TRM-B9): a collection that cannot be read, or none declared, gives no matrix, the three checks read as they do without one, and the evidence says why.
- G4: `plugins/temperspec-tgraph/docs/specs/traceability-matrix.spec.md` (TRM-B10, TRM-B11, TRM-B12, TRM-B13): the matrix is a readable document of the run, outside the run's commits and changed paths, written by the check alone, with the seconds spent recorded for the run.
- G5: `plugins/temperspec-tgraph/docs/specs/traceability-matrix.spec.md` (TRM-B8): a quick-lane run runs no collection command and builds no matrix. The rules the lane has (the triage note's `Tests` files carry each criterion, the evidence lists the tests per criterion) are stated by CRT-B1 and CRT-B7, and the one rule no spec stated, that the outcome check reads the test files of the whole workspace in every lane, is read in `checks.py` lines 2757-2763 and written as the second scenario of TRM-B8.
- G6: `plugins/temperspec-tgraph/docs/specs/traceability-matrix.spec.md` (TRM-B4, TRM-B5) and `plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md` (CRT-B16): closed on the owner's answer, no decision record.

## Uncertainties closed

- U1: Assumed: no file names a command that lists tests, so the commands file gets a new optional list `collect_commands`, each entry run only when a declared command covers it (RCM-B10), and the repository's command prints one test per line as `path::name` (RCM-B11), so that no runner's own output is parsed by name. Read: `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 41-64 (the engine reads `commands` and `long_commands` and ignores any other key) and lines 159-185 (a command runs only when a declared prefix starts it), `tempergraph.commands.json` lines 1-17 (declares no collection command), `checks.py` line 2492 (where a check starts a declared command). If wrong: the owner wants the key or the parser in the engine, and RCM-B10, RCM-B11 and TRM-B7 are rewritten with an engine spec that states a general capability and names no workflow (EWB-B6, EWB-B7).
- U2: Owner: a, the leads of CRT-B5 and CRT-B6, with the operator's condition of 2026-12-10: a test with no lead is recorded as `no lead found` and never as through a public entry point; the matrix names the lead of a test it marks around the entry; the code verdict answers each such test and is not asked about the others (TRM-B4, TRM-B5, CRT-B16).
- U3: Answered: both kinds are criteria and each check keeps the criteria it reads (`plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md` Purpose; `checks.py` line 2306 for the ids of a test row's `Proves` cell and lines 2744-2753 for the criteria the run added, reworded or changed). A spec criterion maps to the behaviours in its brackets (`specfmt.py` lines 259-265); a task criterion `AC <n>` has none, because the plan rule uses it only when no spec criterion fits (`.claude/rules/temperspec/plan.rule.md` line 87). Written as TRM-B3.
- U4: Assumed: a skip is read from the file as it is read now (`specfmt.py` lines 1055-1065, `checks.py` lines 2110-2127), so a conditional skip or a skip call far from the test is not seen, and the collection form carries no skip (TRM-B2); a collection that cannot be read, whether none is declared or a declared command fails, gives no matrix and no failure of the three checks, and only the evidence tells the two apart (TRM-B7, TRM-B9), because the plan's verification commands fail on a test that cannot be collected. If wrong: a failed declaration weakens the gates until a person reads the evidence, and the owner may ask that a failed collection fails the check, which changes TRM-B7 and TRM-B9.

## Changed documents

- `plugins/temperspec-tgraph/docs/specs/traceability-matrix.spec.md`: new
- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md`: Purpose, RCM-B10, RCM-B11, RCM-AC10, RCM-AC11
- `plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md`: Purpose, CRT-B16, CRT-AC17
- `plugins/temperspec-tgraph/docs/specs/side-by-side-runs.spec.md`: SBS-B7 and a `Depends on` row
- `plugins/temperspec-tgraph/docs/specs/code.spec.md`: the criterion `ts-code-proof`
- `plugins/temperspec-tgraph/docs/specs/phase.spec.md`: the criterion `ts-phs-proof`
- `plugins/temperspec-tgraph/docs/specs/overview.spec.md`: the criterion `ts-traced`, and the Purpose's list names the new spec

## Decisions

- G6: answered a, with the operator's condition that a test with no lead is recorded as `no lead found` and not as through a public entry point
- U2: answered a, the same decision seen as the term the task uses
- The matrix is a spec of its own and not an extension of `criterion-tests.spec.md`, because three gates share it and the code gate's spec has room for little more
- No engine change: the package reads `collect_commands` from the repository's file itself and the engine runs the commands through its resolver as it runs any declared command, so EWB-B6 and EWB-B7 ask nothing
- Criterion 4 asks that the hand-off say the matrix was not built and why: the check evidence says so for each run (TRM-B9), and this repository's `tempergraph.commands.json` declares no collection command (lines 1-17), so the matrix is not built on this repository's own runs until it declares one
- No decision record and no research note: no gap row asks for one
- The preview lists two `ts-dis-adrpair` leads between `plugins/temperspec-tgraph/docs/adr/short-discovery-visit.adr.md`, which `overview.spec.md` names and this change edits, and `plugins/tempergraph/docs/adr/the-engine-names-no-workflow.adr.md` and `plugins/tempergraph/docs/adr/model-and-effort-per-unit.adr.md`. The change touches none of the three records, and an accepted record takes only a pointer line for a spec that takes over its rules, so no pointer line is added

## Architectural behaviours

- ABH-B15: met. This step changes no judge brief and no rule file; the plan keeps the sentence and the truth ranking of `plugins/temperspec-tgraph/judges/code.md` when it adds the answer of CRT-B16.
- ABH-B22: met. The same: the plan keeps the sentence that a spec states what is verified and a record gives the reason.

## Inferred behaviours

- RCM-B10 and RCM-B11: the key `collect_commands` and the line form `path::name`; the task asks only for a declared command. Read: `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 41-64 and 159-185. The form is the one `pytest --collect-only -q` prints; the pytest how-to guide says that command generates a file of such lines (https://docs.pytest.org/en/stable/how-to/usage.html), which the plan confirms on this repository by running it.
- TRM-B2: a mark that expects a test to fail counts as skipped; read in `specfmt.py` lines 1055-1056 (`SKIP_MARK` holds `xfail`).
- TRM-B6: the clause "in the tree it checks" keeps the own-base reading of SBS-B7 on the test files; read in `checks.py` lines 2767-2781.
- TRM-B7: a declared collection command that fails gives no matrix and no failure; the task states it for no declaration only (U4).
- TRM-B8, second scenario: the outcome check reads the test files of the workspace in the quick lane too; read in `checks.py` lines 2757-2763.
- TRM-B11: the matrix document is no change of the run; the precedent is the regeneration report, which is never committed (`plugins/temperspec-tgraph/workflow/temperspec/regeneration.py` line 4), and `checks.py` line 2328 leaves `.tempergraph/` out of the changed paths of the quick lane.
- TRM-B13: the seconds of a collection that could not be read count; the task says the time the program adds is recorded.

## Open questions

- Should this repository declare `collect_commands` in its own `tempergraph.commands.json` in the change that builds the matrix? Options: a) no, the matrix is built only where a repository declares the commands, and this repository declares them in a later change; b) yes, one entry for the package's tests, `cd plugins/temperspec-tgraph && python -m pytest --collect-only -q`; c) yes, an entry for each folder that holds tests. Until answered: a

## Left to the plan

- U5: the file name and place of the matrix document and the field of the run's record that holds the seconds (TRM-B10, TRM-B13); the document stays out of the changed paths (TRM-B11) and must not become a hand-over document of the independent review (IRV-B5, IRV-B6).
- U6: how long a collection command may take and what the check does at its limit (TRM-B7 gives no matrix for a command that does not finish); whether a collection command belongs under `long_commands` (TRN-B27); the code step's check preview leaves a long command to the gate (LTG-B1), so a preview may build no matrix.
- Which criteria each check asks of: the phase check the proof rows of its phase, the code check those of the plan, the outcome check those of the edited specs; the file rule of CRT-B1 (the row's file) stays.
- How a collected name is found in the test file: a class part, a bracketed parameter and a JavaScript `it(` string (`checks.py` lines 2104-2140); a collected test whose text cannot be found carries a criterion only by its name.
- Where no matrix is built, the reading of carrying is the line search of `specfmt.py` lines 1059-1065, wider than the definition in CRT (a name, or a comment on the test); criterion 4 keeps it and no spec blesses it.
- Two collection commands that list the same test; an output path that is absolute or names no file of the repository.
- A declared collection that fails: whether it also shows as a finding that fails nothing; a `maybe` on `ts-traced` is read as an existing gap (`checks.py` lines 2842-2844), so it would need another criterion.
- `ts-code-named` (CRT-B4) reads a named test from the test files; a named test the collection does not list still counts there. No criterion asks for a change.
- A run whose check asks no test of any criterion (a documents-only run, `checks.py` lines 2830-2831, or a plan with no test row): what the evidence says of the matrix.
- A Python repository whose commands file prepare wrote and to which a step adds `collect_commands`: the file is then among the changed paths (RCM-B9).
- Existing tests that read the proof by an id in a file: the tests that name `ts-code-proof`, `ts-phs-proof` or `ts-traced` are in `tests/test_criterion_tests.py`, `tests/test_phase_coding.py`, `tests/test_side_by_side_runs.py`, `tests/test_outcome_pause.py`, `tests/test_outcome_pause_run.py`, `tests/test_gate_criteria.py` and `tests/test_temperspec.py`; their contexts declare no collection command, so they should keep passing, and any that pins a pass on an id in a comment goes in the code report with its reason.
- The declared texts of the three criteria are in `outcome.json` and in the files the regeneration step renews from it; one change note goes in `changes/0.9.0.json`.
- The fixtures of criterion 3 (a must-fail fixture for each of the three checks and a must-pass fixture) name nothing of a repository (PNT-B1).

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 41-64, 159-185): the engine reads `commands` and `long_commands` and resolves a command only against a declared prefix.
- `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (lines 516-539): prepare writes the six Python commands and no collection command; RCM-B6 and RCM-B7 stay.
- `plugins/temperspec-tgraph/workflow/temperspec/regeneration.py` (lines 1-6, 385-390): the precedent of a report the program writes and never commits.
- `plugins/temperspec-tgraph/workflow/temperspec/review.py` (line 247): the review's change leaves out the hand-over documents.
- `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md` (IRV-B5, IRV-B6, lines 52-63): the reader's hand-over documents, which the matrix document must not join.
- `plugins/tempergraph/docs/specs/command-turns.spec.md` (TRN-B27, lines 72-78): `long_commands`.
- `plugins/tempergraph/docs/specs/commands-left-to-the-gate.spec.md` (LTG-B1, line 27): what a preview leaves to the gate.
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 499-502, 598-615): the commands file as prepare wrote it is no change of the run, which a `collect_commands` entry added by a step ends.

## Reading list

- `plugins/temperspec-tgraph/docs/specs/traceability-matrix.spec.md` (TRM-B1 to TRM-B13, TRM-AC1 to TRM-AC13): the behaviours the plan builds and the criteria its tests carry
- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md` (RCM-B1, RCM-B2, RCM-B10, RCM-B11): the declaration of the collection commands and the lines they print
- `plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md` (Purpose, CRT-B1, CRT-B5, CRT-B6, CRT-B7, CRT-B16): proof, leads, the evidence line and the judge's answer
- `plugins/temperspec-tgraph/docs/specs/side-by-side-runs.spec.md` (SBS-B6, SBS-B7): the criteria `ts-traced` asks of and the existing gap
- `plugins/temperspec-tgraph/docs/specs/code.spec.md` (line 14): the text of `ts-code-proof` the declared criterion copies
- `plugins/temperspec-tgraph/docs/specs/phase.spec.md` (line 13): the text of `ts-phs-proof` the declared criterion copies
- `plugins/temperspec-tgraph/docs/specs/overview.spec.md` (line 41): the text of `ts-traced` the declared criterion copies
- `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md` (PNT-B1): the fixtures name nothing of a repository
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 574-628, 2209-2325, 2481-2514, 2532-2615, 2622-2666, 2737-2788, 2820-2847): the evidence, the leads, the proof reader, the command run, and the three checks
- `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (lines 177-181, 259-265, 1047-1065): the criterion's behaviours, the marker and the skip marks
- `plugins/temperspec-tgraph/judges/code.md` (lines 17-20): the bullet on leads where the answer of CRT-B16 goes, beside the sentences of ABH-B15 and ABH-B22
- `plugins/temperspec-tgraph/outcome.json` (lines 118, 1418, 1560): the declared texts of `ts-traced`, `ts-phs-proof` and `ts-code-proof`
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 41-64, 159-185): the reader of the commands file and the resolver, to keep the new key out of the engine
- `tempergraph.commands.json` (lines 1-17): this repository's declaration, which holds no collection command
- `plugins/temperspec-tgraph/pytest.ini` (lines 4-5): `testpaths = tests`, the folder a collection command for the package's tests collects
- `plugins/temperspec-tgraph/tests/test_criterion_tests.py` (the tests that name `ts-code-proof`): the stand-in contexts for proof, leads and evidence
- `plugins/temperspec-tgraph/tests/test_phase_coding.py` (line 191): the phase check's case of a skipped test
- `plugins/temperspec-tgraph/tests/test_side_by_side_runs.py` (the tests that name `ts-traced`): the cases of SBS-B6 and SBS-B7
