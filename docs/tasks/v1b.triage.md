# Triage: v1b

## Task

`batch-queue/tasks/v1b-review-blockers-are-decided-by-the-check.md`: the temperspec review gate decides "no blocking finding remains" by its check instead of a judge, names the step the run goes back to from the check, and states a finding marked `cannot be met` from the check.

## Acceptance criteria

1. The gate's verdict on `ts-rev-blockers` is decided by its check from the findings file: a finding marked blocking makes the criterion UNMET, naming each blocking finding by number, file, line and text; no finding marked blocking, or a Findings section that says None, makes it MET. Proven by fixture runs through the gate with NO judge session and with a scripted judge that grades every criterion MET: with a blocking finding the run goes back in both, with none it proceeds in both.
2. A findings file that is missing, empty or unparseable is never read as "no blocker": the criterion is then not MET, in a fixture with no judge session and in one with a judge that always says MET.
3. The check names the step a run with a blocking finding goes back to, and the gate declares both targets and its judge no longer names it. Proven through real runs for: a blocking finding on a file the change does not touch (the plan step, IRV-B10), one on a changed file (the code step, IRV-B9), a quick-lane run (the code step, IRV-B27), and a second review (held to the step of the first trip, IRV-B12); the reason of the visit holds the blocking findings numbered as IRV-B11 says. For each target the loop budget bounds the trip and a blocking finding left after it pauses with `block_repeat` showing the findings (IRV-B13). A review with no blocking finding and one with only findings that are not blocking proceed (IRV-B14).
4. A finding marked `cannot be met` is stated by the check, so the run pauses with the reason `cannot_be_met`, showing the reader's fact under `ts-rev-blockers`, and goes back to neither step, with the blocking findings listed beside the fact when there are any (IRV-B28, CNM-B9). Proven by a fixture run with no judge session and by one with a judge that always says MET; no judge session is started because of the statement (CNM-B10).
5. The 50 reviewed cases of the gate are kept, none deleted, and each case's review document is a fixture of the check with its confirmed label for `ts-rev-blockers` as the expected result, in the form the repository's check cases take; all 50 pass. The 14 known-good cases whose document quotes blocking marks under an earlier review round, outside the Findings section, stay MET; a fixture proves a blocking mark outside the Findings section does not fail the criterion and one inside it does. The two oldest cases hold a check record with a line for each check-verified criterion, like the other 48. What becomes of the gate's calibration folder when the gate keeps no judged criterion is stated in the package's spec.
6. If no criterion of the gate is left for a judge, the gate has no judge and its record says so; if the judge stays for another aspect, its brief no longer asks it to grade `ts-rev-blockers` or to name the step, and a finding marked blocking sends the run back even if every judge session says MET. Which of the two holds is the plan's decision, stated with its reason; the need is the sentence just above.
7. The package's declared minimum engine is raised to 0.12.1 in `tempergraph.json`; the package's own test of that field (`tests/test_min_engine.py`) is updated; and the engine's manifests test (`plugins/tempergraph/engine/tests/test_package_engine_minimum_manifests.py`) is updated to the set of minimums that results. That is the one allowed engine-side test edit; no other engine change.
8. The package's spec states who decides `ts-rev-blockers`, the step it names and the statement, with behaviour ids and acceptance ids for criteria 1 to 5; the existing behaviours IRV-B9 to IRV-B14, IRV-B27 and IRV-B28 keep their wording unless it names the judge for what the check now decides, and each such change is listed in the report.
9. One note, with a human `line` of at most 25 words and a `group`, is added to `changes/0.9.1.json` with the next free id (`E0.9.1-7` unless discovery finds it taken), kind `behaviour` or `changed`, never `added`; it says the minimum engine is now 0.12.1.

## Intent

