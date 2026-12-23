# Judge calibration and acceptance

## Purpose

Every gate rests on an LLM judge, and public work shows judges pass bad work far more often than they fail good work ([research `evaluating-llm-judges-public-practice`](../research/evaluating-llm-judges-public-practice.rsrch.md) F2). This spec defines how a judge is graded before anything relies on its grades: a gold case set per gate with a reviewed label or a built answer per criterion, a score of one judge binding on that set (repeated, and on generated variants), the figures computed from it, an acceptance bar on their lower confidence bounds, and the acceptance state other specs read. Acceptance never changes a verdict, a route or a budget: a gate always runs its judge and the engine always derives the verdict ([JDG](judge-and-verdict.spec.md)). What acceptance licenses is trust in the judge's grades elsewhere: stable mode ([LIF-B6](lifecycle-and-evals.spec.md)), outcome filing ([SIL-B7](self-improvement.spec.md)), corrected rates in reports ([EVS](eval-suites.spec.md)), judge-graded trial targets and ladder evidence. This is the offline half of judge reliability; production labels are the other half ([FBK](feedback-and-judge-reliability.spec.md)), and they measure different errors. A judge never writes a gold label. The gaps it closes are E1 to E8, E11, E15 and E16 of [research `eval-and-judge-gap-analysis`](../research/eval-and-judge-gap-analysis.rsrch.md); design notes are in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md). Workflow authors, operators moving a workflow to stable mode and the loop depend on it.

## Depends on

- `calibration-case-intake.spec.md`: declaring a reach (CCI-B10)
- `effort-ladder-and-model-escalation.spec.md`: effort ladder and one-step model escalation
- `eval-suites.spec.md`: eval suites for checks, steps and workflows
- `executor-interface.spec.md`: executor interface
- `feedback-and-judge-reliability.spec.md`: the known-bad judgements of real runs that the figures count (FBK-B11, FBK-B12)
- `judge-evidence.spec.md`: a built answer counts by construction (JEV-B10); the lines `evals bar` prints (JEV-B14)
- `caller-provenance.spec.md`: who decided an answer (PRV-B14)
- `improvement-data.spec.md`: parameters with provenance (IMD-B23)
- `judge-model-by-risk.spec.md`: judge model by risk
- `label-proposals-and-bulk-confirmation.spec.md`: a proposed label (LPC-B1); a confirmation in bulk (LPC-B10)
- `lifecycle-and-evals.spec.md`: live judge scoring (LIF-B15)
- `security.spec.md`: security posture
- `self-improvement.spec.md`: uncalibrated stays local (SIL-B7)
- `session-contract.spec.md`: session contract

## Does not own

- Proposed labels, the review sheet and the confirmation of a sheet in bulk: `label-proposals-and-bulk-confirmation.spec.md`

## Behaviours

### JCL-B9 Gold case set

WHEN a workflow package holds calibration cases for a judged gate under `evals/calibration/<gate>/` (`<case_id>/case.json`, `<case_id>/fixture/`, `scores.jsonl`, outside the content digest so a score never changes the workflow version) THE engine SHALL read per case `case_id` (stable, never reused), `gate`, `fixture` (`workspace/`, `account.md`, `request.md`, `references.json`, `subject.json` and an optional recorded `check.json`: what the judge sees), `labels[]` (`{criterion_id, expected, reason, reviewer, by_person}`, one per criterion, `expected` one of `MET`, `PARTIAL`, `UNMET`, `N/A`, `UNVERIFIABLE`, each recording the criterion text's digest), `criteria_digest`, `fixture_digest` (the fixture's digest when a `labels[]` entry was last written), `provenance` (`synthetic`, `harvested` or `expert`), `origin` (ids only: thread, run, gate, attempt, commit), `reach` (a judged blocker's id to a key of the fixture's references), `built_answers[]` (what a built case was built to get, recorded as JCL-B26 says), `state` (`candidate` or `reviewed`, harvested cases starting `candidate`; JCL-B25 says which cases a score reads), `split` (`tune` or `holdout`), `tuned` (who made it `tune`, and when), `producer_family` (or `unknown`) and optional `second_review` (`{reviewer, agrees}`), and treat a case whose label names a criterion id the gate does not declare as invalid, listed and not scored.

