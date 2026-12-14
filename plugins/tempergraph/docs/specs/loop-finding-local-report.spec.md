# The local report of a loop finding

## Purpose

A loop report holds the facts of a finding as ids, enums, numbers and versions, and leaves out the text the run kept on the machine: what a judge wrote as evidence and fix, and what a check said. This spec owns the verb that prints one finding's recorded facts and that text to standard output on the machine that made the run, so that the person who made the run, or an agent working on that machine, can read what the report left out, and each report names the command that prints it. The verb reads and prints: it writes nothing, queues nothing and sends nothing.

## Depends on

- `check-contract-and-command-runs.spec.md`: the check record names the criteria that failed and holds no message (CHK-B26)
- `engine-cli.spec.md`: how a thread is named and refused (CLI-B29)
- `gate-judgement-files.spec.md`: the judge's text a run keeps for each blocking attempt (GJF-B1)
- `improvement-data.spec.md`: the machine id a record carries (IMD-B5)
- `local-observability-store.spec.md`: the removal of local evidence (LOS-B16)
- `loop-issues.spec.md`: the fingerprint a report shows under `## Fingerprint` (ISS-B2)
- `run-events.spec.md`: the evidence of a check record (EVT-B28)

## Does not own

- The listing of the reports the loop sent, kept waiting or withheld: `loop-summary-and-review-retries.spec.md`
- The sections of a report and the other commands it names: `loop-issues.spec.md`
- Whether a report is sent, kept waiting or withheld, and that a report under default settings is sent with no prompt: `loop-filing-state.spec.md`
- What a run keeps of a judge's text: `gate-judgement-files.spec.md`
- What a check's record holds: `run-events.spec.md`
- How long local evidence is kept: `local-observability-store.spec.md`
- How `status --detail` shows the attempts of a unit: `run-detail-document.spec.md`

## Behaviours

### LFR-B1 The local report of a finding is printed by its thread and its id

WHEN `improve reports show <thread> <finding> [--json]` is given a thread named as [CLI-B29](engine-cli.spec.md) names one and the fingerprint that a report of the finding shows under `## Fingerprint` ([ISS-B2](loop-issues.spec.md)), and the thread's findings hold a finding of that id that this machine recorded, THE engine CLI SHALL print its local report on standard output, as text or as one JSON document with `schema_version`, and exit 0.

- GIVEN a thread whose findings hold a finding that this machine recorded WHEN the command is given the thread and the finding's id THEN the finding's facts and texts are printed and the exit code is 0
- GIVEN the same thread WHEN `--json` is given THEN standard output is one JSON document whose first key is `schema_version`, holding the same facts and texts
- GIVEN two threads that each hold a finding of one cause at one unit, so that both have one id WHEN the command is given the first thread and that id THEN it prints the facts of the first thread's finding only

### LFR-B2 The recorded facts come first

WHEN the local report of a finding is printed THE engine CLI SHALL print, before any text, each fact that the finding's record holds, by the name the record gives it and with the value it holds.

- GIVEN a finding recorded with the cause `c`, the unit `a`, the count 2 and a machine id WHEN its report is printed THEN the cause, unit, count and machine id are printed with those values before any text
- GIVEN a finding whose record holds a check id, and one whose record holds none WHEN each report is printed THEN the first prints the check id among its facts and the second prints no check id

### LFR-B3 The judge's text of the finding's unit follows the facts

WHEN the local report of a finding is printed THE engine CLI SHALL print, for each attempt of the finding's unit that its judge blocked, oldest first, the visit and the attempt and, for each criterion that blocked it, its id, status, evidence, place and fix as the run kept them ([GJF-B1](gate-judgement-files.spec.md)), each text that the run did not keep or has removed reading `not recorded`.

- GIVEN a unit whose judge blocked attempt 1 on `c1` and `c2` and passed attempt 2 WHEN the report of a finding at that unit is printed THEN attempt 1 shows both criteria, each with status, evidence, place and fix, and attempt 2 shows none
- GIVEN that run after its evidence was removed ([LOS-B16](local-observability-store.spec.md)) WHEN the report is printed THEN attempt 1 still shows `c1` and `c2`, and each evidence, place and fix reads `not recorded`
- GIVEN an evidence text that the run cut to 400 characters WHEN it is printed THEN it is printed as kept, at most 400 characters long

### LFR-B4 The evidence of each failed check of the finding's unit follows

WHEN the local report of a finding is printed THE engine CLI SHALL print, for each attempt of the finding's unit whose check failed, oldest first, the attempt, the ids of the criteria that failed and the evidence of the check's record in the run log ([EVT-B28](run-events.spec.md), [CHK-B26](check-contract-and-command-runs.spec.md)).

- GIVEN a unit whose check failed at attempt 1 on `k1` and at attempt 2 on `k2` WHEN the report of a finding at that unit is printed THEN attempt 1 shows `k1` and its check evidence and attempt 2 shows `k2` and its check evidence
- GIVEN a unit whose check failed at attempt 1 and passed at attempt 2 WHEN the report is printed THEN attempt 1 is shown and attempt 2 is not

### LFR-B5 The message of a failed criterion is printed for the unit's last attempt

WHEN the local report of a finding is printed THE engine CLI SHALL print the message, place and fix of each criterion of LFR-B4 that failed the check of the unit's last attempt, and `not recorded` in their place for each criterion of an earlier attempt.

