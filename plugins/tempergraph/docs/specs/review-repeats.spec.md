# Review repeats

## Purpose

Split from [session review](session-review.spec.md) by capability, keeping its ids: how a review category kept again and again, in several sessions of one run or in several runs of a workflow, is counted, recorded as a finding, handed to the proposer and filed for a person ([ADR `review-repeats-and-corroborated-artifact-observations-file`](../adr/review-repeats-and-corroborated-artifact-observations-file.adr.md), [ADR `review-observations-are-candidates-corroborated-before-they-file`](../adr/review-observations-are-candidates-corroborated-before-they-file.adr.md)). Counting is not reading: a repeat is arithmetic over observations whose citations the engine has already checked ([SRV-B20](session-review.spec.md)). Workflow authors who read `improve backlog`, the loop and the proposer depend on it.

## Depends on

- `improvement-data.spec.md`: parameters with provenance (IMD-B23)
- `improvement-proposals.spec.md`: the loop's own proposals (PRP-B23)
- `self-improvement.spec.md`: records on every exit (SIL-B8)
- `loop-issues.spec.md`: one issue per cause and the "seen again" comment (ISS-B7, ISS-B13), the mute of a closed issue (ISS-B3)
- `cause-prebinding.spec.md`: a person's open issue that names the cause takes the comment (PBD-B2, PBD-B3, PBD-B4)
- `loop-filing-state.spec.md`: a dry run and a hold (LFS-B2)
- `loop-held-findings.spec.md`: a finding that one run saw and no rule names is held (HLF-B1)

## Behaviours

### SRV-B26 A category kept in several sessions is a finding

WHEN the reviews of a run have kept the same category on the same unit in at least `review.repeat_sessions` (3, provenance `default_no_data`) distinct sessions THE engine SHALL record one finding `review_repeat:<category>` on that unit in the thread's findings ([SIL-B8](self-improvement.spec.md)), once per unit and category in the run, carrying the unit, the category and the session keys and no note text, as a fault of the workflow except that `environment_fault` gives `infra` and `request_ambiguous` gives `designed` (SRV-B19; the reasons are in [ADR `review-repeats-and-corroborated-artifact-observations-file`](../adr/review-repeats-and-corroborated-artifact-observations-file.adr.md)).

- GIVEN `tool_thrash` kept on `a` in sessions `a.1.step`, `a.2.retry` and `a.3.retry` WHEN the reviews end THEN the thread's findings hold one `review_repeat:tool_thrash` finding on `a` with those three session keys and no note text, and `improve backlog` lists a cluster for it
- GIVEN `tool_thrash` kept on `a` in two sessions and rejected by the citation check in a third WHEN the reviews end THEN no `review_repeat` finding is recorded
- GIVEN `tool_thrash` kept on `a` three times in one session and once in a second WHEN the reviews end THEN no `review_repeat` finding is recorded
- GIVEN `tool_thrash` kept in three sessions of `a` and in two of `b` WHEN the reviews end THEN the finding is on `a` only
- GIVEN `environment_fault` kept in three sessions of `a` WHEN the reviews end THEN the finding is class `infra` and no cluster of `improve backlog` holds it

### SRV-B32 A category kept in several runs is a finding

WHEN the reviews of a run end with a category kept on a unit, and the reviews of at least `review.repeat_runs` runs of the workflow (3, provenance `default_no_data`, [IMD-B23](improvement-data.spec.md)), this run included, have kept that category on that unit, each run counting once however many of its sessions kept it, THE engine SHALL record one finding `review_repeat:<category>` on that unit in the thread's findings ([SIL-B8](self-improvement.spec.md)), once per unit and category in the run whichever of SRV-B26 and this behaviour records it, carrying the unit, the category and the ids of those runs and no note text, with the class and side that SRV-B26 gives.

