# Check reads of a commit

## Purpose

How many commands a check of the workflow asks for to read files of a commit, and which of those reads a later attempt of the same gate does not start again. A check *reads files of a commit* when it asks for a command that prints a file as a commit holds it, lists the files a commit holds or shows how a commit differs from another. The engine lists each command a check asked for in the check's record and counts them ([CRR-B6 and CRR-B7](../../../tempergraph/docs/specs/command-run-reuse.spec.md)). What a check says about what it reads is stated by the spec of that check; how many commands the reading takes is stated here. The plan step, the discovery step and the maintainers of the workflow depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `../../../tempergraph/docs/specs/command-run-reuse.spec.md`: the check's record that counts the commands a check asked for and lists each with its state (CRR-B5, CRR-B6, CRR-B7)
- `plan-rows.spec.md`: the task rows of a plan, and the read of the base commit that a removal row asks for (PRW-B4)
- `file-spec-index.spec.md`: the specs that own a file a plan's row names (FSI-B2, FSI-B4)
- `architectural-behaviours.spec.md`: the owners and the accepted decision records that the plan check reads for its judge (ABH-B23)

## Does not own

- Which decision records are accepted, and what the plan check gives its judge about the files a plan changes: `architectural-behaviours.spec.md`
- Which specs own a file: `file-spec-index.spec.md`
- Which completed marks of a plan survive a trip back: `kept-marks.spec.md`
- The key that makes two calls the same and the paths a call leaves out of it: `../../../tempergraph/docs/specs/command-run-reuse.spec.md`
- When the engine returns a stored run: `../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md`

## Behaviours

### CMR-B1 A check's commands do not follow the repository's documents

WHEN a check of the workflow reads files of a commit THE check SHALL ask for a number of commands that is the same on two repositories that differ only in how many specs and decision records the run left unchanged.

- GIVEN a run that changed one decision record, and two repositories that hold 50 and 100 other decision records WHEN the discovery check runs on each THEN the two check records count the same number of commands
- GIVEN a plan whose rows name files owned by five specs that each name a decision record, on a repository and on one that holds forty more specs and records WHEN the plan check runs on each THEN the two check records count the same number of commands
- GIVEN a run that edited one spec, and two repositories that hold 20 and 40 other specs WHEN the outcome check runs on each THEN the two check records count the same number of commands

### CMR-B2 The plan check's commands are bounded by the files its rows name

WHEN the plan check runs on a plan whose rows carry no completed mark THE plan check SHALL ask for at most ten commands plus one for each distinct file the plan's task rows name, whatever the number of specs, owning specs and decision records the repository holds.

- GIVEN a plan whose rows name three distinct files owned by specs that each name a decision record WHEN the plan check runs THEN its check record counts at most 13 commands
- GIVEN the same plan on a repository with twice the specs and decision records WHEN the plan check runs THEN its check record counts at most 13 commands
- GIVEN a plan with three rows that name two distinct files WHEN the plan check runs THEN its check record counts at most 12 commands

### CMR-B3 A read of a file at a commit is answered from the earlier attempt

WHEN the plan check or the expand check runs for an attempt after the first and the files of the workspace differ from those of the earlier attempt only in the plan THE check SHALL answer each read of a file at a commit that the earlier attempt made from that attempt, so that no process starts for it and its entry in the check's record holds the state `reused`.

- GIVEN a first attempt whose check read the decision records of the base commit, and a retry whose step changed only the plan WHEN the plan check runs THEN each of those reads is listed in the check's record with the state `reused` and starts no process
- GIVEN the same two attempts and a retried plan with a removal row for a file the first plan did not name WHEN the plan check runs THEN the read of that file at the base commit is listed with the state `run` and each read of the first attempt with the state `reused`
- GIVEN a first attempt whose check read the plan at an earlier commit of the run, and a retry that changed only the plan WHEN the expand check runs THEN that read is listed with the state `reused`
- GIVEN an environment in which the engine refuses a run at the base, so that a read of a file at a commit does not start WHEN the plan check runs THEN it reads that file and each later file of a commit by a plain command, and its verdicts, findings and evidence are those it gives when the reads start

## Acceptance criteria

- CMR-AC1 (CMR-B1): On two fixture repositories that differ only in how many specs and decision records a fixture run left unchanged, the check record of each of the plan check, the expand check, the discovery check and the outcome check counts the same number of commands (CRR-B7), also for a plan whose rows name files owned by specs that each name a decision record (FSI-B2, FSI-B4, ABH-B23) and for a discovery run that wrote a record replacing another
- CMR-AC2 (CMR-B1): The check record of the discovery check on a fixture run that changes one decision record in a repository of 150 decision records counts at most ten commands plus one for each file the run changed, and the check's verdicts, findings and evidence are those the same fixture gives when each decision record of the base commit is read by a command of its own
- CMR-AC3 (CMR-B2): The check record of the plan check on a fixture plan whose rows name files owned by at least 20 specs that each name a decision record, in a repository of at least 300 specs and 150 decision records, counts at most ten commands plus one for each distinct file the rows name, also in a repository of twice that size, and the check's verdict, findings and evidence text are those the same fixture gives when each decision record of the base commit is read by a command of its own
- CMR-AC4 (CMR-B3): The check record of a fixture plan check and of a fixture expand check, each run a second time after a change to the plan alone, lists each read of a file at a commit that the first run made with the state `reused` (CRR-B5) and lists every command the second run asked for (CRR-B6), and the plan check's record lists the read of a base file named only by a removal row that the second plan adds (PRW-B4) with the state `run`
