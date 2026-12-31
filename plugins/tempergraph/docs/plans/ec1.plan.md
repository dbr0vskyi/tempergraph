---
task: ec1
complexity: complex
status: planned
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

### Phase 2: The judge counts what was left out of the whole

Goal: the judge's input for a stored cut shows one marker that names the characters left out of the evidence the check returned, a fact in the head and a fact in the tail are shown, and a text the check did not cut is cut as before.
Weight: medium

### Phase 3: A person reads how much was left out

Goal: both writers of the `check` record carry `evidence_omitted` for a cut check and none for one kept whole, `status --detail` shows it in the attempt's `check`, and one changelog note states the change.
Weight: medium

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_detail.py tests/test_check_lead_evidence.py tests/test_check_record_commands.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_scrub.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_cause_bindings_documents.py tests/test_check_back_target_documents.py tests/test_contract_tables.py tests/test_loop_own_proposals.py tests/test_prompt_audit_name_sets.py tests/test_release_content.py tests/test_version_places.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The expand step writes the proof table.

## 4. Docs to update

- None: `check-evidence.spec.md`, `gate-readers.spec.md` and the `specs/README.md` index line were written by discovery, and no other document states the 8,000-character cut, the judge's count or the record's keys (searched `plugins/**/*.md` for "chars omitted", "8,000 char" and "evidence_omitted"). EVT-B28, RDD-B9 and CHK-B14 stay true.
