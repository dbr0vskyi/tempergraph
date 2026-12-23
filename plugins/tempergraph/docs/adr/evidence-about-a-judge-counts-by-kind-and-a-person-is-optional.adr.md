# Evidence about a judge counts by its kind, and a person is optional when real runs exist

## Context

This record replaces [`judges-accepted-on-labelled-error-rates`](judges-accepted-on-labelled-error-rates.adr.md) whole. That record accepts a judge on two error rates over a gold set and says "Labels come only from people and facts". The new rule changes that part, so the decision is restated here with what still holds.

The owner decided on 2026-12-23, answering "May facts and agent-made decisions count toward a judge's measured state, with a person's confirmation needed only for the strictest stage, or not at all?": "Allow, person is optional in case we have real runs".

Where an operating agent answers every pause, every derived label has the source `agent` and counts in no figure, and no shipped case holds a person's label. No judge leaves `unmeasured`, so no workflow reaches `stable`.

## Current state

- A label's `source` is `person` only for an answer a person decided, `agent` for an agent's own answer and `fact` for a derived fact (FBK-B8; `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` lines 70-71, 159; `plugins/tempergraph/engine/src/tempergraph/observe/labels.py` line 82).
- The figures keep only rows of `source` `person` or `fact`, so an agent's label counts in no figure (FBK-B11, FBK-B2; `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` line 243).
- The grade rule asks for 20 labels, a false pass rate of at most 0.15, 5 known-bad judgements, a label in 30 days and a passing live score (FBK-B12; `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` lines 271-293).
- A case is `reviewed` only when a person labelled every criterion, and a proposed label counts nowhere (JCL-B23, LPC-B3; `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` lines 322-332).
- A gate is `provisional` when `synthetic_share` is above 0.5 and `accepted` otherwise; `stable` and the promotion check read `accepted` (JCL-B17, LIF-B6, PRO-B9; `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` lines 61, 930-931).
- The replaced record says "Labels come only from people and facts; another judge never supplies one" and that no gate is accepted until someone writes or harvests 20 known-bad findings (`plugins/tempergraph/docs/adr/judges-accepted-on-labelled-error-rates.adr.md` lines 16, 41).
- An audit of one machine's records on 2026-12-23 found 78 derived labels, all of source `agent`, every judged gate `unmeasured`, and shipped cases built with a known answer holding no person's label (`batch-queue/tasks/ev1-evidence-about-a-judge-counts-by-kind-and-a-person-is-optional-when-real-runs-exist.md` lines 9-16).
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
For: F2, F5. Against: breaks C1; F1, no judge leaves `unmeasured` while an agent answers the pauses.

### B. Evidence counted by kind, a person optional when real runs exist

How it works: every label holds one of five kinds and a decider; every figure shows the counts per kind; a pass is confirmed by surviving a window, a block by the next attempt fixing what it named; an agent's `agree` counts only through confirmation; a built case's answer counts by construction under model-free conditions; real-run known-bad judgements count beside case findings in the half limit.
For: F1, F2, F3, F4, F6. Against: F5, two fields on a label, one parameter and one counting rule are new.

### C. Agent outcomes counted as a person's

How it works: `source=agent` is read as `person`, with no kinds.
For: F1, F5. Against: breaks C2; F2, F3.

### D. No measurement

How it works: no grade and no acceptance state, every judge trusted or none.
For: F5. Against: breaks C4, acceptance would license nothing; F2, F3, F6.

## Decision

We will take option B. The parts of the replaced record that still hold are restated.

