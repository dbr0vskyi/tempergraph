A loop proposal can express a flow change (a new unit, a route, a step split into passes with their own gates) and the shape of an artifact (its size or kind); each is classified, checked against a first rule set, and trialled or reviewed (issue: #397, slice 1)

Ready (2026-12-04). Owner decision of 2026-12-03 (D15, was Q22): "recommended approach": flow changes and artifact shapes first, in that order; a step together with its gate after them; then skills and prompt decomposition, lanes, and adjustment of a run in progress. Owner answers of 2026-12-04 (D30 to D32): Q23 "go with recommendation with further re review of decision."; Q24 "go with recommended but we should define criteria for something like splitting and other operations, like 'new node should have verifiable outcome', I think we will need to create a whole set of rules and extend them with the time with loop"; Q25 "go with recommendation". Engine only (`plugins/tempergraph`); the engine names no workflow.

What the answers decide:

- Q23: a flow change that fewer than 8 recorded cases of the case set reach lands on a person's review with no trial required, and says so with the count. The decision is re-reviewed after the first 5 flow proposals have been reviewed, or on 2027-01-03 (30 days), whichever comes first (hand-over, "To re-review").
- Q24: a proposed new unit, or a pass of a split, comes with its own gate and is admitted as a whole unit. What a structural change must meet is a rule set: first version drafted in `drafts/structure-change-rules.md` (87 rules in 11 sections; 52 stated in the repository today, the rest marked proposed), waiting for the owner's reading (Q27). It grows through the loop.
- Q25: the reviewed case set (#180) is needed only before the first trial. Until a package has a reviewed case, every flow or artifact proposal is review only.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Records to read before the start: `improvement-closes-through-measured-proposals`, `paired-trial-on-a-fixed-case-set`, `steps-and-their-graders-change-apart`, `new-node-kinds-keep-the-gated-unit`, `workflows-as-data`, `the-engine-names-no-workflow`.

One conflict is known and is answered by criterion 6, not by a stop: `steps-and-their-graders-change-apart` decides "A proposal may touch one side only", and PRP-B1 refuses `mixed_sides`. A whole new unit with its gate, and a split that moves criteria to the passes' gates, touch both sides. The owner decided it (Q24); the record is accepted and is not edited.

## Measured

Engine 0.11.0, the loop's second half run on its own issues #384 and #382 on 2026-12-03 (6.11 USD, no usable proposal):

- The proposer's brief (`improve/proposals.py`, `PROPOSER_BRIEF`) offers a step's template, lessons, limits, model, tools, a declared step file, or the judge brief, a criterion or a check. The classifier (PRP-B14) knows `flow` (a route arm, a split into passes, a new unit); the brief does not offer it, and no trial rule says what a paired trial of a flow change compares.
- A changed `produces` entry (size, kind) has no class: the patch is refused `no_change`.
- #384, third group, needed a route back to the plan from a phase item (flow); #382 needed a larger reading finding (artifact shape). Both cause records chose class `prompt` (`5b6668bc743f`, `460817b2afa4`).

## Acceptance criteria

1. The proposer is offered a flow change, and a proposal that adds a unit, changes a route or its targets, or splits a step into passes with their own gates is classified `flow` with what changed (unit added, route changed, step split), validated as a workflow that loads, and recorded as a proposal. The cause record's remedy classes and the proposer's brief name the same classes, held together by a test.
2. A proposal that changes an artifact's declared size or kind has a class of its own on the producer side and is not refused `no_change`; its record names the artifact and every unit that reads it.
3. Trial or review: a proposal of either kind opens for a person's review and is never applied or merged by the loop. A flow change that fewer than 8 cases of the case set reach, and any proposal of either kind for a package with no reviewed case, opens with no trial at every autonomy level, and its record and pull request say so with the count. With 8 or more reaching cases a flow change is compared on those cases at the run's outcome gate and by cost; a gate the proposal adds has no reliability figure and never grades its own trial; an artifact change counts the prompt size of every reader.
4. A new unit, or a pass of a split, comes with its own gate and is admitted as a whole unit: a split's criteria move to the passes' gates with id, text, severity and verifier unchanged. A flow or artifact proposal cannot weaken a grader: one that removes a gate, a criterion or a check, lowers a severity, or routes around a gate is classed `weakening` and stays person-only (PRP-B2); one that changes an existing step together with its own existing gate in any other way is refused until slice 3.
5. The first rule set exists as a rule file of the engine that the proposer and the proposal judge are given: the rules of `drafts/structure-change-rules.md`, sections 0 to 3 and 5, as the owner accepts them (Q27), each with an id. A proposal that breaks a rule a program can check is refused with that rule's id and the rule set's version on its record; a rule only a judge can check is a criterion of the proposal judge that names the evidence to cite. Each rule has a test with one fixture that breaks it and one that meets it, and the test carries the rule's id. The file names no workflow, unit or artifact of a package.
6. A decision record states the owner's decisions of 2026-12-04 on what a loop proposal may change together (a whole new unit or pass with its own gate; a split's criteria moved unchanged; review with no trial below 8 reaching cases, with the re-review date). It restates the rules of `steps-and-their-graders-change-apart` unchanged except for that point and replaces that record whole (the owner's rule of 2026-12-04 for a record touched in one point of its decision); that record gains one pointer line under its title and no other change. The specs state the behaviours within their byte budgets, each new test carries the id it proves, and nothing names a workflow.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Two runs, since 6 criteria are more than a run takes: `p1a` (criteria 1, 3, 4, 5 for sections 0 to 3, and 6: flow, the rule file, the record) and then `p1b` (criterion 2, the artifact part of 3, and section 5 of the rule file). The operator splits the file at launch; `p1b` starts when `p1a` has merged.

## The rule set (criterion 5)

Draft: `drafts/structure-change-rules.md` on this branch. One section per operation; each rule has an id, who checks it (a program or a judge), its reason and its source, and every rule not found in the repository is marked proposed. This slice builds sections 0 (every structural change), 1 (split), 2 (new unit), 3 (route) and 5 (artifact). Sections 4 (arm), 6 and 7 (criteria), 8 (limits), 9 (skill) and 10 (dynamic adjustment) wait for their slices; a rule of those sections that today's classifier already enforces (PRP-B14, PRP-B2) stays enforced as it is.

- The owner's example is rule `unit-verifiable-outcome`: a new unit declares at least one artifact or value, and its own gate holds at least one blocker criterion on it verified by a deterministic check, or by a judge criterion whose method and references name the artifact.
- Where the file lives (recommended in the draft, for discovery to confirm against `engine-workflow-boundary.spec.md`): engine data beside `data/promotion.json`, with a `rules_version` stored on every proposal record; a package may later declare further rules of its own that refuse more and never less (not in this slice).
- How it grows (draft, "How this rule set grows"): a rule is added or changed with the rule, the case that showed the need and the acceptance by the owner or a reviewer. Not built in this slice beyond the count of refusals per rule id.
- A change the owner makes to the draft when he reads it (Q27) is taken into criterion 5 before launch. If Q27 is not answered at launch, the draft as it stands is the first version (the recommendation).

## What the classifier and the trial rules need (not binding)

| Kind | Classifier (PRP-B14) | Validation | Trial (PRP-B17 to PRP-B21) |
|---|---|---|---|
| New unit | `flow`, detail `unit_added`; the new unit's gate is on the grader side, so a new unit with a gate is two sides: admitted only as a whole new unit | loads; every route target exists; the unit declares tools, limits and a gate | cases that reach it; graded at the outcome gate, not by its own gate (no reliability figure, PRP-B20) |
| Route | `flow`, detail `route_changed`; a route that skips a gate is `weakening` | loads; loop budgets set for a new line back | cases that take the changed arm; the count of cases that reach it is stated, and below 8 the proposal opens for review with no trial (Q23) |
| Step split into passes | `flow`, detail `step_split`; each pass has a gate | the passes' artifacts cover the old step's `produces` | paired on the same cases; cost and time compared, since a split adds sessions |
| Artifact size or kind | new class (for example `artifact`), producer side | readers still load; the size is within the engine's bounds | readers' prompt size counted (PTG-B2, PTG-B3); the gate that reads the artifact grades both arms |

## Out of scope

A step together with its existing gate (slice 3, needs a decision record of its own: it relaxes PRP-B1 further than criterion 6 does); skills and prompt decomposition, lanes, adjustment of a run in progress (slice 4, each after a research note), and the rule set's sections for them; a package's own rule file; a route back from a map item (MAP-B11; request `m2`, #392); the reviewed case set itself (#180); anything on the engine side (PRP-B10).

Likely files: `improve/proposals.py`, `improve/analysis.py`, `improve/trials.py`, a new data file for the rules and a new spec for them (`improvement-proposals.spec.md` holds 30,521 of 30,720 bytes), `cause-analysis.spec.md`, `proposal-text-growth.spec.md`, one new decision record, one pointer line in `steps-and-their-graders-change-apart.adr.md`, `docs/adr/README.md`, tests; the version files and one change note.

Must not run beside: `m3`, `m6`, `i283`, `i282`, `i228a` (`improve/proposals.py`); `d2` or any request that adds an engine decision record or edits `docs/adr/README.md`. Expected lane: standard, two runs (`p1a`, `p1b`).

Order: slot 2, after `m6` (not earlier: it shares `improve/proposals.py` with `m3` and `m6`), and after `d2` has merged (the index of decision records).

After it lands (operator): the re-review of the Q23 rule is put to the owner when 5 flow proposals have been reviewed, or on 2027-01-03, whichever comes first.
