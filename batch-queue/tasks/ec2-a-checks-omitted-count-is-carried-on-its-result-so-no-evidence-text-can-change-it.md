# A check's count of evidence left out is carried on its result and stored with it, so no text of the evidence can change it

Ready (2027-01-01), stream B (second live sample: the reading steps of a real run on the antigravity executor), ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names none. Small size, one run, target 15 USD.

Start note (operator, written by an agent; no decision of the owner is quoted). Issue #758, found by a cold read of the change that landed for #752 (thread ec1, engine 0.14.0, trunk 9f3e110ad). The stream runs `read_component` and `read_gap` on the antigravity executor by the operator's choice; this changes nothing in what the run must deliver. Evidence: `evidence_omitted` in `run/checks.py` reads the count of characters left out back from the shape of the stored evidence. Evidence of at most 8,000 characters that holds, by its own content, a head of 3,980 characters, a text in the shape of the cut marker with any number and a tail of 3,980 characters is stored unchanged and read as cut. The record's `evidence_omitted`, `status --detail` and the judge's marker then show that number (reproduced with 99999). The specs CEV-B2 and the change note E0.14.0-17 say older stored results "read as nothing left out", which holds only while no evidence contains such text.

Known to bear on it, read before the plan: #758, #752 and its result comment, the spec that holds CEV-B1 and CEV-B2, RDR-B11 and RDR-B20 and the spec that holds them, CHK-B14, `run/checks.py` (`show_evidence`, `evidence_omitted`, where a check's result is stored and reused), `run/judging.py`, `render/prompt.py` (the retry prompt's use of `show_evidence`), `run/detail.py` or wherever `status --detail` reads the count.

## Acceptance criteria

1. The number of characters a cut left out is held on the check's result when the cut is made and stored with the result; every reader (the judge's prompt, the retry prompt, the run record, `status --detail`, `logs --kind check`) takes it from there, and none reads it from the text.
2. Evidence within the limit whose own text has the shape of the marker (head, marker with any number, tail) is stored unchanged and shows nothing left out to every reader.
3. A result stored before this change, which carries no count, reads as nothing left out whatever its text holds; the spec says so and a test shows it with a marker-shaped text.
4. A result reused from the cache keeps its count.
5. RDR-B11 names the exception RDR-B20 makes to it, in the spec that holds RDR-B11, by a pointer sentence and without rewriting any accepted decision record.
6. Tests, model-free, each failing at the base: marker-shaped evidence within the limit (nothing left out, at each reader of criterion 1 that a test can reach without a model); evidence over the limit (the true count, once); an old stored result with marker-shaped text; a cached result.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user: the count of check evidence left out is now kept with the check's result, so evidence that looks like the cut marker is no longer read as cut; line within 25 words.

Verify: the repository's declared commands for the engine (`python -m pytest` on the check-evidence, checks, judging, prompt and spec-form/budget/docs/release-content tests and each file the run adds, with `-n 0`), `ruff check src tests`, `mypy` on the changed source files.

## Out of scope

The stored limit and the judge's head and tail sizes, the marker's wording, what a workflow's check writes, changing any accepted decision record.

Must not run beside: nothing known. op2 (live) changes stop, resume, the run worktree, `run/gate.py`, `run/runner.py` and `durability/status.py`; if this run must change one of those, it says so in the plan. cc1 changes the temperspec package's code-step checks.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/run/checks.py`, `src/tempergraph/run/judging.py`, `src/tempergraph/render/prompt.py`, the detail reader, their tests, `../docs/specs/` for CEV and RDR, the changelog file.