- GIVEN a unit whose check failed at attempts 1 and 2 and whose thread paused after attempt 2 WHEN the report is printed THEN the criteria of attempt 2 show message, place and fix, and those of attempt 1 show their ids and `not recorded`
- GIVEN a unit whose check failed at attempt 1 and passed at attempt 2 WHEN the report is printed THEN the criteria of attempt 1 show their ids and `not recorded` for message, place and fix

### LFR-B6 A part the unit has no attempt for reads none

WHEN the finding's unit has no attempt that its judge blocked, or no attempt whose check failed, THE engine CLI SHALL print `none` in place of that part, print every other part and exit 0.

- GIVEN a finding whose unit's judge never blocked an attempt WHEN its report is printed THEN the judge's part reads `none`, the facts and the check's part are printed and the exit code is 0
- GIVEN a finding whose unit had no blocked attempt and no failed check WHEN its report is printed THEN both parts read `none` and the facts are printed

### LFR-B7 A finding that this machine does not hold is refused

WHEN `improve reports show` is given a thread that no run of the state root has ([CLI-B29](engine-cli.spec.md)), an id that no finding of the thread has, or the id of a finding whose record names a machine other than this one ([IMD-B5](improvement-data.spec.md)) THE engine CLI SHALL exit 2 before it prints a fact or a text, saying which of the three it found.

- GIVEN a thread whose findings hold no finding of an id WHEN the command is given that id THEN it exits 2, says the finding is unknown and prints no fact
- GIVEN a finding whose record names a machine id other than this machine's WHEN the command is given its thread and id THEN it exits 2, says the finding is of another machine and prints no fact and no text
- GIVEN a thread that no run of the state root has WHEN the command is given it THEN it exits 2 and prints no fact

### LFR-B8 The verb writes and sends nothing

WHEN `improve reports show` runs, whether it prints a local report or refuses, THE engine CLI SHALL make no request to a code host and leave the state root unchanged.

- GIVEN a code host that records every request and a fixture state root WHEN the command prints a report, as text and with `--json`, THEN the host received no request and the state root's hash is unchanged
- GIVEN the same host and state root WHEN the command refuses THEN the host received no request and the state root's hash is unchanged
- GIVEN a canary in the local text of a finding WHEN its report is printed THEN the canary is on standard output and in no file or outbox entry under the state root

### LFR-B9 A report names the command that prints the local report of each of its findings

WHEN the loop opens an issue or adds a "seen again" comment ([ISS-B7](loop-issues.spec.md)) THE loop SHALL write under `## Steps to reproduce` ([ISS-B2](loop-issues.spec.md)), for each finding the report lists, the command of LFR-B1 with that finding's thread and fingerprint.

- GIVEN a finding of thread `a/t1` with the fingerprint `f1` WHEN its issue opens THEN `## Steps to reproduce` holds `tempergraph improve reports show a/t1 f1`
- GIVEN one cause that files at three units WHEN its issue opens THEN `## Steps to reproduce` holds that command once for each of the three fingerprints
- GIVEN an open issue of that cause WHEN its "seen again" comment is written THEN the comment's `## Steps to reproduce` holds that command for each finding the comment lists

## Acceptance criteria

- LFR-AC1 (LFR-B1, LFR-B2): Against a fixture state root whose thread holds a finding that this machine recorded, `improve reports show <thread> <id>` exits 0 and prints each fact of the finding's record before any text, `--json` prints one document whose first key is `schema_version` with the same facts, and two fixture threads that hold one id for one cause at one unit each print the facts of their own thread's record
- LFR-AC2 (LFR-B3, LFR-B6): A fixture run whose scripted judge blocks attempt 1 on two criteria and passes attempt 2 prints for a finding at that unit attempt 1 with each criterion's status, evidence, place and fix as kept and nothing for attempt 2, prints the same attempt and criterion ids with `not recorded` for each evidence, place and fix once the run's evidence folder is removed, and prints `none` in place of the judge's part for a finding at a unit whose judge never blocked
- LFR-AC3 (LFR-B4, LFR-B5, LFR-B6): A fixture run whose check fails at attempts 1 and 2 and whose thread then pauses prints for each failed attempt the ids of its failed criteria and its check record's evidence, prints message, place and fix for the criteria of attempt 2 only and `not recorded` for those of attempt 1, prints `not recorded` for both attempts after a pass at a later attempt, and prints `none` in place of the check's part for a unit whose check never failed
- LFR-AC4 (LFR-B7): `improve reports show` given an id that no finding of a fixture thread has, the id of a fixture finding whose record names another machine, and a thread that no run of the fixture state root has exits 2 for each, says which of the three it found and prints no fact and no text
- LFR-AC5 (LFR-B8): With a canary planted in the local text of a fixture finding, `improve reports show`, as text, with `--json` and when it refuses, makes no request to a code host that records every request and leaves the state root's hash unchanged, and the canary is on standard output and in no file, outbox entry or ledger row
- LFR-AC6 (LFR-B9): Against a fake code host, the issue of a fixture finding and the "seen again" comment on it each hold under `## Steps to reproduce` the command `tempergraph improve reports show` with the finding's thread id and fingerprint and are sent, and one cause that files at three units holds that command once for each of its three fingerprints
