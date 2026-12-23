# Evidence about a judge counts by its kind, and a person is optional when real runs exist

Stands beside [`graduate-a-workflow-from-local-to-pipeline-by-measured-criteria`](graduate-a-workflow-from-local-to-pipeline-by-measured-criteria.adr.md); this record changes one of its rules: the `pipeline` stage asks for no agreement with a person's labels.

| | |
|---|---|
| Status | proposed |
| Date | 2026-12-23 |
| Authors | Claude (discovery step of a temperspec run) |
| Supersedes | [`judges-accepted-on-labelled-error-rates`](judges-accepted-on-labelled-error-rates.adr.md) |

## Context

This record replaces [`judges-accepted-on-labelled-error-rates`](judges-accepted-on-labelled-error-rates.adr.md) whole: that record says "Labels come only from people and facts", which the new rule changes, so what still holds is restated here. It does not replace the record it stands beside, whose other rules hold.

The owner decided on 2026-12-23, answering "May facts and agent-made decisions count toward a judge's measured state, with a person's confirmation needed only for the strictest stage, or not at all?": "Allow, person is optional in case we have real runs".

Where an operating agent answers every pause, every derived label has the source `agent` and counts in no figure, so no judge leaves `unmeasured` and no workflow reaches `stable`. No shipped case holds a person's label.

## Current state

- A label's `source` is `person` only for an answer a person decided, else `agent` or `fact` (FBK-B8; `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` lines 70-71).
- The figures count only rows of `source` `person` or `fact` (`plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` line 243).
- A score reads only `reviewed` cases, those a person labelled on every criterion (JCL-B23; `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` lines 218-231).
- A gate is `provisional` above a `synthetic_share` of 0.5, else `accepted`; `stable` and the promotion check read `accepted` (JCL-B17, LIF-B6, PRO-B9).
- The record of the stages asks at `pipeline` for agreement with a person's labels (its criteria table and C4), and the promotion check reads the grade `reliable` there (PRO-B9).
- An audit of one machine's records on 2026-12-23 found 78 derived labels, all of source `agent`, and every judged gate `unmeasured` (the task of this change).

## Forces

- C1 (constraint): A person's label is welcome and required nowhere when real runs exist. Source: the owner's decision of 2026-12-23, quoted in Context
- C2 (constraint): An agent writes no label as a person, confirms no sheet and never makes a judge look right by approving its own passes. Source: PRV-B14, LPC-B13 and criterion 5 of the task file
- C3 (constraint): A label holds ids, closed words, verdicts, counts and digests only. Source: SEC-B9
- C4 (constraint): The numbers of the acceptance bar and the half limit stay as the specs state them, and acceptance never changes a verdict. Source: JCL-B16, JCL-B17
- F1: A judge can be measured from what runs show while an agent answers every pause.
- F2: Evidence that says a judge was right rests on more than silence or one model's word.
- F3: A reader sees how much of every figure rests on each source.
- F4: A person's decision counts whenever it exists.
- F5: Few new fields, states and parameters.
- F6: What no evidence can see is said, not hidden.

## Options considered

### A. A person required, as the replaced record states

How it works: labels come from people and facts only, and a case counts only when a person labelled every criterion.
For: F2, F5. Against: breaks C1; F1.

### B. Evidence counted by kind, a person optional when real runs exist

How it works: each label holds a kind and a decider and figures show the counts per kind; a pass is confirmed by surviving a window and a block by the next attempt fixing what it named; a built case's recorded answer counts by construction; known-bad run judgements count in the half limit.
For: F1, F2, F3, F4, F6. Against: F5, two fields on a label, a built-answer record with its verb, one window and new counting rules.

### C. Agent outcomes counted as a person's

How it works: `source=agent` is read as `person`, with no kinds.
For: F1, F5. Against: breaks C2; F2, F3.

### D. No measurement

How it works: no grade and no acceptance state, every judge trusted or none.
For: F5. Against: breaks C4; F2, F3, F6.

## Decision

We will take option B. What still holds of the replaced record is restated.

