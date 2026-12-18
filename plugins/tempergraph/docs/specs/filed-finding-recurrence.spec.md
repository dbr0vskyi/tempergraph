# Recurrence of filed findings

## Purpose

After the loop files an issue for a finding, a maintainer wants to know from the engine alone whether a fix was recorded for it, how many runs finished after that and whether the finding came back. A person or an agent records a fix for a fingerprint with one verb: the commit it names, the workflow version it names or both, and the time it was recorded, with no text. A read-only verb lists each fingerprint that the loop filed an issue for with its issue, when it was first seen and first filed, how often and in how many threads it was seen, and one state: no fix recorded, fix recorded or seen again after the fix. Everything is read from the state root's findings, loop logs, run logs and fix records: no code host is asked, no model is called and only the fix verb writes. A fix record changes nothing that the loop files, comments on, holds or mutes. Maintainers who fix the loop's issues depend on it.

## Depends on

- `contracts.spec.md`: exit codes (CON-B13)
- `engine-cli.spec.md`: a mutating verb records its caller (CLI-B16)
- `improvement-data.spec.md`: a loop record is a kind of its own (IMD-B8)
- `local-observability-store.spec.md`: the findings and the loop log of a thread (LOS-B8)
- `loop-held-findings.spec.md`: the hold of a finding (HLF-B1 to HLF-B13)
- `loop-issues.spec.md`: what a filing does with a closed issue (ISS-B3, ISS-B4)
- `loop-seen-again-comment.spec.md`: the comment on an open issue (SAC-B2)
- `promotion-check.spec.md`: real runs (PRO-B12)
- `version-metadata.spec.md`: the workflow version id (VER-B14, VER-B15)
- Outside: git's full commit id, 40 or 64 lowercase hexadecimal digits

## Does not own

- Which runs are real runs: `promotion-check.spec.md`
- What a filing does with an open, closed or muted issue: `loop-issues.spec.md`
- Which findings the loop holds back and the list of them: `loop-held-findings.spec.md`
- The precision, the effect and the time to fix that `report --loop` derives from fix records: `improvement-data.spec.md`

## Behaviours

### FFR-B1 A fix is recorded for a fingerprint

WHEN `improve fix <fingerprint> [--commit <hash>] [--version <version>]` names a fingerprint that a finding of the state root holds and gives a commit, a version or both THE engine CLI SHALL append to the state root one fix record that holds only the workflow, the fingerprint, the time it was recorded and the commit and the version it names, as a record kind of its own with `schema_version` ([IMD-B8](improvement-data.spec.md)).

- GIVEN a fingerprint that a finding of workflow `w` holds WHEN `improve fix` runs with a full commit id THEN the state root holds one fix record of `w` and the fingerprint that names the commit and the time, and no version
- GIVEN the same fingerprint WHEN `improve fix` runs with a workflow version only THEN the record names the version and no commit
- GIVEN the same fingerprint WHEN `improve fix` runs with a commit and a version THEN the record names both

### FFR-B2 The verb prints the fix it holds

WHEN `improve fix` ends without a refusal THE engine CLI SHALL print the fix record that names the fix, whether this call added it, and its caller block ([CLI-B16](engine-cli.spec.md)), as one line of text or, with `--json`, as one document that holds `schema_version`, `added`, `fix` and `caller`.

- GIVEN a fix not yet recorded WHEN `improve fix --json` runs THEN the document holds `added` true, the record under `fix` and the caller block
- GIVEN a fix already recorded WHEN `improve fix --json` runs with the same fingerprint, commit and version THEN `added` is false and `fix` holds the record of the first call

### FFR-B3 A commit or a version of another form is refused

WHEN `improve fix` is given neither `--commit` nor `--version`, a `--commit` that is not a full commit id (40 or 64 lowercase hexadecimal digits), or a `--version` that is not a workflow version (three numbers joined by `.`, with `+` and 12 lowercase hexadecimal digits after them for a content version, [VER-B14, VER-B15](version-metadata.spec.md)) THE engine CLI SHALL refuse with exit 2 ([CON-B13](contracts.spec.md)) before any write, naming the option and never printing its value.

