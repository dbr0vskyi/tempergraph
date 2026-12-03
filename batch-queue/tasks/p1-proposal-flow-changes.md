A loop proposal can express a flow change (a new unit, a route, a step split into passes with their own gates) and the shape of an artifact (its size or kind), and each is classified, validated and trialled (issue: #397, slice 1)

DRAFT (2026-12-03), for the owner to read; not launched. Owner decision of 2026-12-03 (D15, was Q22): "recommended approach": flow changes and artifact shapes first, in that order; a step together with its gate after them; then skills and prompt decomposition, lanes, and adjustment of a run in progress. Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Records to read before the start: `improvement-closes-through-measured-proposals`, `paired-trial-on-a-fixed-case-set`, `steps-and-their-graders-change-apart`, `new-node-kinds-keep-the-gated-unit`, `workflows-as-data`.

## Measured

Engine 0.11.0, the loop's second half run on its own issues #384 and #382 on 2026-12-03 (6.11 USD, no usable proposal):

- The proposer's brief (`improve/proposals.py`, `PROPOSER_BRIEF`) offers a step's template, lessons, limits, model, tools, a declared step file, or the judge brief, a criterion or a check. The classifier (PRP-B14) knows `flow` (a route arm, a split into passes, a new unit); the brief does not offer it, and no trial rule says what a paired trial of a flow change compares.
- A changed `produces` entry (size, kind) has no class: the patch is refused `no_change`.
- #384, third group, needed a route back to the plan from a phase item (flow); #382 needed a larger reading finding (artifact shape). Both cause records chose class `prompt` (`5b6668bc743f`, `460817b2afa4`).

## Acceptance criteria

1. The proposer is offered a flow change, and a proposal that adds a unit, changes a route or its targets, or splits a step into passes with their own gates is classified `flow` with what changed (unit added, route changed, step split), validated as a workflow that loads, and recorded as a proposal.
2. A proposal that changes an artifact's declared size or kind has a class of its own on the producer side and is not refused `no_change`; its record names the artifact and every unit that reads it.
3. The trial rules say, for each of the two kinds, what a paired trial compares and when no trial is possible: a flow change is compared on cases that reach the changed route, at the run's outcome gate and by cost; a new unit's gate has no reliability figure and never grades its own trial; an artifact change counts the prompt size of every reader. A proposal of either kind opens for a person's review and is never applied or merged by the loop.
4. A flow or artifact proposal cannot weaken a grader: one that removes a gate, a criterion or a check, lowers a severity, or routes around a gate is classed `weakening` and stays person-only (PRP-B2); one that changes a step and its own gate together is refused until slice 3.
5. The cause record's remedy classes and the proposer's brief name the same classes, held together by a test; the specs state the behaviour within their byte budgets, each new test carries the id it proves, and nothing names a workflow.

Version numbers and change-note ids are assigned at merge.

## What the classifier and the trial rules need (not binding)

| Kind | Classifier (PRP-B14) | Validation | Trial (PRP-B17 to PRP-B21) |
|---|---|---|---|
| New unit | `flow`, detail `unit_added`; the new unit's gate is on the grader side, so a new unit with a gate is two sides: admitted only as a whole new unit | loads; every route target exists; the unit declares tools, limits and a gate | cases that reach it; graded at the outcome gate, not by its own gate (no reliability figure, PRP-B20) |
| Route | `flow`, detail `route_changed`; a route that skips a gate is `weakening` | loads; loop budgets set for a new line back | cases that take the changed arm; the share of the case set that reaches it is stated, and below a minimum the proposal opens for review with no trial |
| Step split into passes | `flow`, detail `step_split`; each pass has a gate | the passes' artifacts cover the old step's `produces` | paired on the same cases; cost and time compared, since a split adds sessions |
| Artifact size or kind | new class (for example `artifact`), producer side | readers still load; the size is within the engine's bounds | readers' prompt size counted (PTG-B2, PTG-B3); the gate that reads the artifact grades both arms |

Open points for the owner (asked as Q23, Q24 and Q25 in `OWNER-QUESTIONS.md` on 2026-12-04, with options and a recommendation; this draft is not launched before they are answered):

- (a) Trial or review only: is a flow change trialled when fewer than a set share of the cases reach the changed route, or opened for review with no trial?
- (b) A new unit brings its own gate. Is that admitted in slice 1 (as above), or left to slice 3 with the rule on a step and its gate?
- (c) Is #180 (a reviewed case set) required before this slice, or only before its first trial?

## Out of scope

A step together with its existing gate (slice 3, needs a decision record: it relaxes PRP-B1); skills and prompt decomposition, lanes, adjustment of a run in progress (slice 4, each after a research note); anything on the engine side (PRP-B10).

Likely files: `improve/proposals.py`, `improve/analysis.py`, `improve/trials.py`, `improvement-proposals.spec.md`, `cause-analysis.spec.md`, `proposal-text-growth.spec.md`, tests; the version files and one change note.

Must not run beside: `m3`, `m6`, `i283`, `i282`, `i228a` (`improve/proposals.py`). Expected lane: standard; more than one run (two kinds: split into `p1a` flow and `p1b` artifact if discovery finds more than 5 criteria's worth).

Order: after `m3` and `m6`; not before the owner has read this draft.
