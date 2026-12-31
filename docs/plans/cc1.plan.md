---
task: cc1
complexity: complex
status: in-progress
specs: [plugins/temperspec-tgraph/docs/specs/code.spec.md, plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md, plugins/temperspec-tgraph/docs/specs/session-record-checks.spec.md, plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md, plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md, plugins/temperspec-tgraph/docs/specs/phase-coding.spec.md, plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md]
---

# Plan: a repair visit checks its repair the way the gate reads it, and the findings say which part failed

## 0. Hand-off

- Triage note: `docs/tasks/cc1.triage.md`
- Hand-off: `docs/tasks/cc1.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/code.spec.md` (ts-code-repair, ts-code-previewnamed, ts-code-previewed, ts-code-fixfiles, ts-code-named, ts-code-order, ts-code-evidence, ts-code-once, ts-code-preview, ts-code-left, ts-code-wait), `plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md` (CRT-B3, CRT-B4, CRT-B17, CRT-B20, CRT-AC21), `plugins/temperspec-tgraph/docs/specs/session-record-checks.spec.md` (SRC-B6 to SRC-B9, SRC-B16, SRC-AC8, SRC-AC21). Named by the hand-off and left unopened: `verification-commands.spec.md`, `failing-test-comparison.spec.md`, `phase-coding.spec.md` and `repository-commands.spec.md`; the ids they own are read from the hand-off's lines.
- Extra files opened, beyond the reading list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands, and that the package's `changes` folder is bookkeeping and no regeneration output, so the note is a row); `plugins/temperspec-tgraph/pytest.ini` and `ruff.toml` (the package's own test and lint set-up); `plugins/temperspec-tgraph/changes/0.11.0.json` (its last id is `E0.11.0-17`); `tests/test_gate_criteria.py` (its table of 27 guards is fixed, so the new package facts join no table), `tests/test_cheap_first.py`, `tests/test_failing_test_no_time.py` (its `_Stand` and `judge` helpers), `tests/test_criterion_tests.py` (its `_context`, `_quick` and `_planned` helpers) and `tests/test_phase_coding.py` (to see what the phase check's order tests pin). Nothing else was opened.
- Why this design: the specs are written; the plan builds the prompt paragraph, then the three check changes (the order finding, the naming conditions with the preview's decision, the fix text), each phase test first. The three check changes are all in `plugins/temperspec-tgraph/workflow/temperspec/checks.py`, one phase each, so that a trip back mends one finding at a time. The package is the only place that changes; no engine file does.
- Why complex: `checks.py` alone is far over the 200,000 bytes a simple plan may name, so the expand step writes the rows.
- The loop's drafted change (proposal `39890f422e45`, branch `improve/39890f422e45`) could not be read in this step, which has no git. The prompt row of phase 1 starts from `git diff dbr0vskyi/trunk improve/39890f422e45 -- plugins/temperspec-tgraph` (read-only git, if the branch is in the checkout) and takes its wording where it states the four rules of ts-code-repair, and changes it only where ts-code-repair, a decision record or a gate shows it wrong, and says why in the code report.

Lines left to the plan, each settled:

- U3 (spec sizes): the plan edits no spec; the three specs are within 400 lines and 30,720 bytes as discovery left them (`code.spec.md` 22,465 bytes, `criterion-tests.spec.md` 27,653 bytes), and R8 keeps them there through the budget tests of the verification list.
- Two forms of the brief (rows with evidence for a retry attempt, numbered lines for a visit after a trip back): phase 1's paragraph starts from either, and takes the test files from a finding's fix, not from evidence (R1). The paragraph for a failed regeneration (RGF-AC5, `prompts/code.md` lines 17 and 43) stays word for word, and its rule "change nothing else" outranks the general paragraph for a regeneration finding.
- Step 6 says never to run a plan's full verification command plainly "at any point of the visit"; the new paragraph lets a repair run plainly only the files a fix lists. Phase 1 words the two so that they read together, and keeps every phrase `tests/test_package_facts.py` pins for ts-code-once, ts-code-preview, ts-code-left and ts-code-wait.
- Tests of criterion 2 and 6: the package's own mechanism for a prompt fact is `SAYS` and `_prove` in `tests/test_package_facts.py` (the prompt is the thing the fact is about, as for ts-code-once); phase 1 adds ts-code-repair there with the phrases of each of the four rules and shows each phrase is needed by `_prove`. No test of the plan searches a document's text for any other reason, and no test depends on a model. Each rule's truth is proven by a behaviour test of its own: the fix text (phase 5), the session record (phase 2) and the naming conditions (phase 3). A test that proves a criterion carries its id.
- Session-record test of criterion 2: SRC-B6's first scenario with an `edit` of an existing test file and SRC-B16's second scenario; the `_code` helper of `tests/test_session_record_checks.py` gives `session` only, so phase 2 gives it a `visit_session` too. The assertion at line 495 of that file (the finding "names the phase only") changes with SRC-B6.
- Phase check (PHC-B8): `_test_first` serves the code check and the phase check (`ts-phs-order`). The plan lets both findings name the first source file, so PHC-B8's "naming the phase" stays true and no second implementation exists; the phase tests are in the verification list.
- The naming finding: `_named_test` returns a boolean and `_named` gives one text; phase 3 gives each named test its own condition (CRT-B20), keeps `AC <n>` in the message (existing tests read it) and keeps a reason of three words or more outside code spans as a pass.
- A naming miss in a preview withholds the preview's verification commands (VCG-B6, as ts-code-previewed says). The prompt is not told so: ts-code-repair states four rules and no more, and the default of three preview calls in an attempt holds a first call, a call after the naming repair and one more.
- The code report in a preview: the file found by the task id in the triage note's folder is the only one the preview reads for ts-code-named, whether or not the state holds a path, as ts-code-previewnamed says. The report's headings and the quick lane's `done` rows stay undecided in a preview. The docstring of `code_check` changes with it.
- Scope of ts-code-fixfiles: the fix that asks the code step to change code or a test (the findings that carry `FIX_COMMAND`), not `FIX_NO_TIME`, `FIX_HANG`, `FIX_EMPTY` or `FIX_STANDS`; the files are those of the at most 5 tests the evidence names (FTC-B3); a name that begins with no path lists no file; where the declared test-file command has a `cd <folder> &&`, the names are read relative to that folder and the plain command is the declared one (RCM-B12).
- The changes note: one note of at most 25 words in the line, in `plugins/temperspec-tgraph/changes/0.11.0.json`, with the next free id read at the file's end (`E0.11.0-18` at the base).

Reach checked: `outcome.json` is unchanged (ts-code-named and ts-code-order keep their text, which `tests/test_spec_budget_and_moved_ids.py` compares); `tests/test_gate_criteria.py` holds a fixed table, so the new package facts add nothing there; HUM-B16, the engine's rendering of the findings, is not changed.

Verification covers every test that carries an id of a spec the run edits, every test that globs the spec files of those specs' folder and every test that names a file a row changes: the whole package suite (command 1) holds all of them, with `tests/test_phase_coding.py` and `tests/test_phase_tests.py` for the phase check, and the engine's four spec-and-notes tests are command 2. No test is left out.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The code prompt tells a session whose brief lists the findings of a failed gate to take every finding in turn; to check a failing verification command by running alone, plainly, the test files its fix lists and then calling the preview once more, a lint or type command of the plan being run only through the preview; to change a phase's test file before its source files, because the order check reads only the checked session's calls; and to repair a naming finding in both the Note of the criterion's row and the literal `AC <n>` of the named test. Each statement is worded for the conditions where it holds, and step 6 and step 9 read together with it | ts-code-repair, ts-code-fixfiles, SRC-B16, CRT-B20 |
| R2 | AC 2 | A test pins each of the four rules of the paragraph in `prompts/code.md`, through the package's `SAYS` mechanism, and the spec row of ts-code-repair is a package fact of section 7 and no criterion of a gate | ts-code-repair |
| R3 | AC 2 | A session-record test shows that a retry attempt which edits a phase's test file before its source passes the order criterion, although an earlier attempt of the visit wrote the test file, and that the reverse order fails | SRC-B16, SRC-AC21, SRC-B6, SRC-AC8 |
| R4 | AC 3 | A preview of the code gate's check decides ts-code-named from the code report that the folder of the triage note holds for the task id, whether or not the session has handed the report over, and reports no failure for the report while that folder holds none | ts-code-previewnamed, ts-code-previewed, VCG-B1 |
| R5 | AC 4 | The finding of an unnamed criterion says which condition failed: no row, no code span, file or test not found, test without the criterion's literal id, or test skipped; each of the five says its own condition and none of the other four, and a row with a reason gives no finding | CRT-B20, CRT-AC21, CRT-B3, CRT-B4 |
| R6 | AC 5 | The fix of a verification command that fails with failing tests named in its evidence lists the file of each named test with the plain command that runs it alone where the repository declares one, and says to call the preview once more | ts-code-fixfiles, ts-code-evidence, FTC-B3 |
| R7 | AC 5 | The order finding of the code check and of the phase check names the first source file changed before its test file | SRC-B6, SRC-AC8, PHC-B8 |
| R8 | AC 6 | Every changed behaviour has its spec behaviour and criterion, numbered on with the spec's own prefix; no spec passes 400 lines or 30,720 bytes; a note of at most 25 words is in the changes file of the package's unreleased version; no test depends on a model and none only searches a document's text | ts-code-repair, ts-code-previewnamed, ts-code-fixfiles, CRT-B20, CRT-AC21, SRC-B16, SRC-AC21 |

## 2. Phases

### Phase 1: The code prompt's paragraph for a repair visit

Goal: `prompts/code.md` holds a paragraph for a visit that repairs the gate's numbered findings, with the four rules of ts-code-repair, read together with steps 6 and 9, and `tests/test_package_facts.py` pins each rule and the spec row.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R2, R8 | `plugins/temperspec-tgraph/tests/test_package_facts.py` | ts-code-repair, AC 1, AC 2, AC 6 | Add a `ts-code-repair` entry to `SAYS` for `code.md` whose phrases are one for each of the four rules (take every finding in turn; run alone, plainly, the test files a fix lists and then call the preview once more, a lint or type command only through the preview; change a phase's test file before its source files because the order check reads only the checked session's calls; repair a naming finding in both the Note and the literal `AC <n>`). Add a test carrying `ts-code-repair, AC 1, AC 2` that runs `_prove("ts-code-repair", tmp_path)`, so each phrase is shown needed. Add a test carrying `AC 6` that reads `code.spec.md`, `criterion-tests.spec.md` and `session-record-checks.spec.md` of `plugins/temperspec-tgraph/docs/specs/` and asserts each is at most 400 lines and 30,720 bytes, and that `- [ ] ts-code-repair ` is a row of section 7 of `code.spec.md` and is not named in section 6 | ✓ 2026-12-31 | |
| 1.2 | code | R1 | `plugins/temperspec-tgraph/prompts/code.md` | | Add, after the paragraph `**A failed regeneration.**`, a paragraph for a visit whose reason lists the numbered findings of a failed gate, stating the four rules of ts-code-repair each with the condition where it holds: every finding in turn; a failing verification command checked by running alone, plainly, the test files its fix lists, then one more call of the preview, a lint or type command of the plan only through the preview; the phase's test file changed before its source files because the order check reads only the checked session's calls; a naming finding repaired in both the Note of the criterion's row and the literal `AC <n>` of the named test. Reword the first sentence of step 6 and step 9's last-but-one sentence so that they read together with it (a plain run of the files a fix lists is allowed), keeping every phrase `SAYS` pins for ts-code-once, ts-code-preview, ts-code-left and ts-code-wait, and keep the paragraph `A failed regeneration` word for word | ✓ 2026-12-31 | |

### Phase 2: The order finding names the first source file

Goal: the order finding of the code check and the phase check names the first source file changed before its test file, and a session-record test shows that a retry attempt which edits the test file before the source passes.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R3, R7 | `plugins/temperspec-tgraph/tests/test_session_record_checks.py` | SRC-AC21, SRC-AC8, AC 2, AC 5 | Give the `_code` helper an optional `visit_session` beside `session`. Add a test carrying `SRC-AC21, AC 2` in which an earlier attempt of the visit wrote a phase's test file and the checked session edits the test file before the source (pass) and a second case where it edits the source first (fail). Change the assertion at line 495 so the finding of `ts-code-order` names the first source file changed before its test file (`src/b.py`) in its message or fix, and carry `AC 5` | ✓ 2026-12-31 | |
| 2.2 | code | R7 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | In `_test_first`, name the first source file of the phase changed before the phase's first test write in the message and the fix of the failing finding, keeping the phase label, so the code check and the phase check (`ts-phs-order`) both name it; update the docstring | ✓ 2026-12-31 | |

### Phase 3: The naming finding says which condition failed

Goal: the finding of an unnamed criterion says its own one of the five conditions of CRT-B20, tested on a stand-in run for each condition and for a row with a reason.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R5 | `plugins/temperspec-tgraph/tests/test_criterion_tests.py` | CRT-AC21, AC 4 | Add a test, carrying `CRT-AC21, AC 4`, that runs the code gate on the quick-lane stand-in (`_quick`) once for each of five Notes for `AC 2`: an empty row, a row with no code span, a `path::name` of a file that is not there or a name no file holds, a test without the criterion's literal `AC 2`, and a skipped test. Each finding names `AC 2`, says its own condition and none of the other four conditions' words, and a row with a reason of three words or more gives no finding. Existing tests that read `AC 1` in the message keep passing | ✓ 2026-12-31 | |
| 3.2 | code | R5 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Replace the boolean `_named_test` with a function that gives each `path::name` span its own condition (file not found, test not found, test without the criterion's id, test skipped) and the pass; make `_named` give the finding of each unnamed criterion the message of its condition (no row, no code span, file or test not found, no literal id, skipped) with `AC <n>` kept in the message, keep a reason of three words or more outside the code spans as a pass, and update the `ts-code-named` docstrings | ✓ 2026-12-31 | |

### Phase 4: The preview decides the naming criterion from the report found by task id

Goal: a preview of the code gate's check decides ts-code-named from the code report that the triage note's folder holds for the task id, and returns no failure for it while that folder holds none.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 4.1 | test | R4 | `plugins/temperspec-tgraph/tests/test_criterion_tests.py` | ts-code-previewnamed, AC 3 | Add a test carrying `ts-code-previewnamed, AC 3` that runs the code gate as a preview on a scratch workspace whose state holds no code report path and whose `docs/tasks/` folder holds `<task id>.report.md` with a row naming no test: the preview fails `ts-code-named`; with a named test it passes; with no report file in the folder it returns no failure for `ts-code-named` and none for the report's absence | ✓ 2026-12-31 | |
| 4.2 | code | R4 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | In `code_check`, read the code report in a preview from the file `<task id>.report.md` that the triage note's folder holds (the way `_preview_note` finds the triage note) whether or not the state holds a path, decide `ts-code-named` from it in a preview, and return no failure for it while the folder holds none; keep the report's headings and the quick lane's `done` rows undecided in a preview; update the docstring of `code_check` | ✓ 2026-12-31 | |

### Phase 5: The fix of a failing verification command lists the test files

Goal: the fix of a verification command that fails with failing tests named in its evidence lists the files of those tests and the plain command that runs each alone, and says to call the preview once more.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 5.1 | test | R6 | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py` | ts-code-fixfiles, AC 5 | Add a test carrying `ts-code-fixfiles, AC 5` that uses `_Stand` and `judge` for a command that fails two named tests of `tests/test_a.py` and `tests/test_b.py`: the failing finding's fix lists both files, the plain command that runs each alone where the declared `run_named` allows, and says to call the preview once more; at most 5 tests are listed; a name with no path lists no file; the fixes `FIX_NO_TIME`, `FIX_HANG`, `FIX_EMPTY` and `FIX_STANDS` stay as they are | ✓ 2026-12-31 | |
| 5.2 | code | R6 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Where the verification command fails with tests named in its evidence, build the fix from `FIX_COMMAND` plus the file of each named test (at most 5, FTC-B3; a name with no path lists no file; names read relative to a declared `cd <folder> &&`) and the plain command that runs it alone where the repository declares one, and say to call the preview once more; leave the other fixes unchanged | ✓ 2026-12-31 | |

### Phase 6: The change note and the spec budgets

Goal: the changes file of the package's unreleased version holds the one note for this change, and the three edited specs stay within 400 lines and 30,720 bytes.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 6.1 | docs | R8 | `plugins/temperspec-tgraph/changes/0.11.0.json` | | Append the entry `E0.11.0-18` (audience operator, kind behaviour, surface document, a note of at most 25 words in the line, proof ids ts-code-repair, CRT-AC21, SRC-AC21) before the `release` object | ✓ 2026-12-31 | |

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/tempergraph/engine && python -m pytest -n 0 tests/test_spec_form.py tests/test_spec_budget.py tests/test_release_content.py tests/test_docs.py`
- `cd plugins/temperspec-tgraph && ruff check workflow tests`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/temperspec-tgraph/tests/test_package_facts.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 2 | `plugins/temperspec-tgraph/tests/test_session_record_checks.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 3 | `plugins/temperspec-tgraph/tests/test_criterion_tests.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 4 | `plugins/temperspec-tgraph/tests/test_criterion_tests.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 5 | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 6 | `plugins/temperspec-tgraph/tests/test_package_facts.py` | `cd plugins/temperspec-tgraph && python -m pytest` |

## 4. Docs to update

- `plugins/temperspec-tgraph/changes/0.11.0.json`: it gains the one note for this change (a user-facing line of at most 25 words, with the ids of the criteria that prove it)