- GIVEN `instruction_ignored` kept on `a` in one session of each of three runs of a workflow WHEN the reviews of the third run end THEN that run's findings hold one `review_repeat:instruction_ignored` finding on `a` naming the three runs and no note text, and `improve backlog` lists a cluster for it
- GIVEN `instruction_ignored` kept on `a` in two runs only WHEN the reviews of the second run end THEN no `review_repeat` finding is recorded and `improve backlog` lists no cluster for it
- GIVEN `instruction_ignored` kept on `a` in two runs and rejected by the citation check in a third WHEN the reviews of the third run end THEN no `review_repeat` finding is recorded
- GIVEN `instruction_ignored` kept on `a` in two runs and on `b` in a third WHEN the reviews of the third run end THEN no `review_repeat` finding is recorded
- GIVEN `instruction_ignored` kept on `a` in two sessions of one run and in two sessions of another WHEN the reviews of the second run end THEN no `review_repeat` finding is recorded
- GIVEN `tool_thrash` kept on `a` in two runs and in three sessions of a third WHEN the reviews of the third run end THEN that run holds one `review_repeat:tool_thrash` finding
- GIVEN `instruction_ignored` kept on `a` in four runs WHEN the reviews of the fourth run end THEN that run holds one finding too and the cluster of `improve backlog` lists two runs
- GIVEN `environment_fault` kept on `a` in three runs WHEN the reviews of the third run end THEN the finding is class `infra` and no cluster of `improve backlog` holds it

### SRV-B27 The finding corroborates its own category

WHEN SRV-B26 or SRV-B32 records a finding THE engine SHALL count the kept observations of its category on its unit in its run as corroborated by it, as SRV-B7 does for a model-free finding: the finding carries `review:<category>` and a `review_weight` that is their number, and `improve review show` and `improve review summary` report them `corroborated`.

- GIVEN three kept `tool_thrash` observations on `a` and the finding `review_repeat:tool_thrash` WHEN `improve review show` runs THEN each of the three is `corroborated`, and the cluster of `improve backlog` has a `review_weight` of 3
- GIVEN a kept `tool_thrash` observation on `b` and the finding on `a` WHEN `improve review show` runs THEN the observation on `b` is not `corroborated`
- GIVEN a kept `tool_thrash` observation on `a` in each of three runs and the finding of SRV-B32 in the third WHEN `improve review show` runs on the first run and on the third THEN the observation of the third is `corroborated` and the observation of the first is not

### SRV-B28 A review repeat is the proposer's input and an issue

WHEN SRV-B26 or SRV-B32 records a finding of class `fault` THE loop SHALL give it to the proposer, its cluster open to the loop's own proposal when the autonomy allows proposals ([PRP-B23](improvement-proposals.spec.md)), and file it from the loop child that recorded it through the loop's filing path with no judge: one issue per cause naming the category, the unit and the runs or sessions and no note text, a "seen again" comment on the open issue of the cause or on a person's open issue bound to it ([ISS-B7, ISS-B13](loop-issues.spec.md), [PBD-B4](cause-prebinding.spec.md)), the daily cap, the dry run and the hold ([LFS-B2](loop-filing-state.spec.md)) and the mute of a closed issue ([ISS-B3](loop-issues.spec.md)).

- GIVEN `tool_thrash` kept on `a` in three sessions of one run and a code host with no issue of the cause WHEN the loop child ends THEN the finding is held `one_run` ([HLF-B1](loop-held-findings.spec.md)) and no issue is opened
- GIVEN that finding held and the same finding recorded by a later run WHEN its loop child ends THEN one issue names `review:tool_thrash`, the unit `a` and the sessions or runs and holds no note, and a third run's finding comments on it and opens no second issue
- GIVEN an open issue a person filed that holds the line `tempergraph:bind=<workflow>/review_repeat:tool_thrash` WHEN such a finding files at its second run THEN that issue gets the comment and no issue is opened

## Acceptance criteria

- SRV-AC10 (SRV-B26, SRV-B27): Fixture review records that keep one category on one unit in three sessions give one finding with the unit, the category and the three session keys and no note text, listed by `improve backlog`, and show those observations `corroborated`, while two sessions give none
- SRV-AC11 (SRV-B28): Against a fake code host, a review repeat recorded by one fixture run's loop child is held `one_run` and opens no issue, the same finding recorded by a second run opens one issue that names its category, unit and sessions or runs and holds no note text, a third run's finding comments on that issue and opens none, a person's open issue that holds its bind line takes the second run's comment instead of a new issue, and runs that record no repeat file nothing
- SRV-AC17 (SRV-B32, SRV-B27): Fixture review records that keep one category on one unit in one session of each of three runs give one finding in the third run, with the unit, the category and the three run ids and no note text, listed by `improve backlog`, and show the third run's observation `corroborated`, while two runs give no finding and no cluster, under the parameter `review.repeat_runs` (3, provenance `default_no_data`)
- SRV-AC18 (SRV-B28): A stable-mode fixture at autonomy `propose` whose third run's review records the finding of SRV-B32 is proposed on by the loop child, and the same fixture at autonomy `file` proposes nothing, holds the finding `one_run` and has its cluster listed by `improve backlog`

