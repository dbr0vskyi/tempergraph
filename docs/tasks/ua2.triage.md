# Triage: ua2

## Task

`batch-queue/tasks/ua2-a-cause-analysis-whose-main-cause-reads-is-recorded-when-one-sub-cause-does-not-pair.md`: a cause analysis whose main fields read and pair is recorded even when a sub-cause does not pair, and the sub-cause left out is named (issue #750).

## Acceptance criteria

1. A reply whose main cause, place, remedy class, evidence, candidates and confidence read, and whose main place and remedy class pair, is recorded even when one or more of its sub-causes do not pair. Each sub-cause that reads and pairs is kept.
2. Each sub-cause left out is named in the record by its index, the class of its place and its remedy class, with no text of the reply, and `improve show` prints it. A pair fault of the main place and remedy class still refuses the analysis as today.
3. `improve analyses <workflow>` counts, per cause kind, the analyses recorded with a sub-cause left out, beside the refusals per reason.
4. The proposer starts from a record with sub-causes left out as from any recorded cause; a spec sentence says so.
5. A second session is still skipped for a reason a second session would repeat (CAD-B5), and started for the others, as today.
6. Tests, model-free, each failing at the base: a reply with one unpaired sub-cause and a reading main cause (recorded, one sub-cause named as left out); a reply with every sub-cause unpaired (recorded, no sub-cause kept); a reply whose main place and remedy class do not pair (refused `pair` as today); the count of criterion 3.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: a cause analysis that cost a session is not thrown away because one of its optional sub-causes is malformed, and a person can see which sub-cause was dropped.
- In scope: reading a reply with unpaired sub-causes as recorded; a record field naming each sub-cause left out; `improve show`; the per-kind count in `improve analyses`; a spec sentence on the proposer; the tests; the changelog note.
- Out of scope: the pairing rule itself, the analysis prompt, the re-ask of other reasons, the proposer's brief, items 2, 5 and 6 of #750.
- Assumptions:
  - A1: only a sub-cause that has every key and type right and fails only the pairing is left out; a sub-cause with another fault still makes the reply unreadable (`field_type`). If wrong: CAN-B32 and CAD-B2 are written wider than the task means.
  - A2: the "class of its place" is the place class CAN-B18 pairs with remedy classes, not the place sentence. If wrong: the record field holds the wrong value and the spec is rewritten.
  - A3: a left-out sub-cause is not counted in the shares check (CAN-B35) or the three-sub-cause limit (CAN-B33) beyond what the kept ones do. If wrong: a recorded analysis may be refused `shares` or `sub_causes` on the left-out ones.

## Existing documents

- `plugins/tempergraph/docs/specs/cause-analysis-diagnosis.spec.md`: read in full. CAD-B2 and CAD-B3 give `pair` with field `sub_causes` for an unpaired sub-cause; CAD-B4 and CAD-B5 cover the record and the skipped second session; CAD-B9 (CAD-AC5) counts analyses by kind and reason.
- `plugins/tempergraph/docs/specs/cause-analysis.spec.md`: read in part. CAN-B16 and CAN-B17 cover the re-ask and the record fields. CAN-B32 reads a sub-cause with an unpaired place and class as no analysis. CAN-B23 covers `improve show`. CAN-B18 covers the pairing. CAN-B33 to CAN-B35 cover the limits.
- `plugins/tempergraph/docs/specs/proposer-brief.spec.md`: read in part. PBR-B2 writes the cause record with its sub-causes for the proposer, and PBR-B4 covers no recorded cause.
- `plugins/tempergraph/engine/src/tempergraph/improve/analysis.py` (lines 185-238): `pair_fault` on a sub-cause returns `Unreadable("pair", "sub_causes")` after the main fields read.

## Architectural behaviours

- EWB-B2: meets. The change names no workflow and holds no identifier a package declares.
- EWB-B6: meets. The need is met as an engine mechanism with an engine fixture, as the task says.

## Uncertainties

- U1 names: what is the record's field and the shape of an entry naming a sub-cause left out (index, place class, remedy class), and how does `improve show` print it? Shapes the behaviours written in CAN-B17 or CAN-B32. Route: docs
- U2 terms: what is "the class of its place"? The specs pair a place with a remedy class (CAN-B18), but the analysis reads the place as a sentence. Shapes what the record holds. Route: code
- U3 existing behaviour: how does the count of criterion 3 sit in the `improve analyses` JSON and text output, beside the per-reason refusals of CAD-B9? Shapes CAD-B9 and its criterion. Route: code
- U4 failures: if a reply has unpaired sub-causes and also another fault, or a left-out sub-cause would have broken the shares or count rule, which refusal applies? Shapes CAN-B14 and CAN-B35. Route: code

## Gaps

- G1 spec update: a reply with unpaired sub-causes is recorded with each kept and each left out named, while an unpaired main place and remedy class still refuses `pair`. The owner is `plugins/tempergraph/docs/specs/cause-analysis.spec.md` (CAN-B32 reads such a reply as no analysis); CAD-B2 and CAD-B3 state `pair` for a sub-cause. Searched `docs/specs/` for "sub-cause", "pair": no behaviour states the recording. Findable
- G2 spec gap: a record field naming the sub-causes left out, and its print by `improve show`. The owner is `plugins/tempergraph/docs/specs/cause-analysis.spec.md` (CAN-B17, CAN-B23). Searched `docs/specs/` for "left out", "unpaired", "sub_causes" fields: nothing. Findable
- G3 spec update: the count of analyses recorded with a sub-cause left out, per cause kind. The owner is `plugins/tempergraph/docs/specs/cause-analysis-diagnosis.spec.md` (CAD-B9 counts `recorded` and refusals only). Findable
- G4 spec update: the proposer reads a record with sub-causes left out as any recorded cause. The owner is `plugins/tempergraph/docs/specs/proposer-brief.spec.md` (PBR-B2). Findable
- G5 spec update: the reason `pair` on `sub_causes` ends (CAD-B2, CAD-B3 state it) and the second session is still skipped for a repeated reason. The owner is `plugins/tempergraph/docs/specs/cause-analysis-diagnosis.spec.md`; CAD-B5 holds the skip rule. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
