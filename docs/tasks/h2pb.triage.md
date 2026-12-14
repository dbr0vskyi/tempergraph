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
- In scope: making the package's prompts, judge briefs, hand-off, pull request text and review check do what `continued-thread.spec.md` and `pull-request-description.spec.md` (PRD-B12, PRD-B13) state; the review check's handling of the reader's `cannot be met` statement (IRV-B28 wording); one change note; tests that run through `run` and `resume`.
- Out of scope: the engine (`h2e`, `h2c`, `h2p0`); the judges' use of the statement and the repeat pause (`h2p1`); the early steps taking the earlier thread's documents as inputs; `h2b`; routing an outcome failure to the step that can change the fact (#197); what a lasting ruling does (Q60); any change to what a gate declares.
- Assumptions:
  - A1: telling the judges that a left-out criterion is outside "each criterion is achieved" does not conflict with CRS-B5 or CRS-B7 (CTD-B5 states the same). If wrong: the owner must decide and the brief rule is dropped or CRS-B5 is reworded
  - A2: `h2p0` has landed, so `{adjustment}`, the judge `references` name `adjustment` and `ctx.adjustment` exist (CTN-B14 and CTN-B15). If wrong: the run cannot read an adjustment and the task is blocked on the engine
  - A3: the change note goes in `plugins/temperspec-tgraph/changes/0.9.1.json`, as the task's version note says, not in `0.9.0.json`. If wrong: a released note file is edited
  - A4: the "report of the package" that states the number left out is the code report or the hand-off, and the plan settles which (PRD-B12 already puts the number in the pull request text). If wrong: the count appears in the wrong note and criterion 2 is not met
  - A5: the earlier thread's `docs/tasks/h2p.*.md` files on this branch are the case of criterion 3 and are never read as h2pb's own. If wrong: a check reads another id's file
  - A6: `continued-thread.spec.md` and PRD-B12 and PRD-B13 on this branch are the accepted statement of criteria 1 to 3 and are not rewritten. If wrong: discovery rewrites behaviours that are already right

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/continued-thread.spec.md`: CTD-B1 to CTD-B9 state how a label names a criterion, what the six prompts and judges are told, no change without an adjustment (CTD-B3), a left-out criterion not graded as met (CTD-B4) nor a failure (CTD-B5), a blocking finding with only that ground sending the run nowhere (CTD-B6), changed criteria (CTD-B7), the hand-off headings (CTD-B8) and no fallback to another id's document (CTD-B9); CTD-AC1 to CTD-AC8 prove them
- `plugins/temperspec-tgraph/docs/specs/pull-request-description.spec.md`: PRD-B12 and PRD-B13 list `Criteria not done` (with the count) and `Criteria changed`; PRD-AC12 and PRD-AC13
- `plugins/tempergraph/docs/specs/thread-continuation.spec.md`: CTN-B1 to CTN-B15 define the start with `--continues` and `--left-out`, and the reading of the adjustment by a check and the finalizer
- `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md`: CRS-B5 and CRS-B7 state that an adjustment changes no gate's criteria, grade or verdict
- `plugins/tempergraph/docs/specs/run-outcome.spec.md`: OUT-B37 to OUT-B39 list a left-out criterion as not met and cap the verdict
- `plugins/tempergraph/docs/specs/criterion-cannot-be-met.spec.md`: CNM-B3 and CNM-B5 pause the run on a statement
- `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md`: IRV-B28 pauses the run when the review lists a finding marked `cannot be met`, IRV-AC29 proves it; neither says the pause holds when the judge's answer repeats nothing
- `plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md`: OGT-B13 pauses the gate on a fact no step can change
- `plugins/temperspec-tgraph/docs/specs/gate-criteria.spec.md`, `judge-reading.spec.md`, `side-by-side-runs.spec.md`: the gate and judge rules a brief line must keep
- `plugins/temperspec-tgraph/docs/specs/architectural-behaviours.spec.md`: ABH-B5 is named by the task

## Architectural behaviours

- PNT-B1: meets. The brief lines and documentation name no repository's documents; a label names a criterion by number (CTD-B1)
- EWB-B6: meets. The engine need was made a general mechanism in `h2p0`; this request builds nothing in the engine
- EWB-B2: meets. The package reads the engine's key `adjustment` and holds no engine identifier beyond what the engine declares

## Uncertainties

- U1 terms: what the "report of the package" is that states the number left out (PRD-B12 puts the count in the pull request text; the hand-off and code report are not said). Detail of which note carries the count. Route: plan
- U2 existing behaviour: can criterion 4 be done model-free inside the package, by making the review check raise the `cannot be met` pause on the reader's statement alone? Shapes whether the criterion is met or the run stops with what the engine needs, and whether IRV-B28 is reworded. Route: code
- U3 existing behaviour: which eval cases the changed briefs touch, so which stale judge scores the report must name. Detail of the report. Route: plan
- U4 existing behaviour: which early-step prompts and the pull request builder read the triage note's numbered criteria, and in which file the adjustment is listed. Detail of the edit. Route: plan

## Gaps

- G1 existing behaviour: a workflow reading its thread's adjustment (prompts, label rule, left-out not graded as met nor as a failure, no change with no adjustment). Searched `plugins/temperspec-tgraph/docs/specs/`: `continued-thread.spec.md` states it. Covered by CTD-B2 and CTD-AC2
- G2 spec update: the hand-off and the pull request text list left-out and changed criteria under their own heading as not done. Covered by CTD-B8 and CTD-AC7
- G3 spec update: a reader's `cannot be met` statement pauses the run when the review judge does not repeat it. The owner is `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md` (IRV-B28, IRV-AC29), which says a review that lists such a finding pauses but not that the judge's answer is irrelevant; the code adds the statement to the evidence and raises no finding. Findable
- G4 existing behaviour: each check of the package finds the thread's documents by its own task id and never by an earlier id. Covered by CTD-B9 and CTD-AC8

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
