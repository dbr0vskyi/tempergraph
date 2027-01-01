# Diagnosis of cause analyses

## Purpose

A cause analysis ([CAN](cause-analysis.spec.md)) that ends refused says why without keeping any text of the model's reply. When a reply cannot be read, the record names the reason, from a closed list that is the engine's own and the same for every workflow, and the field of the reply it concerns, and says whether a second session was started: none is started for a reason that a second session repeats. The record also names who started the verb. A recorded analysis that left a sub-cause out names it by its index and the classes of its place and remedy, with no text of the reply. A person counts a workflow's analyses by cause kind and by reason, and those recorded with a sub-cause left out, with a read verb that calls no model and no code host.

## Depends on

- `cause-analysis.spec.md`: the verb (CAN-B1); a listed cluster (CAN-B3); the re-ask (CAN-B16); the place and remedy class of a reply (CAN-B18); a readable reply (CAN-B29); showing a record (CAN-B23); a sub-cause left out (CAN-B32)
- `caller-provenance.spec.md`: a declaration that cannot raise trust (PRV-B5); the read of the caller (PRV-B12); the caller's kind (PRV-B13); a relayed call that decides nothing (PRV-B14); the options (PRV-B18)
- `contracts.spec.md`: exit codes (CON-B13)
- `improvement-proposals.spec.md`: the change classes a remedy class may be (PRP-B14)

## Does not own

- Which replies read as an analysis, what is checked of one that does, and the order of the refusals: `cause-analysis.spec.md`
- A session that ends in failure, its refusal and its error class: `cause-analysis.spec.md`
- How a call is classified and which signals and options count: `caller-provenance.spec.md`
- What the proposer drafts when no cause is recorded: `proposer-brief.spec.md`

## Behaviours

### CAD-B1 A reply with no readable block has a reason

WHEN a session that ended without failure gives a reply that holds no text, holds text but no complete fenced block (a reply cut off before the closing fence is one) or holds a last complete fenced block that is not a JSON object THE engine SHALL give the reply the reason `no_reply_text`, `no_block` or `not_json` respectively.

- GIVEN a session that ended without failure and a reply of blank text WHEN the engine reads the reply THEN its reason is `no_reply_text`
- GIVEN a reply that opens a fenced block and ends before the closing fence WHEN the engine reads the reply THEN its reason is `no_block`
- GIVEN a reply whose last complete fenced block does not parse as JSON, or parses as a list WHEN the engine reads the reply THEN its reason is `not_json`

### CAD-B2 A block of the wrong shape has a reason

WHEN the last complete fenced block of a reply is a JSON object that cannot be read as an analysis or as no cause found THE engine SHALL give the reply the first that holds of `keys` (a key of the reply shape is missing or another key is present in the block itself), `field_type` (a value of the wrong type, an empty sentence, a number outside its range, or an entry of `candidates` or `sub_causes` that lacks a key or holds another) and `pair` (a place and remedy class that [CAN-B18](cause-analysis.spec.md) does not pair).

- GIVEN a block that lacks the key `evidence` WHEN the engine reads the reply THEN its reason is `keys`
- GIVEN a block with every key whose `confidence` is 7 and whose place is `environment` with the remedy class `tools` WHEN the engine reads the reply THEN its reason is `field_type`, the first of the two that hold
- GIVEN a block with every key and values of the right type whose place is `environment` with the remedy class `tools` WHEN the engine reads the reply THEN its reason is `pair`

### CAD-B3 The reason names a field of the reply shape

WHEN the engine gives the reason `keys`, `field_type` or `pair` THE engine SHALL give with it the field that holds the fault, one of `cause`, `place`, `remedy_class`, `evidence`, `candidates`, `confidence` and `sub_causes` (for a `field_type` fault in an entry of `candidates` or `sub_causes`, that list; `remedy_class` for `pair`; for `keys`, the first missing key or null when only another key is present), and never a key or word that the reply chose.

- GIVEN a block that lacks `evidence` WHEN the engine reads the reply THEN the reason is `keys` and the field is `evidence`
- GIVEN a block with every key of the shape and one more key named by a marker string WHEN the engine reads the reply THEN the reason is `keys`, the field is null and the marker is in no part of the record
- GIVEN a block with a sub-cause whose share is 0, or with a candidate that holds one key more than its shape WHEN the engine reads the reply THEN the reason is `field_type` and the field is `sub_causes` for the first and `candidates` for the second

