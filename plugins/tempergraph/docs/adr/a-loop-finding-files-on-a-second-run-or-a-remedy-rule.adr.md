# A loop finding files on a second run or a remedy rule, and is held otherwise

Stands beside [`loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`](loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md), which decides which kinds of cause a loop report files; this record decides how many runs a finding needs, which causes are never filed and that the rest is held, and narrows point 6 of that record for a finding that one run saw.

## Context

The loop files a finding as soon as its own rules decide to file it, and for several lenses that is the first sighting. Of the 50 open loop issues read on 2026-12-14, 14 ended their remedy line with "not determined", 9 were filed in three hours on first sighting and 7 recorded a person's answer or a generic budget. The owner decided on 2026-12-15: "The loop files only a cause that is seen in more than one run OR has a remedy rule; operator answers and generic budget buckets are never filed; everything else is kept locally and shown by a command. The one-issue-per-cause record stays."

This record does not replace [`loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`](loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md): its point 6 says which kinds of cause are filed, not how many runs must have seen one.

## Current state

- Point 6 of the accepted record says a repeat with an avoidable cause is filed and one that only made a step polish its own work is not, an environment cause is filed when it can be fixed and recorded when local to one machine, and trips back and spent loop budgets follow the same rule ([point 6](loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md)).
- `decide` files a review or artifact finding at once, a cost finding when its rule says it files, a friction finding by its judge's answers or its count, a workflow-side outcome finding by the pattern rule and any other fault as `fault` (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py` lines 226 to 275, [SIL-B3](../specs/self-improvement.spec.md), [LCR-B6](../specs/loop-cost-rules.spec.md), [SRV-B28](../specs/review-repeats.spec.md)).
- The pattern rule counts the threads that recorded a fingerprint as class `fault` inside `pattern_rule.window_days`, a thread once however many segments it has, on this state root only (`filing.py` lines 109 to 132, `plugins/tempergraph/engine/src/tempergraph/improve/child.py` lines 413 to 418, [SIL-B46](../specs/self-improvement.spec.md)).
- A finding the loop does not file is recorded with a reason and nothing is sent; the summary counts them by reason and no verb lists them one by one ([FFD-B19](../specs/friction-filing-decisions.spec.md), [SIL-B54](../specs/loop-summary-and-review-retries.spec.md), `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` lines 214 to 232).
- The remedy table holds three rules and the cost causes and `route_rare_arm` have none (`plugins/tempergraph/engine/src/tempergraph/improve/remedy_rules.py` lines 56 to 63, [LRR-B1](../specs/loop-remedy-rules.spec.md)).
- Four answer causes file by the pattern rule alone (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py` lines 41 and 278 to 295), and `retries_spent` and `loop_budget_spent` are class `fault` (`plugins/tempergraph/engine/src/tempergraph/improve/causes.py` lines 50 to 54).

## Forces

- C1 (constraint): One issue is kept for each cause. Source: the owner, 2026-12-15; [ISS-B7](../specs/loop-issues.spec.md)
- C2 (constraint): One sighting of an engine fault of the outcome lens is enough to file it. Source: [SIL-B3](../specs/self-improvement.spec.md); the operator note of the request, 2026-12-15
- C3 (constraint): What the loop keeps and shows holds ids, enums, numbers and fixed words, never text of a run. Source: [SEC-B9](../specs/security.spec.md)
- C4 (constraint): The engine names no workflow. Source: `CLAUDE.md`, [EWB-B2](../specs/engine-workflow-boundary.spec.md)
- C5 (constraint): The body of an accepted record is not edited. Source: `.claude/rules/temperspec/decision.rule.md`
- F1: A developer who opens the tracker finds issues to act on, with no first-sighting noise.
- F2: What is not filed stays visible on the machine, one finding at a time.
- F3: A finding that a rule names a remedy for is not delayed.
- F4: The test reads records the loop already keeps, with no new store.

## Options considered

### A. Keep filing on first sighting

How it works: nothing changes.
For: F3, F4. Against: F1, F2.

### B. Apply the pattern rule of three runs to every finding

How it works: every finding waits for three runs under three requests in 30 days.
For: F1, F4. Against: C2, F2, F3.

### C. Refuse a list of causes and file the rest on first sighting

How it works: the answer and budget causes are never filed; every other finding files as `decide` decides.
For: F3, F4. Against: F1 (review, cost and judged findings seen once still file), F2.

### D. File on a second run or a remedy rule, refuse a closed list, hold and list the rest (chosen)

How it works: a finding `decide` would file files only when more than one run saw it, a rule of the remedy table names its remedy or it is an engine fault of the outcome lens; a closed list of causes is never filed; every other finding is recorded with one reason word, listed by a read-only verb and filed at the first exit that meets the rule.
For: F1, F2, F3, F4. Against: a fault seen once with no rule reaches the tracker one run later.

## Decision

We will take option D. Point 6 of the accepted record stands as it says it: a repeat with an avoidable cause is fileable and one that only made a step polish its own work is not, an environment cause is fileable when it can be fixed and recorded when local to one machine, trips back follow the same rule, and what the records and the judge cannot tell is not filed. On top of it:

1. A fileable finding files only when more than one run saw it, counted by thread on the state root inside the pattern rule's window with a rerun counted as the thread it reran, or when a rule of the remedy table names its remedy for it, or when it is an engine fault found by the outcome lens, which still files at its first sighting as SIL-B3 says.
2. These causes are never filed, whatever the count: `answer_overrode`, `upstream_confirmed`, `retry_same_failure`, `agent_decided`, `pushback` and `retry_passed_unchanged` with the detail `retry_budget`, which record an answer at a pause; and `retries_spent` and `loop_budget_spent` while no rule of the remedy table holds for them. The list is written in `loop-held-findings.spec.md`.
3. Every other fileable finding is held: recorded with one reason word, listed with the runs that saw it, and filed once by the normal path at the first exit that meets point 1.

## Decision rationale

- C1 holds: a held finding that files opens at most one issue for its cause.
- C2 holds: the outcome lens's engine fault files at its first sighting.
- C3 holds: the record and the listing carry fingerprints, cause codes, reason words and numbers.
- C4 holds: the rule names no workflow and is proven with engine fixtures.
- C5 holds: the accepted record gains one pointer line and nothing else.
- F1 is met: a first-sighting finding with no rule waits for a second run, and the answer and budget causes never file.
- F2 is met: each held finding is listed with its reason and its runs seen.
- F3 is met: a rule of the remedy table files at the first sighting, and rules are added for the cost causes and the rare arm.
- F4 is met: the count reads the findings the pattern rule already reads.

## Consequences

- A finding that one run saw waits on the machine until a second run records it.
- The issues of the answer and budget causes stop; their findings stay in the thread's findings and in the summary's counts.

## Risks

- A real fault seen in one run with no rule reaches the tracker only at a second run. Limited by: a finding a rule names, and the outcome lens's engine fault, still file at once. Noticed by: the held verb's count and the summary's `held_back` by reason.
- The closed list refuses a cause a developer could act on. Limited by: `retries_spent` and `loop_budget_spent` file when a rule holds. Noticed by: a held finding of the list that a person files by hand.
- A rerun that no record links to its thread counts as a second run. Limited by: a rerun's records carry the thread it reran ([IMD-B17](../specs/improvement-data.spec.md)). Noticed by: an issue whose runs are one thread and its reruns.

## Assumptions

- A1: Two runs of a workflow on one state root are enough to call a finding a pattern. Check: count the issues filed on a second run that are closed as not planned. If wrong: the number of runs becomes a parameter and is raised.
- A2: The fingerprint (side, workflow, cause, unit) is the right match for the same finding. Check: list the held findings of one cause at several units. If wrong: a cause seen at a second unit holds again.
- A3: The causes of the closed list carry no action for the workflow's author. Check: read the held findings of the list for one a person acts on. If wrong: the cause leaves the list in a new record.

## Revisit when

Of the loop's issues opened in a month, more than 10% are closed as not planned or as a duplicate
A held finding of the closed list is filed by a person and fixed
The held verb lists 50 findings that one state root held for 30 days
