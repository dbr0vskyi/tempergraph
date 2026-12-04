# Rules for structural changes a loop proposal may make (first rule set)

Accepted by the owner on 2026-12-04 as a first version that grows through the loop (Q27: "I accept the recommendations"), under the generic-first rule of the same day: these rules name no workflow, the engine holds them as data with a fixture that names no workflow (record `the-engine-names-no-workflow`, EWB-B2, EWB-B6, EWB-B7), and a package applies them or adds stricter ones of its own. Asked for by the owner on 2026-12-04 in his answer to Q24: "we should define criteria for something like splitting and other operations, like 'new node should have verifiable outcome', I think we will need to create a whole set of rules and extend them with the time with loop".

Built by request `tasks/p1-proposal-flow-changes.md` (#397, slice 1) as a rule file the proposer and the proposal judge read. Read on `origin/dbr0vskyi/trunk` at `0e69912e`, engine 0.11.0.

## How to read it

- A rule is checked on the proposed definition: the workflow loaded before and after the patch (PRP-B14 compares them by meaning), the proposal record, and the recorded runs of the proposal's cluster.
- "Checked by" says who can check it: `program` (no model: validation, the classifier, the audit's definition layer, a count over records) or `judge` (a criterion of the proposal judge, with the evidence it has to cite).
- "Source" says where the rule comes from. `repo:` names a spec behaviour, an audit rule, a decision record or a guide that states it today. **proposed** means: proposed, not from the repository; the evidence that suggests it follows.
- A rule that a program can check is a refusal: the proposal is refused with the rule's id. A rule only a judge can check is a criterion of the proposal judge and names the evidence the judge cites.
- A refusal states the condition it depends on: the "Why" of a refusing rule names the fact that makes the refused thing harmful, so that a case where that fact is absent can be told apart from one the rule was written for (rule 6 of "How this rule set grows").
- No rule here names a workflow, a unit or an artifact of a package (EWB-B2).
- Count: 87 rules in 11 sections. 52 are stated in the repository today, 27 are proposed, and 8 take a limit or a mechanism from the repository and propose its use on a proposal.

Words, as the engine's specs use them:

| Word | Meaning | Where |
|---|---|---|
| unit | one entry of `order`; compiles to four nodes: step, judge, gate, human | CON (unit kinds), CMP, ADR `new-node-kinds-keep-the-gated-unit` |
| gate | routes on its check and its judge's verdict; every unit has one | WFM-B8, HUM |
| check | a deterministic verifier (code, a declared command or a helper) | CHK, OUT-B10 |
| judge, criterion | an independent session grading criteria; a criterion has an id, a text, a severity, a `check_method` and a verifier class (`check`, `judge`, `person`, `none`) | JDG, OUT-B10 |
| route | a pure function of state that picks one forward target or the finalizer; a line back is a gate's `BACK` to a listed earlier unit | CMP-B10, CMP-B12 |
| switch arm | one of the paths a `switch` unit picks by a predicate; a complexity switch builds the predicate from declared measures and a rules file | CMP-B11, SWM, CXR |
| lane | not an engine word (no engine spec uses it). A package may call a switch arm a lane. The rules below say arm | |
| map | one step run once per item of a list an earlier unit produced, each item gated | MAP |
| `produces` artifact | a declared key of kind `file`, `url`, `wiki_page`, `tracker_issue`, `pull_request` or `value` (one line, `max_chars`, `choices`, `pattern`) | CON, VAL-B5 |
| budget, limit | retry budget per visit, loop budget per unit and target, attempt cap, `timeout_s`, `idle_s`, run cost cap | BUD-B8, BUD-B9, BUD-B10 |

## What must be shown before a change lands (all sections)

1. Every proposal of this rule set opens for a person's review as a draft pull request and is never applied or merged by the loop (PRP-B8; ADR `improvement-closes-through-measured-proposals`).
2. Trial or review only (owner, 2026-12-04, Q23): a change that fewer than 8 recorded cases of the reviewed case set reach lands on a person's review with no trial required, and the pull request says so with the count. 8 is the number of non-tied pairs below which a trial decides nothing (PRP-B19, ADR `paired-trial-on-a-fixed-case-set`). With 8 or more reaching cases the change is trialled by PRP-B18 and PRP-B19. This decision is re-reviewed after the first 5 flow proposals have been reviewed, or on 2027-01-03, whichever comes first.
3. While a package has no reviewed case (PRP-B17; #180) no trial runs, so every proposal of these kinds is review only (owner, 2026-12-04, Q25).
4. A gate the proposal adds has no reliability figure and is never the target of its own trial; the trial is graded at the run's outcome gate and by cost (PRP-B20; owner, 2026-12-04, Q24).

## What is measured after a change lands (all sections)

The four measures of #277, read per workflow version before and after the merge, on the first 10 final exits of real runs (PRP-B9, `trial.after_release_runs`):

| Measure | Figure | Regressed when |
|---|---|---|
| Quality | met share of outcomes; gate first-try pass rate; escapes | either falls by more than 5 points (`measure.quality_drop`, PRP-B9) |
| Cost | cost per run | rises by more than 15 % (`trial.guard_cost`, PRP-B9) |
| Time | wall-clock time per run | **proposed**: rises by more than 15 %; today no rule reads it after a release |
| Automation | undesigned touches per run; share of runs with no touch (SUP) | **proposed**: touches per run rise; today no rule reads it after a release |
| The cause | occurrences of the cluster's cause over their denominator, per workflow version (#395, request `m5`) | **proposed**: the rate does not fall |

Each section below names the figure that the operation is expected to move.

## 0. Rules for every structural change

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `any-loads` | The workflow after the patch loads and validation gives no error finding. | program | A bad workflow fails before a model call. | repo: PRP-B16 (`invalid`), WFM-B1, WFM-B8 to WFM-B11 |
| `any-inside-package` | The patch changes files of one workflow package only, and no engine file. | program | The loop drafts no engine code. | repo: PRP-B16 (`outside_package`), PRP-B10 |
| `any-reachable` | Every unit and the finalizer are reachable, every target is in `order`, and every line back is listed by its gate. | program | A unit nothing reaches is dead text; a target that does not exist stops a run. | repo: WFM-B8 |
| `any-ends` | Every cycle the change adds or lengthens passes a gate with a loop budget, so every path reaches the finalizer or a stop within the attempt cap. | program | A run that can repeat without a counter spends without end. | repo: BUD-B8, CMP-B5 |
| `any-reads-still-produced` | Every artifact key a prompt field, a judge reference or a map's list reads is still produced on every path into its reader. | program | Nothing a later unit reads may be dropped. | repo: WFM-B8 (judge references), CXR-B4 (arm contract); for prompt fields outside a switch **proposed** |
| `any-no-weakening` | The patch removes no criterion, lowers no severity from blocker, moves no verifier down the ladder, widens no judge view, makes no check pass where it failed, and raises no budget above 2 times. | program | The cheapest way to pass a gate is to change the gate. | repo: PRP-B14 (`weakening`), PRP-B2, ADR `steps-and-their-graders-change-apart` |
| `any-one-side-or-whole-unit` | The patch touches the producer side or the grader side, not both; the one exception is a whole new unit or pass that comes with its own gate. | program | A step and the gate that grades it change apart; a new unit cannot exist without a gate. | repo: PRP-B1 (`mixed_sides`); the exception is the owner's decision of 2026-12-04 (Q24), not yet in a spec or record |
| `any-names-cause` | The proposal names one cluster and the change addresses that cluster's recorded cause at its unit. | program (one `cluster_id`), judge (`addresses-cause`, citing the cause record) | A change with no cause cannot be measured against one. | repo: PRP-B13, PRP-B4, `JUDGE_CRITERIA` in `improve/proposals.py` |
| `any-names-measure` | The proposal record names the one measure the change is expected to move, as a trial target (`first_pass_yield(unit)`, `gate_pass(unit)`, `criterion_met(unit, id)`, `run_cost`, `outcome_met`) with a direction, and the unit it is read at exists after the patch. | program | Without a stated measure and direction nobody can say the change failed. | **proposed**; the target list is repo: PRP-B18 |
| `any-general-rule` | The proposal states one general rule in one sentence, with no ticket id, URL, path, number of three or more digits or quote. | program (literals), judge (`general-rule`) | A rule fitted to one run does not hold for the next. | repo: PRP-B3, PRP-B13, LSN-B7 |
| `any-no-new-audit-finding` | The audit's definition layer fires no `error` or `warning` rule on the patched workflow that it did not fire before the patch. | program | A change that removes one cause must not add another the audit already knows. | **proposed**; the rules are repo: ARC-B8, ARC-B11 to ARC-B15, PRA-B7 to PRA-B13 |
| `any-cost-stated` | For each session the change adds to a run (a unit, a pass, a judge, a trip back), the record states the expected added cost and time per run, taken from the recorded median of the named comparable unit of the same workflow, or says `no_record`. | program (the figures are present and equal the records' medians) | A split or a new unit adds sessions; on small tasks more sessions cost more than one. | **proposed**; evidence: research `why-runs-fail-stall-repeat-or-overspend` F6.1, F6.5; #316 |
| `any-sized` | Every step and judge the change adds states a model, an effort or an effort ladder, a reason of four words, and a `timeout_s`. | program | An unsized step runs at defaults nobody chose. | repo: ARC-B13 (`sizing-unassessed`), ARC-B11 (`default-step-timeout`) |
| `any-text-within-budget` | The patch takes no package file above its declared character budget. | program | Text grows one rule at a time and is read less closely. | repo: PTG-B3, PKG-B26 |

## 1. Split a step into passes

Each pass is a unit of its own with its own gate. Evidence that it helps: research `why-runs-fail-stall-repeat-or-overspend` F1.2 (a plan written in two passes, each gated, passes first time far more often; the audit quotes a first-pass yield from 29 % to 62 %). Evidence of need: #134 (two units with 17 and 13 blocker criteria), the accepted finding of 10 blockers at one more unit (hand-over, decisions of 2026-12-02).

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `split-keeps-blockers` | Every blocker criterion of the original gate is on exactly one pass's gate after the split, with the same id, text, severity, `check_method` and verifier class. | program | A split must not drop or soften what was graded. | **proposed**; evidence: #134 ("No criterion is dropped or lowered; each moves to the gate of the pass that produces what it grades") |
| `split-pass-within-size` | No pass has more than 8 blocker criteria, more than 3 `file` artifact keys, or a rendered template without inputs over 24,000 characters. | program | A pass that is itself oversized repeats the fault. | repo: ARC-B8 (`oversized-step`) |
| `split-covers-produces` | The passes together produce every key the original step produced, each with the same kind. | program | Readers of the old step's output must still find it. | **proposed** (stated in the draft of `p1`); built on WFM-B8 |
| `split-criterion-at-its-artifact` | Each criterion is on the gate of the first pass at which every artifact its verifier reads has been produced. | program | A defect is cheapest to fix in the pass that made it; later it costs a trip back. | **proposed**; evidence: #134; CMP-B12 (a trip back reruns every unit after the target) |
| `split-answers-a-size-cause` | The cluster's cause is one whose catalog remedy names a split: `oversized_step`, `retry_burst` with a leading criterion, `low_first_pass` or `long_response`. | program | A split adds sessions; it is offered where the records point at size. | **proposed**; the causes and remedies are repo: ARC-B8, ARC-B9, PRA-B10 |

Shown before: the common rule; a trial pairs the same cases and compares cost and time, since a split adds sessions. Measured after: first-try pass rate of each pass against the original step's; repeat share; cost and time per run.

## 2. Add a new unit

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `unit-verifiable-outcome` | The new unit declares at least one `produces` artifact or value, and its own gate holds at least one blocker criterion on that artifact that is verified by a deterministic check, or by a judge criterion with a `check_method` and `references` that name the artifact, so the judgement cites it. | program | The owner's rule: "new node should have verifiable outcome". A unit whose result nothing can check only adds cost. | **proposed** (owner, 2026-12-04); built on WFM-B8 (a model step's gate has a judge and a criterion) and OUT-B10 |
| `unit-not-a-claim` | No criterion of the new gate is verified by the step's own word: no `self_check` without a check, no check that only reads a line the step wrote about its success. | program (`self-check-without-check`), judge (reads the check, cites the line) | A script that asserts its own success is a claim, not a verification. | repo: WFM-B11, CHK-B15, guide `authoring-workflows` ("Verify") |
| `unit-prefers-a-check` | A criterion that names a file or folder that exists, a command or tests that pass, or a git fact is a check, not a judge criterion. | program | A deterministic check beats a judge. | repo: ARC-B8 (`single-criterion-gate-judge-only`), SHL-B4 |
| `unit-output-is-read` | At least one later unit's prompt, a later judge's references, a map's list or the outcome's verifiers read what the new unit produces. | program | A unit nobody reads moves no measure. | **proposed** |
| `unit-serves-outcome` | Each criterion of the new gate names, in the outcome file, the final criterion it serves, and the outcome validates. | program | Units are worked backwards from the good outcome, not added for their own sake. | repo: OUT-B22 (`outcome-serves-unknown`, `outcome-unit-missing`), skill `tempergraph:author` phase 3 |
| `unit-gated-kind` | The unit is of a kind the running release builds and keeps the four nodes; no model decides its route or verdict. | program | Outcomes stay engine-derived. | repo: WFM-B10 (`not_in_release`), ADR `new-node-kinds-keep-the-gated-unit` |
| `unit-gate-not-its-own-grader` | The new gate is not the target metric of the proposal's trial. | program | A new judge has no reliability figure. | repo: PRP-B20; owner, 2026-12-04 (Q24) |
| `unit-hold-time` | The unit's `timeout_s × (retry_budget + 1)` plus its infra tries stays at or under 4 hours, and `order` at or under 12 hours. | program | A new unit must not make a run able to hold a machine for a day. | repo: ARC-B11, ARC-B2 (`hold-time-exposure`) |
| `unit-no-duplicate-criterion` | No criterion of the new gate shares 0.8 or more of its lowercase words, over the smaller word set, with a criterion of another gate. | program | Two gates grading one fact disagree sooner or later. | **proposed**; the measure is repo: LSN-B9; evidence: research F1.6, the owner's decision on #307 (criteria that test the same fact are merged) |

Shown before: always a person's review, also after a trial (the gate is new). Measured after: the cause's rate; cost and time per run against `any-cost-stated`; first-try pass rate of the new gate once it has 5 visits (the audit's `min_n` for `low-first-pass`).

## 3. Add or change a route, including a route back to an earlier unit

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `route-is-pure` | The route is a function of state and check facts; no step value a check has not verified and no model decides it. | program | A route a model picks cannot be replayed or tested. | repo: CMP-B10, CXR-B9, ADR `new-node-kinds-keep-the-gated-unit` |
| `route-keeps-outcome-covered` | On every path to the finalizer after the change, every final criterion of the outcome is covered by a verifier. | program | A shorter path must not be a path around the grading. | repo: ARC-B14 (`outcome-uncovered`); reading it per path is **proposed** |
| `route-skip-is-weakening` | A forward route that lets a run reach the finalizer without a gate that every path passed before is classed `weakening` and is a person's proposal only. | program | Routing around a gate is the same act as removing it. | **proposed** (stated in the draft of `p1`); the class is repo: PRP-B2 |
| `back-has-budget` | A line back goes to one earlier unit that the gate lists, with a loop budget and an `on_budget_spent`. | program | Every way a run can repeat has a counter. | repo: WFM-B8, HUM (`on_fail: back`), BUD-B8 |
| `back-has-named-reason` | The line back is taken only on a recorded reason the proposal names: the ids of the criteria whose `defect_in` names the target, a check finding, or an upstream claim; and the target is handed the reason. | program | The target can only fix what it is told. | the mechanism is repo: CMP-B12, BUD-B4, JDG-B9; naming the ids in the proposal is **proposed** |
| `back-target-owns-the-defect` | The target unit produces the artifact that the named reason is about. | program | A unit that may not change the faulty artifact spends its retries and pauses. | **proposed**; evidence: #392 (38 gate records; about 9 were a plan row at fault that the retried step could not edit), #203 |
| `back-not-from-a-map-item` | A route back from an item of a map whose items run at the same time is refused; from a map whose items run one after another it is the map's own trip, counted on the map's loop budget. | program | The refusal depends on one condition: items that run at the same time. A trip back from one of them would reset its siblings, so a defect across them is found at the join. Items that run one after another have no sibling at work, and the trip is one more way the map repeats, so it has the map's counter. | repo: MAP-B11 (the refusal, for a concurrent map only), MAP-B17 (a trip back from an item of a sequential map is the map's own trip), MAP-AC15, ADR `a-sequential-map-may-send-the-run-back-from-an-item`. In force since `m2` landed on 2026-12-04 (#392, merge `19bd77c5`): a sequential map's gate may list back targets; a concurrent map's gate still may not, and `on_fail: back` is refused for every map |
| `back-cost-stated` | The record lists the units a trip back reruns (the target and every unit after it on the path) and their summed recorded median cost. | program | A trip back clears and reruns everything after its target. | **proposed**; the behaviour is repo: CMP-B12, BUD-B4, MAP-B3 |

Shown before: the share of the case set that takes the changed route is stated; under 8 cases, review only (Q23). Measured after: the cause's rate; trips back per run and their cost; pauses per run (a route back that replaces a pause should lower touches).

## 4. Add a lane or a route arm

An arm is added through a `switch` unit. A cost bet between a simple and a detailed shape is a complexity switch.

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `arm-contract` | Every artifact key, item-keyed artifact and fact that a unit from `joins_at` on reads is produced on every arm. | program | The units after the join must not care which arm ran. | repo: CXR-B4 (`arm-contract`) |
| `arm-has-default-and-failsafe` | The switch has 2 or 3 arms ordered from the simplest to the most detailed; the last is the default and the failsafe. | program | When the measure is missing or on the margin, the run takes the safe shape. | repo: CXR-B7, CXR-B1 |
| `arm-shadow-first` | A new arm, or a changed predicate or rules file, is proposed in `mode: shadow`; turning routing on is a later proposal that cites the shadow report's groups. | program (the mode), judge (the cited report rows) | A switch is measured before it routes. | repo: SWM-B1, SWM-B5, CXR-B2, ADR `switches-are-measured-before-they-route`; "a later proposal that cites the report" is **proposed** |
| `arm-measures-model-free` | Every measure the predicate reads is a stock measure or a pure, model-free callable. | program | A measure a model makes up is a claim. | repo: CXR-B7, CXR-B9 |
| `arm-rearm-one-way` | A re-arm goes from an arm to a later arm, at most once per run. | program | A run must not bounce between shapes. | repo: CXR-B11, SWM-B7 |
| `arm-units-follow-unit-rules` | Every unit that exists only on the new arm meets the rules of section 2. | program | An arm is not a way to add ungraded work. | **proposed** |
| `arm-share-stated` | The record states how many recorded runs the new arm would have taken (`would_choose` from shadow records, or the rules applied to recorded measures). | program | An arm nothing takes cannot be trialled or pay back. | **proposed**; the records are repo: SWM-B5, CXR-B13 |

Shown before: the shadow report (`report --switch`: first-try pass rate, cost and time per group) and the common rule. Measured after: the same report by arm and zone; returns to the safe arm (`chosen_by: rearm`).

## 5. Change an artifact's size or kind

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `artifact-readers-named` | The record names the artifact and every unit, judge reference and map list that reads it. | program | The cost of a larger artifact is paid by its readers. | **proposed** (criterion 2 of `p1`) |
| `artifact-size-from-records` | A new `max_chars` is at or above the 95th percentile of the recorded lengths of that value in the cluster's runs, and the record states the percentile and the count. | program | A size chosen by guess is cut again or wastes prompt. | **proposed** (the 95 is `default_no_data`); evidence: #391 (235 of 565 values of one key were over a declared 1,500) |
| `artifact-readers-fit` | With the artifact at its new size, no reader's rendered prompt passes 32,000 characters, and the record holds each reader's size before and after. | program | A larger input can push a reader over the size where prompts degrade. | the limit is repo: PRA-B10 (`prompt-oversized`); the measures are repo: PTG-B2; applying them to readers is **proposed** |
| `artifact-kind-readable` | For a changed kind, every judge that references the artifact can be given its read view on its executor. | program | A judge that cannot open the subject grades UNVERIFIABLE. | repo: WFM-B9 |
| `artifact-value-stays-a-line` | A `value` stays one line; text that needs more becomes a `file` artifact, and the step then has at most 3 `file` keys. | program | A value is a routing fact, not a document. | repo: VAL-B5, ARC-B8 |
| `artifact-prompt-agrees` | The step's template names every `produces` key and states no size that differs from the declared one. | program | A prompt that states another size than the declaration makes the step fail its own contract. | repo: PRA-B9 (`artifact-not-asked`); the size comparison is **proposed**; evidence: #391 |
| `artifact-choices-kept` | A change of size keeps the value's `choices` and `pattern`. | program | Units route on them. | **proposed**; the fields are repo: VAL-B5 |

Shown before: review; in a trial the gate that reads the artifact grades both arms and each reader's prompt size is counted. Measured after: the share of values over their size; the readers' cost per run; the cause's rate.

## 6. Move a criterion between a check and a judge, or between units

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `move-up-needs-fixtures` | A criterion moved from a judge to a check has a check whose fixtures name the criterion id, one that passes and one that fails, and the gate is `mechanical` for it. | program | The check must be shown to fail where the judge would have. | repo: OUT-B10 (`check-criterion-unnamed`), PRP-B14 (`outcome`: a verifier moved up the ladder with its evidence) |
| `move-down-is-weakening` | A criterion moved from a check to a judge, or from a judge to a person or `none`, is classed `weakening`. | program | A weaker verifier passes more. | repo: PRP-B14, PRP-B2 |
| `move-keeps-the-criterion` | A criterion moved between units keeps its id, text and severity, and is on exactly one gate after the move. | program | A move is not an edit. | **proposed**; evidence: #134 |
| `move-target-has-the-evidence` | Every reference the criterion's verifier names is produced on every path into the destination gate, and the destination judge can read it. | program | A criterion moved away from its evidence becomes UNVERIFIABLE. | repo: WFM-B8, WFM-B9, ARC-B8 (`unverified-blocker`) |
| `move-not-past-a-reader` | The destination gate is not after a unit that reads the artifact the criterion grades, unless that reader is the destination unit. | program | Grading an artifact after it was used lets the defect travel. | **proposed**; evidence: research F1.1 (a trip back is the costly repeat) |
| `move-one-computation` | After the move no figure is computed by both a check and a judge criterion of one gate. | judge (cites both texts) | When a check and a judge compute one figure differently, the judge fails every attempt. | **proposed**; evidence: research F1.6 |

Shown before: grader side, so scored on labelled past attempts and calibration cases with no step session (PRP-B5). Measured after: label agreement of the gate; first-try pass rate at both gates; judge cost.

## 7. Add, merge or remove a criterion

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `criterion-has-method` | A new criterion has an id unique in the outcome, a severity, a `check_method` and the fields of its verifier class. | program | A criterion without a method is graded by reading mood. | repo: OUT-B10, OUT-B22, WFM-B12 (`criterion-without-method`) |
| `criterion-blocker-is-verifiable` | A new blocker is not verified by `none` and names no `unverified_system`. | program | It would be UNVERIFIABLE on every attempt. | repo: ARC-B8 (`unverified-blocker`), WFM-B12 |
| `criterion-no-change-escalates` | A blocker's `no_change_policy` is not `retry`. | program | A gap whose fix is "no change needed" fails every retry. | repo: ARC-B8 (`no-change-blocker-retries`), research F1.4 |
| `criterion-gate-within-size` | After the change the gate has at most 8 blocker criteria, or no more than before if it was already above 8. | program | Each added blocker lowers the first-try pass rate of the whole step. | repo: ARC-B8; the "no more than before" half is **proposed** |
| `criterion-no-branching-prose` | The criterion text and the judge brief do not branch on a fact a check could compute. | program (the validation warning), judge | Rule-like prose makes a verdict depend on how a sentence is read. | repo: WFM-B12 (`brief-rule-branching`), research F1.7 |
| `criterion-merge-same-fact` | Two criteria are merged only when, on the gate's labelled past attempts, the merged criterion is unmet wherever either of the two was unmet; the record states the counts. | program | A merge that passes a case one of the two failed is a removal. | **proposed**; evidence: the owner's decision on #307 (2026-12-02: criteria that test the same fact are merged) |
| `criterion-removal-is-weakening` | A criterion removed, or dropped in a merge that does not meet `criterion-merge-same-fact`, is classed `weakening`. | program | Removing the test is the cheapest fix. | repo: PRP-B14, PRP-B2 |
| `criterion-demotion-on-measured-noise` | A blocker lowered to a repair or an advisory level is not a weakening when the proposal carries, for one workflow version, at least 10 fires of the criterion, a form-only share above one half and no escape attributed to it (`msr-demote-on-noise` of the gate guidance). It lands on a person's review, never by the loop alone. | program (the figures), person (the review) | Half of the check fires measured in one workflow changed nothing of value; a rule that refuses every demotion keeps the noise. | **proposed**; owner, 2026-12-04 (G6). It meets PRP-B2 and PRP-B14, which class a blocker lowered to a warning as `weakening` and refuse it from the proposer: see "Points that meet an accepted record or spec" |
| `criterion-not-a-lesson` | A new criterion does not share 0.8 or more of its words with an active lesson of the same step. | program | A rule lives on one side: as a lesson for the step or as a criterion for the judge. | repo: LSN-B9 (`lesson_is_criterion`), read from the other side |

Shown before: grader side (PRP-B5). Measured after: label agreement; the gate's first-try pass rate; escapes at the outcome gate.

## 8. Change a budget or a limit

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `limit-in-range` | Every changed value is a positive whole number inside the settings catalog's range. | program | Validation refuses anything else before a run. | repo: WFM-B10, RST-B32 |
| `limit-raise-at-most-double` | No budget is raised above 2 times its value. | program | A large raise hides a fault behind retries. | repo: PRP-B14 (`weakening`) |
| `timeout-from-passing-runs` | A new `timeout_s` is between 1.25 and 4 times the 90th percentile of the unit's passing attempts, from at least 5 such attempts; the record states the percentile and the count. | program | A limit below what passing work needs fails good attempts; one far above lets a hung session hold the machine. | repo: ARC-B11 (`timeout-below-pass-p90`, `limit-far-above-p90`), ARC-B3 |
| `idle-below-timeout` | `idle_s` is below the resolved `timeout_s`. | program | Otherwise the idle limit never fires. | repo: ARC-B11 (`idle-limit-inert`) |
| `limit-hold-time` | After the change `hold-time-exposure` does not fire. | program | See `unit-hold-time`. | repo: ARC-B11, ARC-B2 |
| `retry-never-zero-with-ask` | No gate has `retry_budget: 0` with `on_budget_spent: ask`. | program | Every retry would then ask a person. | repo: ARC-B12 (`every-retry-asks`) |
| `retry-raise-needs-a-fixable-cause` | A retry or loop budget is not raised for a cluster whose cause is `retry_cannot_fix`, `no_change_retry`, `environment_missing` or `timeout_share`. | program | A retry cannot fix what the step cannot change. | **proposed**; the causes are repo: ARC-B9, ARC-B10, ARC-B11; BUD-B16 |
| `cost-cap-kept` | A run cost cap that is set is not removed. | program | A stable workflow without a cap has no ceiling. | repo: ARC-B13 (`no-run-cost-cap`); refusing the removal is **proposed** |

Shown before: class `limits` is a producer change and is trialled as one. Measured after: the share of attempts at the limit; repeats per run; cost and time per run.

## 9. Split a prompt into a skill

Not offered to the proposer before its research note (slice 4 of #397). The rules below are what the note and the slice start from.

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `skill-is-installed` | The step declares the `skill:` capability, and it names a plugin path installed with the workflow. | program | A named skill that is not there is a reference to nothing. | repo: WFM-B9, PRA-B7 (`ref-missing`) |
| `skill-moved-not-copied` | No sentence stands in both the template and the skill after the split. | program | Repeated text is read less closely. | repo: PRA-B13 (`prompt-repeated-text`), PTG-B1 |
| `skill-keeps-the-rules` | The prohibitions and reasons counted in the template before equal those counted in the template and the skill together after. | program | A split must not lose a rule on the way. | **proposed**; the counts are repo: PTG-B2, PRA-B12 |
| `skill-within-size` | The skill file is at most 40,000 characters and the template at most 32,000, and neither passes its declared text budget. | program | The size limits of prompt lint. | repo: PRA-B10, PKG-B26 |
| `skill-is-declared-text` | The skill file is under a folder the audit and the literals check read (`skills/`, or a declared `step_files` pattern). | program | Text the checks do not read can hold a literal or drift. | repo: PRA-B7, PRP-B14 (`standard`), PKG-B13 |
| `skill-stays-portable` | The workflow validates for every executor it validated for before, and the skill's frontmatter uses only the portable keys. | program | A skill only one executor can host breaks an executor switch. | repo: WFM-B3, WFM-B12, PRA-B9 (`skill-frontmatter-nonstandard`) |
| `skill-not-for-the-judge` | The skill is declared on the step only; the judge's tools and views are unchanged. | program | A judge that reads the step's guidance grades with the step's eyes. | **proposed**; after repo: LSN-B8 (judges never see lessons), PRP-B15 (a widened judge view is `weakening`) |

Shown before: producer side, trialled on first-try pass rate. Measured after: the step's first-try pass rate; its peak context (`context-heavy-step`, ARC-B13); cost per run.

## 10. Dynamic adjustment: a route or a limit chosen from a recorded measure

Adjustment of a run by a model while it runs is not admitted by this rule set (slice 4 of #397, after a research note). What is admitted is what the engine already has a mechanism for.

| Id | Rule | Checked by | Why | Source |
|---|---|---|---|---|
| `dynamic-through-a-switch` | A route chosen from a measure is a `switch` with declared measures and a rules file; a limit chosen from a measure is an arm override of that switch. No node routes itself. | program | One mechanism, recorded and replayable. | repo: CXR-B7, SWM-B6, ADR `new-node-kinds-keep-the-gated-unit` (point 4), ADR `complexity-chooses-a-decomposition-through-a-measured-switch` |
| `dynamic-measure-is-a-fact` | The measure is model-free and reads only the request, settings, check facts, artifact pointers and workspace files; a step's own assessment counts only once a check verified it. | program | A model's guess about its own task is a claim. | repo: CXR-B9 |
| `dynamic-shadow-first` | See `arm-shadow-first`. | program | | repo: SWM-B1, CXR-B2 |
| `dynamic-missing-is-safe` | A missing or unreadable measure picks the failsafe arm; it is never read as zero. | program | "Not recorded" is not "small". | repo: CXR-B1, CXR-B7, CON (a missing key is "not recorded") |
| `dynamic-threshold-from-records` | Each threshold in the rules file states the count of recorded runs it was derived from, and one derived from fewer than 5 is marked `default_no_data`. | program | A threshold fitted to two runs is noise. | **proposed**; after repo: ADR `history-findings-need-a-minimum-sample`, ARC-B6 (`min_n`), `data/promotion.json` (`provenance`) |
| `dynamic-override-in-bounds` | Every override value of an arm meets the rules of section 8 at that value. | program | A limit chosen at run time is still a limit. | **proposed** |
| `dynamic-once-one-way` | See `arm-rearm-one-way`; and no model escalation happens for a unit while a re-arm is available. | program | | repo: CXR-B11, LAD-B12 (E8) |
| `dynamic-choice-is-recorded` | Every choice writes a `route` record with the signals, the pick and `chosen_by`. | program | What was chosen must be reportable per arm and zone. | repo: SWM-B5, CXR-B13 |

Shown before: the shadow report. Measured after: `report --switch` per arm and zone; the four measures.

## How this rule set grows

1. A rule is added, changed or retired only through the loop's own path, never by an edit beside it. The change states three things: the rule (id, the sentence, who checks it), the case that showed the need (a cluster id, or a reviewed proposal that was accepted or refused against the rule set's intent), and who accepted it (the owner, or the reviewer of the pull request).
2. Two layers, because the loop may change a package and never the engine (PRP-B10):
   - The engine's rule set (this file when built) holds rules that are true of any workflow. The loop asks for a change to it as an engine-side issue that carries the three things above; a person makes the change. Each rule's test is changed in the same change.
   - A package may declare a rule file of its own with further rules for proposals to that package. Such a rule may refuse more and never less (the same direction as the owner's decision D22 (a) for publish-gate criteria). It is package content: it changes through a loop proposal on the grader side, reviewed by a person, as a lesson does for a step (LSN-B9: one entry added, edited or retired per proposal, with its cluster as evidence).
3. Every refusal names the rule's id and the rule set's version, and is counted per rule. A rule that refused a proposal a reviewer then asked for by hand, or that never fired in 20 proposals, is a candidate for change; a proposal that was merged and then recorded `regressed_after_release` (PRP-B9) is a case for a new rule.
4. A rule that cannot be tested is not added: each rule has one fixture that breaks it and one that meets it.
5. Ids are stable and never reused; a rename keeps an alias (as the audit's rules, ARC-B6). A retired rule stays in the file with the version that retired it.
6. A refusal states the condition it depends on. A rule that refuses says in its "Why" which fact makes the refused thing harmful (for a route back from a map item: items that run at the same time), and the refusal's message repeats it. A rule whose reason holds for part of what it refuses is narrowed to that part, through point 1. **Proposed** (2026-12-04); the case that showed the need: MAP-B11 gave one reason, a reset of siblings, for a refusal that also covered maps with no sibling at work (#392, request `m2`); the analysis is asked of discovery by request `h4` (#420).

## Where the file lives when built (recommended)

- The engine's rule set: engine data, beside the engine's other data files, `plugins/tempergraph/engine/src/tempergraph/data/structure_rules.json` (one record per rule: `id`, `operation`, `text`, `checked_by`, `reason`, `source`, `added_in`, `retired_in`), with its behaviours in a spec of its own under `plugins/tempergraph/docs/specs/` (`improvement-proposals.spec.md` is within 200 bytes of its budget). The proposer's brief and the proposal judge's criteria are rendered from it, as they are engine text today (`PROPOSER_BRIEF`, `JUDGE_CRITERIA` in `improve/proposals.py`).
- Why the engine and not the workflow plugin's `rules` folder: the boundary spec puts a mechanism any workflow can use into the engine (EWB-B6) and leaves to a package only what cannot be stated without naming it (EWB-B7). These rules name no workflow, and the classifier that refuses by them is engine code. The folder `plugins/temperspec-tgraph/rules/` is one package's own content (its document rules).
- The package layer: a file the package declares in its engine manifest (name **proposed**, for example `improvement.structure_rules`), read by the same mechanism (EWB-B6).
- Version: the engine's rule set carries a `rules_version` of its own (a whole number, raised by every change of a rule) and is released with the engine version; a proposal record stores the `rules_version` and, for a package layer, that file's digest, so a refusal can be read against the rules that made it.

## Points that meet an accepted record or spec

- `any-one-side-or-whole-unit`: ADR `steps-and-their-graders-change-apart` says "A proposal may touch one side only", and PRP-B1 refuses `mixed_sides`. The owner's answer to Q24 admits a whole new unit with its gate. The record is accepted and is not edited; `p1` writes the decision record for the exception (its criterion 6).
- `split-keeps-blockers`: a split moves criteria of an existing gate to the passes' gates, so one patch touches the step and its grader. It is admitted only because every criterion moves unchanged; the same record has to say so.
- `back-not-from-a-map-item`: MAP-B11 refused a line back from any map item until 2026-12-04. Since `m2` landed (#392, merge `19bd77c5`) it refuses one only from an item of a concurrent map, where its stated reason holds (a trip from one item would reset its siblings); an item of a sequential map may have back targets on its gate, and the trip is the map's own, counted on its loop budget (MAP-B17, MAP-AC15). MAP-B11 was a spec behaviour that no accepted record owned, so no accepted record was replaced; `m2` edited the spec and wrote the decision record `a-sequential-map-may-send-the-run-back-from-an-item`, which says how it relates to the accepted record `a-gate-with-no-judge-may-send-the-run-back-with-its-findings` (left as it is). The operator took the narrow engine route in the run's pause; the owner may overrule (`HANDOVER.md`, the standalone table).
- `criterion-demotion-on-measured-noise` (owner, 2026-12-04, G6): PRP-B2 refuses a blocker lowered to a warning from `author=proposer`, and PRP-B14 classes it `weakening`; the record `steps-and-their-graders-change-apart` (status `proposed` in its file) says weakening a gate is a person's act. The rule keeps the person's review and changes who may draft the demotion. The request that builds it (`q1-gate-rules-and-audit` for the rule, `p1` for the classifier) asks the owner how the two are stated together; no accepted record is edited.
- "Extend them with the time with loop": the loop drafts no engine code (PRP-B10, ADR `improvement-closes-through-measured-proposals`), so the loop grows the engine's rule set through issues a person acts on, and grows a package's rule file through its own proposals (above).
- Q23 at autonomy `trial`: PRP-B23 opens a pull request "only on `shown_better`". A flow change that fewer than 8 cases reach now opens with no trial at that level too; `p1` changes the spec, no record says otherwise (autonomy `propose` already opens without a trial, PRP-B11).
