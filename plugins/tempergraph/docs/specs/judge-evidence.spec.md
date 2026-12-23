# Evidence about a judge's judgements

## Purpose

A judge's grades are trusted only as far as evidence shows them right or wrong, and evidence differs in who or what decided it. This spec owns the closed set of kinds of evidence about one judgement and who decides each, the way every figure and listing counts the kinds side by side, what confirms and what contradicts a judged pass or block from records alone, why an agent's say-so about a judgement never makes a judge look right, why a person's label is welcome and required nowhere, how a case built with a known answer counts, and the plain words a person reads for each judged gate. A run judgement is a judgement of any run, trial and dry runs included, that the ledger's labels speak about, as against a built case. The printed words `measured on real runs` count run judgements, those of trial and dry runs too, though a promotion does not count these as real runs. One risk stays: a miss that nothing ever catches is in no kind of evidence, so every miss rate from runs is a lower bound. The independent evidence that lowers it is counted by the figures and is no machinery of its own.

## Depends on

- `feedback-and-judge-reliability.spec.md`: the label row (FBK-B8), derived labels (FBK-B9), figures (FBK-B11), the grade rule (FBK-B12), the queue (FBK-B18)
- `judge-calibration.spec.md`: the case set (JCL-B9), stale labels and fixtures (JCL-B12), tune and holdout (JCL-B11), the bar (JCL-B16), the state (JCL-B17), the figures (JCL-B15, JCL-B24)
- `built-calibration-cases.spec.md`: the cases a score reads (JCL-B28), a built answer (JCL-B29)
- `judge-and-verdict.spec.md`: the re-read of a judgement (JDG-B17)
- `session-contract.spec.md`: the model family an executor declares for an alias (SSN-B4)
- `caller-provenance.spec.md`: who decided an answer (PRV-B14)
- `outside-command-results.spec.md`: an outside source a repository declares (OCR-B1)
- `pull-request-read.spec.md`: only a person's reviews are counted (OUT-B25)
- `improvement-data.spec.md`: parameters with provenance (IMD-B23)
- `security.spec.md`: a label holds no text (SEC-B9)

## Does not own

- The label row, its derivation, the grade rule and the queue: `feedback-and-judge-reliability.spec.md`
- Gold cases, the acceptance bar and the acceptance state: `judge-calibration.spec.md`
- When a judgement is re-read and what verdict follows: `judge-and-verdict.spec.md`
- Who counts as a person: `caller-provenance.spec.md`

## Behaviours

### JEV-B1 Every label carries its kind and its decider

WHEN a label about a judgement is written, in the ledger or on a calibration case, THE engine SHALL record in it one `evidence` kind, `fact`, `agent_outcome`, `person_outcome`, `defect` or `construction`, and one `decider`, `program`, `agent` or `person`: `program` for a fact, `agent` for an agent outcome, `person` for a person outcome, and for a defect or a construction whoever recorded it or set its answer, `agent` when that is not recorded.

- GIVEN a pause answered by a person WHEN its label is written THEN it holds `person_outcome` and `person`
- GIVEN a defect that an agent recorded WHEN its label is written THEN it holds `defect` and `agent`
- GIVEN the answer a case was built with, whose setter is not recorded WHEN it is counted THEN it is `construction`, decided by `agent`

### JEV-B2 Which kind evidence takes

