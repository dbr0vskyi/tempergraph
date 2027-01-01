---
task: ec2
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/check-evidence.spec.md, plugins/tempergraph/docs/specs/gate-readers.spec.md]
---

# Plan: a check's omitted count is carried on its result

## 0. Hand-off

- Triage note: `docs/tasks/ec2.triage.md`
- Hand-off: `docs/tasks/ec2.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B1 to CEV-B7, CEV-AC1 to CEV-AC8), `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B11, RDR-B20, RDR-AC12, RDR-AC13). Discovery has already edited both; the plan edits no spec.
- Extra files opened beyond the reading list, each for one fact: `tempergraph.commands.json` (the commands a verification item may start with); a search of `plugins/` for `evidence_omitted` and `show_evidence` (every reader of the count); a search of the engine's tests for `CEV-`, `RDR-` and for tests that glob the spec folder (the verification list); a search of the `plugins` documents for `chars omitted` (only the two specs and earlier task notes hold it, so no guide is made false).
- Why this design: `CheckResult` (`contracts.py`) gains one whole-number field, `evidence_omitted`, the name the run record already uses. `normalise` in `run/checks.py` sets it from the cut it makes and from nothing a check returns, so a check that sets the field itself changes nothing. `show_evidence` takes the count as an argument and stops parsing the text. The text reader `evidence_omitted(stored)` and its regex go away, because a reader of the text is the defect. The marker stays in the stored text (A2). Each place that rebuilds a result from storage reads the key with a default of 0, so a result with no count shows nothing left out (CEV-B6).
- Left to the plan, each line settled:
  - The field name and a missing key: `evidence_omitted`, read as 0 at `result_from` in the worker, the stored attempt's `check` read by the next attempt, the persisted retry inputs of a usage-limit stop, and a calibration case's `check.json`. Covered by R1, R3 and R4.
  - A stored count that is no whole number of at least 0: it reads as no count, as CEV-B6 reads a missing one; no new behaviour is stated. Covered by R3.
  - `CheckResult` is public (`api.py`): the field is set only by `normalise` at the cut, so a check's own value shows nowhere. Covered by R1 and R2.
  - The count must reach `AttemptContext` and the persisted retry inputs, or a rerun reads none. Covered by R4. `prior_failing` compares text, which keeps its marker (A2), so it is unchanged.
  - Results the engine writes itself hold short texts and no cut, so their count is 0 (default). Covered by R3. `dataclasses.replace` keeps the field.
  - Criterion 6 asks that each test fail at the base. Tests use marker-shaped text, a result with no count, a count set on the result and the record key; each differs at the base. Tests of evidence over the limit and of a cached result that would pass at the base are written with a `Guard` column text by the expand step, naming what they keep true. Covered by R6.
  - `tests/test_check_evidence.py` fails a `run/*.py` line that holds `evidence` and `8000`; the new code keeps the limit in `EVIDENCE_STORED_LIMIT` only. Covered by R1.
  - The changelog note goes into the unreleased `0.14.0.json` with the next free id after `E0.14.0-17`, at most 25 words, its `proof` naming CEV-AC4 to CEV-AC8 and not CEV-AC1 (`tests/test_check_evidence_record.py` wants exactly one entry naming CEV-AC1). Covered by R7.
  - An old run-log `check` record with no key: `observe/detail.py` already copies the key only when present, so it needs no change. Covered by R3.
- Open questions carried from discovery, with the default taken: Q1, "the cache" of criterion 4 is read as the places that read a stored result again (CEV-B5), because the engine holds no cache of whole check results (the test of a cached result is a test of those places). Q2, `logs --kind check` prints command output files and never read the count from text, so it changes nothing (the evidence spec's `Does not own` says so). The owner should answer Q1.
- Inferred behaviour: CEV-B7's 2,000-character cut of the retry prompt is read from the code and tests (PRM-B5 does not state it); the plan keeps it.
- CEV-B5's calibration scenario needs a recorded check result that holds the count. The count rides in the case's recorded check (`improve/intake.py` captures the stored `check`); `judge-calibration.spec.md` is not edited.
- Unchanged by the plan: the stored limit, the judge's head and tail sizes, the marker wording, and every accepted decision record (EWB-B2 and EWB-B6: no row names a workflow).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The cut sets the count of characters left out on the check's result; the result stores it, and the judge's prompt, the retry prompt, the `check` record and `status --detail` take it from there and never from the text | CEV-B1, CEV-B2, CEV-B3, CEV-B4, CEV-AC2, CEV-AC3, CEV-AC5 |
| R2 | AC 2 | Evidence within the limit whose text has the shape of the marker is stored unchanged and shows nothing left out to every reader | CEV-B4, CEV-AC4, CEV-AC5 |
| R3 | AC 3 | A result stored with no count reads as nothing left out at the stored limit, whatever words its text holds | CEV-B6, CEV-AC7 |
| R4 | AC 4 | A result read again from where the engine kept it (the next attempt, the rerun after a usage limit, a calibration case's recorded result) keeps its count | CEV-B5, CEV-B7, CEV-AC6, CEV-AC8 |
| R5 | AC 5 | RDR-B11 names the exception RDR-B20 makes to it in the spec that holds RDR-B11, by its sentence, with no decision record changed | RDR-B11, RDR-B20, RDR-AC12, RDR-AC13 |
| R6 | AC 6 | Model-free tests, each failing at the base: marker-shaped evidence within the limit at each reader a test reaches, evidence over the limit with its true count once, an old stored result with marker-shaped text, a result read again | CEV-AC4, CEV-AC5, CEV-AC6, CEV-AC7 |
| R7 | AC 7 | Every changed behaviour has a spec behaviour and a criterion a test decides, ids numbered on with each spec's prefix, each spec within 30,720 bytes and 400 lines, and one changelog note | CEV-B4, CEV-B5, CEV-B6, CEV-B7, CEV-AC4, CEV-AC5, CEV-AC6, CEV-AC7, CEV-AC8 |

## 2. Phases

### Phase 1: The count is set at the cut and read from the result

Goal: a check's result carries the count its cut left out, and the judge's prompt, the retry prompt, the `check` record and `status --detail` take the count from the result, so evidence with marker-shaped words shows nothing left out and evidence over the limit shows the true count once.
Weight: medium

### Phase 2: A stored result keeps the count it was made with

Goal: a result that crosses the check worker, the stored attempt, the persisted retry inputs of a usage-limit stop or a calibration case keeps its count, and a result with no count shows nothing left out whatever its text holds.
Weight: medium

### Phase 3: The pointer, the budget and the changelog

Goal: RDR-B11's sentence is proved to name RDR-B20, both edited specs are proved within 400 lines and 30,720 bytes, and one changelog note in the unreleased version names CEV-AC4 to CEV-AC8.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_detail.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_release_content.py tests/test_audit_history_rules.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The expand step writes the proof table, adds to the first command each test file it creates and each test that pins a signature or a field the rows change (a search of the engine's tests for `show_evidence`, `evidence_omitted`, `CheckResult(` and `AttemptContext(`), and names in section 0 of its rows each test it leaves out with why. `tests/test_audit_history_rules.py` names `check-evidence` and is run for that reason.

## 4. Docs to update

- None. Discovery already edited `plugins/tempergraph/docs/specs/check-evidence.spec.md` and `plugins/tempergraph/docs/specs/gate-readers.spec.md`, and no other document states the count's source.
