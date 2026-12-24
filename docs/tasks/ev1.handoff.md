# Hand-off: ev1

## Problem

The specs let only a person's or a fact's label grade a judge and only a person's label make a case count, so while an operating agent answers every pause no judge leaves `unmeasured` and no workflow reaches `stable`. The owner decided on 2026-12-23: "Allow, person is optional in case we have real runs". The specs now count evidence about a judgement by kind and decider, say from records alone what confirms and contradicts a judged pass or block, count a built case's recorded answer by construction and print the words a person reads. Documents only; nothing is built.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B1, JEV-B2, JEV-B16, JEV-AC1) and `by_person` in the label fields of JCL-B9. `construction` is only a built answer; a person's label on any case is `person_outcome`; a label with neither field is read by its `source`, and a case label as a person's when it holds `by_person` true or `decided_by` `person`, or neither of them in a `reviewed` case, else as an agent's. An `expert` case does not count as built
- G2: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B4 to JEV-B7, JEV-B18 to JEV-B21, JEV-AC3, JEV-AC4, JEV-AC10 to JEV-AC13) and `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md` (the `audit` and `pushback` clauses of FBK-B9). A disagreeing approval, rerun, pushback, explicit or cross-executor audit label contradicts a pass and blocks its confirmation, as does a re-read that flips it; the work a gate covered is the judged unit's; a block is also contradicted by an `explicit` disagree and by a re-read that flips it; an `audit` `agree` adds to no count that says a judge was right
- G4: `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B15, JCL-AC21) and one pointer paragraph in `plugins/tempergraph/docs/adr/graduate-a-workflow-from-local-to-pipeline-by-measured-criteria.adr.md`; the record `plugins/tempergraph/docs/adr/evidence-about-a-judge-counts-by-kind-and-a-person-is-optional.adr.md` names that rule as changed. The share is the `synthetic` findings over every case's known-bad findings plus the real-run known-bad judgements, the latter counted when the share is computed, at each read of a state as well as at a score
- G5: `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B14, JCL-B28, JCL-AC22) with JEV-B10. A score reads a built case; only a criterion with a built answer or a person's label gives a finding, the others are in no figure, and an answer `MET` or `N/A` counts as known-good. JCL-B23 is unchanged: the case stays `candidate`
- G6: no new document. Covered by FBK-B9 and FBK-AC1
- G7: `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B13, JEV-AC8). The count takes another model family as the run's session records and the executors' declared families show it; an equal or unknown family is not counted
- G8: no new document. Covered by JEV-B14 and JEV-AC9
- G11: `plugins/tempergraph/docs/specs/label-proposals-and-bulk-confirmation.spec.md` (LPC-B3, LPC-AC3; LPC-AC8 already speaks of the cases a score reads and is unchanged)
- G12: `plugins/tempergraph/docs/specs/judge-calibration.spec.md` says it once (JCL-B28) and JCL-B6, JCL-B14, JCL-B20, JCL-B21, JCL-B24, JCL-AC11 and JCL-AC12 point to it; `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md` (LIF-B15, LIF-B16, LIF-AC11); `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B4, PCI-B14, PCI-B15, PCI-AC17: the reason `candidate` is narrower than the case state, a `candidate` case with no built answer, so a built case whose answer the patch invalidates is listed `labels_stale`)
- G13: `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md` (FBK-B19 with its table, FBK-AC10), JEV-B11 for the window, and JCL-B30 with JCL-AC24 for the half limit
- G14: `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B9, JCL-B29, JCL-B31, JCL-AC23, JCL-AC25) with JEV-B10. The built answer is a record of its own, written by `evals answer` with its digests and its setter, and the case-set digest covers it; the `seed` block stays the author's (SCF-B19 and SCF-AC7 unchanged), and a case written before holds no built answer until one is recorded. After a fixture change, an answer recorded again counts by construction and a person's label of that case stays `stale` until that label is confirmed or changed (JCL-B12, stated once; JCL-B28 and JEV-B10 point to it; JCL-B9 gives each label its own fixture digest)

## Changed documents

- Landing note: the behaviours this note calls JCL-B28 to JCL-B31 and JCL-AC21 to JCL-AC25 were JCL-B25 to JCL-B28 and JCL-AC16 to JCL-AC20 in the run, renamed because trunk took those ids; JCL-B28 to JCL-B31 and JCL-AC22 to JCL-AC25 now live in `plugins/tempergraph/docs/specs/built-calibration-cases.spec.md`, beside trunk's JCL-B27 (the seed cases of a scaffold) and JCL-AC18 to JCL-AC20, which moved there with it to keep `judge-calibration.spec.md` within its size limit. No id was changed except these.

- `plugins/tempergraph/docs/specs/judge-evidence.spec.md`: new (JEV-B1 to JEV-B21, JEV-AC1 to JEV-AC13)
- `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md`: FBK-B2, FBK-B9, FBK-B10, FBK-B11, FBK-B12, FBK-B13, FBK-B18 (new), FBK-B19 (new), FBK-AC4, FBK-AC6, FBK-AC10, `Depends on`
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: Purpose, `Depends on`, JCL-B6, B9, B12, B14, B15, B16 (the link to the new record), B18, B20 (a scenario), B21, B24, JCL-AC9, AC11, AC12, AC21; JCL-B3 and JCL-B17 are untouched
- `plugins/tempergraph/docs/specs/label-proposals-and-bulk-confirmation.spec.md`: Purpose, `Depends on`, LPC-B3, LPC-AC3
- `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md`: `Depends on`, LIF-B15, LIF-B16, LIF-AC11
- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`: `Depends on`, PCI-B4, PCI-B14, PCI-B15, PCI-AC17
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md`: PRV-B22 and the `Depends on` row for FBK-B2. An agent's `disagree` now counts, so neither may say its labels grade nothing
- `plugins/tempergraph/docs/adr/evidence-about-a-judge-counts-by-kind-and-a-person-is-optional.adr.md`: new, `proposed`; replaces `judges-accepted-on-labelled-error-rates`
- `plugins/tempergraph/docs/adr/judges-accepted-on-labelled-error-rates.adr.md`: one pointer line
- `plugins/tempergraph/docs/adr/graduate-a-workflow-from-local-to-pipeline-by-measured-criteria.adr.md`: one pointer paragraph
- `plugins/tempergraph/docs/adr/README.md`: index
- `plugins/tempergraph/docs/specs/README.md`: index
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`: entry `E0.13.0-10`, the change note that says this is a specification and not yet built
- `docs/tasks/ev1.handoff.md`: this note

