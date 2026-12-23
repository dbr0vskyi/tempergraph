# Evidence about a judge's judgements

## Purpose

A judge's grades are trusted only as far as evidence shows them right or wrong, and evidence differs in who or what decided it. This spec owns the closed set of kinds of evidence about one judgement and who decides each, the way every figure and listing counts the kinds side by side, what confirms and what contradicts a judged pass or block from records alone, why an agent's say-so never makes a judge look right, why a person's label is welcome and required nowhere, how a case built with a known answer counts, and the plain words a person reads for each judged gate. One risk stays: a miss that nothing ever catches is in no kind of evidence, so every miss rate from real runs is a lower bound. The independent evidence that lowers it is counted by the figures and is no machinery of its own.

## Depends on

- `feedback-and-judge-reliability.spec.md`: the label row (FBK-B8), derived labels (FBK-B9), figures (FBK-B11), the grade rule (FBK-B12), the queue (FBK-B18)
- `judge-calibration.spec.md`: the case set (JCL-B9), stale labels and fixtures (JCL-B12), tune and holdout (JCL-B11), the bar (JCL-B16), the state (JCL-B17), the figures (JCL-B15, JCL-B24)
- `caller-provenance.spec.md`: who decided an answer (PRV-B14)
- `outside-command-results.spec.md`: an outside source a repository declares (OCR-B1)
- `pull-request-read.spec.md`: only a person's reviews are counted (OUT-B25)
- `improvement-data.spec.md`: parameters with provenance (IMD-B23)
- `security.spec.md`: a label holds no text (SEC-B9)

## Does not own

- The label row, its derivation, the grade rule and the queue: `feedback-and-judge-reliability.spec.md`
- Gold cases, the acceptance bar and the acceptance state: `judge-calibration.spec.md`
- Who counts as a person: `caller-provenance.spec.md`

## Behaviours

### JEV-B1 Every label carries its kind and its decider

WHEN a label about a judgement is written, in the ledger or on a calibration case, THE engine SHALL record in it one `evidence` kind, `fact`, `agent_outcome`, `person_outcome`, `defect` or `construction`, and one `decider`, `program`, `agent` or `person`: `program` for a fact, `agent` for an agent outcome, `person` for a person outcome, and for a defect or a construction whoever recorded it or set its answer, `agent` when that is not recorded.

- GIVEN a pause answered by a person WHEN its label is written THEN it holds `person_outcome` and `person`
- GIVEN a defect that an agent recorded WHEN its label is written THEN it holds `defect` and `agent`
- GIVEN the answer a case was built with, whose setter is not recorded WHEN its label is written THEN its decider is `agent`

### JEV-B2 Which kind evidence takes

WHEN evidence about a judgement is recorded or derived THE engine SHALL give it the kind of what decided it: `fact` for a finding of a program (an `audit` label, a confirmation, a failed check or outside result, a flip), `defect` for a recorded defect, `construction` for a label on a calibration case, and for an act of a person or an agent `person_outcome` when its `decided_by` is `person` ([PRV-B14](caller-provenance.spec.md)) and `agent_outcome` otherwise.

- GIVEN an `audit` label WHEN it is written THEN it holds `fact` and `program`
- GIVEN a send-back that an agent decided on its own WHEN its label is derived THEN it holds `agent_outcome` and `agent`
- GIVEN a label that a person wrote on a calibration case WHEN it is read THEN it holds `construction` and `person`

### JEV-B3 Every kind counts and is shown beside the others

WHEN a figure or a listing counts labels about a judge THE engine SHALL count each label under its kind, drop none, and show the five counts side by side, a total standing only beside them.

- GIVEN 30 labels of which 20 are `agent_outcome`, 6 `fact` and 4 `person_outcome` WHEN a figure is shown THEN it shows `agent_outcome` 20, `fact` 6, `person_outcome` 4, `defect` 0 and `construction` 0, with a total of 30 beside them
- GIVEN labels of one kind only WHEN a figure is shown THEN the other four counts are shown as 0

### JEV-B4 A pass that survives is confirmed

WHEN the window of `reliability.survival_days` days after a judged pass has ended, nothing recorded since the pass contradicts it (JEV-B5) and, where the repository declares an outside source for the judged commit ([OCR-B1](outside-command-results.spec.md)), that source's result for the commit passed THE engine SHALL count the pass as confirmed, a `fact` valued `agree`, with no model call.

