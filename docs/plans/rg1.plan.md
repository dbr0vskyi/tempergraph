---
task: rg1
complexity: complex
status: in-progress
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

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R2, R7 | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` | GFC-AC14 | Add a helper that builds a throwaway git repository in `tmp_path` (`git init`, `git add` of `lib/cli/run.py` of 20 lines) and a test named `test_gfc_ac14_...`: `` `cli/run.py:3-9` `` passes and the result's evidence holds `lib/cli/run.py`; `` `cli/run.py:15-25` `` fails naming `lib/cli/run.py`, lines 15-25 and the 20 lines | ✓ 2026-12-22 | |
| 1.2 | test | R1, R3, R6, R7 | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` | GFC-AC15 | Add `test_gfc_ac15_...`: in the tracked workspace `` `ib/cli/run.py` ``, a tracked file the workspace lacks (added to the index, then deleted), an untracked file and `` `../run.py` `` each fail naming the cited path; in a workspace git does not track `` `cli/run.py` `` fails naming it | ✓ 2026-12-22 | |
| 1.3 | test | R1, R6, R7 | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` | GFC-AC15 | Add `test_gfc_ac15_the_old_failing_forms_fail_in_both_workspaces`: in a git-tracked and in an untracked workspace each failing form of GFC-AC2, GFC-AC3, GFC-AC4, GFC-AC6 and GFC-AC11 (missing file, path outside the workspace, range past the end, id the file lacks, existing file after `Not read:`, missing file the row does not say is created) still fails as before | ✓ 2026-12-22 | the old failing forms must still fail, so this test also passes at the base |
| 1.4 | test | R1, R7 | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` | GFC-AC16 | Add `test_gfc_ac16_...`: two tracked files ending with `cli/run.py` fail naming both full paths; seven name the first five sorted by path; with `src/a.py` and `lib/src/a.py` tracked `` `src/a.py` `` passes (a path from the root wins) | ✓ 2026-12-22 | |
| 1.5 | code | R1, R7 | `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` | | Add `git ls-files` to `ALLOW` so the check's context may run it (no test pins the list; `test_temperspec.py` only resolves the last stage's commands against it) | ✓ 2026-12-22 | |
| 1.6 | code | R1, R2, R3, R6 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Add `_tracked_paths(ctx)` beside `_untracked_paths` (`git ls-files -z` once per check, cached on the context, empty when the run fails). In `read_gap_check`, for a path of two or more names that names no file from the root and has no `..`, resolve it to the one tracked file whose path ends with it on whole names and that the workspace holds, decide lines and ids on the full path, and name the full path in the evidence of a pass and in a failing message; none or several fail naming the cited path, several naming at most 5 candidates sorted by path. A path from the root, patterns, `Not read:` places, created files and the line and id rules stay as they are | ✓ 2026-12-22 | |

### Phase 2: The brief states the rule once with four worked examples

