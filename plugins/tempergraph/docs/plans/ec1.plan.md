---
task: ec1
complexity: complex
status: in-progress
specs: [plugins/tempergraph/docs/specs/check-evidence.spec.md, plugins/tempergraph/docs/specs/gate-readers.spec.md]
---

# Plan: a check's stored evidence is cut once, at a mark, and the judge counts what was left out of the whole

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/ec1.triage.md`; hand-off: `plugins/tempergraph/docs/tasks/ec1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B1 to CEV-B3, CEV-AC1 to CEV-AC3), `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B11, RDR-B20, RDR-AC12, RDR-AC13); `plugins/tempergraph/docs/specs/run-events.spec.md` EVT-B28 (lines 146-151) and `plugins/tempergraph/docs/specs/run-detail-document.spec.md` RDD-B9 (heading and scenarios; its long sentence was not read in full, and the plan does not depend on it) are not edited: the new spec states the record key and the detail key.
- Extra files opened beyond the reading list, and why: `plugins/tempergraph/engine/tests/test_detail.py` (lines 560-644, the pattern for a detail test of an attempt's `check`), `plugins/tempergraph/engine/tests/test_check_record_commands.py` (lines 1-70, a fixture run with a check that reads the record back), `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (14 entries, the last id `E0.14.0-14`), `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands; the changelog folder is bookkeeping, not a regeneration output, so its note gets a row).
- Why this design: the stored text is the evidence's head and tail around one marker (CEV-B1), so a person and the judge read the same shape. The judge learns the true size from that marker alone: the cut is a shape the engine writes (the marker sits at one fixed offset and the text has one fixed length), so a reader of a stored text recognises it and reads the count, and no new field has to travel through the state document, the worker's result, calibration and intake. The record's `evidence_omitted` is the same count read from the stored text, so the two writers of the `check` record and the detail share one reading.
- Mechanism the rows follow (names are the plan's choice):
  - `plugins/tempergraph/engine/src/tempergraph/security/scrub.py`: `head_tail` gains an optional keyword `total` (the length of the whole text, default its own length) used only in the count of its marker, and a constant `MARKER_ROOM = 40` that `head_tail` reserves for its marker and the check module reuses. No existing call changes.
  - `plugins/tempergraph/engine/src/tempergraph/run/checks.py`: a constant `EVIDENCE_STORED_LIMIT = 8000  # CEV-B1`, the one place the number stands in the engine; `cut_evidence(text)` (scrubbed text of at most the limit unchanged, longer text through `head_tail` with the limit, so head 3,980, tail 3,980 and the count of the whole minus 7,960); `evidence_omitted(stored)` (the count when the text is the shape `cut_evidence` writes: its marker, the words of `head_tail`, starts at offset 3,980 and the length is 7,960 plus the marker's length; otherwise 0). `normalise` stores `cut_evidence(scrub(res.evidence))`, scrubbing the whole before the cut, so a value of the scrubber's shape across the cut is gone from every part (CEV-AC1).
  - `plugins/tempergraph/engine/src/tempergraph/run/judging.py`: `render_judge` shows check evidence through a helper that, for a stored text with a count, cuts the stored head and tail to 1,980 each and names the count of the whole (`evidence_omitted(stored)` plus 7,960 minus 3,960, through `head_tail(..., total=...)`), and for any other text calls `head_tail(text, EVIDENCE_LIMIT)` as before (RDR-B11 unchanged). One marker, never two (RDR-B20).
  - `plugins/tempergraph/engine/src/tempergraph/run/nodes.py`: the two writers of the `check` record (the joined check of a map and the attempt or item) add `evidence_omitted` only when `evidence_omitted(cres.evidence)` is above 0.
  - `plugins/tempergraph/engine/src/tempergraph/observe/detail.py`: `_on_check` copies `evidence_omitted` into the attempt's `check` when the record holds it, as it copies `commands`.
