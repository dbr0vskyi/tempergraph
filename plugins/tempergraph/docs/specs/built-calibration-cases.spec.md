# Built calibration cases

## Purpose

A calibration case built with a known answer (provenance `synthetic`) is how a judge is graded when no person has labelled a case. This spec owns how such a case is made and read: the seed cases a scaffolded package starts with, the answer recorded for a criterion of a built case, which cases and which answers a score reads, the named limit on how much built cases may stand for, and what the case-set digest covers. Its behaviours keep the ids of the judge-calibration spec they were split from (`JCL`). The case set, the acceptance bar and the acceptance state are in [`judge-calibration.spec.md`](judge-calibration.spec.md); which built answers count, and the words a person reads, are in [`judge-evidence.spec.md`](judge-evidence.spec.md). Workflow authors, operators and the improvement loop depend on it.

## Depends on

- `judge-calibration.spec.md`: the case set (JCL-B9), stale labels and fixtures (JCL-B12), the score (JCL-B14), the acceptance state (JCL-B17), the figures (JCL-B24)
- `judge-evidence.spec.md`: a built answer counts by construction (JEV-B10)
- `blueprint-and-scaffold.spec.md`: the seeds of a judged criterion (SCF-B19)
- `caller-provenance.spec.md`: who decided an answer (PRV-B14)
- `improvement-data.spec.md`: parameters with provenance (IMD-B23)

## Does not own

- The case set, labels, the acceptance bar and the acceptance state: `judge-calibration.spec.md`
- Which built answers count and the lines `evals bar` prints: `judge-evidence.spec.md`

## Behaviours

### JCL-B27 A scaffolded package starts with the seed cases the session holds

WHEN `scaffold` writes a package from a session whose judged criterion has a `scale.seeds` list ([SCF-B19](blueprint-and-scaffold.spec.md)) THE scaffold SHALL write, for each seed that a source of the session names (`author intake --seed <id> --kind example_good|example_bad --artifact <key>`) and each judged criterion whose seeds hold at least one met seed (an `example_good`) and one unmet seed (an `example_bad`) the session holds the example of, one case `evals/calibration/<gate>/<seed>/` in the form of JCL-B9: `case.json` as the engine writes it (`labels` empty, `state` `candidate`, `provenance` `synthetic`, `split` `holdout`) with a `seed` block (`criterion_id`, `expected` `MET` or `UNMET`, `reason`) and a `fixture/` holding `subject.json` and `workspace/<key><suffix>`, the person's example file as saved; and name in its report (`seeds_not_written`: `gate`, `seed`, `criterion`, `why`) each seed it could not build (no source names it, the source names no artifact or one the gate's judge is not given, is no example or has no saved file, or the criterion lacks a met and an unmet pair), writing no case for it and nothing else (no `request.md`, `account.md` or `references.json`, which the session does not hold, and no `PARTIAL`, which an example does not tell from `UNMET`). The files join `scaffold.files`; the literal scan reads none of them, as it reads no check fixture; `--update` keeps a case file whose bytes a person changed (a label).

- GIVEN a criterion with seeds `a` (an `example_good` of `notes`) and `b` (an `example_bad` of `notes`) WHEN `scaffold` runs THEN `evals/calibration/<gate>/a/` and `.../b/` hold a candidate case each, read by no score and counted in no figure, as the `seed` block is no built answer ([JEV-B10](judge-evidence.spec.md)), until a person labels every criterion or `evals answer` (JCL-B29) records a built answer, which alone counts
- GIVEN the same criterion whose seed `b` has no source WHEN `scaffold` runs THEN no case is written for `a` or `b` and `seeds_not_written` names `b` (no source) and `a` (no pair)
- GIVEN a case a person has labelled WHEN `scaffold --update` runs THEN `case.json` keeps its bytes and is listed `person_edited`

### JCL-B28 The cases a score reads

WHEN a score or its figures take the cases of a gate THE engine SHALL read, of the cases not invalid (JCL-B9), each `reviewed` case holding a label not `stale` (JCL-B12) and each case holding a built answer that counts ([JEV-B10](judge-evidence.spec.md)), giving each criterion of a case it reads the person's label not `stale` where it holds one, else the built answer that counts, and no finding where it holds neither.

