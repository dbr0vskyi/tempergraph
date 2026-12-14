# Triage: n3d

## Task

`batch-queue/tasks/n3d-both-arms-of-a-grader-trial-are-scored-on-the-same-labels.md` (issue #590, follow-up of n3c): a grader trial scores both arms on the same labels, counts what a patch made unscorable wherever the verdict is shown, and the withheld `evals/` comes back whatever it is. Engine change, generic.

## Acceptance criteria

1. In a grader trial both arms are scored on the labels arm A scored on the package before the patch. A label the patch made unscorable for arm B (reworded, renamed, removed) is never left out of arm B's score unsaid: either the whole case is listed as lost with a closed-set reason word, or the lost labels are listed per case with their count and ids and the pair says it was made on fewer labels. The spec states which, and no pair figure shows arm B winning a case on a subset of arm A's labels without saying so. MUST-FAIL, through `improve trial` and `--json`, with the model call stubbed: a two-label case where the patch rewords one criterion, one where it renames one, one where it rewords both (today's listed case, unchanged).
2. Wherever the engine shows or publishes a grader trial's verdict (the output of `improve trial`, `--json`, `improve show`, the result comment, the draft pull request body, the loop report) the count of lost cases, and of lost labels if criterion 1 lists labels, stands beside it. Published text holds counts and reason words only: no label, criterion or fixture text. A case id is published only where `loop-report-fields.spec.md` admits a declared name (LRF-B2, LRF-B9); the plan says what it admits for a case id and, if nothing, publishes counts alone. MUST-FAIL: a fixture trial that loses a case and a label, against a fake code host, shows the counts in both texts; a trial that loses none shows today's text.
3. After a proposer's session the package copy's `evals` is as it was: a folder, a link to a folder, or absent; a link is no reason for refusal by itself. A withheld copy left by a killed or failed session is found at the next `improve propose` for that workflow and put back or reported by name with what a person can do; it is never overwritten or left unnamed. MUST-FAIL: a stand-in session over a package whose `evals` is a link ends `drafted`; a leftover copy is named at the next call.
4. Every case arm A scored and arm B did not is listed, with a reason word from a closed set that has a word for "other". MUST-FAIL: a case that becomes `fixture_changed` or `candidate` for arm B is listed.

## Intent

- Goal: a grader trial's pair figures compare like with like, nothing a patch made unscorable disappears unsaid from any place the verdict is read, and a proposer's session never leaves the package's `evals/` changed or stranded.
- In scope: arm B's label set in a grader trial; the lost-case (and, if chosen, lost-label) listing and its closed reason set; the counts in `improve trial`, `--json`, `improve show`, the result comment, the draft pull request body and the loop report; the withheld `evals` copy as a link or absent; a leftover withheld copy found at the next `improve propose`; one change note in `0.12.0.json`; spec text in `proposal-case-isolation.spec.md` or a spec of its own.
- Out of scope: owner question Q67 (a listed case is not counted: PRP-B19 and PCI-B11 stay); #589, #598 to #600, #596, #597, #607; whether a person's patch may touch `evals/`; any workflow named in engine source.
- Assumptions:
  - A1: the existing tests stay unchanged except those that pin pair figures of a case with partly changed labels or the text of a result comment or draft body. If wrong: a changed assertion is a finding.
  - A2: the loop report counts only what a spec admits as counts and reason words. If wrong: LRF-B2 types need a new type, which is a larger spec change.
  - A3: PRP-B19 stays untouched; if a criterion needs it, the run stops. If wrong: Q67 is reopened by the run.

## Existing documents

- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`: PCI-B2 and PCI-B13 (proposer's session and the `evals/` it leaves), PCI-B4 (arm B scored on the cases as before the patch, states cases not labels), PCI-B9 to PCI-B11 (`unscorable` listing with reasons `invalid` and `labels_stale`, shown by `improve trial`, listed not counted); about 19.5 KB, room for new behaviours
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B5 (grader trial), PRP-B19 (decision rule), PRP-B25 (result comment); near budget, pointer line at most
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: JCL-B9 (invalid case), JCL-B12 (stale labels, only the reworded label is stale), JCL-B14 (score and digest); near budget
- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md`: LRF-B2 (closed list of types), LRF-B9; `plugins/tempergraph/docs/specs/loop-issue-text.spec.md`: LIT-B2 (no `@`); bear on the published counts
- `plugins/tempergraph/docs/adr/paired-trial-on-a-fixed-case-set.adr.md`: the decision record the task names; it supersedes nothing and no record replaces it, so it counts as accepted. I did not read its decision text, only found the file; no criterion is judged to contradict it, since criteria 1 and 4 keep pairs on a fixed case set

## Architectural behaviours

- EWB-B2: meets. The criteria are stated for any workflow and the tests use an engine fixture naming none.
- EWB-B6: meets. The change is a general mechanism of the engine's improvement loop, not a workflow's need.

## Uncertainties

- U1 scope: criterion 1 allows two designs (whole case listed as lost with a reason, or lost labels listed per case with count and ids and the pair marked as made on fewer labels). Shapes which behaviours are written and what criterion 2 counts. Route: docs
- U2 names: which closed set of reason words does criterion 4 use (one word per skip reason of `usable` plus `other`) and does `unscorable.why` keep `invalid` and `labels_stale` unchanged. Shapes PCI-B9 and the record's form. Route: code
- U3 names: what a published text may say of a case id under LRF-B2 and LRF-B9; the task leaves it to the plan, with counts alone if nothing is admitted. Shapes the result comment and draft body behaviours. Route: docs
- U4 life cycle: what a leftover withheld `evals` copy is at the next `improve propose`: put back, or reported by name with an action. Shapes the new behaviour for criterion 3. Route: code
- U5 existing behaviour: how does the loop report count `shown_better` trials alone today and where do lost counts stand beside the verdict there. Shapes the loop-report field list. Route: code
- U6 failures: exact wording of the refusal or report for a leftover copy and for an `evals` link whose target cannot be put back. Detail of the message. Route: plan

## Gaps

- G1 spec update: both arms scored on the same labels, with lost labels or cases listed. PCI-B4 states same cases and PCI-B9 lists cases, neither states labels; JCL-B12 leaves other labels current. Owner capability `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`. Searched `docs/specs/` for "labels", "unscorable", "stale": nothing on a partial label set. Findable
- G2 spec update: closed reason set for a case arm A scored and arm B did not (`invalid`, `labels_stale`, `candidate`, `fixture_changed`, other). PCI-B9 names two words. Owner `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`. Findable
- G3 spec gap: counts of lost cases and labels beside a grader verdict in `improve show`, the result comment, the draft body and the loop report. PCI-B10 covers `improve trial` only; PRP-B25 and LRF-B2 are silent on the count. Owner `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`, with a pointer line elsewhere. Searched `docs/specs/` for "unscorable" and "result comment": only PCI-B10. Findable
- G4 existing behaviour: the withheld `evals` copy is moved and put back by the proposer's session; a link is treated as withheld and never restored, and a killed session leaves a `*.evals` orphan. PCI-B13 states the content kept, not a link to a folder as `evals` itself, an absent `evals`, or an orphan. Owner `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`. Searched specs for "leftover", ".evals", "withheld": nothing for this. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