### CAD-B4 The record holds the reason and no text of a reply

WHEN an analysis ends `refused` with `unparsed` THE engine SHALL write in its record `reason` and `reason_field`, those of the last reply it read (CAD-B1 to CAD-B3), and `second_session`, `started` or `skipped_repeats`, and no text of any reply. WHEN the second session itself fails or reaches the cap, the record is refused `session_failed` (its `error_class` says `cap_reached` for the cap) and holds none of the three fields, not the first reply's reason, so the analysis counts under `session_failed`.

- GIVEN a first reply with no block and a second reply that lacks `confidence` WHEN the verb ends THEN the record is `refused` with `unparsed`, `reason` `keys`, `reason_field` `confidence`, `second_session` `started` and `spend` counts two sessions
- GIVEN that record WHEN `improve show` is given its `analysis_id` THEN it prints the same `reason`, `reason_field` and `second_session` ([CAN-B23](cause-analysis.spec.md))
- GIVEN an analysis refused with `session_failed` WHEN the verb ends THEN its record holds none of `reason`, `reason_field` and `second_session`

### CAD-B5 A reason a second session repeats starts no second session

WHEN the first reply of an analysis cannot be read and its reason is `pair` THE engine SHALL start no second session and record `refused` with `unparsed` and `second_session` `skipped_repeats`.

- GIVEN a first reply with the reason `pair` WHEN the verb ends THEN the record is `refused` with `unparsed`, `reason` `pair`, `second_session` `skipped_repeats` and `spend` counts one session
- GIVEN a first reply with the reason `no_block` and a second reply that can be read WHEN the verb ends THEN a second session was started and `spend` counts two sessions
- GIVEN a first reply with the reason `field_type` and a second with the reason `pair` WHEN the verb ends THEN the record holds `reason` `pair` and `second_session` `started`, and no third session was started

### CAD-B6 The re-ask names the reason

WHEN the engine re-asks after a reply that cannot be read ([CAN-B16](cause-analysis.spec.md)) THE engine SHALL name in the second session's prompt the reason of that reply and its field when it has one, and hold no text of that reply.

- GIVEN a first reply with no block WHEN the second session starts THEN its prompt names `no_block`
- GIVEN a first reply that lacks `evidence` and holds a marker string WHEN the second session starts THEN its prompt names `keys` and `evidence` and does not hold the marker

### CAD-B7 The author is read from the caller

WHEN `improve analyse` ([CAN-B1](cause-analysis.spec.md)) writes a record, with `--relayed` or without it, THE engine SHALL write `author` `agent` when the caller's kind ([PRV-B13](caller-provenance.spec.md)) is `agent` and `person` for every other kind.

- GIVEN a call that carries the host marker of [PRV-B12](caller-provenance.spec.md) WHEN the verb ends THEN the record's `author` is `agent`
- GIVEN a call from a terminal that gives no host marker and no declaration, or from a CI job with no terminal WHEN the verb ends THEN `author` is `person`
- GIVEN a call that passes `--relayed`, with a host marker or from a terminal WHEN the verb runs THEN it is not refused `relay_not_applicable` ([PRV-B14](caller-provenance.spec.md)) and `author` is `agent` for the host marker and `person` for the terminal, as without `--relayed`

### CAD-B8 A call is read for its caller before a session starts

WHEN `improve analyse` is called THE engine SHALL read the caller, as [PRV-B12](caller-provenance.spec.md) reads it and with the options of [PRV-B18](caller-provenance.spec.md), before it starts a session or writes a file, so that a call the classification refuses starts no session and writes no record.

- GIVEN a call with a host marker that passes `--caller person` WHEN it runs THEN it exits 2 ([CON-B13](contracts.spec.md)) with `caller_conflict`, starts no session and writes no record ([PRV-B5](caller-provenance.spec.md))
- GIVEN a call that passes `--caller scheduler` WHEN it runs THEN it exits 2 with `caller_reserved`, starts no session and writes no record

### CAD-B9 A person counts a workflow's analyses by cause kind