- GIVEN a `candidate` built case whose only answer is a built answer `MET` for one criterion of two WHEN a score reads it THEN it gives one known-good finding, for that criterion, and none for the other
- GIVEN that case with a person's label for the same criterion that differs WHEN a score reads it THEN the finding's expected status is the person's
- GIVEN a `candidate` case with a `seed` block and no built answer WHEN a score takes the gate's cases THEN it is skipped as a `candidate`


### JCL-B29 Recording a built answer

WHEN `evals answer <workflow>/<gate>/<case> --criterion <id> --expected <status> --reason <text> [--json]` runs on a case of provenance `synthetic` THE engine SHALL record in it, with no model call, a built answer for the criterion holding that status and reason, the digests of the criterion's text and check method and of the fixture, and as `set_by` `person` where a person decided a call made without `--relayed` (PRV-B14), else `agent`, replacing an earlier one for that criterion.

- GIVEN an agent's call for a criterion of a built case WHEN it ends THEN the case holds a built answer with `set_by` `agent`, no label and no proposed label
- GIVEN a `harvested` or `expert` case, or a criterion id the gate does not declare, WHEN `evals answer` runs THEN it exits 2 and the case is unchanged


### JCL-B30 The half limit on built cases is a named value

WHEN `evals bar --json` runs THE engine SHALL show among the bar's values, under `synthetic_share`, the most that the figure of that name may be for the state `accepted` (JCL-B17), 0.5, with the provenance `default_no_data` ([IMD-B23](improvement-data.spec.md)) and its sentence of why, a limit that no package `bar.json` changes.

- GIVEN a workflow with no `bar.json` WHEN `evals bar --json` runs THEN the limit shows 0.5, `default_no_data` and why: a built case shows only the failures its author thought of, so built cases stand for at most half of the known-bad evidence
- GIVEN a `bar.json` that sets `synthetic_share` to 0.7 or 0.3 WHEN `evals bar --json` runs THEN the limit shows 0.5


### JCL-B31 The case-set digest covers built answers and fixtures

WHEN the case-set digest of a gate is taken (JCL-B14) THE engine SHALL cover in it the present fixture of each case a score reads (JCL-B28) and, as it does a label's, the status of each built answer read, so that a change to either changes it.

- GIVEN a scored gate WHEN `evals answer` records an answer that adds a case to those a score reads, or changes the status of one the score read, THEN `evals bar` shows the gate `stale`
- GIVEN a scored gate WHEN a case's fixture changes and its label is confirmed with the same status THEN `evals bar` shows the gate `stale`
- GIVEN a scored gate WHEN `evals answer` records a counting answer's status again and it still counts THEN the gate's state is unchanged

## Acceptance criteria

- JCL-AC18 (JCL-B27): A fixture session with a met and an unmet seed example for each of two gates yields four candidate cases that `cal.cases` and `cal.state` read (each skipped `candidate`), recorded in `scaffold.files`, and rung 8 grades them with nothing saved by hand
- JCL-AC19 (JCL-B27): A seed with no source, no artifact, a foreign artifact, a kind that is no example, a missing file, an unsafe id or no partner writes no case and is named with its reason; a labelled case survives `--update`
- JCL-AC20 (JCL-B27): `author intake --seed` records the id on the source and refuses a kind that is no example and more than one file
- JCL-AC22 (JCL-B28, JCL-B14, JCL-B24): A fixture gate holding a `reviewed` case, a built case with a built answer for one criterion of two, one with a person's label beside a built answer, one with only a `seed` block and one with only a proposed label scores the first three alone, with one finding for the second and the person's status for the third, and counts in `labels_read` what it read
- JCL-AC23 (JCL-B29): `evals answer` by an agent on a fixture built case, `--relayed` too, records the answer with the digests of its criterion and fixture and `set_by` `agent`, writes no label and no proposed label and calls no model, and on a `harvested` case or an undeclared criterion exits 2 with the case file byte-equal
- JCL-AC24 (JCL-B30): With no `bar.json` `evals bar --json` on a fixture shows the limit `synthetic_share` 0.5 with `default_no_data` and its why, a `bar.json` that sets it to 0.7 or 0.3 still shows 0.5, and a gate whose every rule holds is `accepted` at 0.5 and `provisional` above it
- JCL-AC25 (JCL-B31): A scored fixture gate reads `stale` after `evals answer` adds a case to those a score reads or changes a status the score read, and after a label of a case with a changed fixture is confirmed with its old status, and keeps its state after `evals answer` records a counting answer's status again
