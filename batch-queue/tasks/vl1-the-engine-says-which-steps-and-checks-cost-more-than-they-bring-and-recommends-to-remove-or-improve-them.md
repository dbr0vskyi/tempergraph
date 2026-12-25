The engine says, for any workflow, which steps, checks and judged criteria cost more than they bring, with the evidence, and recommends to remove or to improve each, removal first (owner, 2026-12-25; issues: #724)

Ready (2026-12-25), medium, one run, target 45 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-25). The owner's words: "engine should help to identify the workflow expensive retries and places that brings low value - it's either should be improved or removed, probably removed than improved". Everything else in this file is the operating agent's wording. The engine has cost rules for a UNIT (`loop-cost-rules.spec.md`: a large first-attempt share, a quiet judge, a check that fails on the first try, a repeat share). None looks at one criterion, none looks at what a retry changed, and none recommends to remove anything; the loop's proposer is told never to remove a criterion. Spec first. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record; the rule that the loop never loosens a gate by itself stands. No other stop is expected.

Known to bear on it, read before the plan: `loop-cost-rules.spec.md` (LCR), `observability-and-cost.spec.md` (OBS-B15, B21), the judge counts of `report --judges` (E0.14.0-4) and the defect records of `improve defect` (E0.14.0-2: what a review found after a gate had passed), `improvement-proposals.spec.md` and the proposer's brief (what it may not touch), `workflow-audit` and its rule for a criterion with no consumer, `session-activity` records (which tools a session used, on what), `loop-report-fields.spec.md`; issues #280 (the backlog's ranking), #664 and #715 (a map's items counted as repeats: the figures here must not repeat that fault), #681 (a proposal that takes a protection away is never tried automatically), #425.

## Measured by hand (one workflow, 204 runs, 2026-12-25, no model call; scripts of the operator)

- 4,740 USD, of which 1,750 for repeated work: 853 after a trip back to an earlier step, 449 after a failed program check (878 retries), 415 after a judge's block (481 retries), 32 after a fault of a session or tool. No report of the engine shows this split.
- Where a retry followed the failure of one check alone, the session's edits tell what the check brought. A check that asks whether a rule file was opened: 22 retries, 21 changed nothing. One that asks whether tests were written before code: 24 retries, 19 changed nothing (the order cannot be repaired afterwards). One that asks for a test of each requirement: 54 retries, 46 changed code or tests.
- Counted by how often it fails, the wrong thing comes first: the most frequent reason of one week cost 14 USD in all.
- It took a person's question, three scripts and an hour to see this.

## Acceptance criteria

1. The price of repeated work by its cause. One reading verb shows for a workflow and a window what repeated work cost, split by what began it: a trip back (from which gate to which unit), a program check, a judge's criterion, a fault of a session or tool; in money, sessions and time, and the time of commands a check ran. First work and repeated work add up to the whole; an item of a map is no repeat of another item.
2. What each criterion brought. For each criterion of each gate, checks and judged ones alike: how often it was asked, failed and was the only failure; the cost of the retries it began; whether the next attempt passed it; and what that attempt changed, by kinds the engine can tell with no model (the artifact the criterion is about, another file, nothing), so that a retry that changed nothing is seen.
3. What was missed. Beside it: the defects recorded later against the gate or the criterion (E0.14.0-2), and failures of later gates on the same subject, so that a cheap criterion that lets faults through is not read as good.
4. A rare guard is not a useless one. A criterion that seldom fails is never recommended for removal for that reason alone: the report says "seldom fails, cannot be judged from these runs". What counts as evidence of little value is stated in the spec as rules with ids over the figures of criteria 1 to 3, each with its least number of cases.
5. A recommendation, with its reason. For each place that a rule holds for, one line: remove, make it a note that does not block, merge it with another, move it earlier or let a program decide it, or improve its text; removal or a note comes first where retries mostly changed nothing, and improvement where the failure was real and the text or the step was at fault. The line names the rule, the figures and what would be saved, and what is lost if it is wrong. The same for a whole step whose output no later step reads.
6. Ranked by what it costs, not by how often it fails; the first rows of the report are the ones worth acting on, and the report says how much of the repeated cost they hold.
7. Nothing is loosened by itself. The engine recommends; a person decides, for every level of autonomy. One command records the decision (accepted, refused with a reason, later), a refused one is not shown again before the figures change, and the loop's proposer may draft the change of an accepted one.
8. Tried before it is taken out. An accepted removal can first run as a note: the criterion is still asked and recorded for a stated number of runs and blocks nothing; after that the report compares: what it would have stopped, what later gates and recorded defects say about those cases, and what was saved; then the person removes it or puts it back.
9. The loop finds it by itself. The cost lens makes a finding for a place a rule of criterion 4 holds for, by the paths, limits and privacy rules every finding has: ids and numbers only, one issue for one cause.
10. Tests, generic and model-free, each failing at the base: runs of a scripted workflow with a check whose retries change nothing, one whose retries repair the artifact, one that seldom fails, a judged criterion that passes work a later record faults, a trip back, a map; the sums of criterion 1; every kind of recommendation; a decision recorded and respected; a criterion run as a note. No test starts a live model session or pins a fixed change note id.
11. Records written before this change are read as far as they go; a figure they cannot give reads "not recorded", never zero. On a store of 200 runs the report ends within a stated time.
12. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: one note in the open engine version's change notes, next free id read at the run's base, written for a user: the engine now shows which steps and checks of a workflow cost more than they bring, and recommends what to remove or improve; its `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

After the landing (the operator, no task of the run): the report is run on the operator's store, where three low-value checks are known from the count by hand above and are left in place on purpose until then (the owner, 2026-12-25). The report has to find them by itself and rank them by their small cost, below the trips back.

## Proposed design (not binding)

- One pass over the stored records that gives each session the cause that began it; the report, the cost lens and the backlog read the same result.
- Slices if the plan is large: the reading (criteria 1 to 4, 6, 11) first, then recommendation, decision and note mode (5, 7 to 9).

## Out of scope

Removing or changing any criterion of a shipped package; measuring a judge against labelled cases; the ranking of the backlog's other clusters (#280).

Must not run beside: a run that edits `improve/lenses.py`, `observe/report*.py` or the cost rules (`rp1`, `sg1`).