- GIVEN a fixture state root WHEN `improve fix` runs with a fingerprint and no option THEN it exits 2 naming `--commit` and `--version` and the state root's hash is unchanged
- GIVEN a commit abbreviated to seven digits WHEN `improve fix --commit` runs with it THEN it exits 2 naming `--commit`, the seven digits are in no line printed and the state root's hash is unchanged
- GIVEN the version `1.2` WHEN `improve fix --version` runs with it THEN it exits 2 naming `--version`, the value is in no line printed and the state root's hash is unchanged

### FFR-B4 A fingerprint that no finding holds is refused

WHEN `improve fix` names a fingerprint that no finding of the state root holds THE engine CLI SHALL refuse with exit 2 before any write, saying that no finding holds it and never printing the argument.

- GIVEN a state root whose findings hold fingerprint `a` WHEN `improve fix` runs with fingerprint `b`, held by no finding, and a full commit id THEN it exits 2, `b` is in no line printed and the state root's hash is unchanged
- GIVEN a state root with no finding WHEN `improve fix` runs THEN it exits 2 and writes nothing

### FFR-B5 The same fix recorded twice is one record

WHEN `improve fix` names a fingerprint, a commit and a version that a fix record of that fingerprint already names, an absent commit or version matching an absent one, THE engine CLI SHALL add no record, leave the state root unchanged and exit 0.

- GIVEN a fix recorded with a commit WHEN `improve fix` runs a second time with that fingerprint and that commit THEN `improve filed` shows one fix and the state root's hash is the one the first call left
- GIVEN that fix WHEN `improve fix` runs with the same commit and a version THEN a second record is added
- GIVEN records of a fingerprint that name commit `c` and then commit `d` WHEN `improve fix` runs with `c` a second time THEN no record is added

### FFR-B6 The fix recorded last is the fingerprint's fix

WHEN a fingerprint has more than one fix record THE engine CLI SHALL take the one written last as its fix, so that its runs since, its sightings after it and its state (FFR-B10 to FFR-B12) count from that record alone.

- GIVEN a fix recorded at `t1`, a run that saw the fingerprint after `t1`, and a different fix recorded at `t2` after that run WHEN `improve filed` runs THEN the fix shown is the one of `t2`, its state is `fix_recorded` and its runs since count from `t2`

### FFR-B7 The filed findings are listed, their number first

WHEN `improve filed [--json]` is given THE engine CLI SHALL print the number of fingerprints that have an `issue_filed` row in the loop log of a thread of the state root ([LOS-B8](local-observability-store.spec.md)) and then one record for each, ordered by the time it was first filed, the latest first, a tie going to the fingerprint in alphabetical order, in text or, with `--json`, in one document that holds `schema_version`, `count` and `filed`.

- GIVEN two fingerprints filed on different days and a third whose loop log holds only an `issue_commented` row WHEN `improve filed` runs THEN its first line says 2 filed and the next two lines show the later filing first
- GIVEN a fingerprint with an `issue_filed` row in each of two threads WHEN `improve filed --json` runs THEN `count` counts it once and `filed` holds one record for it
- GIVEN no `issue_filed` row in the state root WHEN `improve filed` runs THEN its first line says 0 filed and no record follows

### FFR-B8 The record of a filed finding

WHEN `improve filed` prints the record of a fingerprint THE engine CLI SHALL give its workflow, its fingerprint, its issue (the repository and the number of the issue of its earliest `issue_filed` row), the time it was first seen (FFR-B9), the time it was first filed, its sightings, its threads and its state (FFR-B10), as the members `workflow`, `fingerprint`, `issue` (`repo`, `number`), `first_seen`, `first_filed`, `sightings`, `threads` and `state` with `--json`.

