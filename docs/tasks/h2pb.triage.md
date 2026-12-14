# Triage: h2pb

## Task

`batch-queue/tasks/h2p-the-review-code-and-outcome-gates-grade-an-adjusted-task.md` (issue #402, slice `h2p` of `h2a2`): the temperspec package tells its judges and early steps what a continued thread's caller left out or changed, lists left-out criteria as not done in the hand-off and pull request text, and lets a reader's "cannot be met" pause the run even when the review judge does not repeat it.

## Acceptance criteria

1. The review, code and outcome judges, and the triage, discovery and plan steps, are told for this thread which criteria the caller left out or changed and why. The judges' briefs say that a criterion left out is not graded as met and not as a failure of this thread: a blocking finding that says only that a left-out criterion is unmet sends the run nowhere, and a real defect whose text names that criterion still blocks. The package states how a label names a criterion (for example its number); a label naming none is listed all the same. Proven through each gate by a fixture run started with `--continues` and `--left-out` and a scripted judge, both cases; with no adjustment the prompts and briefs are the base's byte for byte.
2. The run's hand-off and its pull request text list each left-out criterion with its reason under their own heading as not done, never among the achieved criteria, and each changed criterion with its reason; the report of the package states the number left out. A fixture run shows the engine's verdict `met_with_open` and the listing in the same run; a run with no adjustment has no such heading.
3. Documents of the earlier thread on the branch (`docs/tasks/<earlier id>.*.md`, its plan) are never read as the new thread's own: a fixture with those files present on the branch and the new thread's own missing shows each check of the package refuse the missing own document and read none of the earlier. This one is a pin: it is expected to pass on the base too, and the report says so; it must fail if a check ever falls back to another id's file.
4. A reader's finding marked `cannot be met`, with no other blocking finding, reaches the pause `cannot_be_met` also when the review judge's answer does not repeat it: a fixture whose scripted judge grades MET and states nothing ends paused with the fact shown, and not in the outcome gate. If this cannot be done in the package, stop and say what the engine would need.

## Intent

- Goal: when a person or orchestrator adjusts a task and starts a new thread from the old branch, the package's gates and steps know which criteria are left out or changed, so a left-out criterion is never graded as met nor held against the new thread, and the hand-off and pull request show it as not done.
- In scope: the package's triage, discovery and plan prompts; the review, code and outcome judge briefs; the hand-off and pull request text; the review check's handling of the reader's `cannot be met` statement; one new spec of the package; one change note; tests that run through `run` and `resume`.
- Out of scope: the engine (`h2e`, `h2c`, `h2p0`); the judges' use of the statement and the repeat pause (`h2p1`); the early steps taking the earlier thread's documents as inputs; `h2b`; routing an outcome failure to the step that can change the fact (#197); what a lasting ruling does (Q60); any change to what a gate declares.
- Assumptions:
  - A1: telling the judges that a left-out criterion is outside "each criterion is achieved" does not conflict with CRS-B5 or CRS-B7: the criteria, blockers and statuses stay, the engine still derives `met_with_open`, and the package changes only the judge's reading. If wrong: the owner must decide (the task says to stop and ask) and the brief rule is dropped or CRS-B5 is reworded
  - A2: `h2p0` has landed, so `{adjustment}`, the judge `references` name `adjustment` and `ctx.adjustment` exist (CTN-B14 and CTN-B15). If wrong: the run cannot read an adjustment and the task is blocked on the engine
  - A3: the change note goes in `plugins/temperspec-tgraph/changes/0.9.1.json`, as the task's version note says, not in `0.9.0.json`. If wrong: a released note file is edited
  - A4: the "report of the package" that states the number left out is the code report or the hand-off, and the plan settles which. If wrong: the count appears in the wrong note and criterion 2 is not met
  - A5: the earlier thread's `docs/tasks/h2p.*.md` files on this branch are the case of criterion 3 and are never read as h2pb's own. If wrong: a check reads another id's file

## Existing documents

- `plugins/tempergraph/docs/specs/thread-continuation.spec.md`: CTN-B1 to CTN-B15 define the start with `--continues` and `--left-out`, and the reading of the adjustment by a check and the finalizer
- `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md`: CRS-B5 and CRS-B7 state that an adjustment changes no gate's criteria, grade or verdict
- `plugins/tempergraph/docs/specs/run-outcome.spec.md`: OUT-B37 to OUT-B39 list a left-out criterion as not met and cap the verdict
- `plugins/tempergraph/docs/specs/criterion-cannot-be-met.spec.md`: CNM-B3 and CNM-B5 pause the run on a statement
- `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md`: IRV-B12 to IRV-B14, IRV-B24 and IRV-B28 cover the trip back, the repeated block, the brief and the `cannot be met` pause; near its size budget
- `plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md`: OGT-B13 pauses the gate on a fact no step can change
- `plugins/temperspec-tgraph/docs/specs/pull-request-description.spec.md`: lists the task's criteria as written and holds no section for criteria not done
- `plugins/temperspec-tgraph/docs/specs/gate-criteria.spec.md`, `judge-reading.spec.md`, `side-by-side-runs.spec.md`: the gate and judge rules a new brief line must keep
- `plugins/temperspec-tgraph/docs/specs/architectural-behaviours.spec.md`: ABH-B5 is named by the task
- No spec of the package states anything about an adjustment: a search of `plugins/temperspec-tgraph/docs/specs/` finds none

## Architectural behaviours

- PNT-B1: meets. The new brief lines and the package's documentation name no repository's documents; the package states how a label names a criterion by number
- EWB-B6: meets. The engine need was made a general mechanism in `h2p0`; this request builds nothing in the engine
- EWB-B2: meets. The package reads the engine's key `adjustment` and holds no engine identifier beyond what the engine declares

## Uncertainties

- U1 terms: how does a label name a criterion, and what happens to a label that names none? Shapes which behaviours the new spec writes (the number rule and the listing of an unmatched label). Route: docs
- U2 terms: what the "report of the package" is that states the number left out. Detail of which note carries the count. Route: plan
- U3 failures: when the judge's brief says a left-out criterion is not a failure of this thread, how is a blocking finding that "says only" it is unmet told from one whose text names a real defect of that criterion? Shapes the brief rule and the fixture cases. Route: code
- U4 existing behaviour: can criterion 4 be done model-free inside the package, by making `review_check` raise the `cannot be met` pause on the reader's statement alone? Shapes whether the criterion is met or the run stops with what the engine needs. Route: code
- U5 life cycle: a changed criterion (not left out) gets only a listing with its reason; whether a changed criterion alters any judge's reading is not stated. Shapes the brief text. Route: docs
- U6 existing behaviour: the stale judge scores the report must name depend on which eval cases the changed briefs touch. Detail of the report. Route: plan
- U7 existing behaviour: which of the early steps' prompts and the PR builder read the triage note's numbered criteria, and in which file `summary.py` can list the adjustment. Detail of the edit. Route: plan

## Gaps

- G1 spec gap: a workflow reading its thread's adjustment, that is, the lines told to the judges and early steps, the rule for a label naming a criterion, a left-out criterion not graded as met nor as this thread's failure, and no change with no adjustment. The owner is a new spec of the package, because `independent-review.spec.md` is near its budget; it uses CTN-B14 and CRS-B7. Searched `plugins/temperspec-tgraph/docs/specs/` for "adjustment", "left out", "continues": nothing. Findable
- G2 spec update: the hand-off and the pull request text list left-out and changed criteria under their own heading as not done. The owner is `plugins/temperspec-tgraph/docs/specs/pull-request-description.spec.md`, which lists the criteria as written and holds no such section. Findable
- G3 spec update: a reader's `cannot be met` statement pauses the run when the review judge does not repeat it. The owner is `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md` (IRV-B28), which says only that a finding marked so pauses; the code adds it to the evidence and raises no finding. Findable
- G4 existing behaviour: each check of the package finds the thread's documents by the exact name of its own task id and never by an earlier id (`_preview_note`, `_preview_handoff`, `verification.notes`, `summary.py`). No spec states it. The owner is the new spec of G1, or `plugins/temperspec-tgraph/docs/specs/gate-criteria.spec.md` if discovery finds that fits better. Searched the specs for "own task id", "earlier thread": nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
