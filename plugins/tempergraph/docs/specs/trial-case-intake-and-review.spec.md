# Trial case intake and review

## Purpose

Which cases a trial may count, and how a step case is made from a real thread. A case counts in a trial only when a person has reviewed it ([PRP-B17](improvement-proposals.spec.md)): the review is recorded with a digest of the case's content, lapses when the case changes and is recorded only by a caller of kind `person`. A step case ([EVS-B10](eval-step-cases.spec.md)) is drawn from a thread by a draft that holds what the step saw and lies under the state root only, and enters a package only as a rewrite in a person's or an agent's own words that the comparison of [calibration-case-comparison](calibration-case-comparison.spec.md) accepts, so that no text of the thread reaches a package, a record, a report or a pull request. It reuses `evals draft` and `evals add` as [calibration-case-intake](calibration-case-intake.spec.md) states them and the candidates of `evals harvest` ([LIF-B14](lifecycle-and-evals.spec.md)). People who write cases and the loop's trials depend on it.

## Depends on

- `calibration-case-comparison.spec.md`: the comparison that refuses a fixture holding the thread's text (CCI-B7, CCI-B17, CCI-B18, CCI-B25 to CCI-B27)
- `calibration-case-intake.spec.md`: the state-root rule of a draft and the add of a rewritten fixture (CCI-B3, CCI-B6)
- `caller-provenance.spec.md`: the kind `person` (PRV-B13)
- `eval-step-cases.spec.md`: the step case (EVS-B10)
- `improvement-proposals.spec.md`: the case set (PRP-B17)
- `lifecycle-and-evals.spec.md`: the candidates `evals harvest` lists (LIF-B14)
- `map-unit.spec.md`: the item of a mapped step (MAP-B9)
- `security.spec.md`: what a published record may hold (SEC-B9)

## Does not own

- What a draft of a judged attempt holds: `calibration-case-intake.spec.md`
- What the comparison refuses in a fixture and what a refusal says: `calibration-case-comparison.spec.md`
- The fields of a step case and how a step trial runs: `eval-step-cases.spec.md`
- The candidates `evals harvest` lists: `lifecycle-and-evals.spec.md`
- A trial's decision, its cap and its refusals other than the minimum of reviewed cases: `improvement-proposals.spec.md`

## Behaviours

### TCR-B1 A person records a review

WHEN a caller of kind `person` ([PRV-B13](caller-provenance.spec.md)) runs `evals review <workflow>/<case>` for a case of `evals/cases.json`, or `evals review <workflow>/<unit>/<case>` for a step case, THE engine SHALL record in the case `reviewed_by`, the reviewer's handle (the caller's by default), and `reviewed_digest`, the digest of the case's content (TCR-B4), calling no model.

- GIVEN a step case and a person's call WHEN `evals review` runs THEN the case holds `reviewed_by` and `reviewed_digest` and no model is called
- GIVEN a case of `evals/cases.json` WHEN a person runs `evals review` for it THEN that case holds both fields and every other case of the file is as it was

### TCR-B2 Only a person records a review

WHEN a caller whose kind is not `person` ([PRV-B13](caller-provenance.spec.md)) runs `evals review` THE engine SHALL exit 2 and write nothing, whatever the call declares of itself.

- GIVEN a call with a host marker WHEN `evals review` runs THEN it exits 2 and the case holds the bytes it held
- GIVEN a call from a terminal with no host marker WHEN `evals review` runs THEN the review is recorded

### TCR-B3 A case counts only when reviewed

WHEN a trial reads a case of the case set ([PRP-B17](improvement-proposals.spec.md)) or a step case ([EVS-B10](eval-step-cases.spec.md)) THE engine SHALL count it only when it holds `reviewed_by` and a `reviewed_digest` equal to the digest of its content, whatever its `origin` (`authored` or `harvested:<run id>`), and count a case that is not reviewed in no trial.

- GIVEN an authored case with no `reviewed_by` WHEN a trial reads the case set THEN the case is in no pair
- GIVEN a harvested case with `reviewed_by` and a matching `reviewed_digest` WHEN a trial reads the case set THEN the case is read
- GIVEN a case with `reviewed_by` and no `reviewed_digest` WHEN a trial reads it THEN it is not reviewed

### TCR-B4 A change to a case lapses its review

WHEN a case's content, its fields other than its review and, for a step case, the files of its `workspace/`, differs from the content its `reviewed_digest` was taken of THE engine SHALL read the case as not reviewed, counting it in no trial until a person's `evals review` records it.

- GIVEN a reviewed step case WHEN its `expect` is edited THEN it counts in no trial
- GIVEN a reviewed step case WHEN a file of its `workspace/` is edited THEN it counts in no trial
- GIVEN a reviewed case whose file is rewritten with the same content WHEN a trial reads it THEN it still counts

### TCR-B5 A step trial needs a minimum of reviewed cases

WHEN `improve trial` is given a step target for a unit with fewer than `trial.step_min_cases` (12) reviewed step cases THE engine SHALL refuse it before spend with exit 2, writing no trial record and starting no step trial, and name the number of reviewed cases and the minimum.

