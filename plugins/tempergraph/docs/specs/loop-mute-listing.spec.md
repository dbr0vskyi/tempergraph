# What a mute holds back

## Purpose

A mute keeps a declined or repeated fault from opening an issue again, and a new fault can hide under an old mute. This spec states what the loop keeps of each sighting a mute holds back and how a person or an agent reads it, so that a fault under a mute is seen. Maintainers who close the loop's issues depend on it.

## Depends on

- `loop-issues.spec.md`: the mute of a closed issue (ISS-B3) and the waiting create it drops (ISS-B17)
- `loop-event-reports.spec.md`: one report (OEV-B4) and the findings of one event that are recorded muted (OEV-B10, OEV-B12, OEV-B13)
- `improvement-data.spec.md`: the loop report (IMD-B22)

## Does not own

- When a cause is muted and for how long: `loop-issues.spec.md`
- The withheld report that a muted sighting leaves: `loop-filing-state.spec.md`
- A mute of a group of findings of one event: `loop-event-reports.spec.md`

## Behaviours

### MUT-B1 A held-back sighting is kept

WHEN the loop records findings `muted` ([ISS-B3](loop-issues.spec.md), [OEV-B10](loop-event-reports.spec.md), OEV-B12, OEV-B13), or drops a waiting create as `muted` (ISS-B17), THE loop SHALL keep on the machine one sighting for each report (OEV-B4) and each cause whose mute holds its findings back, with that cause, its issue, the issue's close time, the workflow version, the units and the time of the sighting, as ids, words and times only.

- GIVEN a cause muted by an issue closed 5 days ago WHEN it files at three later exits THEN the machine holds three sightings, each with the cause, the issue's number, the close time, the workflow version, units and time and no text of the run
- GIVEN a waiting create of a cause muted since it was queued WHEN a later filing drops it THEN the machine holds its sighting
- GIVEN a muted report led by a failing check, with a trip back that no mute of its own holds (OEV-B13) WHEN the filing ends THEN the machine holds one sighting under the check's cause and its issue, with both units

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

### MUT-B5 A mute the machine only knows from its logs is listed

WHEN the machine holds no sighting of a mute (MUT-B1) but a `muted` record of a loop log of the last `mute.days` names its issue THE engine CLI SHALL list that mute too, with its issue and the number of such records, and `not recorded` for since when and for the versions; a mute that no sighting and no record of the machine names is known to the code host alone, and the verb makes no call to it.

- GIVEN a loop log, written before sightings were kept, with two `muted` records of one issue WHEN the verb runs THEN the mute is listed with that issue, the count 2 and `not recorded` for since when and the versions
- GIVEN that issue also held in the sightings WHEN the verb runs THEN it is listed once, with the sightings' figures

## Acceptance criteria

- MUT-AC1 (MUT-B1): Against a fake code host, fixture muted findings, and a waiting create dropped as muted, leave on the machine the cause, issue, close time, version, units and time of each sighting and no canary of the run's free text, and a muted group whose following findings have no mute of their own leaves one sighting under the leading cause with every unit
- MUT-AC2 (MUT-B1, MUT-B2): The verb that lists the mutes, over a fixture state root, shows each running mute of which the machine holds a sighting, with its issue, close time, count of held-back sightings and versions, omits an ended mute, prints an empty list for none, and a code host that records its calls receives none
- MUT-AC3 (MUT-B3): `report --loop` over the same state root shows the same rows under their workflow, in text and in JSON
- MUT-AC4 (MUT-B4): A fixture mute with a later sighting in a version that no record holds before the close is marked and names the version, and one whose versions all precede the close is not
- MUT-AC5 (MUT-B5): Over a fixture state root whose loop log holds `muted` records and no sighting, the verb and `report --loop` list the mute with the count of records and `not recorded`, a mute held in the sightings is listed once, a record older than `mute.days` is not listed, and no call goes to a code host