- GIVEN a pass 14 days old that nothing contradicts WHEN figures are computed THEN it counts as confirmed
- GIVEN the same pass 13 days old WHEN figures are computed THEN it counts as neither confirmed nor contradicted
- GIVEN a repository that declares an outside source and a pass whose commit has no passed result from it WHEN figures are computed THEN the pass is not confirmed

### JEV-B5 A pass is contradicted by what is recorded after it

WHEN a send-back to the judged unit by a person or an agent, a defect recorded against its run, a check or command that failed on a file the judged unit wrote, a failed outside result for its commit, a second judge's `audit` disagreement, or a block at a re-read of the same, unchanged work is recorded after a judged pass THE engine SHALL count the pass as contradicted, a `disagree` of that evidence's kind (JEV-B2), whenever it was recorded and never as confirmed.

- GIVEN a pass and a person's send-back to its unit on day 3 WHEN figures are computed THEN the pass counts as contradicted by `person_outcome`
- GIVEN a pass counted as confirmed on day 14 WHEN a defect is recorded against its run on day 20 THEN it counts as contradicted by `defect` and not as confirmed
- GIVEN a pass and a failed check on a file that another unit wrote WHEN figures are computed THEN that check does not contradict the pass

### JEV-B6 A block is confirmed when the next attempt fixed what it named

WHEN a judged block (RETRY, BACK or ESCALATE) is followed by an attempt of the same unit that changed a file a blocking criterion's place named and then passed THE engine SHALL count the block as confirmed, a `fact` valued `agree`, with no model call.

- GIVEN a block whose blocker named `docs/a.md` and a next attempt that changed that file and passed WHEN figures are computed THEN the block is confirmed
- GIVEN the same block and a next attempt that changed only `docs/b.md` and passed WHEN figures are computed THEN it is not confirmed
- GIVEN a block whose blockers named no file of the workspace WHEN figures are computed THEN it is never confirmed

### JEV-B7 A block is contradicted when it is overridden or flips

WHEN a judged block is overridden ([FBK-B9](feedback-and-judge-reliability.spec.md) `override`), or the next attempt of its unit passes though no file that a blocking criterion's place named changed, THE engine SHALL count the block as contradicted, a `disagree` of that evidence's kind (JEV-B2), and never as confirmed.

- GIVEN a block overridden by a person's proceed on an ESCALATE whose check passed WHEN figures are computed THEN it counts as contradicted by `person_outcome`
- GIVEN a block and a next attempt that changed none of the files its blockers named and passed WHEN figures are computed THEN it counts as contradicted by `fact`
- GIVEN the same block and a next attempt that changed a named file and passed WHEN figures are computed THEN it counts as confirmed (JEV-B6)

### JEV-B8 An agent's say-so never makes a judge look right

WHEN an agent decided the outcome that is evidence about a judgement THE engine SHALL count it in `n`, every rate and every minimum of the grade only as a `disagree`, a pass or a block counting as right only through its confirmation (JEV-B4, JEV-B6).

- GIVEN an agent's accepted approval of a pass that is 3 days old WHEN figures are computed THEN `agent_outcome` shows 1 and `n` is unchanged
- GIVEN that pass at 14 days with nothing contradicting it WHEN figures are computed THEN the confirmation of JEV-B4 counts, `n` is one higher and `agent_outcome` shows 1
- GIVEN an agent's send-back after a pass WHEN figures are computed THEN it counts as a `disagree` under `agent_outcome`

### JEV-B9 A person is optional

WHEN a binding is graded ([FBK-B12](feedback-and-judge-reliability.spec.md)) or its state is read ([JCL-B17](judge-calibration.spec.md)) THE engine SHALL reach `reliable` and `accepted` from evidence of every kind with no label or decision of a person once the minimums of FBK-B12, JCL-B16 and JCL-B17 are met, and SHALL count a person's label or decision whenever one exists, showing it apart under `person_outcome`.

- GIVEN a binding with 24 counted labels of kinds `fact`, `agent_outcome` and `defect` and none of a person, 6 of them known bad, a label in the last 30 days, a false pass rate under 0.15 and a passing live score WHEN graded THEN it is `reliable`
- GIVEN a gate whose built cases meet every rule of the bar with 20 known-bad findings, 20 known-bad judgements of kinds `fact` and `defect` from real runs and no label of a person WHEN `evals bar` runs THEN its state is `accepted`
- GIVEN that gate with 5 such judgements WHEN `evals bar` runs THEN its state is `provisional`

