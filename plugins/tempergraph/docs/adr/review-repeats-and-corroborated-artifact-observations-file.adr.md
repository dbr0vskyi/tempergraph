# Review repeats and corroborated artifact observations file as issues

Stands beside [ADR `review-observations-are-candidates-corroborated-before-they-file`](review-observations-are-candidates-corroborated-before-they-file.adr.md): a single observation still files nothing on its own.

## Context

This record replaces [ADR `a-review-category-kept-in-several-sessions-never-files-alone`](a-review-category-kept-in-several-sessions-never-files-alone.adr.md). What still holds of it: a review category kept on one unit in at least `review.repeat_sessions` sessions of a run, or in at least `review.repeat_runs` runs, is recorded as a finding of its own, counts as the corroboration of those observations and is the proposer's input; its class follows its category, so a kept environment fault is the host's and records only, and a kept ambiguous request is designed and records only. What it decided and this record changes: that the finding files nothing, in the run that records it or any later one.

The owner answered the open question of the review-repeats spec, whether a repeat seen in several runs reaches a person in any way but `improve backlog` and the loop summary: file them. The proposer needs a person to start it, so a finding that only the proposer reads is dropped in practice: kept findings on a shallow judge and on a step's growing context were recorded as repeats and filed nothing, and over a hundred artifact observations were kept and none reached a person. Nothing new has to be detected; these findings exist and only need to be filed. The risk is noise, and a cause a person already filed must not open a second issue.

## Current state

- A review repeat is recorded by `improve/repeat.py` (SRV-B26, SRV-B32) and given to the proposer only (SRV-B28, `improve/child.py`).
- An artifact observation is checked with no model and kept in `evidence/artifact-review.json` and the `artifact_review_done` record; it files nothing (ALN-B19, `improve/artifact.py`).
- The filing path keeps one issue per cause and comments on a second sighting (ISS-B7, ISS-B13), binds a cause to the target of a duplicate close (BND-B1) and to a person's open issue that holds its bind line (PBD-B3, `improve/prebinding.py`).

## Forces

- C1 (constraint): no issue rests on one model reading alone. Source: ADR `review-observations-are-candidates-corroborated-before-they-file`
- C2 (constraint): an issue holds ids, enums and numbers, never a note. Source: ISS-B10
- C3 (constraint): kept findings reach a person as filed issues. Source: the owner
- F1: a person who filed a cause should get the sighting on that issue, not a duplicate
- F2: fewer issues are less noise

## Options considered

### File repeats and corroborated artifact observations through the normal path

How it works: a review repeat files from the loop child that recorded it; an artifact observation files once a repeat of its category on its unit, a review repeat on its unit or a model-free fault on its unit corroborates it; both go through the duplicate check, extended to the category a person's issue names.
For: C1, C2 and C3 are met; F1 through the extended pre-bind. Against: more issues (F2), bounded by the cap and the mute.

### Show them in the loop summary only

How it works: list repeats and kept observations in `attention` and the loop summary and file nothing.
Against: breaks C3.

### File every kept artifact observation

How it works: each kept observation files on its own.
Against: breaks C1.

## Decision

We will file review repeats and corroborated artifact observations through the loop's normal filing path, after extending the duplicate check to the category they name ([SRV-B28](../specs/review-repeats.spec.md), [ALN-B19, ALN-B33](../specs/artifact-lens.spec.md), [PBD-B2, PBD-B3](../specs/cause-prebinding.spec.md)).

## Decision rationale

C1: a repeat is several kept readings counted with no model, and an artifact observation files only with a second, counted or model-free, source. C2: the finding carries the category, the unit, the runs or sessions and what corroborated it. C3: both file. F1: a person's open issue that names the category or holds the bind line `<workflow>/<cause code>:<category>` takes the comment. F2 is given up in part and bounded by the daily cap, the "seen again" bound and the mute of a closed issue.

## Consequences

- A workflow author sees repeats without running `improve backlog` or the proposer.
- One issue holds one category of one workflow at every unit; a later sighting is a comment.
- The proposer still reads every repeat.

## Risks

- A category that reviewers keep wrongly in several sessions files a wrong issue. Limited by: the citation check and the thresholds. Noticed by: issues closed as not planned, which mute the cause (ISS-B3).

## Assumptions

- A1: three sessions or three runs are enough corroboration for a model reading. Check: the share of these issues closed as completed. If wrong: noise; the thresholds are parameters with provenance `default_no_data`.

## Revisit when

The share of filed repeat or artifact issues closed as not planned passes one half over twenty issues.
