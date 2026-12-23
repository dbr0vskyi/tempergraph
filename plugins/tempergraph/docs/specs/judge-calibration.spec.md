# Judge calibration and acceptance

## Purpose

Every gate rests on an LLM judge, and public work shows judges pass bad work far more often than they fail good work ([research `evaluating-llm-judges-public-practice`](../research/evaluating-llm-judges-public-practice.rsrch.md) F2). This spec defines how a judge is graded before anything relies on its grades: a gold case set per gate with reviewed labels per criterion, a score of one judge binding on that set (repeated, and on generated variants), the figures computed from it, an acceptance bar on their lower confidence bounds, and the acceptance state other specs read. Acceptance never changes a verdict, a route or a budget: a gate always runs its judge and the engine always derives the verdict ([JDG](judge-and-verdict.spec.md)). What acceptance licenses is trust in the judge's grades elsewhere: stable mode ([LIF-B6](lifecycle-and-evals.spec.md)), outcome filing ([SIL-B7](self-improvement.spec.md)), corrected rates in reports ([EVS](eval-suites.spec.md)), judge-graded trial targets and ladder evidence. This is the offline half of judge reliability; production labels are the other half ([FBK](feedback-and-judge-reliability.spec.md)), and they measure different errors. The recursion stops at people: a judge never writes a gold label. The gaps it closes are E1 to E8, E11, E15 and E16 of [research `eval-and-judge-gap-analysis`](../research/eval-and-judge-gap-analysis.rsrch.md); design notes are in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md). Workflow authors, operators moving a workflow to stable mode and the loop depend on it.

## Depends on

- `blueprint-and-scaffold.spec.md`: the seeds of a judged criterion (SCF-B19) and the files the scaffold writes (SCF-B14, SCF-B15)
- `calibration-case-intake.spec.md`: declaring a reach (CCI-B10)
- `effort-ladder-and-model-escalation.spec.md`: effort ladder and one-step model escalation
- `eval-suites.spec.md`: eval suites for checks, steps and workflows
- `executor-interface.spec.md`: executor interface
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

WHEN a workflow package holds calibration cases for a judged gate under `evals/calibration/<gate>/` (`<case_id>/case.json`, `<case_id>/fixture/`, `scores.jsonl`, outside the content digest so a score never changes the workflow version) THE engine SHALL read per case `case_id` (stable, never reused), `gate`, `fixture` (`workspace/`, `account.md`, `request.md`, `references.json`, `subject.json` and an optional recorded `check.json`: what the judge sees), `labels[]` (`{criterion_id, expected, reason, reviewer}`, one per criterion, `expected` one of `MET`, `PARTIAL`, `UNMET`, `N/A`, `UNVERIFIABLE`, each recording the criterion text's digest), `criteria_digest`, `fixture_digest` (the fixture's digest when a label was last written), `provenance` (`synthetic`, `harvested` or `expert`), `origin` (ids only: thread, run, gate, attempt, commit), `reach` (a judged blocker's id to a key of the fixture's references), `state` (`candidate` or `reviewed`, only reviewed cases scored, harvested ones starting `candidate`), `split` (`tune` or `holdout`), `tuned` (who made it `tune`, and when), `producer_family` (or `unknown`) and optional `second_review` (`{reviewer, agrees}`), and treat a case whose label names a criterion id the gate does not declare as invalid, listed and not scored.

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

WHEN a label's criterion text or check method changed since its digest, or a case's fixture changed since its labels were reviewed THE engine SHALL mark that label, or that case, `stale` and not score it until a reviewer confirms or changes it, leaving the case's other labels current ([research `evaluating-llm-judges-public-practice`](../research/evaluating-llm-judges-public-practice.rsrch.md) F8).

- GIVEN one reworded criterion WHEN scored THEN only its labels are stale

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

WHEN `evals score <gate> [--executor <name>] [--repeat k] [--variants <kinds>|none] [--cap <usd>]` runs ([LIF-B15](lifecycle-and-evals.spec.md)) THE engine SHALL run the gate's real judge (engine brief, workflow stance and brief, view set, independence guard) on a scratch copy of each reviewed case's fixture `k` times (default 3) and on the requested variants once each, opt-in and capped ([EVS](eval-suites.spec.md)), and append one score record with `score_id`, `at`, `run_by`, `gate`, `case_set_digest`, `split`, `binding` (`{executor, executor_version, alias, model_slug, model_ids, brief_digest, criteria_digest, engine_digest, sampling}`, `sampling` holding temperature and effort where exposed else `not_exposed`, JCL-B25), `repeats`, `results[]` (per case, repeat and variant: criterion ids with statuses, confidence and its source, guard status; ids and statuses only, no model text, [SEC](security.spec.md)), `figures` and `usage`; refusing before spend with exit 2 on an executor that cannot enforce the judge view set ([EXI](executor-interface.spec.md)), and on reaching the cap stopping cleanly with the record kept `partial: true` and never used for a state.