- GIVEN a fingerprint filed to repository `o/r` as issue 7, seen in three findings of two threads, first seen the day before its first filing WHEN `improve filed --json` runs THEN its record holds `issue` with `repo` `o/r` and `number` 7, both times, `sightings` 3 and `threads` 2
- GIVEN a fingerprint with two `issue_filed` rows, the earlier naming issue 7 and the later issue 9 WHEN `improve filed --json` runs THEN `issue` names 7 and `first_filed` is the time of the earlier row

### FFR-B9 Sightings and threads are counted on the state root

WHEN `improve filed` counts the sightings of a fingerprint THE engine CLI SHALL count as one sighting each finding with the fingerprint, of a class other than `designed`, that a thread of the workflow recorded on the state root, count each thread that recorded one once, a rerun being a thread of its own, and take as the time first seen the earliest time a sighting was recorded.

- GIVEN a thread whose two exits each recorded the fingerprint and a second thread that recorded it once, the earliest at 10:00 WHEN `improve filed --json` runs THEN `sightings` is 3, `threads` is 2 and `first_seen` is 10:00
- GIVEN a finding of class `designed` that holds the fingerprint WHEN `improve filed` runs THEN it is not counted
- GIVEN a thread and a rerun of it that each recorded the fingerprint WHEN `improve filed --json` runs THEN `threads` is 2

### FFR-B10 The state of a filed finding is one of three words

WHEN `improve filed` gives the state of a fingerprint THE engine CLI SHALL give `no_fix_recorded` when it has no fix record, `seen_again_after_fix` when a real run recorded a sighting of it after its fix was recorded (FFR-B12), and `fix_recorded` otherwise, as the member `state` and as the word on its line of text, and no other word.

- GIVEN a filed fingerprint with no fix record WHEN `improve filed` runs THEN its state is `no_fix_recorded`
- GIVEN a fix and no sighting recorded after it by a real run WHEN `improve filed` runs THEN its state is `fix_recorded`
- GIVEN a fix and a sighting recorded after it by a real run WHEN `improve filed` runs THEN its state is `seen_again_after_fix`

### FFR-B11 A fix is shown with the runs since it

WHEN a fingerprint has a fix THE engine CLI SHALL give with its record `fix` (`recorded_at`, `commit` and `version`, null for what the fix does not name) and `runs_since`, the number of the workflow's real runs ([PRO-B12](promotion-check.spec.md)) that finished after `recorded_at`, a run finishing at the time of its last `run_exit` record, and say `no run since` in text when there is none; a fingerprint with no fix has `fix` and `runs_since` null.

- GIVEN a fix recorded at 12:00, real runs of the workflow that ended at 11:00, at 12:00 and at 13:00, a trial run that ended at 13:30 and a run that paused after 12:00 WHEN `improve filed --json` runs THEN `runs_since` is 1
- GIVEN a fix and no real run that ended after it WHEN `improve filed` runs THEN the line says `no run since` and `runs_since` is 0
- GIVEN a filed fingerprint with no fix WHEN `improve filed --json` runs THEN `fix` and `runs_since` are null

### FFR-B12 A sighting after a fix is a recurrence

WHEN a real run of the workflow recorded a sighting (FFR-B9) of a fix's fingerprint after the fix was recorded THE engine CLI SHALL count that sighting in `sightings_since` and its thread in `threads_since`, and count no sighting recorded earlier, whatever its run's end, and none of a run that is not a real run; both members are null without a fix.

- GIVEN a fix and, after it, three real runs of which one recorded the fingerprint twice WHEN `improve filed --json` runs THEN `runs_since` is 3, `sightings_since` is 2, `threads_since` is 1 and `state` is `seen_again_after_fix`
- GIVEN a run that recorded the fingerprint before the fix, paused, and ended after the fix with no later sighting WHEN `improve filed --json` runs THEN `sightings_since` is 0 and `state` is `fix_recorded`
- GIVEN a trial run that recorded the fingerprint after the fix WHEN `improve filed --json` runs THEN `sightings` counts it and `sightings_since` does not

### FFR-B13 The two verbs ask no code host and print no text of a run

WHEN `improve filed` or `improve fix` runs THE engine CLI SHALL make no request to a code host, start no session, and print only ids, times, numbers, state words, commit ids, workflow versions, repository names and the caller block.