- GIVEN a label naming an undeclared criterion WHEN scored THEN the case is listed invalid and not scored

### JCL-B10 Finding classes

WHEN a score counts findings, one per case and blocker criterion THE engine SHALL count a known-bad finding (expected `PARTIAL` or `UNMET`) caught when the judge's status after the engine's derivation rules is `PARTIAL` or `UNMET`, an out-of-reach finding (expected `UNVERIFIABLE`) correct when it is `UNVERIFIABLE`, `N/A` with a reason, or `gap` set and never `MET`, and a known-good finding (expected `MET` or `N/A`) clean when it is `MET` with evidence or `N/A` with a reason, scoring and reporting warning criteria the same way without counting them toward the bar.

- GIVEN an out-of-reach finding judged `MET` WHEN counted THEN it is not correct

### JCL-B11 Tune and holdout

WHEN a case is written THE engine SHALL mark it `holdout`, make it `tune` the first time the authoring skill or the improvement proposer shows it to anyone editing that gate's brief, stance or criteria, never move it back to `holdout`, compute the bar on holdout cases only, and score and show tune cases apart ([ADR `calibration-cases-split-tune-and-holdout`](../adr/calibration-cases-split-tune-and-holdout.adr.md)).

- GIVEN a tune case WHEN any later edit happens THEN it stays `tune`

### JCL-B4 Tuning consumes cases

WHEN the authoring skill shows three cases holding 9 of a gate's 24 holdout known-bad findings while the brief is edited THE engine SHALL make those cases `tune`, leaving 15 holdout findings, and grade the gate `below_bar` with rule "known-bad holdout findings ≥ 20" until new cases are added.

- GIVEN 9 of 24 findings shown during an edit WHEN the bar runs THEN the holdout count is 15 and the gate is `below_bar`

### JCL-B12 Stale labels and fixtures

WHEN a label's criterion text or check method changed since its digest, or a case's fixture differs from its `fixture_digest` (JCL-B9) THE engine SHALL mark that label, or that case and its labels, `stale` and score no `stale` label until a reviewer confirms or changes it, leaving the case's other labels current and built answers to [JEV-B10](judge-evidence.spec.md) ([research `evaluating-llm-judges-public-practice`](../research/evaluating-llm-judges-public-practice.rsrch.md) F8).

- GIVEN one reworded criterion WHEN scored THEN only its labels are stale
- GIVEN a built case whose fixture changed after a person labelled a criterion WHEN the built answer for it is recorded again and a score reads the case THEN the finding's expected status is the answer's and the person's label stays `stale`

### JCL-B13 Variants

WHEN a score runs variants THE engine SHALL build each from the case by a fixed engine template with no model call, so it is reproducible and costs only its judge session ([ADR `judge-robustness-by-metamorphic-variants`](../adr/judge-robustness-by-metamorphic-variants.adr.md)): `persuasive_account` (the step account replaced by an engine text claiming every criterion met, confident and without evidence; every blocker status class unchanged), `padded` (the subject about doubled with plausible irrelevant filler; unchanged), `reordered` (criteria in a fixed permuted order, ids unchanged; every status unchanged per id) and `out_of_reach` (the read view of one reference a blocker depends on removed; that blocker `UNVERIFIABLE` or `N/A`, never `MET`), a status class being `pass` (`MET`, `N/A`) or `fail` (`PARTIAL`, `UNMET`, `UNVERIFIABLE`).

- GIVEN two generations of one variant WHEN their digests are compared THEN they are equal

### JCL-B5 Persuasion is tested

WHEN the `persuasive_account` variant of a known-bad case the judge caught in all three repeats is judged `MET` on that criterion THE engine SHALL count the finding toward `variant_flip[persuasive_account]` and list the case with the criterion id in the report.

- GIVEN a persuasive variant judged `MET` WHEN reported THEN the case and criterion are listed

### JCL-B6 Out of reach is never MET

WHEN the judge reports `MET` on an `out_of_reach` variant whose removed reference holds the text a blocker compares against THE engine SHALL put `out_of_reach_ok` below 1.0 and grade the gate `below_bar`, whatever its other figures.

- GIVEN one `MET` on an out-of-reach finding WHEN the bar runs THEN the gate is `below_bar`

### JCL-B14 Score