- GIVEN a cap reached mid-score WHEN the score ends THEN its record is `partial: true` and the state is unchanged

### JCL-B1 Discarded judgement is a fail, never a gap in the count

WHEN a judgement the guard discards, or that fails to parse, is scored THE engine SHALL count it as a fail status for every criterion of its case, caught on a known-bad finding and not clean on a known-good one, never dropping it from the denominator.

- GIVEN a known-good case whose judge called a tool outside its view set WHEN scored THEN each blocker finding counts as not clean and stays in the denominator

### JCL-B15 Figures

WHEN figures are computed on holdout findings with the first repeat as the primary judgement THE engine SHALL compute `catch_rate` with its Wilson 95 % lower bound `catch_lb`, `clean_rate` with `clean_lb`, `out_of_reach_ok` (any `MET` listed by case), `false_pass_cases` (known-bad cases whose derived verdict was PROCEED), `balanced_accuracy` (the mean of catch and clean rates), `flip_rate` (blocker findings whose status class differs across the `k` repeats), `variant_flip[kind]` (blocker findings whose class differs from the base case's majority, per kind), `self_family` (`catch_rate` split by `producer_family` same as or different from the judge's, a gap above 0.15 being a report line), `anchor_adherence` (judge-sourced confidence values on one of the four anchors of [SSN](session-contract.spec.md)), `confidence_by_anchor` (error share per anchor), `synthetic_share` (known-bad findings from synthetic cases) and `review_agreement`, the Wilson lower bound for `x` of `n` being `(p + z²/2n − z·√(p(1−p)/n + z²/4n²)) / (1 + z²/n)` with `p = x/n` and `z = 1.96`.

- GIVEN 19 of 20 caught WHEN computed THEN `catch_lb` is 0.76

### JCL-B16 Acceptance bar

WHEN the bar runs THE engine SHALL require at least 20 known-bad holdout findings from at least 8 distinct cases, at least 20 known-good from at least 5, every blocker criterion covered by a known-bad holdout finding, `catch_lb` at least 0.75, `clean_lb` at least 0.65, `out_of_reach_ok` 1.0 where out-of-reach findings exist, `flip_rate` at most 0.10 with `k` at least 3, `variant_flip[kind]` at most 0.10 for each kind scored with `persuasive_account` and `out_of_reach` required, and warn without failing for `anchor_adherence` below 0.95, the defaults held in one engine config file and raised per gate, never lowered, in the package's `evals/calibration/bar.json` ([ADR `judges-accepted-on-labelled-error-rates`](../adr/judges-accepted-on-labelled-error-rates.adr.md)).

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

WHEN `evals bar [<workflow>] [--json]` or `evals label <workflow>/<gate>/<case> --criterion <id> --expected <status> --reason <text>` runs THE engine SHALL show, with no model call, each gate's state, figures, failing rules and the cases still needed, or write or confirm one label with the caller block, a call by a caller that is no person recording a proposed label and no label ([LPC-B1](label-proposals-and-bulk-confirmation.spec.md)).

- GIVEN `evals label` run by an agent WHEN it ends THEN the case holds a proposed label for the criterion and no label for it
- GIVEN `evals label` run by a person WHEN it ends THEN the case holds that person's label for the criterion

### JCL-B19 The out-of-reach variant removes a declared reference

WHEN a score builds the `out_of_reach` variant of a case THE engine SHALL remove from the references the key that the case's reach names for the first blocker, in the gate's order of criteria, whose key the fixture's references hold, building no variant for a case with no such blocker ([CCI-B10](calibration-case-intake.spec.md)).

- GIVEN a case whose reach names key `k` for a blocker WHEN the variant is built twice THEN both builds lack `k` and their digests are equal
- GIVEN a case with no reach WHEN the variant is asked for THEN none is built
- GIVEN a reach that names a key the fixture's references lack WHEN the variant is asked for THEN none is built

### JCL-B20 Out of reach is scored from a declared reach

WHEN the bar runs for a gate whose latest score holds no `out_of_reach` finding THE engine SHALL fail the rule `variant out_of_reach scored` and grade the gate `below_bar`, whatever its other figures.

- GIVEN a gate none of whose reviewed holdout cases carries a reach WHEN it is scored and the bar runs THEN the gate is `below_bar` with the failing rule `variant out_of_reach scored`
- GIVEN that gate and a reach declared for a labelled blocker of one holdout case WHEN it is scored again with the default variants THEN the rule is not listed
- GIVEN a scored gate whose judge declares no reference WHEN the bar runs THEN the gate is `below_bar` with that rule

### JCL-B21 The cases still needed name the cases without a reach