- GIVEN a fixture state root with filed findings and fix records and a code host that records every request WHEN each verb runs, with and without `--json`, THEN the host received no request
- GIVEN a code host that raises on any call WHEN `improve filed` runs THEN it prints what it prints with no host
- GIVEN a run whose request, feedback and notes each hold a canary word WHEN either verb runs THEN no canary is in any line of either output

### FFR-B14 The listing writes nothing

WHEN `improve filed` runs THE engine CLI SHALL leave every file of the state root unchanged.

- GIVEN a fixture state root with filed findings, fix records and runs WHEN `improve filed` runs, with and without `--json`, THEN the state root's hash is the same before and after
- GIVEN a state root with no `issue_filed` row WHEN `improve filed` runs THEN it creates no file

### FFR-B15 A fix record changes no filing result

WHEN the loop decides what to do with a finding whose fingerprint has a fix record THE loop SHALL decide it and write the records of the decision as it does with no fix record, so that it files, comments, is held or is muted by the rules of the loop alone.

- GIVEN a fingerprint with a fix record whose issue closed as completed and no open issue WHEN the finding files THEN a new issue opens whose `## Summary` names the closed issue as a possible regression ([ISS-B4](loop-issues.spec.md)) and its `issue_filed` row is the one it has with no fix record
- GIVEN an open loop issue of a fingerprint with a fix record and a later finding WHEN it files THEN the loop's "seen again" comment on the issue is edited ([SAC-B2](loop-seen-again-comment.spec.md)) and no second issue opens
- GIVEN a fingerprint with a fix record whose issue closed as not planned 10 days ago WHEN the finding files THEN it is recorded `muted` ([ISS-B3](loop-issues.spec.md))

## Acceptance criteria

- FFR-AC1 (FFR-B1, FFR-B2): `improve fix` on a fixture state root appends one record that holds only the workflow, the fingerprint, the time and the commit, the version or both that it names, and prints with `--json` a document that holds `schema_version`, `added`, `fix` and `caller`
- FFR-AC2 (FFR-B3, FFR-B4): On a fixture state root, `improve fix` with no option, with a commit of seven digits, with a version of two numbers and with a fingerprint that no fixture finding holds each exit 2, leave the state root's hash unchanged and print none of the values given
- FFR-AC3 (FFR-B5, FFR-B6): On a fixture state root, a fix recorded twice leaves one record and the second call leaves the hash unchanged, a call that differs in commit or version adds a record, a call that repeats the commit of an earlier record adds none, and `improve filed` shows the fix written last
- FFR-AC4 (FFR-B7, FFR-B8, FFR-B9): `improve filed` on fixture state roots prints the number first and one record for each fingerprint that has an `issue_filed` row, ordered by the time it was first filed, the latest first, in text and, with `--json`, in a document that holds `schema_version`, `count` and `filed`, each record holding the workflow, fingerprint, issue, first seen, first filed, sightings, threads and state, with a finding of class `designed` counting for none and a rerun counting as a thread of its own
- FFR-AC5 (FFR-B10, FFR-B11, FFR-B12): On fixture runs before and after a recorded fix, `improve filed` gives `no_fix_recorded` before the record, `fix_recorded` when no real run recorded a sighting after the record, `no run since` in text when no real run ended after the record, and `seen_again_after_fix` with the sightings and the threads after the fix when one did, counting only real runs and only sightings recorded after the record
- FFR-AC6 (FFR-B13, FFR-B14): `improve filed` and `improve fix` on a fixture state root, with a code host that records every request and a canary planted in a run's request, feedback and notes, make no request to the host and print no canary, and `improve filed` leaves the state root's hash unchanged
- FFR-AC7 (FFR-B15): The existing tests of ISS-B3 to ISS-B5, SAC-B1 to SAC-B10 and HLF-B1 to HLF-B13 hold unchanged, and a fixture finding seen after a recorded fix files, comments, is held or is muted as it does with no record, with the same rows in the loop log