## Decisions

- The owner's decision, stated by the task on 2026-12-23: "Allow, person is optional in case we have real runs". It is the ground of the change, quoted in the new record, and no open question. The triage note lists no owner decision
- The new record replaces `judges-accepted-on-labelled-error-rates` whole. It stands beside the graduation record, with a pointer paragraph each, although it changes one of that record's rules: criterion 9 asks for one pointer paragraph in the old record, and a task's criteria rank above the decision rule's "never overrides another in part"
- The built answer is not the `seed` block: reading the seed as the answer would contradict SCF-B19, which the task's start note does not name, and so would stop the run. Cost: no shipped case counts until `evals answer` records its answer
- Assumption: an `expert` case is not built with a known answer. If wrong: JEV-B10, JCL-B29 and JCL-B15 take `expert` too
- Assumption: "work that gate covered" is the judged unit's work, so a send-back to an earlier unit contradicts no pass of this one, though LIF-B23 lists it as a harvest candidate (no label, LIF-B24), and a pass whose unit runs again for that reason can still be confirmed. If wrong: JEV-B5 also takes a send-back to any unit whose work the judge read, and fewer passes are confirmed
- An `audit` label counts in `audit_agreement` and under `fact`, and reaches the other counts of the grade only as a contradiction of a pass (JEV-B19), because a pass counts as right only by survival
- The half limit moves through the figure (JCL-B15), not through JCL-B17, which with JCL-B3 belongs to another branch
- The real-run part of `synthetic_share` is read with the state (JCL-B15), so real runs can move a gate to `accepted` with no new score. It comes from the ledger of the state root that reads it, so a machine whose ledger holds none reads a gate of built cases alone as `provisional`. If wrong (the share fixed by the score record, the same on every machine): real-run evidence counts only after a re-score, which costs a model run
- The case-set digest covers built answers (JCL-B31); JCL-B3 and JCL-B17 are unchanged, and the other branch's additions to the staleness rule stand beside it
- A built answer recorded again after a fixture change counts by construction (criterion 4), and a person's label of that case stays `stale` until a reviewer confirms or changes that label. Each label holds the digest of the fixture it was written for (JCL-B9), as a proposal already does, so confirming one label leaves the others `stale`. A label that holds none, as every label written before does, is read by the case's digest, which no label write changes; with neither digest there is nothing to differ from
- Assumption: after a BACK whose earlier unit changed the named file, the block is neither confirmed (the next attempt did not change it, JEV-B6) nor contradicted (a named file changed since the block, JEV-B7). If wrong: such a block counts as confirmed, or as contradicted
- A person's label replaces an agent's of one `label_kind` about one judgement, whichever is later (FBK-B10), so an agent's `agree` never removes a person's `disagree`
- `measured on real runs` is the task's wording (criterion 6). It counts labels of run judgements (any run, trial and dry runs included), which is wider than PRO-B12's real runs, so the specs name them run judgements and leave "real runs" to PRO-B12 and the printed words. It counts what the binding's `n` counts, so an agent's `agree` is not in it (criterion 2). Assumption: a trial or dry run's pass is evidence, confirmed by survival like any other. If wrong: JEV-B4, JEV-B14 and JCL-B15 narrow to PRO-B12's real runs and fewer judgements count
- One judgement counts once for each kind, decider and value (JEV-B21): a pass with a defect and a failed check counts twice in `n` and the false pass rate and once as known bad, and a person's `agree` is never dropped beside a contradiction (criterion 3). If wrong (once per judgement): an order of kinds is needed and the line by kind of JEV-B14 changes
- A confirmation is dated when it came true: a pass at the end of its survival window, a block at the next attempt's pass (JEV-B20), so a pass made 43 days ago can still be recent. If wrong (dated at the judgement): the windows of FBK-B11 and FBK-B12 hold less evidence and a slow workflow stays `unmeasured` longer
- A `--relayed` call of `evals answer` records `set_by` `agent` (JCL-B29), because PRV-B4 counts `turn_only` as a person's decision, which would let any later message of a person stand behind an agent's answer (criterion 5). If wrong: a person who relays an answer is not counted as having confirmed it
- A relayed decision at a pause keeps today's rule (PRV-B4, PRV-B22, FBK-B8): backed by a person turn that does not name it (`turn_only`), its label is a person's and counts as one (criteria 5 and 7). Risk: an agent's relayed approval can then make a pass count as right. If wrong: JEV-B8 reads `turn_only` as an agent's, and some labels already in a ledger stop counting as a person's
- A defect found after a run passed and the count of flips are named only as kinds (triage A4)
- Left unedited: LIF-B6 and PRO-B9 read `accepted` and `reliable` and ask no person; EVS-B16 and EVS-B4 grade a trial result, which is no label (triage A6)
- Behaviour sentences over 500 characters that were already so (FBK-B9, FBK-B12, JCL-B9, JCL-B14, JCL-B15, JCL-B16, PRV-B22) are edited in place, not split, because a split moves ids
- The check's leads on pairs of older records with no pointer line each way are left: none concerns this decision, and no other accepted record states a rule that the new record changes