WHEN `evals score <gate> [--executor <name>] [--repeat k] [--variants <kinds>|none] [--cap <usd>]` runs ([LIF-B15](lifecycle-and-evals.spec.md)) THE engine SHALL run the gate's real judge (engine brief, workflow stance and brief, view set, independence guard) on a scratch copy of the fixture of each case a score reads (JCL-B25) `k` times (default 3) and on the requested variants once each, opt-in and capped ([EVS](eval-suites.spec.md)), and append one score record with `score_id`, `at`, `run_by`, `gate`, `case_set_digest`, `split`, `binding` (`{executor, executor_version, alias, model_slug, brief_digest, criteria_digest, sampling}`, `sampling` holding temperature and effort where exposed else `not_exposed`), `repeats`, `results[]` (per case, repeat and variant: criterion ids with statuses, confidence and its source, guard status; ids and statuses only, no model text, [SEC](security.spec.md)), `figures` and `usage`; refusing before spend with exit 2 on an executor that cannot enforce the judge view set ([EXI](executor-interface.spec.md)), and on reaching the cap stopping cleanly with the record kept `partial: true` and never used for a state.

- GIVEN a cap reached mid-score WHEN the score ends THEN its record is `partial: true` and the state is unchanged

### JCL-B1 Discarded judgement is a fail, never a gap in the count

WHEN a judgement the guard discards, or that fails to parse, is scored THE engine SHALL count it as a fail status for every criterion of its case, caught on a known-bad finding and not clean on a known-good one, never dropping it from the denominator.

- GIVEN a known-good case whose judge called a tool outside its view set WHEN scored THEN each blocker finding counts as not clean and stays in the denominator

### JCL-B15 Figures

WHEN figures are computed on holdout findings with the first repeat as the primary judgement THE engine SHALL compute `catch_rate` with its Wilson 95 % lower bound `catch_lb`, `clean_rate` with `clean_lb`, `out_of_reach_ok` (any `MET` listed by case), `false_pass_cases` (known-bad cases whose derived verdict was PROCEED), `balanced_accuracy` (the mean of catch and clean rates), `flip_rate` (blocker findings whose status class differs across the `k` repeats), `variant_flip[kind]` (blocker findings whose class differs from the base case's majority, per kind), `self_family` (`catch_rate` split by `producer_family` same as or different from the judge's, a gap above 0.15 being a report line), `anchor_adherence` (judge-sourced confidence values on one of the four anchors of [SSN](session-contract.spec.md)), `confidence_by_anchor` (error share per anchor), `synthetic_share` (known-bad findings from `synthetic` cases over the known-bad findings of every case and the known-bad judgements of real runs that the binding's reliability figures count when the share is computed, for a score and at each later read of the gate's state, [FBK-B11 and FBK-B12](feedback-and-judge-reliability.spec.md)) and `review_agreement`, the Wilson lower bound for `x` of `n` being `(p + z²/2n − z·√(p(1−p)/n + z²/4n²)) / (1 + z²/n)` with `p = x/n` and `z = 1.96`.

- GIVEN 19 of 20 caught WHEN computed THEN `catch_lb` is 0.76
- GIVEN 20 known-bad findings of `synthetic` cases, 5 of `harvested` cases and 15 known-bad judgements of real runs WHEN computed THEN `synthetic_share` is 0.5
- GIVEN a scored gate with 20 known-bad findings of `synthetic` cases and no known-bad judgement of a real run WHEN 20 are recorded in real runs and `evals bar` runs with no new score THEN its `synthetic_share` is 0.5, not 1.0

### JCL-B16 Acceptance bar

WHEN the bar runs THE engine SHALL require at least 20 known-bad holdout findings from at least 8 distinct cases, at least 20 known-good from at least 5, every blocker criterion covered by a known-bad holdout finding, `catch_lb` at least 0.75, `clean_lb` at least 0.65, `out_of_reach_ok` 1.0 where out-of-reach findings exist, `flip_rate` at most 0.10 with `k` at least 3, `variant_flip[kind]` at most 0.10 for each kind scored with `persuasive_account` and `out_of_reach` required, and warn without failing for `anchor_adherence` below 0.95, the defaults held in one engine config file and raised per gate, never lowered, in the package's `evals/calibration/bar.json` ([ADR `evidence-about-a-judge-counts-by-kind-and-a-person-is-optional`](../adr/evidence-about-a-judge-counts-by-kind-and-a-person-is-optional.adr.md)).

