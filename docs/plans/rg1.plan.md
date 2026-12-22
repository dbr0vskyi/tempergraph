---
task: rg1
complexity: complex
status: planned
specs: [plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md, plugins/temperspec-tgraph/docs/specs/gap-reading-brief.spec.md, plugins/temperspec-tgraph/docs/specs/reading-first-attempt-count.spec.md]
---

# Plan: a reading item passes its citation check at the first attempt more often

## 0. Hand-off

- Triage note: `docs/tasks/rg1.triage.md`; hand-off of discovery: `docs/tasks/rg1.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md` (GFC-B2, GFC-B3, GFC-B6, GFC-B9, GFC-B12, GFC-B15 to GFC-B17, GFC-AC14 to GFC-AC16), `plugins/temperspec-tgraph/docs/specs/gap-reading-brief.spec.md` (GRB-B1 to GRB-B3, GRB-AC1 to GRB-AC3), `plugins/temperspec-tgraph/docs/specs/reading-first-attempt-count.spec.md` (RFA-B1, RFA-B2, RFA-AC1, RFA-AC2). Architectural behaviours EWB-B1, EWB-B6 and EWB-B7 are met (the hand-off's section): the change lives in the package and asks nothing of the engine.
- Code read: `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 1817-1838 and 4336-4472), `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` (lines 112-124 and 261-268), `plugins/temperspec-tgraph/prompts/read_gap.md`, `plugins/temperspec-tgraph/tests/test_gap_finding_check.py`, `plugins/temperspec-tgraph/changes/0.10.0.json`, `plugins/temperspec-tgraph/README.md`, `tempergraph.commands.json`. Extra files opened beyond the hand-off's reading list: the task file `batch-queue/tasks/rg1-a-reading-item-passes-its-citation-check-at-the-first-attempt-far-more-often.md`, to confirm the four forms (the hand-off took them from it; they match its "Measured" list), and `plugins/temperspec-tgraph/tests/test_intent_and_uncertainties.py` (lines 150-155), which reads the same prompt.
- Why this design: the check keeps its presence test for a path from the root and adds one lookup, made only for a path of two or more names that names no file from the root, over the files `git ls-files` lists once per check (cached on the context, as `_untracked_paths` does) and the workspace holds. The check's context lets a command run only when the package's allow list names it, and `git ls-files` is not named, so the allow list in `workflow/temperspec/__init__.py` gains `git ls-files` (not the plan's verification list). The brief's one section is rewritten to at most 20 non-blank lines with four worked examples. A package cannot add a verb (hand-off, U1), so the count is a documented command line: a stdlib-only script beside the workflow code that reads the records `tempergraph events <thread> --json` prints, with the counting rule RFA-B1 (an item's first check after each `unit_entered` of the reading step), and the README documents the line.
- Complexity is `complex` by the heavy-phase sign, not by a count of rows: phase 1 needs a large reading set, because the check lives in `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (4,480 lines; the citation check at lines 4336-4472 and the git helper at 1817-1838 depend on helpers spread through the module) and its test file `tests/test_gap_finding_check.py`, which the session reads together with the allow list in `workflow/temperspec/__init__.py`. Phases 2 and 3 are lighter. The expand step writes the rows (test rows first in each phase) and the proof table; it changes no goal here.
- Left to the plan, settled:
  - U3 (numbers): five candidates (GFC-B17, tested in GFC-AC16) and twenty non-blank lines (GRB-B2, tested in GRB-AC2) stay as the specs state; covered by R1 and R4.
  - U5 (`..` and ids on a resolved file): a path with `..` ends no tracked file and fails as GFC-B2 says (GFC-AC15 pins `../run.py`); lines and ids of a short path are decided on the full path (GFC-B15); covered by R1, R2 and R6.
  - How the check lists tracked files: `git ls-files -z` through the check's own command runner, once per check, only when a path needs the lookup; a run that fails (no repository) gives no tracked files and a short path then fails as today (GFC-AC15). Symlinks, submodules and case-insensitive names are stated by no criterion and need no row.
  - Tests of GFC-B15 to GFC-B17 need a workspace git tracks: the test builds a throwaway repository with `git init` and `git add` in `tmp_path`; the fixture folders under `evals/checks/read_gap/` cannot hold a repository and get no unique-ending case. Their old failing forms stay in `test_gfc_ac6_the_check_fixtures_pass_and_fail_as_their_folders_say`, which the expand step leaves as it is.
  - The brief keeps the strings the existing tests read (`tests/test_gap_finding_check.py` lines 315-317, 323-324 and 473-476, and `tests/test_intent_and_uncertainties.py` line 154-155); the brief's rule now says a path starts at the root or is the ending of one file's path (GFC-B9). Covered by R4.
  - A short ending listed after `Not read:` stays read as no place (GFC-B6 decides paths from the root only); no row. A reading whose session ended with no check has no first attempt to count; no row. The lead on the words `Not read:` quoted in prose is not asked by a criterion; no row.
  - The count's command line (hand-off, RFA-B2): Python, because `jq` may be absent where the engine runs; the test runs it on the log of a fixture run with stand-in executors and reads no live session. The reproduction of the request's 54 and 120 on the ten threads is the operator's (their records are not in this repository): the fixture test proves the counting rule, and the command also prints the every-attempt pair, which is the pair the request's figures are read against (hand-off U2). Covered by R5.
  - The change note: one note in `plugins/temperspec-tgraph/changes/0.10.0.json` with the next free id read at the run's base (`E0.10.0-4` at this base), written for a user; no test pins its id (R7).
- Tests the verification does not run: `plugins/tempergraph/engine/tests/test_workflow_packages.py` names no edited file and runs only the package's own tests, which the first command runs. The spec-form and spec-budget tests (`tests/test_temperspec.py`, `tests/test_spec_budget_and_moved_ids.py`), every test that globs the package's spec folder and every test file that carries a GFC, GRB or RFA id are inside the first command.
- Files a person changes by hand: none. The regeneration of `plugins/temperspec-tgraph/stamp.json`, `authoring.json` and the diagram follows the code step and no row edits them.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A cited path of two or more names that is no path of a file from the root and whose names are the last names of the path of exactly one tracked file the workspace holds is read as that file, and the evidence of the check's result names the full path whether the finding passes or fails; a path that ends no tracked file, or a tracked file the workspace lacks or an untracked file, or the paths of several tracked files, fails naming the cited path, and for several it names at most five of them sorted by path | GFC-B2, GFC-B15, GFC-B16, GFC-B17, GFC-AC14, GFC-AC15, GFC-AC16 |
| R2 | AC 2 | A cited line or range beyond the end of the file stays a failure that names the file, the lines and the file's length, for a path from the root and for a short path alike; no other line rule changes | GFC-B3, GFC-B15, GFC-AC3, GFC-AC14 |
| R3 | AC 3 | An existing file listed after `Not read:` still fails with its fix, and a file the gap's row says the task creates and a place searched and not found stay as GFC-B6, GFC-B12 and GFC-B2 state | GFC-B2, GFC-B6, GFC-B12, GFC-AC6, GFC-AC11, GFC-AC15 |
| R4 | AC 4 | The first-attempt brief of a reading session holds the rule of citations in one section of at most 20 non-blank lines, worked examples included, with one worked example of each of the four forms (a path that ends one file, lines inside their file, a cited file beside a `Not read:` list of places not found, a place not found or a file to be created written without a code span), says a path starts at the root or is the ending of one file's path, and lists no file of the workspace | GFC-B9, GRB-B1, GRB-B2, GRB-B3, GFC-AC9, GRB-AC1, GRB-AC2, GRB-AC3 |
| R5 | AC 5 | A documented command line over the engine's `events` verb prints, for a thread, the readings that passed and failed at their first attempt (the first check after each entry into the reading step) and the checks that passed and failed over every attempt, with no model session and no write; the need for a verb is stated in workflow-neutral terms in the hand-off, and the engine is asked for nothing | RFA-B1, RFA-B2, RFA-AC1, RFA-AC2 |
| R6 | AC 6 | Each old failing form (a missing file, a path outside the workspace, a range past the end, an id the file does not hold, an existing file listed as not read, a missing file the row does not say is created) still fails in a workspace git tracks and in one it does not; only the unique-ending case of R1 passes | GFC-AC15, GFC-AC2, GFC-AC3, GFC-AC4, GFC-AC6, GFC-AC11 |
| R7 | AC 7 | Every changed behaviour has a spec behaviour with a criterion and a test of that criterion that fails at the base commit; the tests start no live model session and pin no change note id; the change note is one new entry of `plugins/temperspec-tgraph/changes/0.10.0.json` | GFC-AC14, GFC-AC15, GFC-AC16, GRB-AC1, GRB-AC2, GRB-AC3, RFA-AC1, RFA-AC2 |

## 2. Phases

### Phase 1: The check reads a short path that ends one tracked file

Goal: a citation whose path is the ending of the path of exactly one tracked file is decided on that file and named by its full path in the evidence, a path that ends none or several fails naming the candidates, and every old failing form still fails.
Weight: heavy (large-context)

### Phase 2: The brief states the rule once with four worked examples

Goal: the first-attempt brief of a reading session carries the rule of citations in at most 20 non-blank lines with one worked example of each of the four forms, says a path may be the ending of one file's path, and is the same in every workspace.
Weight: light

### Phase 3: The first-attempt count and the change note

Goal: a documented command line over `events` prints a thread's first-attempt and every-attempt counts of the gap readings' checks with no model call, the README documents it, and one change note records the change for a user.
Weight: medium

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/temperspec-tgraph && ruff check .`

## 4. Docs to update

- `plugins/temperspec-tgraph/README.md`: it documents the command line that prints the first-attempt count of a thread (RFA-B2), which it does not hold yet