Goal: the first-attempt brief of a reading session carries the rule of citations in at most 20 non-blank lines with one worked example of each of the four forms, says a path may be the ending of one file's path, and is the same in every workspace.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R4, R7 | `plugins/temperspec-tgraph/tests/test_gap_reading_brief.py` | GRB-AC1 | New file (imports the fixture-run helpers of `test_gap_finding_check.py` and `test_parallel_reading.py`): `test_grb_ac1_...` reads the first attempt's prompt of an item and finds a path that ends one file with lines after a colon in a code span, lines inside their file, a cited file beside a `Not read:` list of places not found, and a place not found written without a code span | ✓ 2026-12-22 | |
| 2.2 | test | R4, R7 | `plugins/temperspec-tgraph/tests/test_gap_reading_brief.py` | GRB-AC2 | Add `test_grb_ac2_...`: the section of the first prompt that states the rule of citations holds at most 20 non-blank lines, and a fixture section of 21 non-blank lines fails the same count | ✓ 2026-12-22 | |
| 2.3 | test | R4, R7 | `plugins/temperspec-tgraph/tests/test_gap_reading_brief.py` | GRB-AC3 | Add `test_grb_ac3_...`: the first attempt's prompt of the same task and row, rendered in two fixture workspaces that hold different files, is equal | ✓ 2026-12-22 | the brief lists no file of the workspace; it is the same at the base |
| 2.4 | test | R4 | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` | GFC-AC9 | In `test_gfc_ac9_the_first_prompt_shows_the_citation_and_the_unread_list` add the phrase that a path starts at the root of the workspace or is the ending of the path of one file (lower-cased `ending of the path of one file`), keeping the strings already read; the other tests of the file that read the prompt (lines 305-325 and 463-476) keep their strings | ✓ 2026-12-22 | |
| 2.5 | code | R4 | `plugins/temperspec-tgraph/prompts/read_gap.md` | | Rewrite the one section that holds the rule of citations (now "What a program checks before a judge reads your line", lines 39-50) to at most 20 non-blank lines with one worked example for each of the four forms (a path that ends one file, lines inside their file, a cited file beside a `Not read:` list of places not found, a place not found or a file to be created written without a code span), say a path starts at the root or is the ending of one file's path, keep the strings `test_intent_and_uncertainties.py` (line 154-155) and `test_gap_finding_check.py` read, and list no file of the workspace | ✓ 2026-12-22 | |

### Phase 3: The first-attempt count and the change note

Goal: a documented command line over `events` prints a thread's first-attempt and every-attempt counts of the gap readings' checks with no model call, the README documents it, and one change note records the change for a user.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R5, R7 | `plugins/temperspec-tgraph/tests/test_reading_first_attempt_count.py` | RFA-AC1 | New file: a fixture run with stand-in executors (the `Script` of `test_gap_finding_check.py`) in which G1's reading fails its check and passes at the second attempt, G2 passes at its first, and after a `rewind:read_gap` G1 fails once more; `test_rfa_ac1_...` reads the run log's records with the counting function and finds three first attempts, one passed and two failed, no retry among them | ✓ 2026-12-22 | |
| 3.2 | test | R5, R7 | `plugins/temperspec-tgraph/tests/test_reading_first_attempt_count.py` | RFA-AC2 | Add `test_rfa_ac2_...`: the documented command line (run as a subprocess on the records of the same fixture thread, read from its `run.jsonl`) prints 1 passed and 2 failed at the first attempt and 2 passed and 2 failed over every attempt, starts no model session (the executor's session count is unchanged) and leaves the state root's files unchanged; on a log with no check of a gap's reading it prints 0 for each of the four counts | ✓ 2026-12-22 | |
| 3.3 | code | R5 | `plugins/temperspec-tgraph/workflow/temperspec/first_attempt.py` | | New stdlib-only module and script: reads the JSON records `tempergraph events <thread> --json` prints (a file argument or standard input), counts the first check of each reading item after each `unit_entered` of the reading step as its first attempt (a later check before the next entry being a retry, a pause answered with a retry no new entry) and every check of the reading step, prints the four counts (first attempt passed and failed, every attempt passed and failed), reads only, writes nothing, starts no session | ✓ 2026-12-22 | |
| 3.4 | chore | R7 | `plugins/temperspec-tgraph/changes/0.10.0.json` | | Add one entry `E0.10.0-4` (audience `operator`, kind `behaviour`, surface `document`, proof `GFC-AC14`, `GFC-AC15`, `GFC-AC16`, `GRB-AC1`, `GRB-AC2`, `RFA-AC2`) saying in user words that a reading cites a short path that ends one tracked file, the brief shows four worked examples, and the first-attempt count is printed; the `release` block stays | ✓ 2026-12-22 | |
| 3.5 | docs | R5 | `plugins/temperspec-tgraph/README.md` | | Add a short section (before "Running it on this repository") that documents the command line `tempergraph events <thread> --json` piped to `python plugins/temperspec-tgraph/workflow/temperspec/first_attempt.py`, the counting rule (first check after each entry into the reading step), the four printed counts, and that it makes no model call and no write | ✓ 2026-12-22 | |

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/temperspec-tgraph && ruff check .`

The first command runs every test file of the package, among them each file that carries a GFC, GRB or RFA id, the spec-form tests, the tests that glob the package's spec folder and `tests/test_package_neutrality.py`, which names `workflow/temperspec/checks.py`. `plugins/tempergraph/engine/tests/test_workflow_packages.py` names no edited file by its path and runs only the package's own tests, which the first command runs, so it is not run again.

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 2 | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 3 | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 4 | `plugins/temperspec-tgraph/tests/test_gap_reading_brief.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 5 | `plugins/temperspec-tgraph/tests/test_reading_first_attempt_count.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 6 | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 7 | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` | `cd plugins/temperspec-tgraph && python -m pytest` |

## 4. Docs to update

- `plugins/temperspec-tgraph/README.md`: it documents the command line that prints the first-attempt count of a thread (RFA-B2), which it does not hold yet
