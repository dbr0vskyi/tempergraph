# Hand-off: ec1

## Problem

A check's evidence over 8,000 characters is cut to its first 8,000 with no mark (`run/checks.py`, line 1447), and the judge then cuts that copy to 4,000 with a marker whose count starts from the copy, so the judge sees too small a number and a tail that is not the evidence's end. Discovery states the stored limit and the one marked cut in a new spec, the judge's true count in the gate-readers spec, and where a person reads how much was left out in the check record and `status --detail`. No code, test or plan is written.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B1, CEV-AC1): the stored limit of 8,000 characters and the mark of a cut. CHK-B14 stays as it is: "bounded text for the judge" is true and the bound is stated in the new spec (U4)
- G2: `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B20, RDR-AC13): the judge's marker names what was left out of the whole evidence the check returned. RDR-B11 and RDR-AC12 are not edited
- G3: `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B1, CEV-AC1): the existing rule (scrub, then bound at 8,000 characters, read in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` line 1447; no test pins it) is stated with the number, now with a mark
- G4: `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B2, CEV-B3, CEV-AC2, CEV-AC3): the `check` record gets `evidence_omitted` and the attempt's `check` in `status --detail` shows it. EVT-B28 and RDD-B9 are not edited. `logs --kind check` is unchanged: it prints the files under `checks/` (command outputs) and never reads the record (`plugins/tempergraph/engine/src/tempergraph/store/logs.py`, lines 130-135), so criterion 3 is met in `status --detail` ("or")

## Uncertainties closed

- U1: Assumed: the mark counts inside the 8,000 characters (the stored text, mark included, is at most 8,000 characters) and has the judge's words, `⟨… 41 chars omitted …⟩` for 41 left out. `head_tail` keeps its limit minus 40 characters so its output stays within the limit (`plugins/tempergraph/engine/src/tempergraph/security/scrub.py`, lines 50-58) and RDR-B11 says "in at most 4,000 characters in all"; no file says this of stored evidence. If wrong: the mark is added after 8,000 kept characters, a stored text may be about 25 characters over 8,000, the left-out number in CEV-B1's scenarios becomes the length minus 8,000, and the tests of CEV-AC1 change
- U2: Answered: no file says how the judge learns the size and the code has no mechanism: `head_tail` counts from the text it is given (`security/scrub.py`, lines 50-58), the judge calls it on the stored copy (`plugins/tempergraph/engine/src/tempergraph/run/judging.py`, lines 226-229) and `CheckResult` holds only `evidence: str` (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, lines 915-925). One behaviour is written, RDR-B20, in terms of the judge's prompt and holds for a parse of the stored marker or for a count carried beside the evidence; RDR-B11 is not reworded. The mechanism is left to the plan
- U4: Answered: the CHK spec is 30,711 characters, one of them the three-byte `…` on line 62, so about 30,713 of 30,720 bytes (`plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`, a pattern count, not a byte count); `run-events.spec.md` is 30,498 characters and `run-detail-document.spec.md` 30,284, the three within about 430 bytes of the cap (`spec.rule.md`, Length, lines 98-100). The new behaviours therefore sit in a new spec, `check-evidence.spec.md`, and in `gate-readers.spec.md` (19,892 characters after the edit). The record key and the detail key are stated there, as `criterion-cannot-be-met.spec.md` states what the detail's `pause` holds (lines 82 and 133)

## Changed documents

- `plugins/tempergraph/docs/specs/check-evidence.spec.md`: new (CEV-B1 to CEV-B3, CEV-AC1 to CEV-AC3)
- `plugins/tempergraph/docs/specs/gate-readers.spec.md`: RDR-B20 and RDR-AC13 added; a `Depends on` row and a `Does not own` row for the new spec
- `plugins/tempergraph/docs/specs/README.md`: one index line for the new spec (`overview.spec.md`, line 30, says a new spec adds its line there)

## Decisions

- The note's owner decisions: none, so no `answered` or `default taken` line applies
- A cut keeps the head and the tail of the evidence around the mark, not the head only (CEV-B1). The task's start note names the defect "a tail that is not the evidence's real tail"; with head and tail kept at the stored limit, the judge's cut of the stored copy shows the same head and tail as a cut of the whole evidence, and its marker can name the true number (RDR-B20)
- The judge's input holds one marker for the evidence, never the judge's marker and the stored mark together (RDR-B20)
- The mark in the stored text and the number on the record carry no text of the evidence: the marker is its words and a number, the record key is a number (criterion 3)
- The record carries a key of its own, `evidence_omitted`, and EVT-B28 is not edited. The record's `evidence` is the first line and a 200-character clip (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 117-123), so the stored mark, which lies near the 3,980th character, never reaches it; a mark put at its head would move the first line that observers and tests read as the lead (`plugins/tempergraph/engine/tests/test_map_concurrent_writers.py` line 114, match line only). The triage note's assumption A3 holds for `status --detail`, which copies that `evidence` clipped to 400 characters (`observe/detail.py`, lines 320-328), and does not hold for `logs --kind check`, which never reads the record

## Architectural behaviours

- EWB-B2: met. No spec line, scenario or criterion written names a workflow or an identifier a package declares; the scenarios use the evidence's first and last character `a` and `z` and invented sizes
- EWB-B6: met. The need is stated as a general capability of any check's evidence, in a spec with no workflow, for the engine to build and test with fixtures that name none

## Inferred behaviours