- Goal: the review gate's verdict on blocking findings, the step the run goes back to, and the "cannot be met" statement all come from the program that parses the findings file, so no verdict depends on a model that may grade without reading.
- In scope: `review_check` emitting the `ts-rev-blockers` finding, `back_to` and the statement; the gate declaration and `outcome.json` criterion; the judge brief or removal of the judge; the 50 calibration cases turned into check fixtures with labels unchanged; the package spec and the judge-reading spec lines that name the judge for this; the minimum engine 0.12.1 and its two tests; one change note.
- Out of scope: what the review reader reads and writes; other gates' judges and calibration; any engine change beyond the one manifests test edit; re-scoring the judge and counting later sessions and pauses; running a test at the base; changing any confirmed label.
- Assumptions:
  - A1: the engine on trunk already carries `CheckResult.back_to` and `cannot_be_met` (CBT-B1 to B3, CNM-B8 to B10), as the task states. If wrong: the change needs an engine edit the task forbids and the run stops for the owner.
  - A2: a blocking mark counts only inside the Findings section of the review document. If wrong: the 14 known-good cases would turn UNMET and the parse rule is rewritten.
  - A3: the existing review parser already marks the finding kinds the check needs (blocking, `cannot be met`). If wrong: a parser change adds to the code files.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md`: IRV-B9 to B14, B27, B28 state the trips and the pause; no behaviour says who decides `ts-rev-blockers`; it lists the criterion text.
- `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md`: JRD-B14, JRD-B15 (and JRD-AC16, JRD-AC17) tell the review judge to grade `ts-rev-blockers` and state `cannot be met`; they name the judge for what the check now decides.
- `plugins/temperspec-tgraph/docs/specs/review-findings.spec.md`: the findings document and its marks (RVF-B2).
- `plugins/tempergraph/docs/specs/check-chosen-back-target.spec.md`, `criterion-cannot-be-met.spec.md`, `gate-and-human.spec.md`: the engine abilities used as they stand.
- `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md`: the package names no repository's documents.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: the engine names no workflow.

## Architectural behaviours

- PNT-B1: meets. The new check, fixtures, brief and spec text name no spec, record or behaviour id of a particular repository; `tests/test_package_neutrality.py` holds it.
- EWB-B2: meets. The only engine edit is the exact set of minimums in the manifests test, which holds version numbers and no workflow identifier.

## Uncertainties

- U1 scope: does the gate keep a judge for another aspect or lose it (criterion 6)? Shapes which behaviours are written in `judge-reading.spec.md` and what becomes of the calibration folder. Route: docs
- U2 life cycle: what the spec states for the calibration folder of a gate with no judged criterion (criterion 5)? Shapes the behaviour written in the package spec. Route: docs
- U3 existing behaviour: how does `review_check` treat a blocking mark outside the Findings section, and what does the parser return for a file that is empty or unparseable today? Shapes behaviours for criteria 2 and 5. Route: code
- U4 limits: "naming each blocking finding by number, file, line and text" has no stated layout of the check's finding text. Detail of wording. Route: plan
- U5 existing behaviour: which existing assertions pin a judge session or `verified_by: judge` at this gate, so the report can list them? Detail. Route: plan

## Gaps

- G1 spec update: who decides `ts-rev-blockers`, the step it names and the statement. Owner is `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md`; searched it for "ts-rev-blockers", "check", "judge": no behaviour says it. Findable
- G2 spec update: the judge's brief for the review gate no longer grades `ts-rev-blockers` or names the step. Owner is `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md` (JRD-B14, JRD-B15, JRD-AC16, JRD-AC17 name the judge for it). Findable
- G3 spec gap: what becomes of a gate's calibration folder when the gate keeps no judged criterion. Owner is `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md`; searched the package specs for "calibration" in relation to a gate with no judge: nothing for this case. Findable
- G4 existing behaviour: a blocking mark counts only inside the Findings section, and a missing, empty or unparseable findings file is a failure. Owner is `plugins/temperspec-tgraph/docs/specs/review-findings.spec.md`; `review_check` in `workflow/temperspec/checks.py` parses with `review.parse_document` and no spec states the section rule for the verdict. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