## Architectural behaviours

- EWB-B2: met. The new and changed specs and records name no workflow and no identifier a package declares.
- EWB-B6: met. Each need is written as a general mechanism for any judge of any workflow.

## Inferred behaviours

- JEV-B1 (a defect or built answer with no recorded setter is decided by `agent`): FBK-B8 reads an unknown caller as `agent`
- JEV-B2 (a send-back, override, approval or rerun takes the kind of its decider): read in `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` lines 133-171
- JEV-B5 (an audit disagreement contradicts only from another executor; a failed check counts on a file the unit wrote; one defect contradicts every pass of its run; a contradiction after the window still counts): FBK-B9, JDG-B7, criteria 1 and 2
- JEV-B7 (`overridden` is FBK-B9's `override`, so a person's proceed where no check passed contradicts nothing; an `explicit` disagree counts): FBK-B9
- JEV-B13 (how a family is read): SSN-B4; `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` lines 641-646
- JEV-B16 (how an old case label is read): `calibration.py` lines 293-336 and `plugins/tempergraph/engine/src/tempergraph/author/trial.py` lines 345-376, where the authoring trial writes an agent's labels on candidate cases
- JEV-B18 (a flip of the verdict counts, a flip of one criterion under an unchanged verdict does not): JDG-B17, JDG-B19
- JEV-B19 (an `audit` label is left out of `n`, both rates, the known-bad judgements and the labels of the last 30 days): read in `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` lines 247-260
- JCL-B15 (every case's known-bad findings stay in the share): read in `calibration.py` lines 750-769
- JCL-B15 (the real-run part of the share is read with the state): read in `calibration.py` line 923, where a state recomputes its figures from the latest score
- JCL-B29 (the verb `evals answer`, for `synthetic` cases only): no criterion names a verb; it mirrors `evals label` (JCL-B18)
- JCL-B30 (no `bar.json` changes the limit): JCL-B17 fixes it at 0.5 and belongs to another branch; criterion 4 keeps the limit. `calibration.py` lines 794-801 keeps the stricter of the two today, so a file that lowers it stops having an effect when this is built
- JCL-B31 (the digest covers built answers and the present fixture): read in `calibration.py` lines 250-252, where the digest holds the labels a score reads and the case's stored fixture digest; JCL-B3 reads the digest. With the present fixture left out, a label confirmed with its old status after a fixture change would leave a score of the old fixture current
- FBK-B18 (the queue split out of FBK-B13): FBK-B13
- JEV-B2 (a later gate's send-back is a `fact`): LIF-B23 gives it the `source` `fact`
- FBK-B10 (a person's label replaces an agent's), JEV-B3, B5 and B7 (a replaced label is counted and contradicts no further): criteria 2 and 3; read in `reliability.py` lines 221-226, where the later of one kind wins
- JCL-B28 (an invalid case is not read) and JCL-B29 (`set_by` is `person` or `agent`): JCL-B9, PRV-B22
- JCL-B9 (a `labels[]` entry holds `criterion_digest` and `fixture_digest`, and no label write changes the case's): `criterion_digest` read in `calibration.py` lines 322-323; the per-entry fixture digest is how a proposal is kept (lines 316-318)
- JEV-B20 (evidence is dated when it came about, not at the judgement): a stored label takes the time of its evidence, read in `reliability.py` lines 135-172
- JEV-B21 (how several pieces of evidence about one judgement count): FBK-B10 keeps one label of each `label_kind` (`reliability.py` lines 221-226); no criterion says how two contradictions count
- JEV-B5 (a failed check of the pass's own run) and JEV-B4 (an outside source is asked per command): OCR-B1 and the run log, which holds a run's checks
- FBK-B9 (`pushback` needs a send-back of that unit's work) and FBK-B10 (a label replaces another only about the same criterion): read in `reliability.py` lines 142-147 and 225
- FBK-B18 (the queue lists a gate escape without a person's label): read in `reliability.py` lines 362-375; an escape always derives a label, so "without a label" would list none

## Open questions

- None

## Left to the plan

- U1 (Detail): the five kinds and their names are in JEV-B1; the fields are `evidence` and `decider`, chosen not to collide with `label_kind`
- U2 (Detail): today's `source` maps onto kind and decider by JEV-B2 and JEV-B16; `source` is `person` only for a person's `decided_by` (`reliability.py` lines 70-71, `plugins/tempergraph/engine/src/tempergraph/observe/labels.py` line 82)
- U3 (Detail): the window is JEV-B11; the minimums are those of FBK-B12, named by FBK-B19
- U4 (Detail): JCL-B17 names the states, `provisional` is kept and the limit is 0.5 (`calibration.py` lines 54-63, 930-931)
- U5 (Detail): a blocker's place is in the judgement record (JBP-B6). No record holds what the next attempt alone changed: a judge's changed paths count from the entry of the visit (SRV-B34), and a step session's `wrote_paths` from the commit it started at, uncommitted files of earlier attempts included (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 539-567). JEV-B6 and JEV-B7 need a per-attempt digest or diff, and JEV-B7 also what changed since the block by any unit
- Staleness per label (JCL-B9, B12, B28): `calibration.py` `usable` skips a whole case on a changed fixture (lines 232-234), `write_label` rewrites the case's digest (line 330), the digest of a set takes the stored one (lines 250-252), `plugins/tempergraph/engine/src/tempergraph/improve/label_proposals.py` reads the case's digest to tell an answered proposal (lines 53-54), and `author/trial.py` writes labels with none (lines 345-376)
- U6 (Detail): the outside source is the declaration of OCR-B1; no spec defines the defect record or the flip count
- U7 (Detail): the corrected specs are held to 30,720 bytes and 400 lines by the budget check
- U8 (Detail): old rows are read by JEV-B16 and never rewritten; a state is read from the latest score, so it changes when its figures change
- U9 (Detail): "no accepted judge binding" is `plugins/tempergraph/engine/src/tempergraph/package/readiness.py` line 121; "write reviewed cases and run `evals score`" is `calibration.py` line 1079; the judge-graded trial refusal is `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` lines 349-354
- The share reads the machine's ledger (JCL-B15): `calibration.state` (`calibration.py` lines 889-936) takes no state root, and the grade reads the state while the share reads the reliability figures, so the share takes the figures and never the grade; `stable` validation (`readiness.py`) needs the state root too
- The first judgement's failing blockers for JEV-B18 are the marked criteria of the `judgement` record's `reread` (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` line 2499; `plugins/tempergraph/engine/src/tempergraph/run/judging.py` lines 382-397, 414-418, since a re-read needs every failing blocker marked). That first judgement has no gate record of its own, so its evidence takes the gate record it sits in and is no orphan (FBK-B10)
- How a failed check or command is tied to a file its unit wrote (JEV-B5)
- `reliability.py` line 255 counts known-bad per label; JEV-B21 and FBK-B12 count a judgement once
- PCI-B15 with a built answer: `usable` (`calibration.py` lines 229-231) reports `candidate` before it looks at answers, and `trials.py` lines 446-458 passes that through
- The shipped cases hold seeds and no built answer. A seed's reason is free text and may name no path of the fixture, so recording their answers needs a reason for each; a bulk way is a plan choice
- The `out_of_reach` variant of a built case whose first blocker with a reach has no answer gives no finding for it: whether JCL-B19 then takes the next blocker. A gate left with no finding fails `variant out_of_reach scored` while JCL-B21 names no case for it
- Cases no criterion asks for: a `disagree` on one warning criterion, which contradicts a pass as any other does (JEV-B5 names no severity), a judgement with several blockers, a unit with no attempt after a block, a pass with no recorded time, the same task rerun inside the window, a person's `agree` beside a confirmation of one judgement (both count in `n`), an agent's `evals answer` over a person's built answer (a person's `evals label` outranks both, JCL-B28), a built answer that names a criterion the gate has renamed or removed (it counts nowhere, JEV-B10, and its case stays valid, JCL-B9; no listing says so)
- JSON names for the counts per kind, the three counts of independent evidence and `labels_read` beside `labels_on_built_cases`
- Suspected defects, candidates for issues: `pushback` is derived only for `back:` and `rewind:` answers, at any later pause (`reliability.py` lines 142-147), while FBK-B9 says retry or back at the next pause; `labels.binding` takes the last judge session, which after an audit is the audit's (`observe/labels.py` lines 33-43, `nodes.py` lines 2645-2655); the bar file read is `evals/bar.json` (`calibration.py` lines 794-797) while JCL-B16 names `evals/calibration/bar.json`; that file may lower `synthetic_share` (line 63) while JCL-B17 says 0.5
- Build list, listed and not done (criterion 10). Source: `reliability.py` (derivation, figures, grade, queue), `observe/labels.py`, `calibration.py` (case reading and `usable`, case-set digest, figures, share at read time, the `needed` text, the limit shown by `evals bar` with its provenance and why), `params.py`, `readiness.py`, `trials.py`, `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (queue help "should label", a new `answer` verb beside `label`, `labels grades`); `author/trial.py` stays, the seed still serving rung 8. Skills: `plugins/tempergraph/skills/evals/SKILL.md` lines 3, 22-30, 43-45 and 70 say a person writes gold labels; the author skill says nowhere that only a person labels, and its texts on seeds (`SKILL.md` line 62; `references/approve-scaffold-verify.md` lines 28-32, `backwards-and-verification.md` line 36, `outcome-and-guidance.md` lines 33-43) are where `evals answer` belongs. Tests: `plugins/tempergraph/engine/tests/test_calibration.py` line 252 pins the old text; the golden files `tests/golden/loop_report_reads.json` and `.txt` hold the parameter records; new tests carry JEV-AC1 to AC13, JCL-AC21 to AC25, FBK-AC1, AC4, AC6, AC10, LPC-AC3, LIF-AC11 and PCI-AC17

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/harvest.py` (lines 93-131, 168): reads ledger labels and their `label_kind`
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (line 196): uses labels of `source` `person`
- `plugins/tempergraph/engine/src/tempergraph/improve/promotion.py` (line 195): the P4 row asks every judge binding `accepted`
- `plugins/tempergraph/engine/src/tempergraph/run/outcome_trust.py` (lines 6, 39-47): reads `accepted` only, so a `provisional` gate stays uncalibrated
- `plugins/tempergraph/engine/src/tempergraph/run/ladder.py` (lines 17-31, 186): reads the state `accepted` as climbing evidence
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 124-139, 2275-2293): the places and changed paths that JEV-B6 reads
- `plugins/tempergraph/docs/specs/judge-model-by-risk.spec.md` (line 50): every risk level `accepted` for `stable` and `ready`
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md` (PRV-B17): a label's `source` follows `decided_by`

## Reading list

- `plugins/tempergraph/docs/specs/judge-evidence.spec.md` (JEV-B1 to JEV-B21, JEV-AC1 to JEV-AC13): the behaviours to build
- `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md` (FBK-B8, B9, B10, B11, B12, B13, B18, B19, FBK-AC4, AC6, AC10): the label row, figures, grade, parameters and queue
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B9, B12, B14, B15, B17, B18, JCL-AC9, AC21; and in `built-calibration-cases.spec.md` B28 to B31, AC22 to AC25): the cases, staleness, the share, the digest, the new verb and the lines of `evals bar`
- `plugins/tempergraph/docs/specs/label-proposals-and-bulk-confirmation.spec.md` (LPC-B3, LPC-AC3): a proposed label beside a built answer
- `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md` (LIF-B15, LIF-B16, LIF-AC11): the cases a score and a replay run
- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B4, B14, B15, PCI-AC17): what both arms of a trial read, and why a case is unscorable
- `plugins/tempergraph/docs/adr/evidence-about-a-judge-counts-by-kind-and-a-person-is-optional.adr.md` (Decision, Assumptions): why, and what was taken as true
- `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` (lines 70-71, 115-175, 221-295, 360-390): derivation, figures, grade and queue
- `plugins/tempergraph/engine/src/tempergraph/observe/labels.py` (lines 33-100): the explicit label row and its binding
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 54-63, 191-252, 293-336, 641-775, 794-806, 889-962, 1056-1085): cases, labels, share, state and the `needed` text
- `plugins/tempergraph/engine/src/tempergraph/improve/label_proposals.py` (lines 30-67): the digests of a proposal and when one counts as answered
- `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (lines 80-95): the parameter records
- `plugins/tempergraph/engine/src/tempergraph/package/readiness.py` (lines 108-124): the finding text for `stable`
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 307-354): the judge-graded trial refusal
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 150-165, 421-470, 595-610): the verbs, `evals bar` output and `labels grades`
- `plugins/tempergraph/engine/src/tempergraph/author/trial.py` (lines 88-95, 345-376): the seed and the trial's agent labels
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 539-567, 2475-2524, 2645-2675): changed paths, the re-read and the audit
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 355-418): the marks of the failing blockers that JEV-B18 reads from `reread`
- `plugins/tempergraph/skills/evals/SKILL.md` (lines 3, 22-30, 43-45, 70): the sentences that say only a person labels
- `plugins/tempergraph/engine/tests/test_calibration.py` (line 252): the test that pins the old text
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (lines 23-38): the form of a specification-only entry

## Sweep

Each pair of behaviours on one subject, tried on one case. `no` means they gave two results or used one word two ways, and was fixed.

| Pair | Case tried | Agreed |
|---|---|---|
| JCL-B12, B28, JEV-B10 | built case with a person's label; fixture changes; answer recorded again | no: JCL-B12 says it |
| JCL-B9, B12 | fixture changed, a reviewer confirms one label of two | no: a digest on each label |
| JCL-B9, B12, JEV-B10 | does recording an answer renew a label's digest | no: B9 gives it to `labels[]` entries |
| JCL-B9, B12 | which digest a reworded criterion is compared with | no: `labels[]` names `criterion_digest` |
| JCL-B12, B17, B31, PCI-B12 | a label confirmed with its old status after a fixture change | no: B31 covers the present fixture |
| JCL-B28, B12 | a `reviewed` case whose labels are all `stale` | no: B28 does not read it |
| JCL-B28, JEV-B10 | a "current" label and one not `stale` | no: one term |
| JCL-B6, B28 | `MET` on the variant of a blocker with no label or answer | no: B6 means blockers with a finding |
| JCL-B18, JEV-B15 | `unscored` gate with enough cases, or with harvested ones only | no: next act corrected in both |
| JEV-B2, LPC-B10 | label written by a bulk confirmation | no: B2 says "label or act" |
| JEV-B3, JCL-B28 | an agent's trial label beside a built answer | no: B3 excepts B28 |
| JEV-B6, B7 | BACK whose earlier unit changed the named file | no: neither |
| JEV-B7, B5, B19 | an audit judge disagrees with a block | no: B7 means an `explicit` label |
| JEV-B8, B10 | an agent records an answer that the judge matches | no: B8 is about a judgement |
| JEV-B14, JCL-B16, B17 | the example gate of 31 labels in state `provisional` | no: it cannot pass the bar, so `below_bar` |
| JEV-B17, JCL-B17 | built cases only, with a rule of the bar failing | no: the example gate is `provisional` |
| FBK-B12, B19 | two parameters default to 30 | no: B12 names both |
| FBK-B9, JEV-B11 | `labels.rerun_days` set to 7 | no: B9 names it |
| FBK-B11, B12, B19 | a configured `min_labels` | no: B12 reads the parameters |
| JEV-B19, FBK-B19 | a configured `recent_days` | no: B19 names it |
| JEV-B14, JEV-AC5 | "the window": survival or reliability | no: the survival window |
| FBK-B13, JEV-B3 | "kind": `label_kind` or of evidence | no: kind of evidence |
| JEV-B10, JCL-B28 | a `candidate` case whose answer sits beside a person's label that is not `stale` | no: the answer still counts |
| JCL-B9, B28 | reviewed case naming a renamed criterion | no: B28 leaves it out |
| JCL-B29, JEV-B1 | `evals answer` from a pipeline | no: `person` or `agent` |
| JCL-B30, B17 | `bar.json` 0.3, share 0.4 | no: no file changes the limit |
| JCL-B31 and its scenario | same status recorded on an answer that did not count, or that stops counting | no: scenario narrowed |
| JCL-B31 and its scenario, B28 | a counting answer recorded on an invalid case | no: scenario narrowed |
| PCI-B15, JCL-B9 | built answer naming a renamed criterion | no: only a `labels[]` entry makes a case `invalid`, so `labels_stale` |
| PCI-B4, B14, JCL-B28 | is a built answer a label of a pair | no: said |
| LIF-B15, JCL-B14 | candidate case with a `seed` only | no: the cases a score reads |
| JEV-B2, B5, LIF-B23 | kind of a later gate's send-back | no: `fact` |
| JEV-B5, B7, FBK-B10 | a person corrects `disagree` to `agree` | no: unreplaced only |
| FBK-B10, JEV-B8 | a person's `disagree`, then an agent's `agree` | no: the person's counts |
| JEV-B3, FBK-B10 | orphan or replaced label in the counts by kind | no: said |
| JEV-B8, B19, FBK-B9 | a person accepts a 3-day pass | no: or a person's `agree` |
| JEV-B13, B19 | "counted judgements" with `audit` labels only | no: those in `n` |
| JEV-B14, B3, B4 | a confirmation, no ledger row, on the real-runs line | no: labels of any run |
| JEV-B14, B1 | who recorded the scenario's defects | no: said |
| JEV-B14, JCL-B15, PRO-B12 | "real runs" and an authoring trial (a dry run) | no: said in JEV |
| JEV-B15, JCL-B3 | refusal of a `stale` gate | no: names the state |
| JEV-B16, B2, B10 | built answer on a `reviewed` case | no: not a `labels[]` entry |
| JEV-B17, B14 | `provisional` with an agent's `agree` only | no: reads 0 |
| FBK-B19, B12 | why of `min_labels`: judgements or labels | no: labels |
| JEV-B6, B7 | block fixed by the next attempt, or flipped | yes |
| JEV-B4, B5, B18 | a re-read flips, then the window ends | yes |
| JEV-B9, JCL-B15, B17, PRO-B9, PRO-B2, B10 | no label of a person at all | yes |
| JEV-B10, JCL-B29 | an answer recorded twice | yes |
| JEV-B11, FBK-B9 | rerun on day 13 | yes |
| JEV-B12, EVS-B15 | lower bound beside a corrected rate | yes |
| JCL-B19, B20, B21, B28 | reach on a blocker with no answer | yes, left to the plan above |
| JCL-B23, B28, LPC-B3 | built case with a proposed label only | yes |
| JCL-B24, B28, JEV-B14 | stale label in the label counts | yes |
| JCL-B12, LPC-B3, B4, B10 | proposed label beside a stale one, then confirmed | yes |
| JCL-B28, LIF-B16 | cases a replay reruns | yes |
| JCL-B17, LIF-B6, B13, EVS-B16 | `provisional` gate in `stable` and in a trial | yes |
| PRV-B22, FBK-B2, JEV-B2 | pause answered by an agent | yes |
| JEV-B6, B7, B18, FBK-B10 | a block the next attempt fixed, that a person or a re-read then contradicts | no: B6 now names B7 and B18 as exceptions |
| JEV-B3, B21 | the example of 30 labels, two of them about one judgement | no: its scenario gives each a judgement |
| JEV-B5, FBK-B9 | an audit disagreement from another executor | yes |
| JCL-B6, B13, B15 | `MET` on a variant, and `out_of_reach_ok` | yes |
| PCI-B15, JCL-B12 | a patch changes a case's fixture | yes: `fixture_changed` comes before `labels_stale` |
| FBK-B17, JEV-B16 | a case label with no `decided_by` | yes |
| FBK-B8, JEV-B1 | the fields of a label row | yes: B1 adds two |
| JEV-B4, B20, FBK-B11, B12 | the latest evidence is the confirmation of a pass 43 or 45 days old | no: B20 dates it |
| JEV-B5, B21, FBK-B12 | a pass with a recorded defect and a failed check on its file | no: B21 counts one of each kind |
| JEV-B5, B21, FBK-B9 | a person's send-back that also derives a `pushback` label | no: B21 counts one |
| JEV-B19, B21 | `audit` labels on each criterion of one pass | no: `fact` counts the pass once |
| PRO-B12, JEV Purpose, JCL-B15 | "real run" for a trial run | no: run judgements |
| JEV-B10, JCL-B28 | a person's label of one criterion, not `stale`, and another's answer | no: "for that criterion" |
| FBK-B10, B11 | two `audit` labels of one judgement on two criteria | no: replaced per criterion only |
| FBK-B9, JEV-B5 | a retry of a later unit after a PROCEED | no: only a send-back of that unit's work |
| JEV-B15, B17 | a `below_bar` gate with no label of a run | no: B15 writes state, rules and zero lines |
| JEV-B4, OCR-B1 | a check of two commands, one with an outside source | no: asked per command |
| JEV-B5, FBK-B9 | a failed check of a later run on the same file | no: a check of its run |
| LPC-B3, JCL-B28 | a built case with a person's label, a built answer and a proposal | no: LPC-B3 and LPC-AC3 say no person's label |
| FBK-B18, B9 | a gate escape, which always derives a label | no: "without a person's label" |
| JCL-B29, LPC-B16, PRV-B4 | `evals answer --relayed` after an unrelated message of a person | no: `set_by` `agent` |
