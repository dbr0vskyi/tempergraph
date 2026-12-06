# Triage: j1a

## Task

`batch-queue/tasks/j1a-case-from-a-judged-visit.md` (issue #446, slice 1 of `j1`): build a calibration case from a judged visit of a finished thread with no hand copying, let text of the project enter a package only as a neutral rewrite, and let a case declare what each judged blocker reaches so the required `out_of_reach` variant can be built. Engine work, generic, proven with engine fixture workflows. This run came back to triage: the outcome found criterion 4 achieved only in part (see U8 and G8).

## Acceptance criteria

1. For a finished thread and one judged visit of a gate (a unit and an attempt), one verb builds under the state root, with no model call, what the gate's judge was given at that visit: the workspace at the commit the judge graded, the subject, the references with their keys, the recorded check result and the criteria digest, with the origin as ids only. It writes nothing in a package, no label and no score. It takes any judged visit, a harvest candidate or not. An engine fixture thread with two visits of one gate proves that the judge's input rebuilt from each draft has the subject, reference keys and criteria digests recorded at that visit.
2. `evals harvest` also lists a trip back: a judged attempt whose gate proceeded and which a later gate of the same thread sent the run back to or past. The candidate names the later gate's unit and attempt and its kind; it holds no text and writes no label, and every reliability figure is unchanged by it (FBK-B11). Where the record that sent the run back, a person's label or an escape names criteria, the candidate suggests a status for those criteria only; otherwise it says that no criterion is named and suggests none.
3. A case from a real visit enters a package through one verb only, and only as a rewrite. The verb refuses with exit 2 and writes nothing while a file of the offered fixture holds a line of the thread's request, of a step's account, of a person's answer or feedback, or of a review read for the thread. The refusal names the file and the line number and prints none of the text. The case it writes records provenance `harvested` and its origin as ids. A fixture thread whose request, account and feedback each carry a canary proves it: the canary is in no file of the package and in no output of the verb, before and after the case is added.
4. A case can declare, for a judged blocker, the reference that blocker depends on, through a verb that makes no model call and refuses an id that is no judged blocker of the gate and a key the fixture's references do not hold. With the declaration the `out_of_reach` variant is built, with the same digest on two builds, and scored; without one `evals bar` names the cases that lack it under the cases still needed. Declaring it makes no label stale. A draft of criterion 1 carries the declaration wherever the gate's own declaration of what a criterion reads settles it.
5. A case built, added or given a reach declaration this way is `candidate` and `holdout` with no label; none of these verbs moves a case to `tune`, changes a reviewer or writes a score; the suggested statuses of a candidate are never read as labels. A fixture gate with one reviewed case and one new case proves that the reviewed case's state, split, labels and reviewers are byte-equal before and after.

## Intent

- Goal: a person calibrating a gate's judge gets real cases from real runs through verbs, not by assembling fixtures by hand, without project text entering a workflow package, and every gate can reach the `out_of_reach` variant the bar requires, with `evals bar` saying which cases still lack a declaration.
- In scope: a verb that rebuilds a judge's input for one visit under the state root; trip backs as harvest candidates; one verb that adds a rewritten case to a package with a verbatim-text refusal; a verb that declares a blocker's reference (reach); `evals bar` naming the cases that lack a reach; specs, evals skill and tests for these; engine-generic, fixture workflows only.
- Out of scope: proposed labels and bulk confirmation (`j1b`, #447); defects no criterion covers (`j1c`, #448); writing the rewrite with a model; workflow cases from merged changes (#182); labelling example workflows (#34); the bar's numbers; any case, label or score of a workflow package; version numbers, stamps and change-note ids (assigned at merge).
- Assumptions:
  - A1: the commit a judge graded is recoverable from the run log (session start commit and unit commit). If wrong: criterion 1 cannot build for some visits and the verb must say so (CCI-B4 does); a run-log field may have to be added, widening the change.
  - A2: the line comparison of criterion 3 is a floor against verbatim copies after trimming, with a minimum line length, not a proof of neutrality. If wrong: the refusal rule is stated differently and the spec text changes.
  - A3: the `reach` declaration lives in `case.json` outside the fixture digest. If wrong: declaring it would make a case stale, contradicting criterion 4.
  - A4: the task's "Proposed design" is not binding; verb names are discovery's to choose. If wrong: a name the task fixes is changed late, and specs, skill text and tests are renamed.
  - A5: the decision record `judge-robustness-by-metamorphic-variants` is read as standing; no criterion contradicts it. If wrong: a conflict decision would be needed.
  - A6: "without one `evals bar` names the cases that lack it" holds whenever a gate has reviewed holdout cases, scored or not, because the criterion states no condition. If wrong: the weaker reading (only once the rule `variant out_of_reach scored` fails, JCL-B21 today) is enough and G8 closes with no change.

## Existing documents

- `plugins/tempergraph/docs/specs/calibration-case-intake.spec.md`: CCI-B1 to CCI-B13 and CCI-AC1 to CCI-AC10 state the draft, the refusals, the rewrite check, the reach verb and the byte-equal reviewed case (criteria 1, 3, 4 and 5)
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: JCL-B9 fields, JCL-B11/B4 holdout and tune, JCL-B12 stale, JCL-B13 variants, JCL-B16 requires `out_of_reach`, JCL-B18 `evals bar`, JCL-B19 the variant from a reach, JCL-B20 the rule `variant out_of_reach scored`, JCL-B21 the cases still needed name cases without a reach (only once that rule fails), JCL-B22 a gate that declares no reference, JCL-AC10 and JCL-AC11
- `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md`: LIF-B14 label-disagreement harvest, LIF-B17 escapes, LIF-B23 a trip back is a harvest candidate, LIF-AC17
- `plugins/tempergraph/docs/specs/run-options.spec.md`: ROP-B20 the verbs' options, ROP-AC18
- `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md` (FBK-B9, B11, B15) and `security.spec.md` (SEC-B9): constraints that stay
- `plugins/tempergraph/docs/adr/judge-robustness-by-metamorphic-variants.adr.md`, `judges-accepted-on-labelled-error-rates`, `calibration-cases-split-tune-and-holdout`, `the-engine-names-no-workflow`
- Code read: `improve/calibration.py` `needed` (line 1021) adds the cases that lack a reach only under `any(f.startswith("variant out_of_reach scored") for f in st.failing)` (line 1026); that rule exists only after a score. The code report records this as an open finding.

No spec is marked `Kind: architecture`, so there is no `Architectural behaviours` section.

## Uncertainties

- U1 terms: does the workspace of a fixture count as "text of the project" (D39 rule 1) for the refusal of criterion 3? Shapes which files the verb compares and what the spec says about a workspace. Route: owner
- U2 existing behaviour: a gate none of whose judged blockers depends on a reference can never build `out_of_reach`, yet JCL-B16 requires the variant. Shapes whether the bar changes or such a gate is exempt; lowering the bar needs the owner. Route: owner
- U3 data: where the fixture built from a visit lies (part of the harvest candidate or beside it) and what it holds beyond what LIF-B14 lists. Shapes LIF-B14 wording and criterion 1. Route: docs
- U4 existing behaviour: are the graded commit, session start commit and unit commit recorded in the run log for every judged visit, and what does the verb do where they are not? Shapes criterion 1's failure behaviour. Route: code
- U5 existing behaviour: how a trip back is read from gate records (PROCEED of unit A, later BACK whose target is A or before; the gate record carries a null attempt), and what the "kind" of the later gate's record is. Shapes the candidate's fields. Route: code
- U6 limits: the minimum line length and trim rule of the verbatim comparison; criterion 3 gives none, so two readers would measure "a line of the request" differently. Shapes the refusal rule the spec must state with a number. Route: docs
- U7 names: the names of the verbs (visit rebuild, add case, reach declaration) and their options. Detail of the CLI surface. Route: plan
- U8 existing behaviour: criterion 4 says that "without one `evals bar` names the cases that lack it under the cases still needed", with no condition on a score. Two readers measure it differently: JCL-B21 and `needed` list the cases only once a score exists and the rule `variant out_of_reach scored` fails, so a gate with reviewed cases and no score gets "write reviewed cases and run `evals score`" and no list. Shapes JCL-B21's condition and the code of `needed`. Route: docs

## Gaps

- G1 spec gap: rebuilding the input of a judge at one judged visit under the state root. Owner: `calibration-case-intake.spec.md`. Covered by CCI-B1 and CCI-AC1
- G2 spec update: a trip back as a harvest candidate with suggested statuses only for named criteria. Owner: `lifecycle-and-evals.spec.md`. Covered by LIF-B23 and LIF-AC17
- G3 spec gap: adding a rewritten case to a package through one verb with a refusal on verbatim project text and a `harvested` provenance with ids-only origin. Owner: `calibration-case-intake.spec.md`. Covered by CCI-B6 and CCI-AC5
- G4 spec update: the `reach` field and its declaration verb. Owner: `calibration-case-intake.spec.md`. Covered by CCI-B10 and CCI-AC9
- G5 existing behaviour: the `out_of_reach` variant built only from `reach`, and the failing rule `variant out_of_reach scored` for a case without one. Owner: `judge-calibration.spec.md`. Covered by JCL-B20 and JCL-AC11
- G6 spec update: the new verbs never set `tune`, change a reviewer or write a score, and a reach declaration makes no label stale. Owner: `calibration-case-intake.spec.md`. Covered by CCI-B13 and CCI-AC10
- G7 spec update: the verbs in the CLI surface. Owner: `run-options.spec.md`. Covered by ROP-B20 and ROP-AC18
- G8 spec update: `evals bar` names the cases that lack a reach before any score. Owner: `judge-calibration.spec.md`; JCL-B21 states the listing only for a gate where the rule `variant out_of_reach scored` already fails, which needs a score, so it states criterion 4 only in part; searched `docs/specs/` for "lack a reach", "without a reach", "cases still needed": JCL-B21, JCL-B22, JCL-AC11 only. Findable

## Owner decisions

- U1: Does the workspace of a fixture count as project text that the refusal of criterion 3 compares?
  - Options: a) no: compare request, account, feedback and reviews only; the workspace is the rewriter's to reduce; b) yes: also compare workspace files against the thread's workspace
  - Default: a
  - If wrong: a workspace copied verbatim from a project enters a package; fixed by adding the comparison later

- U2: A gate with no judged blocker that depends on a reference cannot build `out_of_reach`, and JCL-B16 requires it. What does the bar do for such a gate?
  - Options: a) keep JCL-B16 as it is: the gate stays `below_bar` until a blocker declares a reference, and the cases still needed say so; b) exempt such a gate from the `out_of_reach` requirement (changes the bar and the record `judges-accepted-on-labelled-error-rates`)
  - Default: a
  - If wrong: a gate whose blockers read no reference can never be accepted until the owner changes the bar

## Route

- Deliver: code
- Route: discovery