WHEN `improve analyses <workflow> [--json]` runs THE engine SHALL print, read-only, one row for each cause kind of the workflow's analysis records with the number of its records, the number `recorded`, the number of those `recorded` that name a sub-cause left out (CAD-B12) and the number refused `unparsed` for each reason of CAD-B1 and CAD-B2, an `unparsed` record that holds no reason being counted under `none`.

- GIVEN records of clusters of kind `a`, two `recorded` (one naming a sub-cause left out), one `unparsed` with the reason `pair` and one `unparsed` with the reason `no_block`, and one `recorded` record of a cluster of kind `b` WHEN `improve analyses w --json` runs THEN `kinds` holds a row with `kind` `a`, `analyses` 4, `recorded` 2, `left_out` 1 and `unparsed` counting `pair` 1, `no_block` 1 and 0 for every other reason and for `none`, and a row with `kind` `b`, `analyses` 1, `recorded` 1, `left_out` 0 and 0 under every reason, and in text the row of kind `a` says `1 with a sub-cause left out`
- GIVEN an `unparsed` record that holds no reason and a `recorded` record that holds no `sub_causes_left_out` WHEN the verb runs THEN `unparsed` counts the first under `none` and `left_out` does not count the second
- GIVEN a workflow with no analysis record WHEN the verb runs THEN it exits 0 and lists no row

### CAD-B10 A record counts under the cause kind of its cluster

WHEN the engine counts an analysis record by cause kind THE engine SHALL take the kind from the cluster the record names, a twin that a listed cluster links in `twin_of` counting as listed ([CAN-B3](cause-analysis.spec.md)): that cluster's cause up to its first `:`, or the whole cause when it holds none, and `unlisted` when no listed cluster is found.

- GIVEN records of a cluster whose cause is `a:1` and of one whose cause is `a:2` WHEN the engine counts them THEN both count under the kind `a`
- GIVEN a record of a cluster whose cause is `b` WHEN the engine counts it THEN it counts under the kind `b`
- GIVEN a record that names a cluster no listed cluster has WHEN the engine counts it THEN it counts under the kind `unlisted`

### CAD-B11 The help lists the verb

WHEN `improve --help` is given THE engine SHALL list the action `analyses` with a one-line help.

- GIVEN `improve --help` WHEN it runs THEN it exits 0 and names `analyses`

### CAD-B12 A sub-cause left out is named in the record

WHEN an analysis ends `recorded` THE engine SHALL write in its record `sub_causes_left_out[]`, one entry in the reply's order for each sub-cause left out ([CAN-B32](cause-analysis.spec.md)) and none when none was, holding its `index` among the reply's sub-causes counted from 1, the `place_class` of its place (`engine`, `environment` or `request` for that word, else `path`) and its `remedy_class` (CAD-B13).

- GIVEN a reply whose cause reads and pairs and whose three sub-causes are one that pairs, a second with a file path as place and the remedy class `engine`, and a third that pairs WHEN the verb ends THEN the record is `recorded`, `spend` counts one session, `sub_causes[]` holds the first and the third, `sub_causes_left_out[]` holds one entry with `index` 2, `place_class` `path` and `remedy_class` `engine`, and `improve show` prints that entry ([CAN-B23](cause-analysis.spec.md))
- GIVEN a reply whose sub-causes all pair WHEN the verb ends THEN the record is `recorded` and `sub_causes_left_out[]` is empty
- GIVEN a reply whose cause has place `engine` and remedy class `flow`, with a sub-cause that does not pair either WHEN the verb ends THEN the record is `refused` with `unparsed`, `reason` `pair` and `reason_field` `remedy_class`, and names no sub-cause left out

### CAD-B13 The entry of a sub-cause left out holds no text of the reply

WHEN a record names a sub-cause left out (CAD-B12) THE engine SHALL hold no text of the reply in that entry, writing its `remedy_class` as the reply gave it only when that is a change class of [PRP-B14](improvement-proposals.spec.md) or one of `engine`, `environment` and `request`, and as null otherwise.

- GIVEN a sub-cause left out whose place is `environment` and whose remedy class is a marker string WHEN the verb ends THEN its entry holds `place_class` `environment` and `remedy_class` null, and the marker is in no part of the record
- GIVEN a sub-cause left out whose place is `request` and whose remedy class is `flow` WHEN the verb ends THEN its entry holds `place_class` `request` and `remedy_class` `flow`