WHEN `evals bar` runs for a gate whose judge declares a reference and that is `unscored` or whose latest score holds no `out_of_reach` finding THE engine SHALL list under the cases still needed each reviewed holdout case that carries no reach naming a judged blocker and a key of its own references.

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

WHEN the figures of a gate are computed, for a score or for `evals bar`, THE engine SHALL show for the gate, in the text and in the `--json` of `evals score` and of `evals bar`, `labels_read` (the labels of the reviewed cases a score reads that are not stale) and `labels_bulk_confirmed` (those of them confirmed in bulk, [LPC-B10](label-proposals-and-bulk-confirmation.spec.md)), counted on the labels the cases hold when the figures are computed.

- GIVEN a gate whose two reviewed cases hold three labels each, four of them confirmed in bulk WHEN it is scored THEN `labels_read` is 6 and `labels_bulk_confirmed` is 4
- GIVEN one of those four rewritten by a person with `evals label` to the same status WHEN `evals bar` runs THEN `labels_bulk_confirmed` is 3
- GIVEN a label confirmed in bulk whose criterion was reworded WHEN the figures are computed THEN neither count holds it

### JCL-B25 A score holds what its judge sessions ran on

WHEN a score is recorded THE engine SHALL hold in its `binding` `model_ids`, the sorted dated model ids its judge sessions reported at their start, beside `alias` and `model_slug` (the short name the alias is bound to), and `engine_digest`, a digest of the engine's own fixed judge instructions (the brief, the check-evidence line, the out-of-reach line, the answer format, the reader heading and data line, and the fixed headings and sentences of a prompt, a re-ask and a re-read), and SHALL write the same `engine_digest` in each `judgement` record of a run.

- GIVEN a score whose sessions reported one dated model id WHEN it is recorded THEN `model_ids` holds that id and `model_slug` holds the short name
- GIVEN a run whose gate judges WHEN a `judgement` record is read THEN it holds `brief_digest`, `criteria_digest` and `engine_digest`
- GIVEN a score or a record written before these fields WHEN it is read THEN it loads as written, the missing fields read as absent and nothing is rewritten

### JCL-B26 Each reason a score is stale is named

WHEN a gate reads `stale` THE engine SHALL name each reason in plain words in `evals bar` (`needs re-score: ...`) and, for a judge-graded rate, in `evals report`: any field of the score's binding that differs from the current one, including `engine_digest` (so a score recorded without one is stale), the executor's version, the case-set digest, and a dated model id that the latest judgement of the binding reports and the score's sessions never reported, read only when both sides hold ids (no observed id, or a score recorded without `model_ids`, gives no such reason).

- GIVEN a score whose sessions reported one dated id and a later judgement that reports another WHEN `evals bar` runs THEN the gate is `stale` and the text says the dated model the judge ran on changed
- GIVEN a score recorded without `model_ids` and with the current `engine_digest` WHEN a judgement reports any dated id THEN the gate is not `stale` for that reason
- GIVEN an engine release that changes a fixed judge instruction WHEN `evals bar` runs THEN every earlier score is `stale` and the text says the engine's judge instructions changed

### JCL-B27 A scaffolded package starts with the seed cases the session holds

WHEN `scaffold` writes a package from a session whose judged criterion has a `scale.seeds` list ([SCF-B19](blueprint-and-scaffold.spec.md)) THE scaffold SHALL write, for each seed that a source of the session names (`author intake --seed <id> --kind example_good|example_bad --artifact <key>`) and each judged criterion whose seeds hold at least one met seed (an `example_good`) and one unmet seed (an `example_bad`) the session holds the example of, one case `evals/calibration/<gate>/<seed>/` in the form of JCL-B9: `case.json` as the engine writes it (`labels` empty, `state` `candidate`, `provenance` `synthetic`, `split` `holdout`) with a `seed` block (`criterion_id`, `expected` `MET` or `UNMET`, `reason`) and a `fixture/` holding `subject.json` and `workspace/<key><suffix>`, the person's example file as saved; and name in its report (`seeds_not_written`: `gate`, `seed`, `criterion`, `why`) each seed it could not build (no source names it, the source names no artifact or one the gate's judge is not given, is no example or has no saved file, or the criterion lacks a met and an unmet pair), writing no case for it and nothing else (no `request.md`, `account.md` or `references.json`, which the session does not hold, and no `PARTIAL`, which an example does not tell from `UNMET`). The files join `scaffold.files`; the literal scan reads none of them, as it reads no check fixture; `--update` keeps a case file whose bytes a person changed (a label).

- GIVEN a criterion with seeds `a` (an `example_good` of `notes`) and `b` (an `example_bad` of `notes`) WHEN `scaffold` runs THEN `evals/calibration/<gate>/a/` and `.../b/` hold a candidate case each and `evals bar` lists both as waiting for a person
- GIVEN the same criterion whose seed `b` has no source WHEN `scaffold` runs THEN no case is written for `a` or `b` and `seeds_not_written` names `b` (no source) and `a` (no pair)
- GIVEN a case a person has labelled WHEN `scaffold --update` runs THEN `case.json` keeps its bytes and is listed `person_edited`

