# Can a gate's check make the run pause with the reason `cannot_be_met`?

## Problem statement

The review's reader may mark a finding `cannot be met` (RVF-B2), and the review spec says the run then pauses with the reason `cannot_be_met` and shows the fact (IRV-B28). Today that pause comes only when the review judge repeats the statement in its row. The unknown: can the package make the pause come from the reader's finding alone, with a check, a script or a declaration, so that a judge that grades the gate MET and states nothing still ends the run in the pause? It decides gap G3 of the task that asks for it, whose last criterion says to stop and say what the engine would need when the package cannot do it.

## Sources consulted

| Source | Type | Where |
|---|---|---|
| A judge's statement: kept, pauses, changes no grade, shown in the payload | docs | `plugins/tempergraph/docs/specs/criterion-cannot-be-met.spec.md` (CNM-B2 to CNM-B5) |
| What a check decides and how a mechanical criterion is decided | docs | `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B1, CHK-B2, CHK-B6) |
| The fields of a check's result and of a check finding | code | `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 844-889) |
| Where a statement is read and where the pause is derived | code | `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 296-311, 396-455) |
| Where the pause payload is built | code | `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 342-347) |
| The causes by which a check alone ends a gate in a pause | code | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1324, 1833-1859) |
| The review check | code | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3824-3837) |
| The review judge's brief and the test that pins it | code | `plugins/temperspec-tgraph/judges/independent_review.md` (line 11), `plugins/temperspec-tgraph/tests/test_judge_reading.py` (lines 269-276) |
| The review's pause | docs | `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md` (IRV-B28) |

## Key findings

### F1 The pause `cannot_be_met` is derived from one input, the judge's row `confirmed`

`derive` reads `cannot_be_met` of the criterion's `CriterionFinding`, the parse of the judge's answer, and keeps it for a criterion of the gate (`judging.py` lines 411-414); when any is held it sets ESCALATE with the reason `cannot_be_met` whatever the grades (lines 430-432). CNM-B3 states the same: the pause follows when the judgement that a verdict comes from holds a statement.

### F2 A check's result has no field that can hold a statement `confirmed`

`CheckResult` holds `result`, `evidence`, `environmental`, `untracked_only`, `findings`, `facts`, `runs` and `reason`, and `CheckFinding` holds `status`, `criterion`, `place`, `fix`, `message` and `kind` (`contracts.py` lines 871-889). `derive` reads a check only for the reasons of an `n_a` finding (`judging.py` lines 301 and 308). CHK-B6 gives a check's facts to later checks and no spec gives a check a way to state a criterion's fact to the verdict.

### F3 A check alone ends a gate in a pause only for fixed causes `supported`

The causes are `environmental` and `not_decided` (`nodes.py` lines 1324, 1833-1859). Neither shows a fact under a criterion, and `environmental` says the machine failed, which is not what a reader's finding says.

### F4 The pause payload is built from the judgement record `supported`

`gate.py` lines 342-347 build `cannot_be_met` of the pause from `state["judgements"][unit]["cannot_be_met"]`, in the order of the gate's criteria. A fact that is not in the judgement is not in the pause.

### F5 A criterion a check decides has no judgement row `supported`

When a check decides a mechanical criterion no judge session starts for it (CHK-B1, CHK-B2), so no row exists in which a statement could be read. Declaring the review's criterion mechanical would remove the pause and not make it.

### F6 The review check lists the reader's statement and raises no finding `confirmed`

`review_check` puts each finding marked `cannot be met` in the evidence and adds nothing to its findings (`checks.py` lines 3824-3831). The pause therefore rests on the brief that tells the judge to repeat the statement (`independent_review.md` line 11), which a test pins (`test_judge_reading.py` lines 269-276). A judge that grades MET and states nothing gives no pause.

### F7 The package writes no judgement `inferred`

The judgement is the engine's parse of the judge session's answer, and a check's context holds the request, artifacts, values, facts, git facts, settings, criteria, adjustment and session record of the attempt and no handle on the judgement record (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 87-119). No declaration of the package that the sources above show reaches the judgement.

## Conclusions

1. The package alone cannot make a reader's finding marked `cannot be met` pause the run when the review judge states nothing. A change to the review check, the briefs or the declarations of the package leaves the pause where F1 puts it.
2. The engine would need a way for a gate's check to state, for one criterion of that gate, the fact that prevents it from being met as written, and to treat the statement as it treats a judge's: kept as one scrubbed line cut to 300 characters (CNM-B2), the verdict ESCALATE with the reason `cannot_be_met` whatever the grades (CNM-B3), no grade changed (CNM-B4), and the criterion and the fact in the pause's payload and in the documents that show it (CNM-B5 to CNM-B7), also when the judge's row holds none.
3. The capability names no workflow: any gate whose check reads a fact that no step can change could state it by declaring its own check and criterion, so it is a mechanism of the engine and not a rule of this package ([EWB-B6](../../../tempergraph/docs/specs/engine-workflow-boundary.spec.md)).
4. Once the engine has it, the package's part is small: the review check states the reader's fact for `ts-rev-blockers`, IRV-B28 gains the case of a judge that states nothing and IRV-AC29 a fixture with a silent judge; the judge's repeat of the statement (JRD-B15) stays valid.

## Open questions

- The form of the statement in a check's result: a field of a finding that names the criterion, or a field of the result that maps criteria to facts.
- How a statement of the check and one of the judge for the same criterion are kept: one entry or two, and which text the pause shows.
- Whether the judge's session still starts for a gate whose check has stated a fact, and what that costs.
- Where a check's statement is recorded, so that the check's record, `why` and `status --detail` show it as they show a judge's.