### JEV-B10 The answer a case was built with counts by construction

WHEN a case of provenance `synthetic` holds the answer it was built with (a criterion, an expected status, a reason) recorded with the digests of the criterion's text, its check method and its fixture, none of them stale ([JCL-B12](judge-calibration.spec.md)), and the reason names a path that exists in the fixture, THE engine SHALL count the answer as a label of kind `construction` in the case's split ([JCL-B11](judge-calibration.spec.md)), with no label of a person.

- GIVEN a built case in the `tune` split whose reason names `workspace/a.md` and that file exists in its fixture WHEN a score reads the gate THEN the answer counts as `construction` in the `tune` split
- GIVEN that case after its fixture changed WHEN a score reads the gate THEN the answer does not count
- GIVEN a reason that names no path of the fixture WHEN a score reads the gate THEN the answer does not count

### JEV-B11 The survival window is a named parameter

WHEN the window of a judged pass is read THE engine SHALL read its length from the parameter `reliability.survival_days`, 14 days, with provenance `default_no_data` ([IMD-B23](improvement-data.spec.md)), a default that has no data behind it and is changed only by a configuration change.

- GIVEN no configuration WHEN the window is read THEN it is 14 days and the parameter shows `default_no_data`

### JEV-B12 A miss rate from real runs is printed as a lower bound

WHEN `labels grades` prints `false_pass_rate` or `false_block_rate` of a binding THE engine SHALL print each as a lower bound, the words `at least` before it in the text and `lower_bound` true beside it in `--json`.

- GIVEN 2 contradicted passes among 40 counted passes WHEN `labels grades` prints the binding THEN `false_pass_rate` reads `at least 0.05`
- GIVEN no contradicted pass WHEN `labels grades` prints the binding THEN `false_pass_rate` reads `at least 0.00`

### JEV-B13 The independent evidence that lowers the bound is counted

WHEN `labels grades` prints the figures of a binding THE engine SHALL print beside the miss rates three counts of the counted judgements, each shown when it is 0: those re-judged by a second judge on another executor ([FBK-B9](feedback-and-judge-reliability.spec.md) `audit`), those whose gate's check ran a command, and those followed by a person's review of the run's pull request ([OUT-B25](pull-request-read.spec.md)).

- GIVEN 40 counted judgements of which 12 were re-judged, 30 have a gate whose check ran a command and 5 were followed by a person's review WHEN `labels grades` prints the binding THEN it prints 12, 30 and 5 beside the miss rates
- GIVEN a binding with none of the three WHEN `labels grades` prints it THEN it prints 0, 0 and 0

### JEV-B14 The words a person reads for a judged gate

WHEN `evals bar` or `labels grades` lists a judged gate THE engine SHALL print these lines in this order: `measured on built cases` with the count of labels of kind `construction` (`labels_by_construction` in `--json`), `measured on real runs` with the count of labels of each other kind, `confirmed by a person` with the count of labels whose decider is `person` and how many of them were confirmed in bulk, and `state`.

- GIVEN a gate scored on 31 labels of kind `construction`, 4 of them a person's with 3 confirmed in bulk, and on 12 labels of real runs (7 `fact`, 3 `agent_outcome`, 2 `defect`), in the state `provisional` WHEN `evals bar` lists it THEN its lines read `measured on built cases: 31`, `measured on real runs: 12 (fact 7, agent_outcome 3, person_outcome 0, defect 2)`, `confirmed by a person: 4 (3 in bulk)` and `state: provisional`
- GIVEN a gate with no label from real runs WHEN `labels grades` lists it THEN `measured on real runs` reads 0 with each of the four kinds at 0

### JEV-B15 A refusal names what is missing and one next act

WHEN a listing, a refusal or a finding says that a judge is not accepted or that a gate has no measure THE engine SHALL write it as the line of JEV-B14 that is missing or the rule of the bar that fails, with one next act that helps, in words that never say a person must label.

