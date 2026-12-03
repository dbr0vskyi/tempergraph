# Questions waiting on the owner

The single list of everything that waits on the owner, in priority order.

State on 2026-12-04: every item asked up to Q22 is answered (hand-over, "Decided 2026-12-03" and "Decided 2026-12-03 and 2026-12-04"). Four questions are open, none of them holds a ready request back: Q23 to Q25 belong to the draft `p1` (not launched until answered), Q26 to `d2` (ready; it runs on the recommendation and stops only if the rule's check objects). Two actions wait that only the owner can take.

- How to answer: reply with ids and choices, e.g. `Q23 a, Q24 a`.
  Options are lettered; a word from the option works too.
- An answered item moves to the decisions table of `HANDOVER.md`
  and is removed here.
- The orchestrator never answers an item itself.
  Until an answer, the line "Meanwhile" is in force.
- Ids are stable: a removed id is not reused.

## A. Loop proposals: the draft `p1-proposal-flow-changes` (#397, slice 1)

The slice lets a loop proposal change the flow of a workflow (a new
unit, a route, a step split into passes) or the shape of an artifact.
Every such proposal opens for a person's review and is never applied
by the loop. Three points decide what the slice builds.

### Q23. A flow change that few cases reach: trial, or review only?

A paired trial compares runs with and without the change on a fixed
set of cases. A changed route is reached by only some of them.

- a. Below a minimum, review only (recommended): when fewer than 8
  cases of the set reach the changed route, the proposal opens for
  review with no trial and says so, with the count. 8 is what a
  trial needs to say anything (#180: 8 untied pairs). No trial money
  is spent on a figure nobody should trust; the person reviews with
  less evidence.
- b. Always trial, and state the count: some data on every
  proposal; a result on 2 or 3 cases looks like evidence and is not,
  and each trial costs runs.
- c. Below the minimum, no proposal at all: nothing weak reaches the
  person; a rare route (often where the fault is) can never be
  improved by the loop.

Meanwhile: `p1` is a draft and is not launched.

Answer:

### Q24. A new unit brings its own gate: in this slice, or later?

In this engine every unit has a gate. A proposal that adds a unit, or
splits a step into passes, therefore writes a step and the gate that
grades it together. The rule so far keeps steps and their graders
apart (a proposal changes one side).

- a. Admit it in this slice, only as a whole new unit or pass
  (recommended): flow changes are what the slice is for, and a new
  unit without a gate cannot exist. The new gate has no reliability
  figure, so it never grades its own trial (the outcome gate does)
  and a person reviews it. Risk: the loop writes a lenient gate for
  its own step; limited by those two.
- b. Leave it to slice 3, with the rule on a step and its existing
  gate: this slice then holds route changes and artifact shapes
  only; the two issues that started it (#384 needed a route, #382 an
  artifact shape) are still served, new units and splits wait.

Meanwhile: `p1` is a draft and is not launched.

Answer:

### Q25. Is a reviewed case set (#180) needed before this slice, or only before its first trial?

- a. Only before the first trial (recommended): the slice is built
  and tested on fixtures now; until #180 exists every flow or
  artifact proposal opens for review with no trial. The loop can
  express these changes sooner; the first ones are judged by a
  person alone.
- b. Before the slice: nothing is built until #180 lands; no
  proposal of the new kinds is ever seen without trial evidence; the
  slice waits on a request that is not drafted.

Meanwhile: `p1` is a draft and is not launched.

Answer:

## B. Decision records

### Q26. One record that replaces three (`d2`, #399)

You asked for the paperwork of your loop-reporting decisions now, as
one record. Your decisions change one part of each of three older
records; the rest of each still holds. The decision rule knows only
"a new record replaces an old one whole" (your answer to Q12 keeps it
so) and asks for one decision per record.

- a. One record replaces all three and repeats in one sentence each
  what still holds of them (recommended; `d1` did the same for one
  record). The old records keep their reasons and gain a pointer
  line. The index then shows three records as replaced although
  their main decisions hold.
- b. The record replaces only
  `one-loop-issue-per-cause-read-from-the-label-list` and says that a
  loop report is neither a row of the run store nor a telemetry
  export, so the other two are not touched. Two records keep a
  sentence that reads against your decision, with no pointer.
- c. Three records, one for each old record: three runs, and your
  decision is split over three files.

Meanwhile: (a), as the draft in `tasks/d2-loop-reporting-record.md`
is written; the run stops and asks if the rule's check reads it as
against the rule.

Answer:

## C. Actions only the owner can take

No answer is needed; each is done by the owner when the time comes.

- PyPI publish approval (#276, `rel1-releases-follow-tags`, D14): in
  the repository settings, set the required reviewers of the
  protected environment the publish job uses. Until it is set, the
  publish that follows an engine tag has no approval step to wait
  on. Until `rel1` lands the publish stays the owner's manual run of
  the publish workflow.
- Merge of a stage pull request (now #385, draft): the permission
  system refuses `gh pr ready` and `gh pr merge` from an agent. The
  orchestrator prepares it (the release date is the merge day, D26)
  and says when it is ready.
