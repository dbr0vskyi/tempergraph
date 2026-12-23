# Hand-off: ev1

## Problem

The specs let only a person's or a fact's label grade a judge and only a person's label make a case count, so while an operating agent answers every pause no judge leaves `unmeasured` and no workflow reaches `stable`. The owner decided on 2026-12-23: "Allow, person is optional in case we have real runs". The specs now count evidence about a judgement by kind and decider, define from records alone what confirms and what contradicts a judged pass or block, count a built case's answer by construction and print the words a person reads. This run changes documents only.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B1, JEV-B2, JEV-B3, JEV-B16) and `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md` (FBK-B2 gives an agent's answer its source and kind, FBK-B9 derives labels for an agent's answer too, FBK-B13 prints the counts of every kind beside each figure)
- G2: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B4, JEV-B5, JEV-B6, JEV-B7, JEV-B8, JEV-B11)
- G3: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B8, JEV-B9) and `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md` (FBK-B11 counts the labels JEV-B8 counts); the grade rule FBK-B12 is unchanged and reads the counted labels of every kind
- G4: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B9) with `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B15, where `synthetic_share` counts the labelled known-bad judgements of real runs beside the findings of cases); JCL-B17 and JCL-B3 are untouched, LIF-B6 and PRO-B9 read `accepted` and need no edit
- G5: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B10, JEV-B14, JEV-B17) and `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B9); the word `provisional` is kept for a gate measured mostly on built cases and does not satisfy `stable`
- G6: the rules the code already has are stated by FBK-B2, FBK-B8, FBK-B9, JCL-B17 and JCL-B23; the one the specs did not state, that a send-back, an override, an approval and a rerun derive a label for any caller with that caller's source, is written into FBK-B9 and JEV-B2 (read in `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` lines 70-71, 125-147, 171)
- G7: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (Purpose, JEV-B12, JEV-B13)
- G8: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B14, JEV-B15), `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B18), `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md` (FBK-B13, FBK-B18)
- G9: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B16, JEV-B3); FBK-B17 is unchanged
- G10: `plugins/tempergraph/docs/adr/evidence-about-a-judge-counts-by-kind-and-a-person-is-optional.adr.md`, which replaces `judges-accepted-on-labelled-error-rates` whole; JCL-B16 names the new record

## Uncertainties closed

- U1: Assumed: the five kinds are the task's own (criterion 1); the words `fact`, `agent_outcome`, `person_outcome`, `defect`, `construction` and the fields `evidence` and `decider` are mine, chosen not to collide with `label_kind` and the ledger row's `kind: label` (FBK-B8, FBK-B9). If wrong: a rename of those words in JEV and in FBK-B2, and no behaviour changes
- U2: Answered: `source` is `person` only when the caller's `decided_by` is `person` and `agent` otherwise, and `audit` is the only `fact` (`plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` lines 70-71, 133-147, 159, 171; `plugins/tempergraph/engine/src/tempergraph/observe/labels.py` line 82); written as JEV-B2, and a row without the fields is read by its `source` or its place (JEV-B16)
- U3: Assumed: the window is 14 days, the span of `labels.rerun_days` (`plugins/tempergraph/engine/src/tempergraph/improve/params.py` line 83), and the minimums of FBK-B12 apply to the labels of every kind together, so the only new number is `reliability.survival_days` (JEV-B11). If wrong: a different default changes one parameter and no behaviour
- U4: Answered: the six state words and the 0.5 limit are in JCL-B17 and `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` lines 54, 61, 930-931; `provisional` is kept and means built cases supply more than half of the known-bad evidence; the limit's reason is in the new record; JCL-B17 stays as written because another branch owns it
- U5: Answered: a blocker's place is in the judgement record (`plugins/tempergraph/docs/specs/judge-block-place.spec.md` JBP-B6, line 62) and an attempt's changed files are in the judge's `agent_run` record (`plugins/tempergraph/docs/specs/judge-read-share.spec.md` SRV-B34, line 17; `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 2275-2293); JEV-B6 reads both and a block with no named file is never confirmed
- U6: Answered: an outside source is the repository's `outside_sources` declaration (`plugins/tempergraph/docs/specs/outside-command-results.spec.md` OCR-B1, line 36), used by JEV-B4 only where declared; no spec defines the defect record or the flip count, so JEV-B5 and JEV-B7 take them as inputs (assumption A4 of the triage note)
- U7: Answered: JEV is a new spec, so no existing spec carries the new behaviours beyond small in-place edits; the self-check preview reports no spec over 400 lines or 30,720 bytes
- U9: Answered: "no accepted judge binding" is `plugins/tempergraph/engine/src/tempergraph/package/readiness.py` line 121, "write reviewed cases and run `evals score`" is `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` line 1079 (asserted at `plugins/tempergraph/engine/tests/test_calibration.py` line 252), and the judge-graded trial refusal is `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` line 353; JEV-B15 states the rule and JCL-B18 pins the `evals bar` text