- GIVEN `stable` validated for a gate with no built case and no label from real runs WHEN it is refused THEN the text says the gate is measured on neither and names one next act, adding a case built with a known answer and running `evals score`
- GIVEN a `provisional` gate WHEN `stable` is refused THEN the text says it is measured on built cases, not on real runs, and names one next act, running the workflow so that real runs add evidence

### JEV-B16 A label without its kind or decider is read from its source or its place

WHEN a label holds no `evidence` or no `decider` THE engine SHALL read its kind and decider from its `source`, `person` as `person_outcome` and `person`, `agent` as `agent_outcome` and `agent`, `fact` as `fact` and `program`, and from its place, a label on a calibration case as `construction` and `person`, rewriting no stored row.

- GIVEN a ledger row of `source` `agent` with neither field WHEN figures are computed THEN it counts under `agent_outcome` and the ledger file's bytes are unchanged
- GIVEN a case label that a person confirmed in bulk and that holds neither field WHEN figures are computed THEN it counts as `construction` and `person`, stays marked as confirmed in bulk, and `labels_bulk_confirmed` counts it ([JCL-B24](judge-calibration.spec.md))

### JEV-B17 A gate measured on built cases says so

WHEN a listing prints the state `provisional` THE engine SHALL print after it that the gate does not satisfy `stable` by itself and, when no label from real runs counts, the words `measured on built cases, not on real runs`.

- GIVEN a gate measured on built cases only WHEN `evals bar` lists it THEN its state line reads `provisional`, `measured on built cases, not on real runs` and `does not satisfy stable by itself`
- GIVEN a `provisional` gate with 12 labels from real runs WHEN `evals bar` lists it THEN its state line reads `provisional` and `does not satisfy stable by itself` and not `measured on built cases, not on real runs`

## Acceptance criteria

- JEV-AC1 (JEV-B1, JEV-B2, JEV-B16): A fixture ledger of rows with `source` `person`, `agent` and `fact` and none of the two fields, and rows derived from fixture run logs for a person's answer, an agent's own answer and an audit judge, each read under its kind and decider as closed words with no text ([SEC-B9](security.spec.md)), and no stored row's bytes change
- JEV-AC2 (JEV-B3): A fixture figure over labels of every kind shows the five counts side by side and a total only beside them, in the text and in the `--json`
- JEV-AC3 (JEV-B4, JEV-B5, JEV-B11): A fixture pass is neither confirmed nor contradicted at 13 days, confirmed at 14 days with nothing recorded, and contradicted, also after it was confirmed, by each of a send-back, a defect, a failed check on a file its unit wrote, a failed outside result, a second judge's `audit` disagreement and a block of unchanged work, with no model call and the window read from `reliability.survival_days` with provenance `default_no_data`
- JEV-AC4 (JEV-B6, JEV-B7): A fixture block is confirmed by a next attempt that changed a file its blocker named and passed, is never confirmed when its blockers named no file, and is contradicted by an override and by a next attempt that passed with no named file changed
- JEV-AC5 (JEV-B8): A fixture binding whose only evidence of right judgements is an agent's accepted approvals of passes younger than the window shows them under `agent_outcome` and counts them in no `n`, no rate and no grade, and an agent's send-back counts as a `disagree`
- JEV-AC6 (JEV-B9): A fixture binding with labels of kinds `fact`, `agent_outcome` and `defect` and none of a person that meets every minimum is graded `reliable`, a fixture gate with built cases that meet the bar and enough known-bad judgements from real runs reaches `accepted` with no label of a person, and a person's label added to either counts and shows under `person_outcome`
- JEV-AC7 (JEV-B10): A fixture built case counts as `construction` while its fixture and criterion digests hold and its reason names a path of its fixture, stops counting after the fixture or the criterion changes or when the reason names no such path, and stays `tune` once an author was shown it
- JEV-AC8 (JEV-B12, JEV-B13): `labels grades` on a fixture prints each miss rate as `at least` with `lower_bound` true in `--json`, and the three counts of independent evidence beside it, zero counts included
- JEV-AC9 (JEV-B14, JEV-B15, JEV-B17): `evals bar` and `labels grades` on fixture gates print the lines `measured on built cases`, `measured on real runs`, `confirmed by a person` and the state in that order, a `provisional` gate adds that it does not satisfy `stable` by itself, no listing, refusal or finding says that a person must label, and a `stable` refusal for a gate with no measure and one for a gate measured on built cases only each name the missing measure and one next act