- Left to the plan (hand-off) and where each ends:
  - U5, the sizes: evidence of 4,001 to 8,000 characters is stored whole and gets the judge's marker only; over 8,000 it is stored cut and the judge shows one marker. The fixtures use 8,000, 8,001, 12,345, 20,000 and 30,000 characters (R1, R2, R3).
  - U2, how the judge learns the size: by reading the stored marker (above). The false reading, a text of exactly the stored shape that the check itself wrote, is the shape's own claim and cannot be told from a cut by anyone; no row guards against it.
  - Criterion 4's last clause: the constant above cites CEV-B1; a test row asserts the one place (R4).
  - The writers of the record and `_on_check`: rows of phase 3 (R3).
  - The retry prompt's 2,000-character cut (`run/nodes.py` line 762) and the check preview's 2,000 characters (`run/selfcheck.py`): no row; no criterion asks for them and the task puts other clips out of scope.
  - Repeat detection (BUD-B16, `repeat_key`): it compares the stored text of a check with no finding. Identical evidence gives an identical stored text and the same key; evidence that differed only past the old 8,000 characters now differs in its tail and is not the same failure. A guard test row in phase 1 pins that identical long evidence keeps the same key.
  - A stored result from an engine before this change (head only, no marker) reads as 0 omitted and is judged as it stands: no row.
  - Empty evidence and evidence of non-ASCII characters: the limit counts characters; the phase 1 fixture holds multi-byte characters and an empty evidence (no marker, no key).
  - The changelog note: one entry in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, id the next free `E0.14.0-<n>` when the row is built (14 entries stand), `audience` operator, `kind` changed, `surface` document, a note within 25 words.
  - The existing pins `tests/test_gate_readers_prompt.py` (marker numbers 1040 and 2040) and `tests/test_scrub.py` line 34 stay true because RDR-B11 and the default of `head_tail` do not change; they run in the verification and are guards.
- Complexity: `complex`. The files the rows will name are `run/nodes.py` (3,022 lines), `run/checks.py` (1,595), `observe/detail.py` (978), `tests/test_detail.py` (744), `run/judging.py` (562), `security/scrub.py` (58) and new tests, about 7,000 lines before any spec: well over 200,000 bytes. Phases 3; the rows are written by the expand step.
- Tests the verification does not run: the engine tests that glob the specs folder and read prose (`test_cause_bindings_documents.py`, `test_check_back_target_documents.py`, `test_contract_tables.py`, `test_loop_own_proposals.py`, `test_prompt_audit_name_sets.py`) are run; the tests of `plugins/temperspec-tgraph/tests/` read that package's own `docs/specs`, not these specs, and are not run.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A check's evidence over 8,000 characters is scrubbed whole, then stored as its head and its tail around one marker that names the characters left out and holds no text of the evidence, in at most 8,000 characters; evidence of 8,000 characters or fewer, an empty one included, is stored unchanged | CEV-B1, CEV-AC1 |
| R2 | AC 2 | The judge's cut of stored evidence shows its head and tail around one marker that names the characters left out of the whole evidence the check returned, never of the stored copy and never two markers | RDR-B20, RDR-AC13 |
| R3 | AC 3 | The `check` record of a cut check holds `evidence_omitted`, written by both writers of the record, and the attempt's `check` of `status --detail` holds it, with no text of the evidence; a check kept whole has no key; no new verb | CEV-B2, CEV-B3, CEV-AC2, CEV-AC3 |
| R4 | AC 4 | The stored limit is stated once, in CEV-B1 with CEV-AC1 deciding it, and the engine holds the number in one named place that cites CEV-B1 | CEV-B1, CEV-AC1 |
| R5 | AC 5 | A fixture check whose evidence has a fact in its first part and one past the old limit gives a judge's input in which each fact is shown or counted by the marker, with a test that names no model | RDR-B20, RDR-AC13, CEV-B1, CEV-AC1 |
| R6 | AC 6 | Scrubbing, RDR-B11's 4,000-character head and tail for evidence the check did not cut, `environmental`, the result words and the repeat key of identical evidence stay as they are | RDR-B11, RDR-AC12, CEV-B1 |
| R7 | AC 7 | Every changed behaviour has its behaviour and criterion in the two specs, both within 30,720 bytes and 400 lines, and the change has one changelog note | CEV-B1, CEV-B2, CEV-B3, RDR-B20 |

## 2. Phases

### Phase 1: Stored evidence is cut once, at a mark

