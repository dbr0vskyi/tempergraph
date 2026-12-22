# Triage: jm1

## Task

`batch-queue/tasks/jm1-how-a-judge-behaves-is-counted-from-ordinary-runs-and-its-faults-become-named-findings.md`: count how each judge behaves from ordinary run records at no model cost, keep every grade's reason and place and both passes of a re-read, and turn a judge's repeatable faults into findings that name the gate and criterion.

## Acceptance criteria

1. Every grade keeps its reason: for every criterion a judge grades other than met or not applicable, of any severity, the judgement record keeps the evidence, place and fix the judge gave, under the same privacy rules as a blocker's today; `why --full` and `status --detail` show them. A pause never shows a non-met grade without its reason when the judge gave one, and says "the judge gave none" when it gave none.
2. Both passes are kept: when a re-read replaces a first grade, the first grade is kept in the record beside the final one, marked as replaced.
3. A table per judged gate and criterion is computed from run records alone, with no model call, over a stated window: how often it was graded and with which statuses; how often its grade could not be verified or was partial; how often it paused a run for an unread place; how often a re-read changed its status; how often a non-met grade of it was followed, with no change to the files it names, by a met grade at the next attempt (a flip); how often the answer at a pause it caused was recorded with the reason "judge error"; and how often a later gate or a recorded post-pass defect contradicted a met grade of it, where such records exist. Each figure carries its count and its denominator; a figure with too few cases says so and shows no percentage.
4. The table is read with one verb in a few seconds on a store of this size, largest fault share first, and the loop report shows per workflow the three criteria with the largest share beside its existing figures. It is labelled as a count from runs, not a calibration: it does not change what `evals bar` says of a judge, and the texts say so.
5. Named findings: a pause for an unread place, a grade that could not be verified, a blocker repeated across visits and a flip each give a finding whose cause names the gate and the criterion id, with a fingerprint equal across threads for the same workflow, gate, criterion and fault word. For these program-decided causes the finding is attributed by the program: no model answer is asked and none can set it aside.
6. Which side is at fault is not guessed: a repeated blocker's finding carries what a program can tell (the same blocker text digest on both visits; whether the files it names changed between the visits; whether the answer at the pause was recorded as a fault of the request, the judge or the step) and no more; the cluster shows these counts so that a person or a cause analysis can tell a criterion's fault from a step's.
7. Existing findings, fingerprints, filed issues and their fix records keep working: a fingerprint that existed before still matches its issue, and the new named findings do not file a second issue for a cluster already filed under the catch-all cause (the spec states the rule that links them).
8. Nothing here files more by itself than the existing caps allow, and no text of a judge's evidence leaves the state root in an issue, a report sent upstream or a cluster name: ids, closed words, counts and digests only. A canary test proves it.
9. Every behaviour has a spec behaviour with an acceptance criterion a test can decide and a test that fails at the base; no test starts a live model session, calls a code host or pins a fixed change note id.

## Intent

- Goal: an unreliable judge is measured by the loop from the runs already paid for and surfaced as findings that name the criterion, so a person does not have to notice it.
- In scope: keeping the reason, place and fix of every non-met grade and the first pass of a re-read; a model-free table per gate and criterion with a stated window; one read verb and a top-three line in the loop report; program-attributed named findings for four faults with a stable fingerprint; the repeated-blocker facts; compatibility with existing fingerprints, issues and fix records; the privacy canary; spec behaviours, tests and one `added` change note in `0.13.0.json`.
- Out of scope: calibration, scoring, replay and labels; changing any judge brief or criterion; proposing or trying a change from the findings; recording defects found after a run passed (criterion 3 only reads them where they exist); changing any gate's routing or any judge's verdict; any change of what `evals bar` says.
- Assumptions:
  - A1: the engine stays generic: no workflow, unit or criterion of a package is named in source or tests (EWB-B2). If wrong: the suite's boundary check fails and the work moves into a package.
  - A2: "the window" is a count or a time span chosen by the design and printed with the table. If wrong: the table's stated window is rewritten.
  - A3: the fault share ordering is the share of a criterion's grades that are faults (unverifiable, partial, unread-place pause, changed by re-read, flip, judge-error answer, contradicted). If wrong: the ordering and the loop report line change.
  - A4: the change note is written at the base's next free id of kind `added`. If wrong: the note is renumbered.

## Existing documents

- `plugins/tempergraph/docs/specs/gate-judgement-files.spec.md`: GJF-B1 says a run keeps each blocking judgement; GJF-B3, GJF-B4 and GJF-B5 cover what a file names, the scrubbing and the index. Only blockers are kept today.
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md`: JDG-B17 to JDG-B25 and JDG-B29 cover the re-read, the verdict from the re-read alone and what the judgement record holds. They do not keep the first pass.
- `plugins/tempergraph/docs/specs/judge-unopened-places.spec.md`: JUO-B4 to JUO-B10 cover grades that rest on unopened places and the pause for them.
- `plugins/tempergraph/docs/specs/judge-block-place.spec.md`: JBP-B6 holds the place of a blocker only.
- `plugins/tempergraph/docs/specs/repeated-block-pause.spec.md`: RBP-B1 to RBP-B7 cover the repeated block pause and what it names.
- `plugins/tempergraph/docs/specs/friction-causes.spec.md`: FRC-B11, FRC-B18 and FRC-B19 cover a pause after a retry, causes reading no finding text and the judge block as the unit's fault. It has no cause that names a criterion for an unread-place pause.
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`: FFD-B1, FFD-B2 and FFD-B17 cover attribution by a model answer and the failing-thing rule.
- `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md`: FBK-B11 and FBK-B3 cover the reliability figures and grades from labels.
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: JCL-B15 and JCL-B16 cover the figures and the acceptance bar that this task must not change.
- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md`: LRF-B1 to LRF-B23 cover declared fields, closed words and the types a report may carry.
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md` and `plugins/tempergraph/docs/specs/filed-finding-recurrence.spec.md`: the caps and the fingerprint's fix records.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural; the engine names no workflow.

