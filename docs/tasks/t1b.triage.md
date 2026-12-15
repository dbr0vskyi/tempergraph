# Triage: t1b

## Task

`batch-queue/tasks/t1b-a-trial-is-not-shown-better-on-a-shrunk-case-set-or-an-unvalidated-judge.md` (issues #590, #589): a grader trial whose patch leaves a labelled case unscorable is never `shown_better`, and a first-pass-yield trial on a gate that has a judge waits for an accepted judge and no longer starts by default.

## Acceptance criteria

1. A trial of a proposal of side `grader` whose patch leaves at least one case unscorable for the patched arm (`unscorable.count` above 0) ends with a verdict of its own in the closed set, `not_comparable` with the reason `unscorable_cases`, never `shown_better`, `not_shown` or `regressed`, whatever the pairs that exist show; its pairs and counts are still recorded. No reader treats it as better: the loop opens no draft pull request for it, `improve open` refuses it as it refuses `not_shown`, the loop funnel counts it apart and not under `shown_better`, and a trial may start again after relabelling. A fixture drives `improve propose` (a person's patch), `improve trial` and the loop step, with a patch that rewords a criterion a label names and a scripted judge that wins every pair; it reads `shown_better` on the base (must-fail).
2. The verdict is shown with the count and the closed reason words of PCI-B15 exactly where the verdict is shown today: the output and `--json` of `improve trial`, `improve show`, the result comment of PRP-B25, the body of any pull request text built from the trial, and the loop report text and `--json`. No text holds a case id, label, criterion or fixture text. With no unscorable case those texts and records are as on the base.
3. A trial whose target is `first_pass_yield(unit)` for a unit whose gate has a judge is refused before spend (exit 2, no trial record, no case started) unless that judge is `reliable` and `accepted`, as for the three targets of PRP-B20. The message names the gate, which condition fails, the free command that shows it (`evals bar <workflow>`, `labels grades <workflow>`) and `run_cost` as a target that stays open. A gate with no judge keeps `first_pass_yield(unit)` as on the base, and so do `run_cost` and `label_agreement`. A scripted arm runner that records its calls proves nothing started.
4. A trial started with no target on a proposal whose unit's gate has a judge takes `run_cost`, not `first_pass_yield(unit)`; on a gate with no judge the default is `first_pass_yield(unit)` as on the base; a grader proposal keeps `label_agreement(gate)`. The trial record's `target_metric` shows which.
5. Everything else is as on the base: the decision of `decide` for a trial with no unscorable case, a trial on `run_cost`, the caps, the case set, stale base, weakening proposals, the guards, and every decision of the table of PRP-B6, proven by the existing tests unchanged.

## Intent

- Goal: a trial result that looks better only because the patch made labelled cases unscorable, or because the judge behind the metric is not validated, can no longer lead to a draft pull request.
- In scope: a new closed verdict for grader trials with unscorable cases and every reader of the verdict (open, loop, funnel, texts); a refusal of judge-graded first-pass-yield trials; the default target on a judged gate; spec edits (PCI-B11 narrowed, a new trial-targets spec, pointers in PRP-B19 and PRP-B20); one change note; tests.
- Out of scope: how a person relabels; the case set itself (#598, #599, #600); how a judge becomes `reliable` or `accepted`; the watch of PRP-B9; any new decision record.
- Assumptions:
  - A1: the record `paired-trial-on-a-fixed-case-set` is `proposed` (its Status row), so no accepted record states PCI-B11 or PRP-B19 and the task's stop condition does not fire. If wrong: the run must stop and ask the owner.
  - A2: the verdict word `not_comparable` and the reason `unscorable_cases` are new and the trial record keeps its pairs and `unscorable` as the base writes them. If wrong: the record shape needs a spec row of its own.
  - A3: `first_pass_yield` with no unit named counts every gate, so it is judged when any gate has a judge (the task's proposed design, not binding). If wrong: the refusal is too wide or too narrow for such trials.
  - A4: the task's must-fail proof on the base is argued from the base code in the report, not run. If wrong: none inside the run.

## Existing documents

- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B18 (trial record, targets), PRP-B19 (decision rule, three words), PRP-B6 (table), PRP-B20 (judge-graded targets need a reliable judge; names `gate_pass`, `criterion_met`, `outcome_met` only), PRP-B25 (result comment), PRP-B8. At the size limit (54 bytes free).
- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`: PCI-B9 (list), PCI-B10 (show), PCI-B11 (a listed case is not counted; the decision is the pairs' alone: narrowed by AC 1), PCI-B15 (reason words), PCI-B16 (published text), PCI-B17 (loop report).
- `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md`: `reliable`. `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: `accepted`.
- `plugins/tempergraph/docs/adr/paired-trial-on-a-fixed-case-set.adr.md`: status proposed, so not an accepted record.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural (EWB).

## Architectural behaviours

- EWB-B2: meets. The criteria name only engine verbs (`evals bar`, `labels grades`), metrics and words, no workflow identifier; fixtures are engine fixtures.
- EWB-B6: meets. The task states a generic mechanism for any workflow.
- EWB-B7: meets. Nothing in the task is for one workflow only.

## Uncertainties

- U1 terms: what makes a gate "have a judge" for a trial whose proposal names no unit (`first_pass_yield` with no unit counts every gate)? Shapes the written rule for the refusal (AC 3) and the default (AC 4). Route: code
- U2 existing behaviour: which readers of the verdict beyond those the task lists (`trials.py`, `proposals.py`, `autonomy.py`, `loop_report.py`, `cli/improve.py`) treat unknown words as better or worse (watch, backlog, report)? Shapes which behaviours name the new word (AC 1). Route: code
- U3 life cycle: how a stored trial or proposal record with no new word, or a `shown_better` record that lists unscorable cases from earlier trials, is read after the change? Detail of the upgrade of old records. Route: plan
- U4 failures: the exact refusal wording of AC 3 (which condition fails when both fail). Detail of the message. Route: plan

## Gaps

- G1 spec update: the verdict of a grader trial that lists unscorable cases (`not_comparable`, reason `unscorable_cases`), its readers and its published texts. Owner: `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B11 says the decision is the pairs' alone; PCI-B16, PCI-B17 state the count only). Searched `docs/specs/` for "not_comparable", "unscorable_cases": nothing. Findable
- G2 spec gap: the target of a trial on first-pass yield of a gate that has a judge needs an accepted and reliable judge, and the default target on a judged gate is `run_cost`. Owner: a new trial-targets spec, with pointers in PRP-B19 and PRP-B20 (PRP-B20 states only `gate_pass`, `criterion_met`, `outcome_met`, and `improvement-proposals.spec.md` has no room). Searched `docs/specs/` for "first_pass_yield", "judged", "accepted": only PRP-B18's target list and PRP-B20. Findable
- G3 existing behaviour: the default target of a trial started with no target (`first_pass_yield(unit)` when the proposal names a unit, else `run_cost`; `label_agreement` for a grader proposal) and the check that a judge-graded target needs a `reliable` and `accepted` judge. The code does it in `improve/trials.py` and no spec states it. Owner: the same new trial-targets spec. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