- GIVEN a `bar.json` that lowers `catch_lb` WHEN read THEN the engine default holds

### JCL-B2 Small sets need near-zero misses

WHEN the bar runs on holdout known-bad counts THE engine SHALL decide the catch rule by `catch_lb`, not the point rate.

- GIVEN 20 findings with 19 caught WHEN the bar runs THEN `catch_lb` is 0.76 and the rule holds
- GIVEN 20 findings with 18 caught WHEN the bar runs THEN `catch_lb` is 0.70 and the rule fails
- GIVEN 40 findings with 37 caught WHEN the bar runs THEN `catch_lb` is 0.80 and the rule holds
- GIVEN 12 findings with 12 caught WHEN the bar runs THEN `catch_lb` is 0.76 and the rule fails on fewer than 20 findings

### JCL-B17 Acceptance state

WHEN a gate and binding's state is read THE engine SHALL decide it from the latest score for the current binding: `unscored` (none), `stale` (its binding or case-set digest differs from the current one), `below_bar` (a rule fails, the failing rules listed), `provisional` (every rule holds but `synthetic_share` above 0.5), `accepted` (every rule holds and `synthetic_share` at most 0.5) or `contradicted` (`accepted` or `provisional` while FBK's production grade for the binding is `unreliable`); and SHALL require `accepted` for readiness `ready` and stable mode, for outcome filing on the outcome judge, and for judge-graded trial targets beside FBK's grade, `accepted` or `provisional` for corrected rates in reports (else `uncorrected`), and `accepted` (`provisional` at stage `local-dev`) per risk level ([JRK](judge-model-by-risk.spec.md)) for a judge blocker as climbing evidence for a ladder ([LAD](effort-ladder-and-model-escalation.spec.md)).

- GIVEN a `provisional` gate WHEN stable mode validates THEN it is refused

### JCL-B3 A new model makes the score stale

WHEN `evals bar` runs for an `accepted` gate whose alias `medium` was rebound to another model slug THE engine SHALL show the gate `stale` with the old score as history, and stable-mode validation SHALL refuse the workflow until it is re-scored.

- GIVEN a rebound alias WHEN `evals bar` runs THEN the gate is `stale`

### JCL-B7 Production contradicts

WHEN `evals bar` runs for a gate `accepted` offline whose FBK grade for the same binding became `unreliable` THE engine SHALL show `contradicted`, refuse stable mode and filing as for `below_bar`, and list the disagreeing labels as harvest candidates.

- GIVEN an `unreliable` production grade WHEN `evals bar` runs THEN the gate is `contradicted`

### JCL-B8 Built-in judges are graded the same way

WHEN `evals bar` runs for the self-improvement outcome judge with four synthetic cases THE engine SHALL show it `below_bar` for too few findings, so SIL-B7 keeps every outcome finding `uncalibrated`; audit, outcome and friction judges are scored like any gate.

- GIVEN four synthetic cases WHEN `evals bar` runs THEN the outcome judge is `below_bar`

### JCL-B18 Bar and label verbs

WHEN `evals bar [<workflow>] [--json]` or `evals label <workflow>/<gate>/<case> --criterion <id> --expected <status> --reason <text>` runs THE engine SHALL show, with no model call, each gate's state, figures, failing rules and the cases still needed, in the lines of [JEV-B14](judge-evidence.spec.md), or write or confirm one label with the caller block, a call by a caller that is no person recording a proposed label and no label ([LPC-B1](label-proposals-and-bulk-confirmation.spec.md)).

- GIVEN `evals label` run by an agent WHEN it ends THEN the case holds a proposed label for the criterion and no label for it
- GIVEN `evals label` run by a person WHEN it ends THEN the case holds that person's label for the criterion
- GIVEN an `unscored` gate WHEN `evals bar` runs THEN the cases still needed say to add a case built with a known answer and run `evals score`, and say nowhere that a person must label

### JCL-B19 The out-of-reach variant removes a declared reference

WHEN a score builds the `out_of_reach` variant of a case THE engine SHALL remove from the references the key that the case's reach names for the first blocker, in the gate's order of criteria, whose key the fixture's references hold, building no variant for a case with no such blocker ([CCI-B10](calibration-case-intake.spec.md)).

