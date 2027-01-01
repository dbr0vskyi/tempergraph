# Triage: ec2

## Task

`batch-queue/tasks/ec2-a-checks-omitted-count-is-carried-on-its-result-so-no-evidence-text-can-change-it.md` (issue #758): the count of characters a cut of check evidence left out is read back from the stored text's shape, so evidence that looks like the cut marker is read as cut. Carry the count on the check's result instead.

## Acceptance criteria

1. The number of characters a cut left out is held on the check's result when the cut is made and stored with the result; every reader (the judge's prompt, the retry prompt, the run record, `status --detail`, `logs --kind check`) takes it from there, and none reads it from the text.
2. Evidence within the limit whose own text has the shape of the marker (head, marker with any number, tail) is stored unchanged and shows nothing left out to every reader.
3. A result stored before this change, which carries no count, reads as nothing left out whatever its text holds; the spec says so and a test shows it with a marker-shaped text.
4. A result reused from the cache keeps its count.
5. RDR-B11 names the exception RDR-B20 makes to it, in the spec that holds RDR-B11, by a pointer sentence and without rewriting any accepted decision record.
6. Tests, model-free, each failing at the base: marker-shaped evidence within the limit (nothing left out, at each reader of criterion 1 that a test can reach without a model); evidence over the limit (the true count, once); an old stored result with marker-shaped text; a cached result.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: no text a check returns can change the number of characters shown as left out; the count is a fact recorded when the engine cuts, not a guess from the text.
- In scope: a count field on the check result set at the cut, stored and reused with the result; every reader taking it from there; old results reading as nothing left out; the pointer sentence in the spec of RDR-B11; specs CEV and RDR updated; model-free tests; one changelog note.
- Out of scope: the stored limit and the judge's head and tail sizes, the marker's wording, what a workflow's check writes, changing any accepted decision record.
- Assumptions:
  - A1: the changelog note goes into the unreleased version file (`0.14.0.json` is the newest present; the next free id is read at the run's base). If wrong: the note lands in the wrong version file and the release-content test fails.
  - A2: the marker stays in the stored text as today; only the count moves. If wrong: CEV-B1's stored shape is rewritten.
  - A3: the task applies to the engine only and names no workflow (EWB). If wrong: the change is moved into a package.

## Existing documents

- `plugins/tempergraph/docs/specs/check-evidence.spec.md`: CEV-B1 (cut once at 8,000), CEV-B2 (record's `evidence_omitted`), CEV-B3 (`status --detail`); says nothing on the count being held on the result or on old results
- `plugins/tempergraph/docs/specs/gate-readers.spec.md`: RDR-B11 (judge's 4,000-character cut), RDR-B20 (marker counts what the check's own cut left out); RDR-B11 has no pointer to RDR-B20
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B14 what a check returns; CHK-B13 reuse of command runs (reuse of a whole result is not stated there)
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural (EWB)

## Architectural behaviours

- EWB-B6: meets. The need is stated for any workflow and proven with an engine fixture.
- EWB-B2: meets. The change holds no identifier a package declares.

## Uncertainties

- U1 existing behaviour: where a check's result is stored, serialized and reused from the cache (`checks.py` around line 1617, `contracts.py` `CheckResult`). Shapes which behaviours name the stored key and the reuse. Route: code
- U2 data: which readers take the count today (`nodes.py` lines 1357 and 1876, `observe/detail.py`, `show_evidence` callers in `render/prompt.py` and `run/judging.py`) and whether `logs --kind check` shows it at all. Shapes which behaviours are written for criterion 1. Route: code

## Gaps

- G1 spec update: the count of characters a cut left out is held on the check's result and stored with it. Owner is `check-evidence.spec.md` (CEV-B1, CEV-B2 state only the record key). Searched specs for "evidence_omitted", "left out": only CEV and RDR. Findable
- G2 spec update: a result stored with no count reads as nothing left out, whatever its text. Owner is `check-evidence.spec.md`. Searched for "older", "stored before": nothing. Findable
- G3 existing behaviour: a result reused from the cache keeps its count. Owner is `check-contract-and-command-runs.spec.md` (CHK-B13, CHK-B14). Searched `docs/specs/` for "cache", "reuse" of a check result: only command-run reuse; code read in U1. Findable
- G4 spec update: RDR-B11 names the exception RDR-B20 makes to it, by a pointer sentence. Owner is `gate-readers.spec.md`. Searched RDR-B11 text: no pointer. Findable
- G5 spec update: `logs --kind check` and the retry prompt show the count from the result, for evidence within the limit none. Owner is `check-evidence.spec.md` (CEV-B3 covers `status --detail` only). Searched specs for "logs --kind check" with "omitted": nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
