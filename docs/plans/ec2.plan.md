---
task: ec2
complexity: complex
status: in-progress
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

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R2, R6 | `plugins/tempergraph/engine/tests/test_check_evidence_count.py` | CEV-AC4, CEV-AC5 | New file, model-free, no workflow named. (a) `normalise` of 7,983 characters made of a 3,980-character head, `⟨… 888 chars omitted …⟩` and a 3,980-character tail returns the text unchanged and `evidence_omitted` 0; of 15,000 characters returns `evidence_omitted` 7040; a count a check sets on its own `CheckResult` is replaced by the cut's. (b) `show_evidence(stored, limit, omitted)` of the marker-shaped text with 0 shows a marker naming 4,023 at 4,000 and 6,023 at 2,000 and none naming 888; of the 15,000-character text with 7040 names 11,040 at 4,000 and 13,040 at 2,000, one marker. (c) `render_judge` with a `CheckResult` of each shape gives the same markers. (d) `_retry_block` of an `AttemptContext` with `check_evidence_omitted` gives 6,023 and 13,040. (e) a fixture run whose check returns the marker-shaped text writes a `check` record with no `evidence_omitted` and `status --detail --json` gives an attempt `check` with none; a fixture run whose check returns 15,000 characters writes `evidence_omitted` 7040 and its judge prompt holds one marker naming 11,040. Helpers come from `tests/test_check_evidence_record.py` and `tests/test_detail.py` | | |
| 1.2 | test | R1, R6 | `plugins/tempergraph/engine/tests/test_check_evidence.py` | CEV-AC5 | Change `test_the_retry_prompt_counts_what_was_left_out_of_the_whole` to build its `AttemptContext` with `check_evidence_omitted` taken from the `CheckResult` that `normalise` returns (13,040 for the 20,000-character text, 3,040 for the 5,000-character text that is stored whole with count 0), and add one test that `normalise` sets `evidence_omitted` to the length of the scrubbed text minus 7,960 only when it is over 8,000. The other tests of the file construct no `AttemptContext` and call no `show_evidence`, so they stay | ✓ 2027-01-01 | |
| 1.3 | test | R1, R2, R6 | `plugins/tempergraph/engine/tests/test_gate_readers_prompt.py` | RDR-AC13, CEV-AC5 | `prompt()` takes the count as an argument and builds `CheckResult(result="PASS", evidence=evidence, evidence_omitted=omitted)`; `stored(n, facts)` returns the stored text with its count from `normalise`, and each test that passes a cut text (`test_judge_counts_what_was_left_out_of_the_whole_evidence`, `test_evidence_stored_whole_gets_only_the_judges_marker`) passes that count, so the judge's marker names 16,040, 4,041 and 4,040 from the count and not from the text. Tests that pass a hand-made text keep count 0 | ✓ 2027-01-01 | |
| 1.4 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/contracts.py` | | Add `evidence_omitted: int = 0` to `CheckResult` after `cannot_be_met`, with a comment citing CEV-B4: the characters the engine's cut left out, set by `normalise` only. Tests that build `CheckResult(` pass keywords and are unchanged by a field with a default | ✓ 2027-01-01 | |
| 1.5 | code | R1, R2 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | `normalise` scrubs the evidence once, stores `cut_evidence` of it and sets `evidence_omitted` to `len(scrubbed) - (EVIDENCE_STORED_LIMIT - MARKER_ROOM)` when `len(scrubbed) > EVIDENCE_STORED_LIMIT` and 0 otherwise, from nothing the check returned. Remove `_OMITTED` and `evidence_omitted(stored)`. `show_evidence(stored, limit, omitted=0)` cuts with `head_tail(stored, limit, total=omitted + EVIDENCE_STORED_LIMIT - MARKER_ROOM)` when `omitted > 0` and `head_tail(stored, limit)` otherwise. `to_json` writes `evidence_omitted` only when it is above 0. The limit stays in `EVIDENCE_STORED_LIMIT` only | ✓ 2027-01-01 | |
| 1.6 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/render/prompt.py` | | `AttemptContext` gains `check_evidence_omitted: int = 0` after `check_evidence`; the retry block calls `show_evidence(ctx.check_evidence, 2000, ctx.check_evidence_omitted)` | ✓ 2027-01-01 | |
| 1.7 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/run/judging.py` | | The judge's prompt calls `show_evidence(inp.check.evidence, EVIDENCE_LIMIT, inp.check.evidence_omitted)` | ✓ 2027-01-01 | |
| 1.8 | code | R1, R2 | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` | | At both `check` record writes (the step's and the map item's), take `evidence_omitted` from `cres.evidence_omitted` and write the key only when it is above 0 (CEV-B2), replacing the calls of `checkmod.evidence_omitted` | ✓ 2027-01-01 | |

### Phase 2: A stored result keeps the count it was made with

Goal: a result that crosses the check worker, the stored attempt, the persisted retry inputs of a usage-limit stop or a calibration case keeps its count, and a result with no count shows nothing left out whatever its text holds.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R3, R4, R6 | `plugins/tempergraph/engine/tests/test_check_evidence_stored.py` | CEV-AC6, CEV-AC7, CEV-AC8 | New file, model-free, no workflow named. (a) `to_json` then `result_from` of a 15,000-character result keeps `evidence_omitted` 7040; a document with no key, a negative, a text or a boolean reads 0. (b) A fixture run whose first attempt's check fails with 15,000 characters and whose second attempt is the retry gives that attempt's prompt one marker naming 13,040 and none second; after 5,000 characters one naming 3,040; after 2,000 all of them. (c) The same retry whose step session a stand-in executor ends with a usage limit is rerun by `resume` with a prompt whose one marker names 13,040. (d) A stored attempt `check` with no count and evidence of a 3,980-character head, `⟨… 12040 chars omitted …⟩` and a 3,980-character tail gives a retry prompt marker naming 6,025 and not 12,040. (e) `evals score` on a calibration case (helpers of `tests/test_calibration.py`) whose recorded check holds evidence cut from 15,000 characters and `evidence_omitted` 7040 gives a judge prompt with one marker naming 11,040; with no count and the marker-shaped text of (d), one naming 4,025 and not 12,040 | | |
| 2.2 | code | R3, R4 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | Add `stored_count(value: Any) -> int`: the value when it is an `int` that is not a `bool` and is at least 0, otherwise 0 (CEV-B6). `to_json` of phase 1 stays as it is | | |
| 2.3 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` | | `result_from` sets `evidence_omitted=checkmod.stored_count(doc.get("evidence_omitted"))`, so a result that crosses the worker keeps its count and a document with no key reads 0 | | |
| 2.4 | code | R3, R4 | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` | | In the attempt's `inputs` add `"check_evidence_omitted": checkmod.stored_count((prev.get("check") or {}).get("evidence_omitted")) if retry else 0` beside `check_evidence`, so the persisted retry inputs of a usage-limit stop hold it, and build `AttemptContext(check_evidence_omitted=checkmod.stored_count(inputs.get("check_evidence_omitted")))` (`.get`, so inputs persisted without the key read 0). `prior_failing` is not changed | | |
| 2.5 | code | R3, R4 | `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` | | The `CheckResult` built from a case's recorded check takes `evidence_omitted=stored_count(s.check.get("evidence_omitted"))` (import from `tempergraph.run.checks`), so a case with no count reads 0 and one with a count keeps it | | |

### Phase 3: The pointer, the budget and the changelog

Goal: RDR-B11's sentence is proved to name RDR-B20, both edited specs are proved within 400 lines and 30,720 bytes, and one changelog note in the unreleased version names CEV-AC4 to CEV-AC8.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R5, R7 | `plugins/tempergraph/engine/tests/test_check_evidence_changelog.py` | RDR-AC12, CEV-AC8 | New file. The sentence of RDR-B11 in `gate-readers.spec.md` names RDR-B20; both edited specs are at most 400 lines and 30,720 bytes; `0.14.0.json` holds exactly one entry whose `proof` names CEV-AC4 to CEV-AC8 and not CEV-AC1, with id `E0.14.0-18`, a note of at most 25 words, and no other entry's `proof` changes | | |
| 3.2 | chore | R7 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` | | Add the entry `E0.14.0-18` after `E0.14.0-17` (audience `operator`, kind `changed`, surface `document`, `detect` empty, `migrate` action `none` with the reason that a result stored before shows nothing left out, group `Runs`, a `line`, a `subject`), its `proof` `["CEV-AC4","CEV-AC5","CEV-AC6","CEV-AC7","CEV-AC8"]` and a `note` of at most 25 words saying the count of characters a cut left out is carried on the check's result, so evidence shaped like the marker shows nothing left out | | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_check_evidence_count.py tests/test_check_evidence_stored.py tests/test_check_evidence_changelog.py tests/test_detail.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_prompt.py tests/test_prompt_limits.py tests/test_calibration.py tests/test_calibration_case_intake.py tests/test_usage_limit.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_release_content.py tests/test_audit_history_rules.py tests/test_antigravity_optin.py tests/test_cause_bindings_documents.py tests/test_check_back_target_documents.py tests/test_contract_tables.py tests/test_engine_names_no_workflow_setting.py tests/test_improvement_aims.py tests/test_loop_own_proposals.py tests/test_prompt_audit_name_sets.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_check_evidence_count.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_check_evidence_count.py tests/test_check_evidence_stored.py tests/test_check_evidence_changelog.py tests/test_detail.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_prompt.py tests/test_prompt_limits.py tests/test_calibration.py tests/test_calibration_case_intake.py tests/test_usage_limit.py` |
| AC 2 | `plugins/tempergraph/engine/tests/test_check_evidence_count.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_check_evidence_count.py tests/test_check_evidence_stored.py tests/test_check_evidence_changelog.py tests/test_detail.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_prompt.py tests/test_prompt_limits.py tests/test_calibration.py tests/test_calibration_case_intake.py tests/test_usage_limit.py` |
| AC 3 | `plugins/tempergraph/engine/tests/test_check_evidence_stored.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_check_evidence_count.py tests/test_check_evidence_stored.py tests/test_check_evidence_changelog.py tests/test_detail.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_prompt.py tests/test_prompt_limits.py tests/test_calibration.py tests/test_calibration_case_intake.py tests/test_usage_limit.py` |
| AC 4 | `plugins/tempergraph/engine/tests/test_check_evidence_stored.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_check_evidence_count.py tests/test_check_evidence_stored.py tests/test_check_evidence_changelog.py tests/test_detail.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_prompt.py tests/test_prompt_limits.py tests/test_calibration.py tests/test_calibration_case_intake.py tests/test_usage_limit.py` |
| AC 5 | `plugins/tempergraph/engine/tests/test_check_evidence_changelog.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_check_evidence_count.py tests/test_check_evidence_stored.py tests/test_check_evidence_changelog.py tests/test_detail.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_prompt.py tests/test_prompt_limits.py tests/test_calibration.py tests/test_calibration_case_intake.py tests/test_usage_limit.py` |
| AC 6 | `plugins/tempergraph/engine/tests/test_check_evidence_count.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_check_evidence_count.py tests/test_check_evidence_stored.py tests/test_check_evidence_changelog.py tests/test_detail.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_prompt.py tests/test_prompt_limits.py tests/test_calibration.py tests/test_calibration_case_intake.py tests/test_usage_limit.py` |
| AC 7 | `plugins/tempergraph/engine/tests/test_check_evidence_changelog.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_check_evidence_count.py tests/test_check_evidence_stored.py tests/test_check_evidence_changelog.py tests/test_detail.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_prompt.py tests/test_prompt_limits.py tests/test_calibration.py tests/test_calibration_case_intake.py tests/test_usage_limit.py` |

`tests/test_audit_history_rules.py` names `check-evidence` and is run for that reason. `tests/test_scrub.py` is not run: it tests `head_tail` alone, which no row changes. The other tests that build `CheckResult(` or `AttemptContext(` pass keywords and are unchanged by a field with a default.

## 4. Docs to update

- None. Discovery already edited `plugins/tempergraph/docs/specs/check-evidence.spec.md` and `plugins/tempergraph/docs/specs/gate-readers.spec.md`, and no other document states the count's source.
