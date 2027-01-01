# Hand-off: ec2

## Problem

The count of characters a cut of check evidence left out is read back from the shape of the stored text, so evidence that holds a head, marker-shaped words and a tail is read as cut, and the invented number reaches the `check` record, `status --detail` and both prompts. The task carries the count on the check's result, set when the cut is made. Discovery states that rule once in the evidence spec, states what a result with no count and a result read again show, extracts the retry prompt's cut, and points RDR-B11 at the exception RDR-B20 makes to it.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B4, CEV-B5, CEV-AC4, CEV-AC5, CEV-AC6): a number of characters left out is counted from the cuts the engine made and stays with the result
- G2: `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B6, CEV-AC7): a result with no count shows nothing left out at the stored limit, whatever words its evidence holds
- G3: `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B5, CEV-AC6): the owner the note names, `check-contract-and-command-runs.spec.md` (CHK-B13, CHK-B14), is not edited. CHK-B13 reuses command runs, the engine holds no cache of check results (U1), and criterion 4 is a case of the count rule the evidence spec owns: a result read again keeps its count
- G4: `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B11 names the RDR-B20 exception in its sentence; RDR-AC12 and RDR-AC13 stay its criteria; no decision record is touched)
- G5: `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B4, CEV-B7, CEV-AC4, CEV-AC5, CEV-AC8, and a `Does not own` row for `logs --kind check`): the retry prompt's cut is stated and its count comes from the cuts made; `logs --kind check` prints command output files and shows no count, so it gets no behaviour (U2)

## Uncertainties closed

- U1: Answered: `CheckResult` (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, lines 914-925) holds no count. The cut is made by `normalise` through `cut_evidence` and the count is read back from the text by `evidence_omitted` (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 1436-1448 and 1459-1478). The result is serialized by `to_json` (lines 1616-1622), crosses the check worker (`plugins/tempergraph/engine/src/tempergraph/run/check_worker.py`, lines 123-134, 176 and 314), is stored as the attempt's `check` (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1347 and 1858; LOS-B3 says the result is kept in the checkpoint), and is read again by the next attempt (`nodes.py`, lines 757-775), by the rerun after a usage limit, whose `inputs` are stored as `reuse` (lines 681-684 and 907), and by a calibration case's recorded check (`plugins/tempergraph/engine/src/tempergraph/improve/calibration.py`, lines 535-542). The engine holds no cache of whole check results: the script cache stores script outcomes only (`plugins/tempergraph/engine/src/tempergraph/run/scriptcache.py`, lines 33-40; `nodes.py`, lines 1510-1567) and command-run reuse stores command runs (CHK-B13). The behaviours name no stored key; the key is the plan's to name
- U2: Answered: the record is written from the text at `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1357 and 1876; `status --detail` copies the record's key and never reads the text (`plugins/tempergraph/engine/src/tempergraph/observe/detail.py`, lines 321-329); the judge's prompt (`plugins/tempergraph/engine/src/tempergraph/run/judging.py`, line 230) and the retry prompt (`plugins/tempergraph/engine/src/tempergraph/render/prompt.py`, lines 196-197) call `show_evidence`, which parses the text (`checks.py`, lines 1451-1456). `logs --kind check` prints the files of a check's commands under the thread's `checks/` folder and reads no evidence and no count (`plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py`, lines 137-177; `plugins/tempergraph/engine/src/tempergraph/store/logs.py`, lines 130-135; LOS-B3, LOS-B14), so no behaviour is written for it and the evidence spec says so under `Does not own`

## Changed documents

- `plugins/tempergraph/docs/specs/check-evidence.spec.md`: edited (CEV-B4 to CEV-B7, CEV-AC4 to CEV-AC8, three `Depends on` rows, two `Does not own` rows)
- `plugins/tempergraph/docs/specs/gate-readers.spec.md`: edited (the sentence of RDR-B11 names the RDR-B20 exception)

## Decisions

- The triage note lists no owner decision.
- The conversation setting and the owner's answers reached this step as unfilled placeholders: read as no pause and no answers. The two questions below carry the reading that changes least.
- Criterion 4 is read as a result read again from where the engine kept it (CEV-B5), because the engine holds no cache of check results.

## Architectural behaviours

- EWB-B6: met. The need is stated for any check of any workflow, in the evidence spec, with fixtures that name no workflow
- EWB-B2: met. The new behaviours name no package, workflow or identifier a package declares

## Inferred behaviours

- CEV-B7: tested in `plugins/tempergraph/engine/tests/test_check_evidence.py` (lines 98-106) and read in `plugins/tempergraph/engine/src/tempergraph/render/prompt.py` (lines 196-197); the criteria ask that the retry prompt take its count from the result and not that its 2,000-character cut be stated
- CEV-B5 (the rerun after a usage limit and the calibration case): read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 681-684, 760-781 and 907), `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 535-542) and `plugins/tempergraph/engine/src/tempergraph/improve/intake.py` (line 167); criterion 4 names a cache the engine does not hold, so the places a stored result is read again are the ones found in the code

## Open questions

- Q1: What does criterion 4's "the cache" name? The engine holds no cache of check results (U1). Options: a) the places that read a stored result again (the next attempt, the rerun after a usage limit, a calibration case's recorded result), which CEV-B5 states; b) a cache of whole check results, which does not exist and which no spec or task describes; c) drop the criterion and the test it names. Until answered: a)
- Q2: Criterion 1 lists `logs --kind check` among the readers that take the count from the result. It prints command output files and shows no count (U2). Options: a) no change, it never read the count from text; b) make it print the count, a new output no spec states. Until answered: a)

## Left to the plan