Goal: a check's evidence over 8,000 characters is stored as head and tail around one marker in at most 8,000 characters, evidence within the limit is stored unchanged, and the one place of the number cites CEV-B1.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R4, R6 | `plugins/tempergraph/engine/tests/test_check_evidence.py` | CEV-AC1 | New file. Through `normalise` of a `CheckResult`: evidence of 8,000 characters is stored unchanged; 8,001 is stored in at most 8,000 characters as head, the marker `⟨… 41 chars omitted …⟩` and tail; 30,000 characters from `a` to `z` is stored beginning with `a`, ending with `z`, with one marker naming 22,040; empty evidence and multi-byte evidence of 8,000 and 8,001 characters follow the same count by characters; a value of the scrubber's shape (`sk-ant-` key) that lies across the cut position is in no part of the stored text; `head_tail(text, limit, total=n)` names `n` minus kept in its marker and the default call is unchanged; `EVIDENCE_STORED_LIMIT` of `run/checks.py` is 8000 and its line cites CEV-B1, and no other source file of `src/tempergraph/run/` writes the literal `8000` as an evidence cut | ✓ 2026-12-31 | |
| 1.2 | test | R6 | `plugins/tempergraph/engine/tests/test_check_evidence.py` | CEV-AC1 | Guard: two `normalise`d results of identical 12,345-character evidence and no findings give an equal `repeat_key`, and a result of the same evidence with a different tail gives a different one; a result with findings keeps the findings key; the result words and `environmental` pass through `normalise` as before | ✓ 2026-12-31 | Repeat key of identical evidence, result words and `environmental` stay as they are |
| 1.3 | code | R1, R4 | `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` | | `head_tail` gains the optional keyword `total: int \| None = None` used only for the count in its marker (the whole text's length by default) and a module constant `MARKER_ROOM = 40` that it reserves in place of the literal 40; every existing call and its output stay the same | ✓ 2026-12-31 | |
| 1.4 | code | R1, R4 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | Add `EVIDENCE_STORED_LIMIT = 8000  # CEV-B1`, `cut_evidence(text)` (unchanged up to the limit, longer text through `head_tail` with the limit) and `evidence_omitted(stored)` (the count when the text has the shape `cut_evidence` writes, otherwise 0); `normalise` stores `cut_evidence(scrub(res.evidence))` in place of `scrub(res.evidence)[:8000]`, scrubbing the whole before the cut | ✓ 2026-12-31 | |

### Phase 2: The judge counts what was left out of the whole

Goal: the judge's input for a stored cut shows one marker that names the characters left out of the evidence the check returned, a fact in the head and a fact in the tail are shown, and a text the check did not cut is cut as before.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R2, R5 | `plugins/tempergraph/engine/tests/test_gate_readers_prompt.py` | RDR-AC13 | Add tests: `render_judge` of a check whose evidence of 20,000 characters went through `normalise` (facts written within its first 1,000, within its last 1,000 and at its middle) holds the first two facts, not the third, and one marker naming 16,040; evidence of 8,001 names 4,041 and of 8,000 names 4,040; a stored cut shows exactly one marker; a fixture of 4,001 to 8,000 characters stored whole gets the judge's own marker only. No model is named | ✓ 2026-12-31 | |
| 2.2 | test | R6 | `plugins/tempergraph/engine/tests/test_gate_readers_prompt.py` | RDR-AC12 | Guard: the existing tests that pin the 1040 and 2040 markers and the 4,000 cut of a text the check did not cut stay as they are, and a new test shows a hand-made 5,000-character evidence with no stored shape is cut by `head_tail` at 4,000 as before | ✓ 2026-12-31 | RDR-B11 head and tail for evidence the check did not cut |
| 2.3 | code | R2, R5, R6 | `plugins/tempergraph/engine/src/tempergraph/run/judging.py` | | In `render_judge`, show check evidence through a helper: for a stored text with a count (`evidence_omitted(stored)` above 0) cut the stored head and tail to 1,980 characters each and name the count of the whole through `head_tail(..., total=...)`, so one marker names what was left out of the evidence the check returned; any other text goes through `head_tail(text, EVIDENCE_LIMIT)` as before; reader results keep their cut | ✓ 2026-12-31 | |

### Phase 3: A person reads how much was left out

Goal: both writers of the `check` record carry `evidence_omitted` for a cut check and none for one kept whole, `status --detail` shows it in the attempt's `check`, and one changelog note states the change.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R3 | `plugins/tempergraph/engine/tests/test_check_evidence_record.py` | CEV-AC2, AC 7 | New file, built on the fixture-run pattern of `test_check_lead_evidence.py` (a check that reads its evidence from the environment): a step gate whose check returns 12,345 characters writes a `check` record with `evidence_omitted` 4385 and no text of the evidence in that key; the joined check of a fixture map writes the same; a check returning 8,000 characters leaves a record with no `evidence_omitted`; a test named for AC 7 reads `check-evidence.spec.md` and `gate-readers.spec.md` and asserts each is within 30,720 bytes and 400 lines, and that `0.14.0.json` holds exactly one entry whose `proof` names `CEV-AC1` | ✓ 2026-12-31 | |
| 3.2 | test | R3 | `plugins/tempergraph/engine/tests/test_detail.py` | CEV-AC3 | Add a test, after the commands test, that runs the fixture of 3.1 and shows `detail(...)` and `status --detail <thread> --json` hold `evidence_omitted` 4385 in the attempt's `check`, and that an attempt whose evidence was kept whole holds no such key | ✓ 2026-12-31 | |
| 3.3 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` | | In the two `check` record writers (the joined check of a map near line 1351 and the attempt or item near line 1869) add `evidence_omitted=evidence_omitted(cres.evidence)` only when it is above 0, through the same `**({...} if ...)` form the neighbouring keys use; import `evidence_omitted` from `run/checks.py` through the module the file already uses | ✓ 2026-12-31 | |
| 3.4 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` | | In `_on_check`, copy `evidence_omitted` into the attempt's `check` when the record holds it, as `commands` is copied, so a record without it gives no key | ✓ 2026-12-31 | |
| 3.5 | chore | R7 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` | | Add one entry `E0.14.0-15` (audience `operator`, kind `changed`, surface `document`, `breaking` false, `migrate` action `none` with a reason, `proof` `CEV-AC1`, `CEV-AC2`, `CEV-AC3`, `RDR-AC13`, a `line`, group `Runs`, and a note within 25 words) saying a check's evidence over 8,000 characters is stored cut once at a marker, the judge counts what was left out of the whole, and the check record and `status --detail` show `evidence_omitted` | ✓ 2026-12-31 | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_detail.py tests/test_check_lead_evidence.py tests/test_check_record_commands.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_scrub.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_cause_bindings_documents.py tests/test_check_back_target_documents.py tests/test_contract_tables.py tests/test_loop_own_proposals.py tests/test_prompt_audit_name_sets.py tests/test_engine_names_no_workflow_setting.py tests/test_improvement_aims.py tests/test_release_content.py tests/test_version_places.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_check_evidence.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_detail.py tests/test_check_lead_evidence.py tests/test_check_record_commands.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_scrub.py` |
| AC 2 | `plugins/tempergraph/engine/tests/test_gate_readers_prompt.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_detail.py tests/test_check_lead_evidence.py tests/test_check_record_commands.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_scrub.py` |
| AC 3 | `plugins/tempergraph/engine/tests/test_check_evidence_record.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_detail.py tests/test_check_lead_evidence.py tests/test_check_record_commands.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_scrub.py` |
| AC 4 | `plugins/tempergraph/engine/tests/test_check_evidence.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_detail.py tests/test_check_lead_evidence.py tests/test_check_record_commands.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_scrub.py` |
| AC 5 | `plugins/tempergraph/engine/tests/test_gate_readers_prompt.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_detail.py tests/test_check_lead_evidence.py tests/test_check_record_commands.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_scrub.py` |
| AC 6 | `plugins/tempergraph/engine/tests/test_check_evidence.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_detail.py tests/test_check_lead_evidence.py tests/test_check_record_commands.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_scrub.py` |
| AC 7 | `plugins/tempergraph/engine/tests/test_check_evidence_record.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_detail.py tests/test_check_lead_evidence.py tests/test_check_record_commands.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_scrub.py` |

## 4. Docs to update

- None: `check-evidence.spec.md`, `gate-readers.spec.md` and the `specs/README.md` index line were written by discovery, and no other document states the 8,000-character cut, the judge's count or the record's keys (searched `plugins/**/*.md` for "chars omitted", "8,000 char" and "evidence_omitted"). EVT-B28, RDD-B9 and CHK-B14 stay true.