- A judge binding is accepted on a class-balanced gold set by two rates per criterion finding, the catch rate on known-bad and the clean rate on known-good findings, each on its Wilson 95 % lower bound, with bars on flips under repeats and on robustness variants ([JCL-B16](../specs/judge-calibration.spec.md)). Acceptance licenses trust elsewhere and never changes a verdict.
- A judge never writes a gold label. Labels come from people, facts, agents, recorded defects and construction, each under its own kind ([JEV-B1](../specs/judge-evidence.spec.md)).
- A person's label or decision about a judgement counts whenever it exists and is required nowhere: `reliable`, `accepted` and the `pipeline` stage are reachable without one ([JEV-B9](../specs/judge-evidence.spec.md), [PRO-B9](../specs/promotion-check.spec.md)).
- From run judgements, a judge looks right only after its pass survived a window, its block was fixed by the next attempt or a person agreed, and an agent's say-so about a judgement counts only against it ([JEV-B4](../specs/judge-evidence.spec.md), [JEV-B6](../specs/judge-evidence.spec.md), [JEV-B8](../specs/judge-evidence.spec.md)). A grade that flips with nothing changed counts against it ([JEV-B7](../specs/judge-evidence.spec.md), [JEV-B18](../specs/judge-evidence.spec.md)).
- A built case's recorded answer counts by construction while its fixture and criterion are unchanged and its reason holds a path of the fixture ([JCL-B29](../specs/built-calibration-cases.spec.md), [JEV-B10](../specs/judge-evidence.spec.md)). At most half of the known-bad evidence may be built cases, so a gate measured only on built cases stays `provisional` and does not satisfy `stable` ([JCL-B15](../specs/judge-calibration.spec.md)).
- Every miss rate from runs is printed as a lower bound ([JEV-B12](../specs/judge-evidence.spec.md)).
- Each number of the grade, the window and the half limit is a named parameter with a default, no data behind it and a sentence of why ([FBK-B19](../specs/feedback-and-judge-reliability.spec.md), [JEV-B11](../specs/judge-evidence.spec.md), [JCL-B30](../specs/built-calibration-cases.spec.md)).

The owner's decision is the sentence quoted in Context and nothing else: the numbers (the 14-day window, the minimums of the grade, the half limit kept as it was), the conditions of a built answer, the reading of a case whose fixture changed and every rule of what confirms or contradicts a judgement are this design's, set by the run that wrote it, and each stays a default with no data behind it until measured.

Given up: the rule that only a person's label can stand for a case, and the strict stage that a person confirms.

## Decision rationale

- C1 is met: grade and state need no label of a person.
- C2 is met: an agent's say-so about a judgement counts only against a judge, and who may write a label as a person is unchanged.
- C3 is met: a ledger row's new fields hold closed words; a built answer's reason is text of the package, as a case label's is.
- C4 is met: the bar's numbers and JCL-B17 are unchanged.
- F1, F3, F4 and F6 are met by counting facts, defects, agents and built cases side by side, by the optional person, and by the lower bound with the counts of independent evidence.
- F2 is met in part, since survival is silence, so the bound is printed.
- F5 is given up in part, as option B says.

## Consequences

- A gate can leave `unmeasured` and a workflow can reach `stable` while an agent answers every pause.
- A grade can rest on evidence in which no person took part, and says so.
- A built answer is a record of its own; the author's `seed` expectation stays free to edit and counts in no score.
- The run part of the built share is read from the ledger of the state root that reads the state, so a gate measured on built cases alone is `provisional` where that ledger holds no known-bad run judgement for the binding, although its score travels with the package.

## Risks

- A pass that nobody checks is confirmed by silence. Limited by: the known-bad minimum, the live score and the printed lower bound. Noticed by: a defect recorded against a confirmed pass of a `reliable` binding.
- A built answer is wrong, or an agent fits its answers to the judge, and no person looks. Limited by: the digests, the half limit and the decider kept on each answer. Noticed by: `disagree` labels from runs on a gate whose built cases all pass.
- An agent records a wrong defect or send-back and lowers a grade. Limited by: the counts per kind. Noticed by: `agent_outcome` `disagree` counts far above `person_outcome` ones.

## Assumptions

- A1: Fourteen days are long enough for a send-back, a rerun or a defect to appear. Check: the age of those labels after a pass in a ledger. If wrong: grades are too high.
- A2: Agent-recorded send-backs and defects are right often enough to count as `disagree`. Check: compare with a person's labels where both exist. If wrong: grades are lower than the judge earns.
- A3: What the next attempt alone changed can be told apart, from the run's records or from a digest the build adds, and compared with the files a blocker named (JBP-B6). Check: SRV-B34 counts a judge's changed paths from the entry of its visit, so a retry's count also holds the earlier attempt's files. If wrong: a block whose named file only an earlier attempt changed is counted as confirmed.
- A4: A defect found after a run passed is recorded by work outside this record, which names it as a kind only. Check: a spec for it is on the base branch. If wrong: defects count nothing.

## Revisit when

A binding graded `reliable` with no label of a person has a defect recorded against a pass counted as confirmed
Fewer than half of the passes counted as confirmed in a ledger are still uncontradicted after a second window