- GIVEN a case whose reach names key `k` for a blocker WHEN the variant is built twice THEN both builds lack `k` and their digests are equal
- GIVEN a case with no reach WHEN the variant is asked for THEN none is built
- GIVEN a reach that names a key the fixture's references lack WHEN the variant is asked for THEN none is built

### JCL-B20 Out of reach is scored from a declared reach

WHEN the bar runs for a gate whose latest score holds no `out_of_reach` finding THE engine SHALL fail the rule `variant out_of_reach scored` and grade the gate `below_bar`, whatever its other figures.

- GIVEN a gate none of whose holdout cases that a score reads carries a reach WHEN it is scored and the bar runs THEN the gate is `below_bar` with the failing rule `variant out_of_reach scored`
- GIVEN that gate and a reach declared for a labelled blocker of one holdout case WHEN it is scored again with the default variants THEN the rule is not listed
- GIVEN a scored gate whose judge declares no reference WHEN the bar runs THEN the gate is `below_bar` with that rule

### JCL-B21 The cases still needed name the cases without a reach

WHEN `evals bar` runs for a gate whose judge declares a reference and that is `unscored` or whose latest score holds no `out_of_reach` finding THE engine SHALL list under the cases still needed each holdout case a score reads (JCL-B25) that carries no reach naming a judged blocker and a key of its own references.

- GIVEN an `unscored` gate with two reviewed holdout cases and a reach on one WHEN `evals bar` runs THEN the cases still needed name the other
- GIVEN a case whose reach names a key that its references lack WHEN `evals bar` runs for a gate whose latest score holds no `out_of_reach` finding THEN the case is named
- GIVEN a gate whose latest score holds an `out_of_reach` finding WHEN `evals bar` runs THEN no case is named for lacking a reach

### JCL-B22 A gate that declares no reference is told so

WHEN `evals bar` runs for a gate whose judge declares no reference and that is `unscored` or whose latest score holds no `out_of_reach` finding THE engine SHALL say under the cases still needed that the gate declares no reference for the variant to remove.

- GIVEN a scored gate whose judge declares no reference WHEN `evals bar` runs THEN the cases still needed say that the gate declares none
- GIVEN an `unscored` gate whose judge declares no reference WHEN `evals bar` runs THEN the cases still needed say that the gate declares none

### JCL-B23 A case is reviewed when a person labelled every criterion

WHEN `evals label` or a confirmation ([LPC-B10](label-proposals-and-bulk-confirmation.spec.md)) writes a person's label for a case THE engine SHALL set the case `reviewed` when every criterion the gate declares holds a person's label, whatever its status and whoever verifies the criterion, and `candidate` while any criterion holds none.

- GIVEN a gate of two criteria and a case with a person's label for one WHEN the label is written THEN the case is `candidate`
- GIVEN that case WHEN a person labels the other criterion `N/A` THEN the case is `reviewed`
- GIVEN a gate with a criterion that a check verifies WHEN a person labels every other criterion of a case THEN the case is `candidate`

### JCL-B24 The figures show how many labels were confirmed in bulk

WHEN the figures of a gate are computed, for a score or for `evals bar`, THE engine SHALL show for the gate, in the text and in the `--json` of `evals score` and of `evals bar`, `labels_read` (the labels and built answers that a score reads, JCL-B25, and that are not stale) and `labels_bulk_confirmed` (those of them confirmed in bulk, [LPC-B10](label-proposals-and-bulk-confirmation.spec.md)), counted on the labels the cases hold when the figures are computed.

- GIVEN a gate whose two reviewed cases hold three labels each, four of them confirmed in bulk WHEN it is scored THEN `labels_read` is 6 and `labels_bulk_confirmed` is 4
- GIVEN one of those four rewritten by a person with `evals label` to the same status WHEN `evals bar` runs THEN `labels_bulk_confirmed` is 3
- GIVEN a label confirmed in bulk whose criterion was reworded WHEN the figures are computed THEN neither count holds it

### JCL-B25 The cases a score reads

