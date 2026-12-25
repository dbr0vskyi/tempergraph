# Environment causes of friction findings

## Purpose

When a finding of a cause in the environment files and when it is only recorded. A cause is in the environment when a session failed from its infrastructure, a check failure was marked environmental, or an operator called a failure the environment's when answering a pause. A cause recorded on a single machine is local to it and is only recorded; one recorded on several machines can be fixed in the engine, the workflow or the repository and is filed. A finding of the host's side, such as the account's usage limit ([FRC-B4](friction-causes.spec.md)) or the host's speed ([SIL-B11](self-improvement.spec.md)), is only recorded, whatever the machines that recorded it. Workflow owners, the engine's maintainers and the operators who read the loop's issues depend on it.

## Depends on

- `friction-causes.spec.md`: a `proceed` that an operator calls environmental (FRC-B7, FRC-B14)
- `friction-filing-decisions.spec.md`: a finding names a failing thing (FFD-B17); the ids a finding holds as failed (FFD-B20)
- `improvement-data.spec.md`: parameters with provenance (IMD-B23)
- `loop-cause-identity.spec.md`: the findings a count takes for a finding's key ids (CID-B4)
- `self-improvement.spec.md`: class and side (SIL-B11); the pattern rule's window and machine count (SIL-B3), which counts class `fault` only (SIL-B46); the repository of a side (SIL-B18)

## Does not own

- Which records make which cause, and a cause's fixed remedy: `friction-causes.spec.md`
- The pattern rule, and the filing of a finding of class `fault` by its judge's answers or by its count (SIL-B3, SIL-B18, SIL-B35): `self-improvement.spec.md`
- Findings of the host's side, which are only recorded: `self-improvement.spec.md`
- What an issue or a comment holds: `loop-issues.spec.md`

## Behaviours

### ENC-B1 A check failure marked environmental is a finding of the workflow's side

WHEN a segment ends at a pause for a check failure that the check marked environmental THE loop SHALL make a finding on the paused unit with cause `environmental`, class `infra`, side `workflow`, a fixed remedy that names the check and the environment it needs, and `failed`, the criterion ids that the failing checks name ([FFD-B20](friction-filing-decisions.spec.md)).

- GIVEN a unit whose check failed the criteria `a` and `b`, marked environmental, and a pause there WHEN the segment exits THEN the unit's findings hold `environmental` of class `infra` and side `workflow` with `failed` `a` and `b`
- GIVEN a check failure that is not marked environmental and a pause there WHEN the segment exits THEN no finding has cause `environmental`

### ENC-B2 A cause of the environment recorded on one machine is local

WHEN a finding of class `infra` and a side other than `host` is decided and fewer than `environment.min_machines` machines (ENC-B4) recorded its fingerprint inside `pattern_rule.window_days` THE loop SHALL record it `local`, with `machines`, the number counted, in its record, and file nothing for it.

- GIVEN `infra:connection` findings of one unit in three runs under three requests, all on one machine WHEN filing runs THEN each is recorded `local` with `machines` 1 and no issue is filed
- GIVEN an `answer_overrode:environment` finding ([FRC-B7](friction-causes.spec.md)) recorded on one machine WHEN filing runs THEN it is recorded `local` and no issue is filed

### ENC-B3 A cause of the environment recorded on several machines files

WHEN such a finding's fingerprint is recorded on at least `environment.min_machines` machines inside the window THE loop SHALL file it to the repository of its side ([SIL-B18](self-improvement.spec.md)), by that recurrence alone and whether or not its judge answered, if it names a failing thing ([FFD-B17](friction-filing-decisions.spec.md)), with the reason `recurring` and `machines` in its record.

- GIVEN an `infra:spawn_failed` finding of one unit, recorded on two machines WHEN filing runs THEN one issue is filed to the engine's repository and its `issue_filed` record holds the reason `recurring` and `machines` 2
- GIVEN an `environmental` finding that holds `failed` `a`, recorded on two machines, and a judge that answered not attributed WHEN filing runs THEN one issue is filed to the workflow's `issue_repository`
- GIVEN an `environmental` finding that holds no `failed`, recorded on two machines WHEN filing runs THEN it is recorded `no_failing_thing` and no issue is filed

### ENC-B4 The machines are counted over findings of any class

WHEN the loop counts the machines that recorded a fingerprint for ENC-B2 or ENC-B3 THE loop SHALL count them as [SIL-B3](self-improvement.spec.md) counts machines, except that it counts the exit's own finding and the earlier findings of the fingerprint that [CID-B4](loop-cause-identity.spec.md) counts, whatever their class (SIL-B46 counts class `fault` only), and compare the count with `environment.min_machines` (2, provenance `default_no_data`, [IMD-B23](improvement-data.spec.md)).

- GIVEN earlier findings of a fingerprint, one of class `infra` on one machine and one of class `designed` on another WHEN the machines are counted THEN they count two
- GIVEN an earlier finding of class `infra` on the machine of the exit's own finding WHEN the machines are counted THEN they count one
- GIVEN an earlier finding recorded 31 days before WHEN the machines are counted THEN its machine does not count

## Acceptance criteria

- ENC-AC1 (ENC-B1): A fixture run whose check fails the criteria `a` and `b` marked environmental and pauses leaves on its unit `environmental` of class `infra` and side `workflow` with `failed` `a` and `b` and a remedy that names the check and neither a prompt nor a step, and a check failure that is not marked environmental leaves no such finding
- ENC-AC2 (ENC-B2, ENC-B4): Against a fake code host, fixture `infra:connection` findings of one unit in three runs under three requests on one machine and an `answer_overrode:environment` finding on one machine are each recorded `local` with `machines` 1 and file no issue and no comment, and an earlier finding recorded 31 days before, or one of other key ids, leaves its machine out of the count
- ENC-AC3 (ENC-B3, ENC-B4): Against a fake code host, fixture findings `infra:spawn_failed` and `environmental` with `failed` `a`, each recorded on two machines, one of them with a judge that answered not attributed, each file one issue to the repository of its side with the reason `recurring` and `machines` 2, and an earlier finding of class `designed` on a second machine counts that machine
