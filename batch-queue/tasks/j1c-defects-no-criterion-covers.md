A defect found after a run's gates passed is recorded against the criterion that should have caught it, or as covered by no criterion; a listing shows per workflow how many defects no criterion covers (issue: #448; umbrella `j1-judges-scored-from-real-runs.md`; related #446, #447, #322, #124)

Ready (2026-12-04). Slot 2, after `j1b`; third of the three slices of `j1`. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture workflow that names no workflow. Owner decision of 2026-12-04 (D39, rule 4, `HANDOVER.md`, "Decided 2026-12-04, judge calibration").

Generic first (owner, 2026-12-04; `HANDOVER.md`, rule 18): nothing specific to one workflow is built into the engine. One workflow's figures stand under "Example (one workflow)" only.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `feedback-and-judge-reliability.spec.md`: FBK-B8 (a label row holds an optional `criterion_id`, a `source` of `person`, `agent` or `fact`, ids and no text), FBK-B9 (the label kinds; `explicit` from `label <thread> <unit> --value agree|disagree [--criterion id] [--attempt n]`), FBK-B11 and FBK-B2 (reliability figures count `person` and `fact` labels only; an agent's answer grades no judge), FBK-B15 (review text stays in local evidence). These stay.
- `run-outcome.spec.md` (OUT-B26: what counts as an escape; `outcome show` prints the escape rate) and `lifecycle-and-evals.spec.md` (LIF-B14, LIF-B17: a disagreeing label and an escape are harvest candidates). These stay; what a candidate suggests per criterion is the run's to change.
- `security.spec.md` (SEC-B9) and the record `the-engine-names-no-workflow`.

## The owner's decision (D39, 2026-12-04, rule 4)

A defect found after a run's gates passed, which no judged criterion covers, is visible as "no criterion covers this", per workflow, and is not lost among the judge's misses.

## Measured

Engine 0.11.0, trunk `d4679eee` (`batch-queue/drafts/judge-calibration-review.md`, "No criterion covers this"; `judge-calibration-evidence.md`, table L):

- A label may name a criterion (FBK-B8) and has no way to say that no criterion of the workflow covers the defect. An escape (OUT-B26) names none. `evals harvest` then suggests the same status for every blocker of the gate, so a defect no judge could have caught reads as a miss of each judged criterion.
- No verb lists defects found after a pass by the criterion that covers them. A calibration set can meet the bar while most defects of the workflow's runs lie outside every criterion, and no report says so.
- Example (one workflow): of 63 fixes made after a run's gates had passed (2026-12-01 to 2026-12-04, read from a ledger kept by hand), 9 map to a judged criterion of the gate that passed the change and 54 to none. By kind: 15 a case the specs did not state, 7 a test on a hand-built input, 5 a document that is no behaviour, 4 another gate's subject, 7 caught by a later review, 7 environment or bookkeeping, 9 where the judge had not passed the commit. One judged blocker of that gate has no real known-bad finding at all.

## Acceptance criteria

1. A defect found after a judged attempt proceeded can be recorded against the finished thread with ids only: the unit and attempt that passed it, the commit that fixed it where there is one, and either the id of a criterion of the workflow that covers it or the fixed value that says no criterion covers it, with a kind from a closed, workflow-neutral list. A criterion id the workflow does not declare is refused with exit 2. The record holds no text: a fixture whose thread carries a canary in its request and in a review proves that the canary is in no record, ledger row or output.
2. One read-only verb prints per workflow, with no model call and with `--json`, the defects found after a pass over a window: the count per covering criterion, the count no criterion covers by kind, and the count not yet classified. Every escape (OUT-B26) and every person's pushback that names no criterion is counted as not yet classified until it is classified, so a workflow with defects and no classification never shows zero.
3. `evals harvest` reads the classification. A defect that names a covering criterion makes a candidate that suggests a status for that criterion and for no other. A defect recorded as covered by no criterion makes no calibration candidate and is counted in no figure of a judge.
4. A classification by a caller that is no person is kept as proposed: the listing shows it apart, it moves no reliability figure (FBK-B11, FBK-B2), and a person's classification of the same defect holds over it with both kept.
5. An engine fixture workflow with three finished threads proves the listing: one defect covered by a judged criterion, one covered by none, one escape not classified give the counts 1, 1 and 1, and the same threads read twice give the same output.

The specs state the behaviour within their byte budgets, each new test carries the id it proves, nothing in the engine names a workflow, and the test files named below and `ruff` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge, never by a task row; version numbers and change-note ids are assigned at merge. No criterion depends on a model call or on a ledger a repository keeps by hand.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_feedback.py tests/test_eval_harvest_replay.py tests/test_outcome_escapes.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `feedback-and-judge-reliability.spec.md` (FBK-B6, FBK-B8 to FBK-B11, FBK-B13), `run-outcome.spec.md` (OUT-B26 and `outcome show`), `lifecycle-and-evals.spec.md` (LIF-B14, LIF-B17), `observe/labels.py`, `improve/harvest.py`, `run/outcome_record.py`, `cli/improve.py`. Discovery may choose otherwise and says why.

- The record of criterion 1 may be the `explicit` label of FBK-B9 with one more value for its criterion (`--criterion none --kind <kind>`) and an optional `--fix <commit>`; the source is `person` or `agent` by the caller block, as for every label.
- Kinds, as a first closed list, from the 54 rows read: `unstated_case` (no stated behaviour names it), `input_not_real` (a test or check on an input the real path does not produce), `document` (a document that is no behaviour), `other_gate` (a criterion of another gate covers it), `not_passed` (no judge pass to disagree with), `environment`. Discovery states the list in a spec; a package adds none.
- The listing may be a section of `outcome show` or of `evals report`; it is a count, never a rate of a judge.
- A defect of kind `other_gate` names that gate's criterion and is then covered, not uncovered.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

What is done with the count: a loop finding, a proposal of a new criterion or check, a gate that reads documents (follow-ups; `h2b`, #322, #124); finding defects (a review inside the run is `h2b`); reading a repository's hand-kept ledger; building cases (`j1a`, #446); prepared labels (`j1b`, #447).

Likely files: `observe/labels.py`, `improve/harvest.py`, `run/outcome_record.py` or a new module, `cli/improve.py` and the `label` verb's parser, `feedback-and-judge-reliability.spec.md`, `lifecycle-and-evals.spec.md`, `run-outcome.spec.md`, `engine-cli.spec.md`, `tests/test_feedback.py`, `tests/test_eval_harvest_replay.py` or new test files; the version files and one change note.

Must not run beside: `j1a` or `j1b`; a request that edits `cli/improve.py` (`f5`, `f4b`, `f2b`, `m5`, `i282`, `i280`, `i295b`, `i296`, `i256`, `i210b`, `i196c`, `i301b`), `run-outcome.spec.md` or `run/outcome_record.py` (`h2a`, `q4`, `q1`, `i280`), `engine-cli.spec.md` where a verb is added there (`a1`, `a3`, `a3b`, `o1b`, `o1c`, `o2`, `o2b`, `o4`, `i277c`). It shares no file with a package-only run and may run beside each. Expected lane: standard.

After it lands: the landing fixes of the next 10 landed runs are classified with the verb, and the share no criterion covers is stated on #448 against 54 of 63.

Order: slot 2, after `j1b`.