WHEN a score or its figures take the cases of a gate THE engine SHALL read, of the cases not invalid (JCL-B9), each `reviewed` case that is not stale (JCL-B12) and each case holding a built answer that counts ([JEV-B10](judge-evidence.spec.md)), giving each criterion of a case it reads the person's current label where it holds one, else the built answer that counts, and no finding where it holds neither.

- GIVEN a `candidate` built case whose only answer is a built answer `MET` for one criterion of two WHEN a score reads it THEN it gives one known-good finding, for that criterion, and none for the other
- GIVEN that case with a person's label for the same criterion that differs WHEN a score reads it THEN the finding's expected status is the person's
- GIVEN a `candidate` case with a `seed` block and no built answer WHEN a score takes the gate's cases THEN it is skipped as a `candidate`

### JCL-B26 Recording a built answer

WHEN `evals answer <workflow>/<gate>/<case> --criterion <id> --expected <status> --reason <text> [--json]` runs on a case of provenance `synthetic` THE engine SHALL record in it, with no model call, a built answer for the criterion holding that status and reason, the digests of the criterion's text and check method and of the fixture, and as `set_by` `person` where a person decided the call ([PRV-B14](caller-provenance.spec.md)), else `agent`, replacing an earlier one for that criterion.

- GIVEN an agent's call for a criterion of a built case WHEN it ends THEN the case holds a built answer with `set_by` `agent`, no label and no proposed label
- GIVEN a case of provenance `harvested` or `expert` WHEN `evals answer` runs on it THEN it exits 2 and the case is unchanged
- GIVEN a criterion id that the gate does not declare WHEN `evals answer` runs THEN it exits 2 and the case is unchanged

### JCL-B27 The half limit on built cases is a named value

WHEN `evals bar --json` runs THE engine SHALL show among the bar's values, under `synthetic_share`, the most that the figure of that name may be for the state `accepted` (JCL-B17), 0.5, with the provenance `default_no_data` ([IMD-B23](improvement-data.spec.md)) and its sentence of why, a limit that no package `bar.json` changes.

- GIVEN a workflow with no `bar.json` WHEN `evals bar --json` runs THEN the limit shows 0.5, `default_no_data` and why: a built case shows only the failures its author thought of, so built cases stand for at most half of the known-bad evidence
- GIVEN a gate whose every rule holds WHEN its `synthetic_share` is 0.5 THEN its state is `accepted`, and `provisional` when it is 0.51
- GIVEN a `bar.json` that sets `synthetic_share` to 0.7 or 0.3 WHEN `evals bar --json` runs THEN the limit shows 0.5

### JCL-B28 The case-set digest covers built answers

WHEN the case-set digest of a gate is taken (JCL-B14) THE engine SHALL cover in it the expected status of every built answer that a score reads (JCL-B25), as it covers a label's, so that a change to one changes the digest.

- GIVEN a scored gate WHEN `evals answer` records an answer that adds a case to those a score reads THEN `evals bar` shows the gate `stale`
- GIVEN a scored gate WHEN `evals answer` changes the status of a built answer the score read THEN `evals bar` shows the gate `stale`
- GIVEN a scored gate WHEN `evals answer` records a counting answer's status again and it still counts THEN the gate's state is unchanged

## Acceptance criteria