- A judge binding is accepted on two error rates computed per criterion finding, the catch rate on known-bad findings and the clean rate on known-good findings, each judged on its Wilson 95 % lower bound, with bars on the flip rate under repeats and on robustness variants ([JCL-B16](../specs/judge-calibration.spec.md)). Acceptance licenses trust elsewhere and never changes a verdict.
- A judge never writes a gold label. Labels come from people, facts, agents, recorded defects and construction, each shown under its own kind ([JEV-B1](../specs/judge-evidence.spec.md)).
- A person's label or decision counts whenever it exists and is required nowhere. `reliable` and `accepted` are reachable from real-run evidence and built cases alone ([JEV-B9](../specs/judge-evidence.spec.md)).
- An agent's say-so never makes a judge look right: an `agree` of an agent counts only after the pass survived its window or the block was fixed ([JEV-B4](../specs/judge-evidence.spec.md), [JEV-B6](../specs/judge-evidence.spec.md), [JEV-B8](../specs/judge-evidence.spec.md)).
- The answer a built case was built with counts by construction when its fixture and criterion are unchanged, its reason names a path of the fixture and its split is kept ([JEV-B10](../specs/judge-evidence.spec.md)). At most half of the known-bad evidence may be built cases, so a gate measured only on built cases stays `provisional` and does not satisfy `stable` ([JCL-B15](../specs/judge-calibration.spec.md)).
- Every miss rate from real runs is printed as a lower bound ([JEV-B12](../specs/judge-evidence.spec.md)).
- Every parameter is a default with no data behind it (`default_no_data`, IMD-B23), with one sentence of why:
  - `reliability.survival_days` 14: the span in which a rerun of the same task already reads as disagreement, so a pass that outlasts it was not redone.
  - `reliability.min_labels` 20: as many judgements as the bar asks of known-bad findings.
  - `reliability.min_known_bad` 5: the fewest at which one stray case is not all of the known-bad evidence.
  - `reliability.recent_days` 30: a grade rests on something that happened in the last month.
  - `reliability.max_false_pass` 0.15: a false pass is the error that ships, and 3 in 20 is the most that lets a judge stand.
  - `reliability.window_days` 90: the figures read one quarter of a binding's life.

Given up: the rule that only a person's label can stand for a case, and the strict stage that a person confirms.

## Decision rationale

- C1 is met: grade and state are reachable with no label of a person.
- C2 is met: an agent's `agree` counts only through confirmation, and the rules on who writes a label as a person are unchanged.
- C3 is met: the two new fields hold closed words.
- C4 is met: the bar's numbers and JCL-B17 are unchanged.
- F1 is met by counting facts, defects, agents and built cases. F2 is met in part: survival is silence, so the bound is printed. F3 is met by the counts per kind. F4 is met. F6 is met by the lower bound and the counts of independent evidence.
- F5 is given up in part: two fields, one parameter and one counting rule.

## Consequences

- A gate can leave `unmeasured` and a workflow can reach `stable` while an agent answers every pause.
- Figures show five counts, never one sum.
- A grade can rest on evidence in which no person took part, and says so.

## Risks

- A judge that passes work nobody checks looks right, because silence confirms a pass. Limited by: the known-bad minimum, the live score and the printed lower bound. Noticed by: a defect recorded against a pass counted as confirmed in a binding graded `reliable`.
- A built case's answer is wrong and counts with no person. Limited by: the digests, the path of the reason and the half limit. Noticed by: a `contradicted` state.
- An agent that records a wrong defect or send-back lowers a grade. Limited by: the counts per kind. Noticed by: `agent_outcome` `disagree` counts far above `person_outcome` ones.

## Assumptions

- A1: Fourteen days are long enough for a send-back, a rerun or a defect to appear. Check: the age of those labels after a pass in a ledger. If wrong: passes are confirmed too early and grades are too high.
- A2: Agent-recorded send-backs and defects are right often enough to count as `disagree`. Check: compare with a person's labels where both exist. If wrong: grades are lower than the judge earns.
- A3: The run's records name the files a blocker named and the files an attempt changed (JBP-B6, SRV-B34). Check: read both. If wrong: fewer blocks are confirmed.
- A4: The record of a defect found after a run passed and the count of grade flips are built elsewhere and named here as kinds only. Check: a spec for each is on the base branch. If wrong: those kinds count nothing.

## Revisit when

A binding graded `reliable` with no label of a person has a defect recorded against a pass counted as confirmed
Fewer than half of the passes counted as confirmed in a ledger are still uncontradicted after a second window