WHEN evidence about a judgement is recorded or derived THE engine SHALL give it one kind: `fact` for a program (an `audit` label, a confirmed pass or block, a later gate's send-back, a failed check, command or outside result, a flip), `defect` for a recorded defect, `construction` for a built answer (JEV-B10), and for any other label or act of a person or an agent, on a case too, `person_outcome` when its `decided_by` is `person` ([PRV-B14](caller-provenance.spec.md)), else `agent_outcome`.

- GIVEN an `audit` label WHEN it is written THEN it holds `fact` and `program`
- GIVEN a send-back that an agent decided on its own WHEN its label is derived THEN it holds `agent_outcome` and `agent`
- GIVEN a label that a person wrote on a case, built or harvested WHEN it is read THEN it holds `person_outcome` and `person`

### JEV-B3 Every kind counts and is shown beside the others

WHEN a figure or a listing counts labels about a judge THE engine SHALL count each of them under its kind, leaving none out for who decided it, except as FBK-B10, JCL-B28, JEV-B8, JEV-B19 and JEV-B21 say, and show the five counts side by side, a total standing only beside them.

- GIVEN 30 labels, each about a judgement of its own, of which 20 are `agent_outcome`, 6 `fact` and 4 `person_outcome` WHEN a figure is shown THEN it shows `agent_outcome` 20, `fact` 6, `person_outcome` 4, `defect` 0 and `construction` 0, with a total of 30 beside them
- GIVEN labels of one kind only WHEN a figure is shown THEN the other four counts are shown as 0

### JEV-B4 A pass that survives is confirmed

WHEN the window of `reliability.survival_days` days after a judged pass has ended, nothing recorded since the pass contradicts it (JEV-B5), no re-read contradicted it (JEV-B18) and, for each command of the gate's check that the repository declares an outside source for ([OCR-B1](outside-command-results.spec.md)), that source's result for the judged commit passed THE engine SHALL count the pass as confirmed, a `fact` valued `agree` dated as JEV-B20 says, with no model call.

- GIVEN a pass 14 days old that nothing contradicts WHEN figures are computed THEN it counts as confirmed
- GIVEN the same pass 13 days old WHEN figures are computed THEN it counts as neither confirmed nor contradicted
- GIVEN a gate whose check asks for a command that has an outside source, and a pass whose commit has no passed result from it WHEN figures are computed THEN the pass is not confirmed

### JEV-B5 A pass is contradicted by what is recorded after it

WHEN after a judged pass a send-back to its unit by a person, an agent or a later gate, an unreplaced `approval`, `rerun`, `pushback` or `explicit` `disagree` about it (FBK-B9, FBK-B10), an `audit` `disagree` of a judge on another executor, a defect against its run, a failed check or command of its run on a file its unit wrote or a failed outside result for its commit is recorded THE engine SHALL count the pass as contradicted, never confirmed, as a `disagree` of the evidence's kind (JEV-B2).

- GIVEN a pass and a person's `reworked` approval of it WHEN figures are computed THEN the pass counts as contradicted by `person_outcome` and not as confirmed
- GIVEN a pass counted as confirmed on day 14 WHEN a defect is recorded against its run on day 20 THEN it counts as contradicted by `defect` and not as confirmed
- GIVEN a pass and a failed check on a file that another unit wrote WHEN figures are computed THEN that check does not contradict the pass

### JEV-B6 A block is confirmed when the next attempt fixed what it named

WHEN the next attempt of a unit after a judged block of it (RETRY, BACK or ESCALATE) itself changes a file a blocking criterion's place named and then passes, the block contradicted by neither JEV-B7 nor JEV-B18, THE engine SHALL count the block as confirmed, a `fact` valued `agree` dated as JEV-B20 says, with no model call.

- GIVEN a block whose blocker named `docs/a.md` and a next attempt that changed that file and passed WHEN figures are computed THEN the block is confirmed
- GIVEN the same block and a next attempt that changed only `docs/b.md` and passed WHEN figures are computed THEN it is not confirmed
- GIVEN that block as a BACK to an earlier unit, which changed `docs/a.md`, and a next attempt that changed nothing and passed WHEN figures are computed THEN it is neither confirmed nor contradicted

### JEV-B7 A block is contradicted when it is overridden or flips

WHEN a judged block is overridden ([FBK-B9](feedback-and-judge-reliability.spec.md) `override`) or has an unreplaced `explicit` `disagree` about it (FBK-B10), or the next attempt of its unit passes though its blockers' places named at least one file and none of those files was changed since the block, THE engine SHALL count the block as contradicted, a `disagree` of that evidence's kind (JEV-B2), and never as confirmed.

- GIVEN a block overridden by a person's proceed on an ESCALATE whose check passed WHEN figures are computed THEN it counts as contradicted by `person_outcome`
- GIVEN a block and a next attempt that passed with none of the files its blockers named changed since the block, by any unit, WHEN figures are computed THEN it counts as contradicted by `fact`
- GIVEN a block whose blockers named no file and a next attempt that passed WHEN figures are computed THEN it counts as neither confirmed nor contradicted

### JEV-B18 A verdict that flips at a re-read is contradicted

WHEN a re-read (JDG-B17) gives a judgement that fails no blocker where the first judgement failed one, or fails a blocker where the first failed none, THE engine SHALL count the first judgement's block or pass as contradicted, never confirmed, a `disagree` of kind `fact`, with no model call and no change to the attempt's verdict.

- GIVEN a first judgement that failed one blocker and a re-read that grades every blocker `MET` WHEN figures are computed THEN the first judgement counts as a block contradicted by `fact`
- GIVEN a first judgement that failed no blocker and marked its gap, and a re-read that fails a blocker WHEN figures are computed after the window of JEV-B4 has ended THEN the first judgement counts as a pass contradicted by `fact` and not as confirmed
- GIVEN a first judgement that failed blocker `a` and a re-read that passes `a` and fails blocker `b` WHEN figures are computed THEN the re-read contradicts nothing

### JEV-B8 An agent's say-so about a judgement never makes a judge look right

WHEN a label of kind `agent_outcome` about a judgement is counted THE engine SHALL count it in `n`, every rate and every minimum of the grade only as a `disagree`, a pass or a block counting as right only through its confirmation (JEV-B4, JEV-B6) or a person's `agree`.

- GIVEN an agent's accepted approval of a pass that is 3 days old WHEN figures are computed THEN `agent_outcome` shows 1 and `n` is unchanged
- GIVEN that pass at 14 days with nothing contradicting it WHEN figures are computed THEN the confirmation of JEV-B4 counts, `n` is one higher and `agent_outcome` shows 1
- GIVEN an agent's send-back after a pass WHEN figures are computed THEN it counts as a `disagree` under `agent_outcome`

### JEV-B19 An audit judge's agreement never makes a judge look right

WHEN an `audit` label is counted THE engine SHALL count it in `audit_agreement` and under its kind (JEV-B3) and, except as a contradiction of a pass (JEV-B5), leave it out of `n`, the false pass and false block rates, the known-bad judgements and the labels of the last `reliability.recent_days` days that [FBK-B12](feedback-and-judge-reliability.spec.md) asks for, a pass or a block counting as right only through its confirmation (JEV-B4, JEV-B6) or a person's `agree`.

- GIVEN `audit` labels that agree on each criterion of a pass 3 days old WHEN figures are computed THEN `fact` counts the pass once (JEV-B21), `audit_agreement` counts each criterion and `n` is unchanged
- GIVEN a binding whose older labels meet every count and rate of FBK-B12 and whose only labels of the last 30 days are `audit` labels that agree WHEN it is graded THEN it is `unmeasured`

### JEV-B21 One judgement counts once for each kind, decider and value

WHEN more than one label or other evidence of one kind, decider and value speaks about one run judgement THE engine SHALL count them as one label in every figure, in `n` if it would count any of them there, dated as the latest of those it would count, else of them all, `audit_agreement` counting each criterion.

- GIVEN a pass with a defect that a person recorded and a failed check on a file its unit wrote WHEN figures are computed THEN `n` counts one `defect` and one `fact` `disagree`, and the judgement counts once as known bad
- GIVEN a pass that two failed checks and a later gate's send-back contradict WHEN figures are computed THEN `fact` counts one `disagree`
- GIVEN a person's send-back that also derives a `pushback` label WHEN figures are computed THEN one `person_outcome` `disagree` counts

### JEV-B9 A person is optional

WHEN a binding is graded ([FBK-B12](feedback-and-judge-reliability.spec.md)) or its state is read ([JCL-B17](judge-calibration.spec.md)) THE engine SHALL reach `reliable` and `accepted` on the minimums of FBK-B12, JCL-B16 and JCL-B17 whether or not a label or decision of a person is among the evidence, asking for none.

- GIVEN a binding with 24 counted labels of kinds `fact`, `agent_outcome` and `defect` and none of a person, 6 of the judgements they speak about known bad, a label in the last 30 days, a false pass rate under 0.15 and a passing live score WHEN graded THEN it is `reliable`
- GIVEN a gate whose built cases meet every rule of the bar with 20 known-bad findings, 20 known-bad run judgements of kinds `fact` and `defect` and no label of a person WHEN `evals bar` runs THEN its state is `accepted`
- GIVEN that gate with 5 such judgements WHEN `evals bar` runs THEN its state is `provisional`

### JEV-B10 The answer a case was built with counts by construction

WHEN a case of provenance `synthetic` holds a built answer (JCL-B29) recorded for its criterion's present text and check method and the present fixture, with a reason that holds the path of a file of that fixture, relative to the fixture or to its `workspace/`, THE engine SHALL count the answer as a `construction` label in the case's split (JCL-B11), whatever labels of a person the case holds, a score reading in its place one of them for that criterion that is not `stale` (JCL-B12, JCL-B28).

- GIVEN a built case in the `tune` split whose built answer's reason holds `workspace/a.md`, a file of its fixture WHEN a score reads the gate THEN the answer counts as `construction` in the `tune` split
- GIVEN that case after its fixture changed WHEN a score reads the gate THEN the answer does not count
- GIVEN a reason that holds no path of the fixture WHEN a score reads the gate THEN the answer does not count

### JEV-B11 The survival window is a named parameter

WHEN the window of a judged pass is read THE engine SHALL read its length from the parameter `reliability.survival_days` ([IMD-B23](improvement-data.spec.md)), 14 days, `default_no_data` and kept with its sentence of why, a default with no data behind it that only a configuration change alters.

- GIVEN no configuration WHEN the window is read THEN it is 14 days and the parameter shows `default_no_data` and why: a rerun within that span (`labels.rerun_days`) already reads as disagreement, so a pass that outlasts it was not redone

### JEV-B20 Each piece of evidence has a date

WHEN the windows of FBK-B11 and FBK-B12 read evidence about a run judgement THE engine SHALL date a confirmed pass at the end of its survival window, what the next attempt decides about a block (JEV-B6, JEV-B7) at that attempt's pass and any other evidence at the time it was recorded.

- GIVEN a binding that meets every other minimum of FBK-B12 and whose latest evidence is the confirmation of a pass made 43 days ago WHEN it is graded THEN it is `reliable`
- GIVEN that binding with the pass made 45 days ago WHEN it is graded THEN it is `unmeasured`
- GIVEN a block judged 40 days ago whose next attempt passed 29 days ago WHEN figures are computed THEN its confirmation is dated 29 days ago

### JEV-B12 A miss rate from runs is printed as a lower bound

WHEN a listing or a report prints a false pass or false block rate computed from the labels of run judgements THE engine SHALL print it as a lower bound, the words `at least` before it in the text and `lower_bound` true beside it in `--json`.

- GIVEN 2 contradicted passes among 40 counted passes WHEN `labels grades` prints the binding THEN `false_pass_rate` reads `at least 0.05`
- GIVEN no contradicted pass WHEN `labels grades` prints the binding THEN `false_pass_rate` reads `at least 0.00`

### JEV-B13 The independent evidence that lowers the bound is counted

WHEN `labels grades` prints the figures of a binding THE engine SHALL print beside the miss rates three counts of the judgements that the labels in its `n` speak about, each also when 0: those a second judge of another model family re-judged, as the run's session records and the executors' declared families (SSN-B4) show, an equal or unknown family not counting; those whose gate's check ran a command; and those that a person's review of the run's pull request followed (OUT-B25).

- GIVEN a binding whose `n` speaks about 40 judgements, of which 12 were re-judged by a judge of another model family, 30 have a gate whose check ran a command and 5 were followed by a person's review WHEN `labels grades` prints the binding THEN it prints 12, 30 and 5 beside the miss rates
- GIVEN 6 judgements re-judged by a judge on another executor of the same model family WHEN `labels grades` prints the binding THEN the first count holds none of them
- GIVEN a binding with none of the three WHEN `labels grades` prints it THEN it prints 0, 0 and 0

### JEV-B14 The words a person reads for a judged gate

WHEN `evals bar` or `labels grades` lists a judged gate THE engine SHALL print in this order `measured on built cases`, the labels a score reads on `synthetic` cases, by kind (JCL-B28; `labels_on_built_cases` in `--json`), `measured on real runs`, the labels of any run that the binding's `n` counts (FBK-B11), by kind, `confirmed by a person`, how many labels that a score reads on any case, or that `n` counts, have the decider `person` and how many of those were confirmed in bulk, and `state`.

- GIVEN a gate whose score reads 27 built answers that an agent recorded and 4 labels a person wrote on `synthetic` cases, 3 of them confirmed in bulk, and whose binding's `n` counts 12 labels of runs (7 `fact`, 3 `agent_outcome` and 2 `defect` that an agent recorded), in the state `below_bar` WHEN `evals bar` lists it THEN its lines read `measured on built cases: 31 (fact 0, agent_outcome 0, person_outcome 4, defect 0, construction 27)`, `measured on real runs: 12 (fact 7, agent_outcome 3, person_outcome 0, defect 2, construction 0)`, `confirmed by a person: 4 (3 in bulk)` and `state: below_bar`
- GIVEN a gate whose only labels of runs are an agent's approvals of passes younger than `reliability.survival_days` WHEN `labels grades` lists it THEN `measured on real runs` reads 0 with each of the five kinds at 0, and the figures show them under `agent_outcome`
- GIVEN a binding whose only label is a person's `disagree` on an authoring trial's pass WHEN `labels grades` lists its gate THEN `measured on real runs` and `confirmed by a person` each count it

### JEV-B15 A refusal names what is missing and one next act

WHEN a listing, a refusal or a finding says that a judge is not accepted or that a gate has no measure THE engine SHALL write in it the gate's state with what JEV-B17 adds, each rule of the bar that fails, each of `measured on built cases` and `measured on real runs` (JEV-B14) that reads 0, and one next act that helps, in words that never say a person must label.

- GIVEN `stable` validated for a gate with no case that a score reads and no label of a run WHEN it is refused THEN the text says the gate is measured on neither and names one next act, adding a case built with a known answer
- GIVEN a `provisional` gate whose `measured on real runs` reads 0 WHEN `stable` is refused THEN the text says it is measured on built cases, not on real runs, and names one next act, running the workflow so that its runs add evidence
- GIVEN a `below_bar` gate whose `measured on real runs` reads 0 WHEN `stable` is refused THEN the text holds `below_bar`, each rule of the bar that fails, `measured on real runs` reading 0 and one next act

### JEV-B16 A label without its kind or decider is read from its source or its place

WHEN a ledger row or a `labels[]` entry holds no `evidence` or no `decider` THE engine SHALL read both from its `source`, `person` as `person_outcome` and `person`, `agent` as `agent_outcome` and `agent`, `fact` as `fact` and `program`, or, for a label on a case, as `person_outcome` and `person` when it holds `by_person` true or `decided_by` `person`, or neither of the two in a `reviewed` case, and as `agent_outcome` and `agent` otherwise, rewriting no stored row.

- GIVEN a ledger row of `source` `agent` with neither field WHEN figures are computed THEN it counts under `agent_outcome` and the ledger file's bytes are unchanged
- GIVEN a case label that a person confirmed in bulk and that holds neither field WHEN figures are computed THEN it counts as `person_outcome` and `person`, stays marked as confirmed in bulk, and `labels_bulk_confirmed` counts it ([JCL-B24](judge-calibration.spec.md))
- GIVEN a label with neither field that an agent's authoring-trial grade wrote on a `candidate` case WHEN it is read THEN it is `agent_outcome` and `agent`

### JEV-B17 A gate measured on built cases says so

WHEN a listing prints the state `provisional` THE engine SHALL print after it that the gate does not satisfy `stable` by itself and, when `measured on real runs` (JEV-B14) reads 0, the words `measured on built cases, not on real runs`.

- GIVEN a `provisional` gate measured on built cases only WHEN `evals bar` lists it THEN its state line reads `provisional`, `measured on built cases, not on real runs` and `does not satisfy stable by itself`
- GIVEN a `provisional` gate whose `measured on real runs` reads 12 WHEN `evals bar` lists it THEN its state line reads `provisional` and `does not satisfy stable by itself` and not `measured on built cases, not on real runs`

## Acceptance criteria

- JEV-AC1 (JEV-B1, JEV-B2, JEV-B16): A fixture ledger of rows with `source` `person`, `agent` and `fact` and none of the two fields, a case label with neither field that holds `by_person` true and one that holds `by_person` false, and rows derived from fixture run logs for a person's answer, an agent's own answer and an audit judge, each read under its kind and decider as closed words with no text ([SEC-B9](security.spec.md)), a built answer on a `reviewed` case staying `construction`, and no stored row's bytes change
- JEV-AC2 (JEV-B3): A fixture figure over labels of every kind shows the five counts side by side and a total only beside them, in the text and in the `--json`
- JEV-AC3 (JEV-B4, JEV-B5, JEV-B11): A fixture pass is neither confirmed nor contradicted at 13 days, confirmed at 14 days with nothing recorded, not confirmed then where a command of its gate's check has a declared outside source with no passed result for its commit, and contradicted, also after it was confirmed, by each of a send-back to its unit, a `disagree` approval, rerun, pushback or `explicit` label about it, an `audit` `disagree` of a judge on another executor, a defect, a failed check of its run on a file its unit wrote and a failed outside result, and by no `disagree` that a later label replaced, with no model call and the window read from `reliability.survival_days` with provenance `default_no_data`
- JEV-AC4 (JEV-B6, JEV-B7): A fixture block is confirmed by a next attempt that changed a file its blocker named and passed, is neither confirmed nor contradicted by a next attempt when its blockers named no file or when only the earlier unit of a BACK changed the named file, and is contradicted by an override, by an `explicit` label that disagrees with it and by a next attempt that passed with no named file changed since the block
- JEV-AC5 (JEV-B8): A fixture binding whose only evidence of right judgements is an agent's accepted approvals of passes younger than the survival window shows them under `agent_outcome` and counts them in no `n`, no rate and no grade, an agent's send-back counts as a `disagree` and a person's accepted approval counts in `n`
- JEV-AC6 (JEV-B9, JEV-B3): A fixture binding with labels of kinds `fact`, `agent_outcome` and `defect` and none of a person that meets every minimum is graded `reliable`, a fixture gate with built cases that meet the bar and enough known-bad run judgements reaches `accepted` with no label of a person, and a person's label added to either counts and shows under `person_outcome`
- JEV-AC7 (JEV-B10): A fixture built case counts as `construction` while its built answer's digests hold and its reason holds a path of its fixture, also beside a person's `stale` label, stops counting after the fixture or the criterion changes or when the reason holds no such path, and stays `tune` once an author was shown it
- JEV-AC8 (JEV-B12, JEV-B13): `labels grades` on a fixture prints each miss rate as `at least` with `lower_bound` true in `--json`, and the three counts of independent evidence beside it, zero counts included, the first holding only judgements that a judge of another model family re-judged
- JEV-AC9 (JEV-B14, JEV-B15, JEV-B17): `evals bar` and `labels grades` on fixture gates print `measured on built cases` and `measured on real runs`, each by kind, `confirmed by a person` with the number confirmed in bulk, and the state, in that order; a `provisional` gate adds that it does not satisfy `stable` by itself; no listing, refusal or finding says that a person must label; a person's label of an authoring trial counts under `measured on real runs` and an agent's `agree` does not, a `stable` refusal for a gate with no measure and one for a gate measured on built cases only each name the missing measure and one next act, one for a `stale` gate names its state and one for a `below_bar` gate names its state, each failing rule and one next act
- JEV-AC10 (JEV-B18, JEV-B4): A fixture run log with a re-read that passes every blocker the first judgement failed counts the first judgement as a block contradicted by `fact`, one with a gap-only first judgement and a re-read that fails a blocker counts it as a pass contradicted by `fact` and, after the window, not as confirmed, and one whose re-read fails another blocker counts neither, with no model call and no change to any verdict
- JEV-AC11 (JEV-B19): A fixture binding whose `audit` labels agree counts each criterion in `audit_agreement` and each pass once under `fact`, with `n`, both rates and the known-bad count as without them, and one whose only labels of the last `reliability.recent_days` days are those is graded `unmeasured`
- JEV-AC12 (JEV-B20): A fixture binding that meets every other minimum of FBK-B12 and whose latest evidence is the confirmation of a pass is graded `reliable` when the pass is 43 days old and `unmeasured` when it is 45 days old, and a confirmation of a block is dated at the next attempt's pass
- JEV-AC13 (JEV-B21): A fixture pass contradicted by a person's recorded defect, two failed checks of its run on files its unit wrote and a later gate's send-back counts one `defect` and one `fact` `disagree` and once as a known-bad judgement, and a person's send-back that also derives a `pushback` label counts one `person_outcome` `disagree`