- CEV-B1 (the tail kept; the cut made after scrubbing): the order is read in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (line 1447, `scrub(...)` and then the slice), the head-and-tail shape comes from RDR-B11 and `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (lines 50-58); the task's criteria ask for a mark where the cut falls and do not say which characters are kept
- CEV-B2, CEV-B3 (the key `evidence_omitted`, present only when evidence was cut): criterion 3 asks that a person read the mark in `status --detail`; the key and its absence for evidence kept whole follow CRR-B5 to CRR-B7 and RDD-B25, where a check record's keys appear only when they apply

## Open questions

- None

## Left to the plan

- U5 (Detail): evidence of 4,001 to 8,000 characters is stored whole and gets the judge's marker only; evidence over 8,000 gets the stored mark, which the judge's cut leaves out, and one marker in the judge's input (RDR-B20). The fixtures of the plan fix the sizes (the scenarios give 8,000, 8,001 and 20,000)
- How the judge learns the true size (U2): parse the stored marker, or carry the number beside the evidence. A parse reads a marker-looking text in unchanged evidence as a cut. A carried number must reach every place a stored result is rebuilt: the state document (`run/checks.py`, `to_json`, lines 1589-1595), the worker's result (`run/check_worker.py`, `result_from`, lines 123-134) and the calibration and intake paths that rebuild a `CheckResult` from a stored dict (`improve/calibration.py` line 537; `improve/intake.py` lines 167 and 628, match lines only)
- Criterion 4's last clause: the number 8,000 in `normalise` is named and cites CEV-B1, as `EVIDENCE_LIMIT` cites RDR-B11; the limit's name and place are the plan's
- The two writers of the `check` record, `run/nodes.py` lines 1351 (the joined check of a map) and 1869 (an attempt or item), and `_on_check` of `observe/detail.py` (lines 320-328), which copies named keys only, each need the new key (CEV-AC2 names both writers)
- The step's retry prompt cuts the stored evidence at 2,000 characters with the same marker (`run/nodes.py` line 762, `render/prompt.py` lines 195-196): no criterion asks for it, so its count still starts from the stored copy, now over a copy whose tail is the evidence's tail
- The check preview prints the first 2,000 characters of the stored evidence with no mark (`run/selfcheck.py` lines 157-158, CHK-B17): not asked
- Repeat detection compares the stored evidence text when a check names no finding (`run/checks.py` lines 1581-1586, `run/nodes.py` lines 2075-2076, `audit/history.py` lines 308 and 353): the plan checks that the cut does not change which failures count as the same
- A stored result written by an engine before this change, resumed after it, holds a head-only copy with no mark and no `evidence_omitted`: it is judged as it stands; no criterion asks for more
- Evidence that is empty, or whose characters are not ASCII: the limit counts characters, not bytes; an empty evidence has no mark and no key
- The changelog note the task names: one note in the file of the unreleased version in `plugins/tempergraph/engine/src/tempergraph/data/changelog/` (the newest file present is `0.14.0.json`; the next free id is read at the run's base), within 25 words, for a user; a version's notes file becomes its release post on the site (`.claude/rules/site.md`)
- The existing tests that name the judge's marker numbers (`plugins/tempergraph/engine/tests/test_gate_readers_prompt.py`, lines 45, 49, 66 and 68; `tests/test_scrub.py` line 34) stay true, because RDR-B11 is unchanged

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 117-123, 1351-1359, 1856, 1869-1878, 2458-2461): `check_evidence` builds the record's evidence from the stored text; the two `check` record writers; the state document is `to_json(cres)`; the judge's prompt takes the check result as `check=cres`
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 33, 320-328): the detail copies the record's `evidence`, clipped to 400, and the keys `commands`, `command_count`, `command_digest`
- `plugins/tempergraph/engine/src/tempergraph/run/outcome.py` (lines 276-286): joins the evidence of a built-in check and a workflow's own before the engine normalises it once, so no text is cut twice there
- `plugins/tempergraph/engine/src/tempergraph/improve/local_report.py` (line 46): prints the record's `evidence` whole (LFR-B4); not changed by a new numeric key

## Reading list

- `plugins/tempergraph/docs/specs/check-evidence.spec.md` (CEV-B1 to CEV-B3, CEV-AC1 to CEV-AC3): the behaviours the plan implements and tests
- `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B11, RDR-B20, RDR-AC12, RDR-AC13): the judge's cut of evidence and its true count
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B14 lines 117-122, CHK-B17): what a check returns; unchanged, the bound it names is CEV-B1
- `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B28 lines 146-151, EVT-AC12): the record's `evidence` stays as it is
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B9, RDD-B15, RDD-B25): the attempt's `check` in the detail, its 400-character clip and the pattern of an added key
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 1432-1451, 1581-1595): `normalise`, the cut site; `repeat_key`; `to_json`
- `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (lines 44-58): `clip` and `head_tail`, the marker and its count
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 24-26, 226-238): the judge's cut of check evidence and of a reader's result
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 117-123, 750-780, 1336-1360, 1850-1880, 2458-2461): the record's evidence, the retry prompt's check evidence, the two record writers, the judge's input
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 123-134): `result_from`, where a stored result is rebuilt
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 915-925): `CheckResult`, which holds the evidence and no count
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 30-34, 320-328): the detail's check entry
- `plugins/tempergraph/engine/tests/test_gate_readers_prompt.py` (lines 40-70): the existing pins of the judge's marker numbers, the pattern for CEV-B1 and RDR-B20 fixtures
- `plugins/tempergraph/engine/tests/test_check_lead_evidence.py` (lines 1-100): fixture runs that read the `check` record back from the run log, the pattern for CEV-AC2
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (lines 4-21): the changelog file of the version under development (the engine is at 0.14.0) and the form of an entry: `id`, `audience`, `kind`, `surface`, `subject`, `line`, `group`, `note`
