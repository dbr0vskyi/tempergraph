# The result of a cause analysis on the loop's issue

## Purpose

A cause analysis ([CAN](cause-analysis.spec.md)) leaves a local record of where a cluster's cause lies, which class of change would remove it and how sure the session was, and that record never leaves the machine on its own. When the loop files a cause whose cluster has a recorded analysis, it adds the analysis's typed result to the cause's open issue as one comment, once for each analysis: remedy class, place, confidence and the shares of the sub-causes the record holds. The comment is made of fields of declared types, so that no sentence, candidate change or citation of the analysis, and no word planted in them, reaches a tracker. A maintainer who triages the loop's issues depends on it to see what a person or an engine run found about the cause without opening the machine's records.

## Depends on

- `cause-analysis.spec.md`: the record of an analysis and its fields (CAN-B17, CAN-B29, CAN-B32); the newest analysis of a cluster (CAN-B24)
- `improvement-proposals.spec.md`: the cluster that holds a finding (PRP-B12)
- `loop-filing-state.spec.md`: a dry run keeps a draft of each write a filing would send (LFS-B9)
- `loop-issues.spec.md`: the open issue of a cause (ISS-B7)
- `loop-seen-again-comment.spec.md`: the running comment of an issue (SAC-B2)
- `loop-report-fields.spec.md`: every field of a report is declared (LRF-B1); an enum is a word of a closed list (LRF-B4)
- `loop-report-requirement-and-place.spec.md`: a path is admitted only from a judgement's places (LRRP-B2)

## Does not own

- What an analysis session asks, checks and records: `cause-analysis.spec.md`
- Which clusters exist and which finding belongs to which: `improvement-proposals.spec.md`
- Which issue a cause goes to: `loop-issues.spec.md`
- The closed list of types and what each admits: `loop-report-fields.spec.md`
- What the check of a built report refuses: `loop-report-gate.spec.md`

## Behaviours

### LAR-B1 The result of a recorded analysis is written to the cause's open issue

WHEN the loop files a cause that has an open loop issue ([ISS-B7](loop-issues.spec.md)) and the newest analysis ([CAN-B24](cause-analysis.spec.md)) of a cluster that holds a finding of the cause ([PRP-B12](improvement-proposals.spec.md)) is `recorded` and has not been written to that issue THE loop SHALL add one comment to the issue that holds the analysis's remedy class, place and confidence and, for each of its sub-causes, the remedy class, place and share.

- GIVEN an open loop issue of a cause and a `recorded` analysis of its cluster with remedy class `engine`, place `engine` and confidence 0.8 WHEN the loop files the cause THEN the issue gets one comment that holds `engine`, `engine` and 0.8
- GIVEN that analysis holding two sub-causes of shares 60 and 40 WHEN the comment is written THEN it holds the remedy class, place and share of each, and a record that holds no sub-cause gives a comment with none
- GIVEN a dry run WHEN the loop files the cause THEN no comment is added and a draft of it is kept ([LFS-B9](loop-filing-state.spec.md))

### LAR-B2 No recorded analysis, nothing written

WHEN a cluster has no analysis, or its newest analysis is `refused` or `no_cause_found`, THE loop SHALL add no analysis comment for that cluster, whatever an earlier analysis of it recorded.

- GIVEN a cluster with no analysis WHEN the loop files its cause THEN no analysis comment is added
- GIVEN a cluster whose newest analysis is `refused` and whose earlier analysis is `recorded` and was never written WHEN the loop files its cause THEN no analysis comment is added
- GIVEN a cluster whose newest analysis is `no_cause_found` WHEN the loop files its cause THEN no analysis comment is added

### LAR-B3 An analysis is written once to an issue

WHEN the loop has written an analysis to an issue THE loop SHALL write that analysis to that issue in no later filing, of any thread or workflow of the state root.

- GIVEN an analysis written to an issue WHEN a second filing of the cause runs, in the same thread or in another, THEN the issue gets no second analysis comment
- GIVEN an analysis comment that waited in the outbox and was sent by `improve outbox send` WHEN the next filing of the cause runs THEN the issue gets no second analysis comment
- GIVEN that issue and a newer `recorded` analysis of the same cluster WHEN the next filing of the cause runs THEN the issue gets one comment holding the newer analysis's result, and a third filing adds none

### LAR-B4 The comment holds fields of declared types and no text of the analysis

WHEN the loop writes the comment of LAR-B1 THE loop SHALL write in it only fields that the list of report fields declares ([LRF-B1](loop-report-fields.spec.md)): the remedy classes and the places that are words as `enum`s, the confidence and the shares as `number`s and the analysis's id as a `digest`, and no sentence, candidate, file name or citation of the record.

- GIVEN a `recorded` analysis whose cause sentence, candidate change, candidate test, candidate file names and cited ids each hold a canary word WHEN its result is written THEN the canary is in no title, label, body or comment of the filing
- GIVEN a `recorded` analysis WHEN its comment is read THEN it holds the remedy class, the place, the confidence and the analysis's id and no other value of the record

### LAR-B5 A place is written only as a word of the engine

WHEN the loop writes the place of an analysis or of one of its sub-causes THE loop SHALL write it only when it is the word `engine`, `environment` or `request`, and `withheld` in its place when it is a path of the workflow's package, in a report to any repository ([LRRP-B2](loop-report-requirement-and-place.spec.md)).

- GIVEN a place that is the word `engine` WHEN the comment is written THEN it shows `engine`
- GIVEN a place that is a path of the package and a report to the repository the run worked in WHEN the comment is written THEN it shows `withheld` and no part of the path

### LAR-B6 The comment is not a "seen again" comment

WHEN the loop adds the comment of LAR-B1 THE loop SHALL add it as a comment of its own, apart from the issue's running comment ([SAC-B2](loop-seen-again-comment.spec.md)), and count it as no sighting.

- GIVEN an issue with a running comment WHEN a recorded analysis of its cluster is written THEN the issue gets the analysis comment and the running comment is unchanged
- GIVEN an issue that got an analysis comment WHEN a sighting files THEN the running comment, not the analysis comment, is edited or added and its count does not include it

## Acceptance criteria

- LAR-AC1 (LAR-B1, LAR-B3): Against a fake code host, a fixture open loop issue of a cause whose cluster has a `recorded` analysis gets one comment holding its remedy class, place, confidence and the share of each sub-cause, a second filing of that cause in the same thread and in another writes nothing more, a newer `recorded` analysis gets one more comment, and a dry run adds no comment and keeps a draft of it
- LAR-AC2 (LAR-B2): Against a fake code host, a fixture cause whose cluster has no analysis, one whose newest analysis is `refused` after an earlier `recorded` one, and one whose newest is `no_cause_found` get no analysis comment
- LAR-AC3 (LAR-B4, LAR-B5): Against a fake code host, a fixture `recorded` analysis whose cause sentence, candidate change and test, candidate file names and cited ids hold a canary word leaves the canary in no title, label, body or comment, the comment holds the analysis's id as a digest, and a place that is a path of the package reads `withheld` in a report to the run's own repository and to another one, while the word `engine` is written
- LAR-AC4 (LAR-B6): Against a fake code host, an issue with a running comment gets the analysis comment beside it, unchanged, and a sighting on an issue that got an analysis comment edits or adds the running comment and does not count the analysis comment
