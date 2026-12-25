# What a mute holds back

## Purpose

A mute keeps a declined or repeated fault from opening an issue again, and a new fault can hide under an old mute. This spec states what the loop keeps of each sighting a mute holds back and how a person or an agent reads it, so that a fault under a mute is seen. Maintainers who close the loop's issues depend on it.

## Depends on

- `loop-issues.spec.md`: the mute of a closed issue (ISS-B3) and the waiting create it drops (ISS-B17)
- `cause-bindings.spec.md`: the mute that a closed target gives (BND-B5)
- `improvement-data.spec.md`: the loop report (IMD-B22)

## Does not own

- When a cause is muted and for how long: `loop-issues.spec.md`
- The withheld report that a muted sighting leaves: `loop-filing-state.spec.md`
- A mute of a group of findings of one event: `loop-event-reports.spec.md`

## Behaviours

### MUT-B1 A held-back sighting is kept

WHEN the loop records a sighting `muted` ([ISS-B3](loop-issues.spec.md), [BND-B5](cause-bindings.spec.md)), or drops a waiting create as `muted` (ISS-B17), THE loop SHALL keep on the machine its cause, the issue, the time that issue was closed, the workflow version, the unit and the time of the sighting, as ids, words and times only.

- GIVEN a finding muted by an issue closed 5 days ago WHEN the filing ends THEN the machine holds its cause, the issue's number, the close time, the workflow version, unit and time of the sighting and no text of the run
- GIVEN the same cause muted at three later exits WHEN they end THEN the machine holds three sightings
- GIVEN a waiting create of a cause muted since it was queued WHEN a later filing drops it THEN the machine holds its sighting

### MUT-B2 A verb lists each mute

WHEN the read-only verb that lists the mutes runs THE engine CLI SHALL print, for each muted cause whose mute still runs, the issue, since when it was closed, the number of sightings held back since and their workflow versions, in text and in JSON, with no call to the code host.

- GIVEN two muted causes, one closed 5 days and one 40 days ago, with `mute.days` 30 WHEN the verb runs THEN it lists the first and not the second
- GIVEN no muted cause WHEN the verb runs THEN it prints an empty list and ends with exit 0

### MUT-B3 The loop report lists each mute

WHEN `report --loop` lists a workflow ([IMD-B22](improvement-data.spec.md)) THE engine SHALL give its entry the mutes of that workflow with the fields of MUT-B2, in text and in JSON.

- GIVEN a workflow with one muted cause WHEN `report --loop --json` runs THEN its entry holds the cause with the issue, since when, the count and the versions

### MUT-B4 A newer version under a mute is marked

WHEN a sighting held back is in a workflow version that no record of the machine holds before the close THE engine SHALL mark the cause's row of MUT-B2 and MUT-B3 as seen in a version newer than the close and name that version.

- GIVEN a mute whose held-back sightings are all in versions seen before the close WHEN the mutes are listed THEN the row is not marked
- GIVEN one later sighting in a version first seen after the close WHEN the mutes are listed THEN the row is marked and names that version

## Acceptance criteria

- MUT-AC1 (MUT-B1): Against a fake code host, fixture muted findings, and a waiting create dropped as muted, leave on the machine the cause, issue, close time, version, unit and time of each sighting and no canary of the run's free text
- MUT-AC2 (MUT-B2): The verb that lists the mutes, over a fixture state root, shows each running mute with its issue, close time, count of held-back sightings and versions, omits an ended mute, prints an empty list for none, and a code host that records its calls receives none
- MUT-AC3 (MUT-B3): `report --loop` over the same state root shows the same rows under their workflow, in text and in JSON
- MUT-AC4 (MUT-B4): A fixture mute with a later sighting in a version that no record holds before the close is marked and names the version, and one whose versions all precede the close is not