## Changed documents

- `plugins/tempergraph/docs/specs/judge-evidence.spec.md`: new
- `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md`: FBK-B2 (cut to the label's source and kind; the counting rule is written once, in JEV-B8), FBK-B9 (a retry or back and a proceed on an ESCALATE are no longer called a person's, because the engine derives them for an agent's answer too), FBK-B11, FBK-B13 (the grades verb), FBK-B18 (new, the queue as optional reading, moved out of FBK-B13), FBK-AC4, FBK-AC6, `Depends on`
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: JCL-B9, JCL-B15, JCL-B16 (the link only, to the new record), JCL-B18 (a clause and a scenario), JCL-AC16 (new), `Depends on`; JCL-B17, JCL-B3 and JCL-B24 are not touched
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md`: PRV-B22 loses the clause "kept out of judge figures" and keeps its link to FBK-B2, and the `Depends on` row for FBK-B2 is reworded. Collateral that the changed FBK-B2 requires: both texts said an agent's labels grade nothing, and an agent's `disagree` now counts under JEV-B8
- `plugins/tempergraph/docs/adr/evidence-about-a-judge-counts-by-kind-and-a-person-is-optional.adr.md`: new, replaces `judges-accepted-on-labelled-error-rates`
- `plugins/tempergraph/docs/adr/judges-accepted-on-labelled-error-rates.adr.md`: one pointer line under the title
- `plugins/tempergraph/docs/adr/README.md`: index, one row for the new record and "replaced by" on the old row
- `plugins/tempergraph/docs/specs/README.md`: index, one row for JEV
- `docs/tasks/ev1.handoff.md`: this note

Read and left as they are, with the reason: the label proposals spec (LPC-B3 stays, a built case's answer is no proposed label), the lifecycle spec (LIF-B6 reads `accepted`), the promotion check spec (PRO-B9 reads `accepted` and the grade `reliable`) and the eval suites spec (EVS-B16 and EVS-B4 leave a case no grader decides for a person and require none); the records on eval graders, judge-graded rates, cross-executor judging and overrides state rules that still hold, so none gains a pointer.

Behaviour sentences over 500 characters that were already so and are edited in place, not split, because a split moves ids and is outside the task's gaps: JCL-B9, JCL-B15, JCL-B16, FBK-B9 and PRV-B22. The preview lists them as leads. It also lists two pairs of decision records that have no pointer line each way with a third record; it reaches them only because the edited `plugins/tempergraph/docs/specs/caller-provenance.spec.md` names two of them, and this run left all three records alone.

## Decisions

- The owner's decision, stated by the task on 2026-12-23: "Allow, person is optional in case we have real runs". It is the ground of the change, quoted in the new record, and is no open question.
- The triage note lists no owner decision.
- The new record replaces `judges-accepted-on-labelled-error-rates` whole and does not stand beside it, because it changes that record's rule that labels come only from people and facts; the decision rule reads that record as accepted when the base branch holds it, whatever its status text says, so its body is not edited and it gains a pointer line only. The status of the new record is `proposed`: the base branch does not hold it, and the index row says so.
- The rule that a pass or a block counts as right only through its confirmation, whoever approved it, is written once, in JEV-B8; FBK-B2 and FBK-B11 point to it and PRV-B22 no longer restates it.
- The state rule is carried by the `synthetic_share` figure (JCL-B15) and not by an edit of JCL-B17, because JCL-B17 and JCL-B3 belong to another branch (criterion 8).
- The defect record and the count of grade flips are named as kinds of evidence only (assumption A4).

## Architectural behaviours

- EWB-B2: met. The new spec, the edits and the record name no workflow and no identifier a package declares.
- EWB-B6: met. The need is written as a general mechanism for any judge of any workflow.

## Inferred behaviours

- JEV-B1 (the decider is `agent` when the setter of a defect or an answer is not recorded): mirrors FBK-B8, where unknown callers and relays without host evidence are `agent`
- JEV-B2 (the kind is the kind of what decided the evidence; a label on a calibration case is `construction`; a send-back, override, approval and rerun take the kind of the act's decider, for any caller): read in `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` lines 70-71, 133-147, 171 and `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` lines 296-334 (only a person's label is stored in a case's labels)
- FBK-B9 (a retry or back and a proceed on an ESCALATE derive a label for an agent's answer too): read in `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` lines 133-147; the task file's audit counts 44 gate escapes and 34 overrides of source `agent`
- JEV-B4 (a declared outside source whose result for the commit is missing or failed leaves the pass unconfirmed): the stricter reading of criterion 2's "its outside result passed"
- JEV-B5 (contradicted whenever recorded, never also confirmed; a block at a re-read of unchanged work contradicts a pass): applies criterion 1's flip to a pass and avoids counting one judgement as both
- JEV-B13 (the three independent sources are counts printed beside the miss rates): criterion 5 asks that the figures count them; the sources are FBK-B9 `audit` and OUT-B25
- JCL-B15 (`synthetic_share` counts real-run known-bad judgements in its denominator): the way criterion 3 and criterion 4 meet without editing JCL-B17
- FBK-B18 (the queue split out of FBK-B13, wording "may label" and "optional reading"): criterion 6; the order is FBK-B13's old text
- JEV-B17 (a `provisional` listing says it does not satisfy `stable` by itself): criterion 4; JCL-B17 already requires `accepted` for `stable`

## Open questions

- None

## Left to the plan

- U8 (Detail): the effect on bindings that already hold a state when the build lands. JEV-B16 reads old rows by their `source` or their place and no row is rewritten; a state is read from the latest score, so it changes only when figures change.
- The records of a defect found after a run passed, of a later check or command that failed on a file a unit wrote, and of a grade flip: JEV names them only as inputs; the plan finds what the run log and the ledger hold.
- Where survival is evaluated (at an exit or when figures are read) and whether a confirmation is stored: JEV-B4 states only what the figures count, and a second derivation of one judgement writes nothing (FBK-B9).
- How a built case stores what JEV-B10 compares: its answer is a `seed` in `case.json` (criterion, expected status, reason) with no digest and no setter, so the build records the digests and the setter when the answer is set, and decides how a reason sentence names a path of the fixture.
- How `labels_by_construction` (JEV-B14, the labels of kind `construction` a score reads, built-case answers included) relates to `labels_read` (JCL-B24, the labels of reviewed cases): JEV-B14 fixes only the first name.
- The JSON names for the counts per kind and for the three counts of independent evidence in `labels grades --json`; JEV-B14 fixes only `labels_by_construction` and JEV-B12 `lower_bound`.
- Cases no criterion asks for: a judgement with several blocking criteria, a unit with no attempt after a block, a pass with no recorded time, a repeated run of the same task inside the window, a judgement that is neither confirmed nor contradicted (JEV counts it nowhere), and two kinds of evidence on one judgement (one `disagree` makes the judgement contradicted).
- The changelog note: one entry in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` after the last `E0.13.0-<n>` id, in the form of entry `E0.13.0-2` (lines 23-38), saying "Specification only, not yet built". This step writes specs, records and the hand-off only, so it is not written; the run ends after discovery, so a person or a later run writes it. `python .github/check-versions.py --base origin/main --head HEAD` is not run here.
- Build list (criterion 10, listed and not done). Source places: `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` (`_source` lines 70-71, `derive` lines 115-173, `figures` lines 229-268 with the filter at line 243, `queue` lines 360-370), `plugins/tempergraph/engine/src/tempergraph/observe/labels.py` (lines 82-100), `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (a record for `reliability.survival_days` near lines 83-88), `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (case reading and `usable`, lines 750-775 for `synthetic_share`, lines 1078-1079 for the text), `plugins/tempergraph/engine/src/tempergraph/package/readiness.py` (lines 108-124), `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 349-354), `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (line 155, the queue help "should label", and the `evals bar` lines at 428-439) and `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (`labels grades`). Skill sentences: `plugins/tempergraph/skills/evals/SKILL.md` lines 3, 22, 43-44 and 70 ("A person writes gold labels", "A judge needs reviewed cases first"); a search of `plugins/tempergraph/skills/author/SKILL.md` for the same words found none, so the plan reads that skill whole. Tests: `plugins/tempergraph/engine/tests/test_calibration.py` line 252 and `plugins/tempergraph/engine/tests/test_readiness.py` line 21 pin the old texts, and each of JEV-AC1 to JEV-AC9, JCL-AC16, FBK-AC4 and FBK-AC6 needs a test that carries its id.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/harvest.py` (lines 118, 128-164): reads `label_kind` and holds its own `origin`; harvest candidates follow FBK-B6
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (line 196): uses labels of `source` `person`
- `plugins/tempergraph/engine/src/tempergraph/run/outcome_trust.py` (lines 6, 39-47): reads `accepted(unit)` only, so a `provisional` gate stays uncalibrated
- `plugins/tempergraph/engine/src/tempergraph/run/ladder.py` (line 82): reads the state `accepted` as climbing evidence
- `plugins/tempergraph/docs/specs/judge-model-by-risk.spec.md` (line 50): requires every risk level `accepted` for `stable` and `ready`
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 124-139, 2275-2293): the places and the changed paths that JEV-B6 reads
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md` (PRV-B17, line 136): says a label's `source` follows `decided_by`, which FBK-B2 still says

## Reading list

- `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B1 to JEV-B17, JEV-AC1 to JEV-AC9): the behaviours the plan implements
- `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md` (FBK-B2, FBK-B9, FBK-B11, FBK-B12, FBK-B13, FBK-B18, FBK-AC4, FBK-AC6): the label row, figures, grade and queue the build changes
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B9, JCL-B15, JCL-B16, JCL-B17, JCL-B18, JCL-B24, JCL-AC16): cases, the share limit, the verbs and counts the build changes
- `plugins/tempergraph/docs/adr/evidence-about-a-judge-counts-by-kind-and-a-person-is-optional.adr.md` (Decision, Assumptions): the decision and the reason of each parameter
- `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` (lines 61-173, 221-293, 360-370): derivation, figures, grade and queue
- `plugins/tempergraph/engine/src/tempergraph/observe/labels.py` (lines 60-100): the explicit label row
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 54-63, 160-209, 296-334, 750-775, 920-936, 1056-1090): case reading, labels, state and the `needed` text
- `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (lines 27-90): the parameter records
- `plugins/tempergraph/engine/src/tempergraph/package/readiness.py` (lines 74-124): the `stable` finding text
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 307-354): the judge-graded trial refusal text
- `plugins/tempergraph/skills/evals/SKILL.md` (lines 3, 22, 43-44, 70): the sentences that say only a person labels
- `plugins/tempergraph/engine/tests/test_calibration.py` (line 252): the test that pins the old text
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (lines 23-38): the form of a specification-only note