- The name of the stored count on the result and in the worker's document; the record's own key `evidence_omitted` is the natural one. A missing key must read as none at each place a result is read back: the worker's document (`result_from`), the stored attempt's `check` (`nodes.py` line 763), the persisted retry `inputs` of a usage-limit stop (line 907: one written before an upgrade holds no count) and a calibration case's `check.json` (`calibration.py` line 537)
- A stored count that is no whole number of at least 0 (a damaged store): no criterion says how it reads
- `CheckResult` is public (`plugins/tempergraph/engine/src/tempergraph/api.py`, lines 24 and 65): a check that sets the new field itself must change nothing any reader shows, so the field is set at the cut and from nothing else (`normalise` builds the result that is stored)
- The count must reach `AttemptContext` (`render/prompt.py`, lines 42-62) and the persisted `inputs`, or a rerun reads none; `prior_failing` carries evidence text for the repeat check only (`nodes.py`, lines 770-772, 2073-2080) and compares text, which keeps its marker (assumption A2)
- Results the engine writes itself hold short texts and no cut (`nodes.py` line 2139, `checks.py` lines 1566-1584, `check_worker.py` lines 303-312); `dataclasses.replace` at `nodes.py` lines 2115-2117 keeps a field
- Criterion 6 asks that each test fail at the base. The base reads the same numbers from the text for evidence over the limit and for a result read again when its text is a true cut (`checks.py` lines 1441-1456), so the plan picks assertions that differ at the base (marker-shaped text, a result with no count, the count on the result) or says which case cannot fail there; a test of "a cached result" has no cache to exercise (Q1)
- `plugins/tempergraph/engine/tests/test_check_evidence.py` (lines 68-78) fails a line of `run/*.py` that holds `evidence` and `8000`; `plugins/tempergraph/engine/tests/test_check_evidence_record.py` (lines 120-131) wants exactly one changelog entry whose `proof` names CEV-AC1, so the new note names CEV-AC4 to CEV-AC8 and not CEV-AC1
- The changelog note (assumption A1): one note in the unreleased version file `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, the next free id after `E0.14.0-17` read at the run's base, at most 25 words; `E0.14.0-17` says older stored results read as nothing left out, which CEV-B6 states and keeps true
- A stored result's key may be absent in the run log too: `status --detail` already copies `evidence_omitted` only when the record holds it (`observe/detail.py`, lines 327-329), so an old record needs no change

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 535-542): rebuilds a `CheckResult` from a case's recorded check and renders the judge's prompt from it, reading `result`, `evidence` and `findings` only; the count must cross here or the case's prompt counts from the stored text alone (CEV-B5, CEV-B6)
- `plugins/tempergraph/engine/src/tempergraph/improve/intake.py` (lines 150-167): captures the attempt's stored `check` into a case, so the count rides along with it once the stored result holds it
- `plugins/tempergraph/engine/src/tempergraph/api.py` (lines 24 and 65): exports `CheckResult` to workflow authors
- `plugins/tempergraph/engine/src/tempergraph/run/outcome.py` (lines 255-287): the outcome check builds and merges results with short evidence; they go through `run_check` and `normalise` like any check
- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (lines 134-160): the preview prints the evidence cut by a plain slice and stores summary counts only; it shows no count
- `plugins/tempergraph/engine/src/tempergraph/run/scriptcache.py` (lines 33-40): holds a script's outcome only, the reason U1 finds no cache of check results
- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 115-177) and `plugins/tempergraph/engine/src/tempergraph/store/logs.py` (lines 121-143): `logs --kind check` prints raw files; nothing to change
- `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (lines 50-63): `head_tail` with its `total` is the one cut every reader uses

## Reading list

- `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B1 to CEV-B7, CEV-AC1 to CEV-AC8): the behaviours the plan implements and proves
- `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B11, RDR-B20, RDR-AC12, RDR-AC13): the judge's cut and the pointer between the two behaviours
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 914-925): `CheckResult`, where the count lives
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 1432-1478, 1563-1586 and 1616-1622): the cut, the text reader to replace, `normalise`, `run_check` and `to_json`
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 123-134, 176 and 303-314): `result_from` and the worker's hand-over of the result
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 681-684, 757-786, 907, 1343-1361, 1854-1881, 2105-2118 and 2461-2471): the retry inputs, the stored rerun inputs, both `check` records and the judge's prompt call
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 215-235): the judge's evidence through `show_evidence`
- `plugins/tempergraph/engine/src/tempergraph/render/prompt.py` (lines 42-62 and 184-206): `AttemptContext` and the retry block
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 321-329): the detail copies the record's key
- `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (lines 50-63): `head_tail` and its `total`
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 535-542): a recorded check read again for the judge's prompt
- `plugins/tempergraph/engine/tests/test_check_evidence.py` (lines 16-106): the tests to extend and the `8000` guard
- `plugins/tempergraph/engine/tests/test_check_evidence_record.py` (lines 24-131): the fixture runs for the record, the checkpoint read and the changelog test
- `plugins/tempergraph/engine/tests/test_gate_readers_prompt.py` (lines 65-110): the judge's count tests of RDR-B20
- `plugins/tempergraph/engine/tests/test_detail.py` (lines 640-662): the `status --detail` test of CEV-AC3
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (lines 371-403): `E0.14.0-17`, and where the new note goes
- `plugins/tempergraph/docs/specs/durability-and-resume.spec.md` (DUR-B12): the rerun after a usage limit that CEV-B5 names
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B9, JCL-B14): the recorded check result and the score that CEV-B5 and CEV-B6 name
- `plugins/tempergraph/docs/specs/prompt-rendering.spec.md` (PRM-B5): the retry prompt that CEV-B7 names
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B3, LOS-B14): what `logs --kind check` prints