## Acceptance criteria

- CAD-AC1 (CAD-B1, CAD-B2, CAD-B3): A scripted executor whose replies are blank text, a fenced block with no closing fence, a block that parses as a list, a block that lacks `evidence`, a block whose `confidence` is 7 and a block whose place is `environment` with the remedy class `tools` leaves, in turn, records refused `unparsed` with the reason `no_reply_text`, `no_block`, `not_json`, `keys`, `field_type` and `pair`, the same in fixture packages of two workflows; the field is `evidence`, `confidence` and `remedy_class` for the last three; a block with both the confidence of 7 and that place and class gives `field_type`; a block with every key and one more, named by a marker string, gives `keys` with a null field and the marker is in no part of its record
- CAD-AC2 (CAD-B4): An analysis whose first reply has no block and whose second lacks `confidence` leaves a record refused `unparsed` with `reason` `keys`, `reason_field` `confidence`, `second_session` `started` and two sessions in `spend`; `improve show` prints those three fields as the record holds them; a record refused `session_failed` holds none of them
- CAD-AC3 (CAD-B5, CAD-B6): A first reply with the reason `pair` leaves one session in `spend` and `second_session` `skipped_repeats`; a first reply with the reason `no_block` is followed by a second session whose prompt names `no_block`, and a first reply that lacks `evidence` by one whose prompt names `keys` and `evidence` and holds none of the first reply's text; a first reply with the reason `field_type` and a second with `pair` leave `reason` `pair`, `second_session` `started` and two sessions, never a third
- CAD-AC4 (CAD-B7, CAD-B8): Calls of `improve analyse` that carry a host marker, that come from a terminal and that come from a CI job with no terminal leave records whose `author` is `agent`, `person` and `person`, and a call that passes `--relayed` with a host marker and one that passes it from a terminal exit 0 and leave records whose `author` is `agent` and `person`; a call with a host marker that passes `--caller person` and one that passes `--caller scheduler` exit 2 with `caller_conflict` and `caller_reserved`, start no session and leave the state root unchanged
- CAD-AC5 (CAD-B9, CAD-B10, CAD-B11): Against a fixture state root that holds records of clusters whose causes are `a:1`, `a:2` and `b`, of a cluster no listed cluster has, of an `unparsed` record with no reason and of `recorded` records, one naming a sub-cause left out and one holding no `sub_causes_left_out`, `improve analyses <workflow> --json` gives a row for each of the kinds `a`, `b` and `unlisted` whose `analyses`, `recorded`, `left_out` and per-reason `unparsed` counts equal the records, counts the record with no reason under `none`, counts in `left_out` the one record that names a sub-cause left out and not the one that holds no such field, starts no session and leaves the state root unchanged; the text row of the kind that holds it says `1 with a sub-cause left out`; a workflow with no record gives no row; `improve --help` names `analyses`
- CAD-AC6 (CAD-B12): A scripted executor whose reply has a cause that reads and pairs and three sub-causes, the second with a file path as place and the remedy class `engine`, leaves a record `recorded` with one session in `spend`, `sub_causes[]` of the first and the third and `sub_causes_left_out[]` of one entry with `index` 2, `place_class` `path` and `remedy_class` `engine`, and `improve show` prints that entry; a reply whose sub-causes all pair leaves `sub_causes_left_out[]` empty, and one whose every sub-cause is left out leaves a `recorded` record with `sub_causes[]` empty and one entry for each; a reply whose cause has place `engine` and remedy class `flow`, with a sub-cause that does not pair either, leaves a record `refused` with `unparsed`, `reason` `pair`, `reason_field` `remedy_class`, `second_session` `skipped_repeats` and no sub-cause named as left out
- CAD-AC7 (CAD-B13): A scripted executor whose reply has a sub-cause left out with place `environment` and a marker string as remedy class leaves an entry with `place_class` `environment` and `remedy_class` null and the marker in no part of the record, and a reply whose sub-cause left out has place `request` and the remedy class `flow` leaves an entry with `place_class` `request` and `remedy_class` `flow`
