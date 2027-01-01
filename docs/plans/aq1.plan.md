---
task: aq1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/executor-antigravity-usage-limit.spec.md, plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md]
---

# Plan: an antigravity session that ends on the tool's quota error is a usage-limit pause

## 0. Hand-off

- Triage note: `docs/tasks/aq1.triage.md`
- Hand-off: `docs/tasks/aq1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/executor-antigravity-usage-limit.spec.md` (AGO-B18, AGU-B1, AGU-AC1 to AGU-AC6), `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B1, AGO-B3, AGO-B5, AGO-B10, AGO-B11, AGO-B14, AGO-B19, AGO-B23, AGO-AC1, AGO-AC3, AGO-AC13, AGO-AC15, AGO-AC21). Discovery wrote both specs and the specs README in this run; no row of this plan edits a spec.
- Extra files opened beyond the hand-off's reading list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands and the bookkeeping list, which the changelog directory is in); a count search of the engine tests for AGO-/AGU- ids and for tests that name the executor files by path (to fix the verification list). No code was read: the plan is `complex`, so the expand step reads the code for its rows.
- Why this design: the pause path already pauses with no retry and prints the reset once an outcome carries `usage_limit` true and a reset instant (hand-off U4: `run/nodes.py`, `run/gate.py`), so the change is in the reading of the outcome (`executors/antigravity.py`), in the executor that feeds it the structured error line and the end instant (`executors/antigravity_executor.py`), and in the fixtures and tests that state what `agy` 1.6.7 prints. Pause code stays unchanged; a test proves it (AGU-AC5).
- Complexity: `complex`. Signs: four phases (limit 3), more than ten files named by rows (fixture files, the README, the stand-in, two source files, at least five test files, the changelog note), more than six test rows. The plan check measures the rows once the expand step has written them.
- Settled from the hand-off's `Left to the plan`, each with the phase that covers it:
  - U3 (end instant and clock): phase 2. The executor reads the wall clock once when the process has ended and passes it to the outcome function as an input; the outcome function reads no clock, and a call given no end instant gives a null reset (AGU-B1; `test_antigravity_classify.py` keeps its no-clock test). Covers R2.
  - How far the executor reads `stderr.log` for the first `AGY_ERROR:` line, and keeping the first line for AGO-B2: phase 2, R1. A line that is not JSON, not an object, holds a `status` or `error_code` of another type, or is very long raises nothing (AGO-B4); the spec reads the code 429 as a number, so the text `"429"` is not the code 429 unless the code step finds a test that pins otherwise, and then it says so in the code report.
  - The exit code of the observed quota session is not in the task's lines and no file holds it. The fixture's `EXIT=` line and the table's `Exit` cell take the `exit_code` that the run's session record holds for the observed sessions (thread `temperspec/rd1`, unit `read_gap`, items G4 and U4: `tempergraph status temperspec/rd1 --detail --unit read_gap`). The code step writes no value it did not read: if the record cannot be read, it leaves the rows that need the value unmarked and the code report says why. AGO-B18 names no exit code (AGU-AC1 proves it with any code), so the classifier does not depend on it. Phase 1, R5, R6.
  - Fixtures: phase 1 (the at-once session from the task's lines with ids replaced; a part-way variant; a variant with no readable reset; an unrelated `AGY_ERROR`; a first line of `Error:`). The fixture format and `standin_agy.py` gain a line for the structured error line. R6.
  - Table and shape tests: phase 3 (observed row with version 1.6.7 beside rows of the earlier version, so the one-(version, date) check allows two versions; counts and lists that name the assumed quota row or 14 observed fixtures; `allowance_spent` leaves `ASSUMED_CLASSES` and `SHAPE_ROWS` as an assumed row; the comparison of a first error line with a wording ignores an opening `error: ` of any case, AGO-B23). R4, R5.
  - The `error_message` step type: phase 3 names it in the table's `step_types_observed` row only when that row lists step types; EAG-B28 already says an unknown step changes no mark, so no behaviour needs it. R5.
  - Another account type printing another wording: no requirement; such a session keeps its class (AGU-AC2), as criterion 4 asks.
  - AGU-B1 open question (a part of zero left out): the plan takes the hand-off's default `Until answered: a`, so `45m10s` and `7s` are read (AGU-AC4). A probe (#87) is out of scope. R2.
  - Two sessions each carry their own reset, and `improve/review.py` already reads `usage_limit_resets_at` of a session: no change, no requirement.
  - Criterion 3's test adds to `test_antigravity_gate.py` the payload's `usage_limit_resets_at` and the resume command with no `--decision` (AGU-AC5); no pause code changes. R3.
  - The changelog note: phase 4, a row serving R3.
- Tests not named by a row but run: the verification list also runs the suite's spec-form and spec-budget tests, the repository-forms test, the release-content and version-places tests (the changelog note) and the workflow-boundary test, because the run edits specs, the changelog and engine source.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A session that ends on the tool's quota error, read from the structured error line (`status` `RESOURCE_EXHAUSTED` or `error_code` 429) and the wording of the result's text, is given `ok` false, `usage_limit` true, `error_kind` `model`, no infra cause and the class `allowance_spent`, at once or part-way, whatever the exit code and the response; with one sign only, or a SUCCESS result, it keeps the class it has | AGO-B18, AGO-B5, AGU-AC1, AGU-AC2, AGU-AC3, AGO-AC3 |
| R2 | AC 2 | The reset `Resets in <h>h<m>m<s>s` of the first line of the result's text is carried as the reset instant, counted from the instant the process ended, with a part of zero possibly left out; an unreadable or absent reset, or no end instant, gives a null reset instant and `usage_limit` stays true | AGU-B1, AGU-AC4 |
| R3 | AC 3 | A session result built from the quota outcome pauses with the reason `usage_limit`, spends no retry and no infra try, is not rerun, and carries the reset instant, or null, as `usage_limit_resets_at` beside a resume command with no `--decision`; the changelog note tells a user that a run on Antigravity that reaches its quota waits for the reset instead of spending its retries | AGU-AC5, AGO-AC14 |
| R4 | AC 4 | An `AGY_ERROR` line of another status or code keeps the class it has today, and a first error line read for a wording is matched whatever the case of its `error:` prefix | AGU-AC2, AGO-B23, AGO-B11, AGO-B10, AGO-AC21, AGO-AC15 |
| R5 | AC 5 | The table of shapes and the fixtures' README hold the `allowance_spent` row as observed, with the tool version 1.6.7, a date and the recorded lines of the result and of the structured error line, in place of the assumed `quota exceeded` wording; the class leaves the assumed marks | AGU-AC6, AGO-B19, AGO-AC13, AGO-AC15 |
| R6 | AC 6 | Model-free tests on recorded fixtures with ids replaced, each failing at the base commit: an at-once quota end; a part-way quota end; a quota end without a readable reset; an unrelated `AGY_ERROR`; the pause with no retry spent | AGU-AC1, AGU-AC2, AGU-AC4, AGU-AC5 |
| R7 | AC 7 | Every changed behaviour has a behaviour and a criterion that a test decides, ids numbered on with each spec's own prefix, and each spec stays within 30,720 bytes and 400 lines; discovery wrote the specs, and the spec-form and spec-budget tests hold them | AGO-B18, AGU-B1, AGO-B23, AGU-AC1, AGU-AC2, AGU-AC3, AGU-AC4, AGU-AC5, AGU-AC6, AGO-AC21 |

## 2. Phases

### Phase 1: Recorded fixtures and the stand-in

Goal: the quota sessions the tool printed exist as model-free fixtures with ids replaced, and the stand-in prints each fixture's structured error line.
Weight: medium

### Phase 2: Read the quota error and its reset

Goal: the outcome of a session with both signs has `usage_limit` true, the class `allowance_spent` and the reset instant counted from the end of the process, and the executor gives the outcome the structured error line and the end instant.
Weight: medium

### Phase 3: The table of shapes and the tests that count it

Goal: the table of shapes, its counts and its checks state the quota row as observed on 1.6.7, a first error line is matched whatever the case of its `error:` prefix, and a session result built from the quota outcome pauses with no retry spent.
Weight: medium

### Phase 4: The fixtures' README and the changelog note

Goal: the README of the fixtures states the observed wording, fields and version, and the engine's changelog holds one note for a user.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_classify.py tests/test_antigravity_shapes.py tests/test_antigravity_stream.py tests/test_antigravity_gate.py tests/test_antigravity_executor.py tests/test_antigravity_records.py tests/test_antigravity_run.py tests/test_usage_limit.py -n 0`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_repository_forms.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_version_places.py tests/test_release_content.py tests/test_engine_workflow_boundary.py -n 0`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The proof table is written by the expand step.

## 4. Docs to update

- `plugins/tempergraph/engine/tests/fixtures/agy/README.md`: its second table holds the `exit_quota` row as assumed with the wording `quota exceeded`, and its single version and date and its fixture file format cover one error line; the row becomes observed on 1.6.7 with the recorded lines, the file format gains the structured error line, and the table may hold rows of two versions.