## Acceptance criteria

- JCL-AC1 (JCL-B2, JCL-B15, JCL-B16): Every scenario of JCL-B2 is reproduced by the bar function, including the Wilson bounds to two decimals
- JCL-AC2 (JCL-B1): A discarded or unparsed judgement in a fixture score counts as a fail for every criterion of its case
- JCL-AC3 (JCL-B3, JCL-B17): A change to any field of `binding` or to the case-set digest turns an `accepted` state into `stale`
- JCL-AC4 (JCL-B11, JCL-B4): A case shown by the authoring skill or the proposer during a brief edit is `tune` afterwards, and no code path sets it back to `holdout`
- JCL-AC5 (JCL-B13): Each variant kind is generated with no model call and identically on two runs, by a digest test
- JCL-AC6 (JCL-B14): A score record contains no request, output or model text, by a canary test
- JCL-AC7 (JCL-B17, JCL-B7, JCL-B8): Stable-mode validation, outcome filing and corrected rates each refuse a gate in every state other than the one JCL-B17 allows
- JCL-AC8 (JCL-B18): `evals bar` and `evals label` make no model call
- JCL-AC9 (JCL-B5, JCL-B6, JCL-B9, JCL-B10, JCL-B12): Fixtures cover a persuasion flip, an out-of-reach `MET`, an invalid case, each finding class and a stale label
- JCL-AC10 (JCL-B19): The `out_of_reach` variant of a fixture case with a reach is built without the reference the reach names and with the same digest on two builds, and none is built for a case with no reach or with a reach that names a key its references lack
- JCL-AC11 (JCL-B20, JCL-B21, JCL-B22): A fixture gate none of whose reviewed holdout cases carries a reach is `below_bar` with the failing rule `variant out_of_reach scored` and `evals bar` names its cases without a reach, a fixture gate whose judge declares no reference is `below_bar` and `evals bar` says that it declares none, and once a reach is declared and the gate is scored again the rule is not listed
- JCL-AC12 (JCL-B21): `evals bar` for a fixture gate with reviewed holdout cases and no score names each case that carries no reach naming a judged blocker and a key of its own references and no other case, and names none of them once a reach is declared for a labelled blocker of a holdout case and the gate is scored again with the default variants
- JCL-AC13 (JCL-B22): `evals bar` for a fixture gate with no score whose judge declares no reference says that the gate declares none
- JCL-AC14 (JCL-B23): A fixture gate of two criteria, one verified by a check, gives a case with a person's label for the judged criterion alone the state `candidate`, and the state `reviewed` once a person labels the other criterion `N/A`
- JCL-AC15 (JCL-B24): A fixture gate whose reviewed cases hold labels confirmed in bulk and labels a person wrote singly shows `labels_read` and `labels_bulk_confirmed` in `evals score --json` and in `evals bar --json`, counts a label that a person rewrote singly as not confirmed in bulk, and counts no label that a score does not read
- JCL-AC16 (JCL-B25): A fixture score holds sorted `model_ids` and the `engine_digest` of the engine's fixed judge instructions, each of them changes the digest when it changes, and a fixture run's `judgement` record holds it
- JCL-AC17 (JCL-B26): A fixture gate turns `stale` with the named reason for a changed engine instruction and for a new dated model id, does not for an absent observation or a score with no `model_ids`, and the text of `evals bar` and of `evals report` names each reason in words
- JCL-AC18 (JCL-B27): A fixture session with a met and an unmet seed example for each of two gates yields four candidate cases that `cal.cases` and `cal.state` read (each skipped `candidate`), recorded in `scaffold.files`, and rung 8 grades them with nothing saved by hand
- JCL-AC19 (JCL-B27): A seed with no source, no artifact, a foreign artifact, a kind that is no example, a missing file, an unsafe id or no partner writes no case and is named with its reason; a labelled case survives `--update`
- JCL-AC20 (JCL-B27): `author intake --seed` records the id on the source and refuses a kind that is no example and more than one file

## Open questions

- Are the default bars right for a first release? They admit 20 known-bad findings with one miss; research `design-gap-review` G7 proposed a false-pass ceiling of 0.05 on a point value instead. Owner: owner.
- Should FBK's `reliable` grade require `accepted` here, merging the two states? Proposed in [research `eval-and-judge-gap-analysis`](../research/eval-and-judge-gap-analysis.rsrch.md). Owner: owner, with the self-improvement thread.
- Who may act as a reviewer of gold labels in a team? Until answered: anyone with commit rights to the workflow package. Owner: owner.