- GIVEN 11 reviewed step cases of a unit and 4 not reviewed WHEN a trial on a step target is asked THEN it exits 2 naming 11 and 12 and starts nothing
- GIVEN 12 reviewed step cases of a unit WHEN a trial on a step target is asked THEN it is not refused for its cases

### TCR-B6 A step draft holds what the step saw

WHEN `evals draft <thread> <unit> --step --attempt <n> [--item <id>]` names an attempt of a unit's step in a thread THE engine SHALL write, with no model call and under the state root only (as [CCI-B3](calibration-case-intake.spec.md) states), a draft that holds the workspace at the commit the step started from, the values earlier units had produced, by key, and, for a mapped step, the item the attempt ran on ([MAP-B9](map-unit.spec.md)).

- GIVEN a step that ran at attempts 1 and 2 on different values of an earlier unit WHEN each attempt is drafted THEN each draft holds the values of its own attempt
- GIVEN a mapped step WHEN an attempt is drafted with `--item` THEN the draft holds that item's id and text
- GIVEN a unit whose gate has no judge WHEN an attempt is drafted THEN the draft is built

### TCR-B9 A harvest candidate is a start for a step draft

WHEN a person names to `evals draft --step` an attempt that `evals harvest` listed as a candidate ([LIF-B14](lifecycle-and-evals.spec.md)) THE engine SHALL draft it as it drafts any other step attempt and leave the candidate as it was.

- GIVEN a candidate that `evals harvest` wrote for an attempt of a unit WHEN that attempt is drafted with `--step` THEN the draft holds what the step saw and the candidate holds the bytes it held
- GIVEN an attempt that no candidate names WHEN it is drafted with `--step` THEN the draft is built

### TCR-B7 A step case enters a package only as a rewrite

WHEN `evals add <workflow>/<unit>/<case> --step --draft <draft> --fixture <folder>` is given a fixture that none of [CCI-B7, CCI-B17, CCI-B18 and CCI-B25 to CCI-B27](calibration-case-comparison.spec.md) refuses THE engine SHALL write the case into the package's `evals/steps/<unit>/<case>/` with the offered fixture, `origin` `harvested:<run id>` and no review, calling no model.

- GIVEN a rewritten fixture with no line of the thread's text WHEN it is added THEN the case is written, holds no `reviewed_by` and counts in no trial
- GIVEN a fixture that holds a line of the thread's text WHEN it is added THEN the verb exits 2 and the package holds the bytes it held
- GIVEN the draft's own fixture offered unchanged WHEN it is added THEN the verb exits 2 and the package holds no new file ([CCI-B6](calibration-case-intake.spec.md))

### TCR-B8 No text of a thread reaches a record or a text

WHEN a trial on a step target writes its record, its report, a pull request text or a comment THE engine SHALL hold in it no text of a thread, of a case's files or of a step's output: ids, counts, statuses, figures and digests only ([SEC-B9](security.spec.md)).

- GIVEN a thread whose request, account and upstream values each carry a canary WHEN a step case is drafted, rewritten and added, a trial on its target runs and its texts are written THEN the canary is in no file of the package, no trial record and no text, and only the draft under the state root holds it
- GIVEN a case whose files hold a marker string WHEN a trial on its unit runs and its texts are written THEN no record or text holds the marker

## Acceptance criteria

- TCR-AC1 (TCR-B1, TCR-B2): Against a fixture package with a step case and a case of `evals/cases.json`, `evals review` from a terminal with no host marker records `reviewed_by` and `reviewed_digest` for each and calls no model, and a call with a host marker, with `--as-agent` or from a CI job with no terminal exits 2 and leaves each case as it was
- TCR-AC2 (TCR-B3, TCR-B4): Over a fixture case set of an authored case with no review, an authored and reviewed case, a harvested and reviewed case, a reviewed case edited in a field, a reviewed step case edited in a file of its `workspace/` and a reviewed case rewritten with the same content, a trial counts the authored and reviewed case, the harvested and reviewed case and the rewritten case, and no other
- TCR-AC3 (TCR-B5): `improve trial` on a step target for a unit with 11 reviewed step cases exits 2 naming 11 and 12, writes no trial record and calls no stand-in, and for a unit with 12 does not refuse it for its cases
- TCR-AC4 (TCR-B6, TCR-B9): Over a fixture thread with a step run at two attempts on different earlier values, a mapped step and a unit whose gate has no judge, `evals draft --step` writes drafts that hold the workspace at the start commit, the values by key and the item, under the state root only, changes no file of the package and leaves a harvest candidate of the attempt as it was
- TCR-AC5 (TCR-B7): `evals add --step` of a rewritten fixture writes the case with no review, and of a fixture that holds a line of the thread's text, of a file that is not UTF-8 text and of the draft's own fixture exits 2 and leaves the package as it was
- TCR-AC6 (TCR-B8): A canary planted in the request, the account and the upstream values of a fixture thread is, after a draft, a rewrite, a trial and the texts, in no file of the package, trial record, report, pull request text or comment, and the draft under the state root holds it