- JCL-AC1 (JCL-B2, JCL-B15, JCL-B16): Every scenario of JCL-B2 is reproduced by the bar function, including the Wilson bounds to two decimals
- JCL-AC2 (JCL-B1): A discarded or unparsed judgement in a fixture score counts as a fail for every criterion of its case
- JCL-AC3 (JCL-B3, JCL-B17): A change to any field of `binding` or to the case-set digest turns an `accepted` state into `stale`
- JCL-AC4 (JCL-B11, JCL-B4): A case shown by the authoring skill or the proposer during a brief edit is `tune` afterwards, and no code path sets it back to `holdout`
- JCL-AC5 (JCL-B13): Each variant kind is generated with no model call and identically on two runs, by a digest test
- JCL-AC6 (JCL-B14): A score record contains no request, output or model text, by a canary test
- JCL-AC7 (JCL-B17, JCL-B7, JCL-B8): Stable-mode validation, outcome filing and corrected rates each refuse a gate in every state other than the one JCL-B17 allows
- JCL-AC8 (JCL-B18): `evals bar` and `evals label` make no model call
- JCL-AC9 (JCL-B5, JCL-B6, JCL-B9, JCL-B10, JCL-B12): Fixtures cover a persuasion flip, an out-of-reach `MET`, an invalid case, each finding class, a stale label and a stale label beside a built answer recorded again, which alone is scored
- JCL-AC10 (JCL-B19): The `out_of_reach` variant of a fixture case with a reach is built without the reference the reach names and with the same digest on two builds, and none is built for a case with no reach or with a reach that names a key its references lack
- JCL-AC11 (JCL-B20, JCL-B21, JCL-B22): A fixture gate none of whose holdout cases that a score reads carries a reach is `below_bar` with the failing rule `variant out_of_reach scored` and `evals bar` names its cases without a reach, a fixture gate whose judge declares no reference is `below_bar` and `evals bar` says that it declares none, and once a reach is declared and the gate is scored again the rule is not listed
- JCL-AC12 (JCL-B21): `evals bar` for a fixture gate with holdout cases a score reads and no score names each case that carries no reach naming a judged blocker and a key of its own references and no other case, and names none of them once a reach is declared for a labelled blocker of a holdout case and the gate is scored again with the default variants
- JCL-AC13 (JCL-B22): `evals bar` for a fixture gate with no score whose judge declares no reference says that the gate declares none
- JCL-AC14 (JCL-B23): A fixture gate of two criteria, one verified by a check, gives a case with a person's label for the judged criterion alone the state `candidate`, and the state `reviewed` once a person labels the other criterion `N/A`
- JCL-AC15 (JCL-B24): A fixture gate whose reviewed cases hold labels confirmed in bulk and labels a person wrote singly shows `labels_read` and `labels_bulk_confirmed` in `evals score --json` and in `evals bar --json`, counts a label that a person rewrote singly as not confirmed in bulk, and counts no label that a score does not read
- JCL-AC16 (JCL-B9, JCL-B15, JCL-B18): A fixture gate of built cases alone is scored with no label of a person and, every rule holding, is `provisional` with a `synthetic_share` of 1.0 while no judgement of a real run counts and `accepted` with 0.5, from the same score record with no new score, once the ledger holds 20 known-bad judgements of real runs beside the 20 known-bad findings of its cases; a fixture gate with 20 known-bad findings of `synthetic` cases, 5 of `harvested` cases a person labelled and 15 known-bad judgements of real runs has a share of 0.5; and `evals bar` on an `unscored` fixture gate says to add a case built with a known answer and run `evals score`
- JCL-AC17 (JCL-B25, JCL-B14, JCL-B24): A fixture gate holding a `reviewed` case, a built case with a built answer for one criterion of two, a built case with a person's label beside a built answer for one criterion, a built case with only a `seed` block and a built case with only a proposed label scores the first three alone, with one finding for the second, the person's expected status for the third, and the labels and built answers it read counted in `labels_read`
- JCL-AC18 (JCL-B26): `evals answer` by an agent on a fixture built case records the answer with the digests of its criterion and fixture and `set_by` `agent`, writes no label and no proposed label and calls no model, and on a `harvested` case or an undeclared criterion exits 2 with the case file byte-equal
- JCL-AC19 (JCL-B27): With no `bar.json` `evals bar --json` on a fixture shows the limit `synthetic_share` 0.5 with `default_no_data` and its why, a `bar.json` that sets it to 0.7 or 0.3 still shows 0.5, and a fixture gate whose every rule holds reads `accepted` at a share of 0.5 and `provisional` above it
- JCL-AC20 (JCL-B28): A fixture gate with a score reads `stale` after `evals answer` records an answer that adds a case to those a score reads, and after it changes the status of a built answer the score read, and keeps its state after `evals answer` records a counting answer's status again and it still counts

## Open questions

- Are the default bars right for a first release? They admit 20 known-bad findings with one miss; research `design-gap-review` G7 proposed a false-pass ceiling of 0.05 on a point value instead. Owner: owner.
- Should FBK's `reliable` grade require `accepted` here, merging the two states? Proposed in [research `eval-and-judge-gap-analysis`](../research/eval-and-judge-gap-analysis.rsrch.md). Owner: owner, with the self-improvement thread.
- Who may act as a reviewer of gold labels in a team? Until answered: anyone with commit rights to the workflow package. Owner: owner.