## Architectural behaviours

- EWB-B2: meets. The table, the causes and the findings take gate and criterion ids from the records at run time and name no package identifier.
- EWB-B6: meets. The need is built as a general engine capability stated without a workflow.

## Uncertainties

- U1 limits: which window does the table state by default, and how many cases are too few to show a percentage? Shapes the behaviours that state the window and the threshold. Route: docs
- U2 names: what is the read verb's name and where does it sit among the CLI verbs (a new verb, or a mode of an existing report)? Shapes the CLI behaviour and the help spec. Route: code
- U3 terms: "fault share", "flip", "the files it names" and "a later gate contradicted a met grade" have no definition in a spec. Shapes the table's behaviours and the finding's fault word. Route: code
- U4 existing behaviour: does an accepted decision record cover judgement evidence kept as blockers only, or the catch-all cause, such that a criterion contradicts it? Candidates to read: `a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md`, which names a judge_error-answered pause. The start note says the run stops and asks if so. Shapes whether a new record is written beside or in place of it. Route: docs
- U5 data: which records hold "the answer at a pause it caused was recorded with the reason judge error", and are records old enough to lack it? Shapes how a figure with no records reads. Route: code
- U6 life cycle: how do the existing 4,723 judgement records, which hold blockers only, read after the change (no first pass, no non-blocker reason)? Shapes the "judge gave none" wording against "not kept". Route: code
- U7 side effects: how does the new named finding link to a cluster already filed under the catch-all cause (criterion 7: "the spec states the rule")? Shapes a new linking behaviour in the filing specs. Route: code
- U8 failures: what does a pause show for a grade whose record predates the change? Detail of the wording. Route: plan

## Gaps

- G1 spec update: judgement records keep the evidence, place and fix of every non-met grade of any severity, and the first pass of a re-read marked as replaced. Owner `plugins/tempergraph/docs/specs/gate-judgement-files.spec.md`; GJF-B1 says blockers only. Searched `docs/specs/` for "blocking judgement", "first grade", "replaced" and found no behaviour for either. Findable
- G2 spec gap: a model-free table of a judge's behaviour per gate and criterion over a window, with counts, denominators and a too-few-cases rule. Owner `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md` as a new capability beside FBK-B11, or a new spec for the table. Searched for "flip", "fault share", "window", "denominator", "from runs": only label-based figures. Findable
- G3 spec gap: the verb that reads the table and the loop report's per-workflow top-three line, labelled as a count and not a calibration. Owner `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` for the line and `plugins/tempergraph/docs/specs/judge-calibration.spec.md` for the "does not change `evals bar`" rule. Searched for "largest share", "count from runs": nothing. Findable
- G4 spec update: a pause shows each non-met grade's reason or says the judge gave none; `why --full` and `status --detail` show them. Owner `plugins/tempergraph/docs/specs/judge-unopened-places.spec.md` for the pause and `plugins/tempergraph/docs/specs/gate-judgement-files.spec.md` for the files. JUO-B7 lists only the unopened files. Searched `plugins/tempergraph/docs/specs/` for "judge gave none" and "gave none": nothing, so no spec states the wording for a grade with no reason. Findable
- G5 spec gap: program-decided causes that name the gate and criterion id, with a fingerprint equal across threads for workflow, gate, criterion and fault word, and attribution by the program with no model answer. Owner `plugins/tempergraph/docs/specs/friction-causes.spec.md`, with the attribution rule in `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`. FFD-B1 and FFD-B2 let a model answer set a finding aside; FFD-B17 needs a failing thing at one unit. Searched for "fault word", "program-decided", "attributed by the program": nothing. Findable
- G6 spec gap: the facts a repeated blocker's finding carries (same digest on both visits, the files it names changed or not, the answer's recorded fault side) and the cluster's counts of them. Owner `plugins/tempergraph/docs/specs/repeated-block-pause.spec.md` for the facts and `plugins/tempergraph/docs/specs/cause-analysis.spec.md` for the cluster. JDG-B29 holds a digest per blocker only. Searched `plugins/tempergraph/docs/specs/` for "same blocker" and "blocker text": nothing states a same-digest-on-both-visits or files-changed-between-visits fact. Findable
- G7 spec gap: a new named finding is linked to a cluster filed under the catch-all cause so that no second issue is filed, and an earlier fingerprint still matches its issue. Owner `plugins/tempergraph/docs/specs/filed-finding-recurrence.spec.md`. Searched for "catch-all", "already filed": nothing. Findable
- G8 spec gap: no text of a judge's evidence leaves the state root in an issue, a report sent upstream or a cluster name, proved by a canary. Owner `plugins/tempergraph/docs/specs/loop-issue-text.spec.md` for the issue text and cluster names, with `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` LRF-B7 for closed words. Searched `plugins/tempergraph/docs/specs/` for "canary": hits cover calibration fixtures, caller provenance, cause comments and sinks (SEC-B2), none a judge's evidence in an issue, report or cluster name. Findable
- G9 existing behaviour: a warning criterion keeps only its text and status in `run/judging.py`, and UNVERIFIABLE and PARTIAL grades become an escalation with a catch-all cause in `improve/causes.py`; no spec states it. Owner `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` and `plugins/tempergraph/docs/specs/friction-causes.spec.md`. Searched for "UNVERIFIABLE", "PARTIAL", "escalation": no behaviour states the cause. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
