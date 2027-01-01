# Cause analysis of a cluster

## Purpose

A cluster of findings says that something repeats, not why. A cause analysis asks a model session, which can read the workflow package and cannot change it, for the cause of one cluster: where the cause lies, which class of change would remove it and one to three candidate changes. Every candidate and the cause cite evidence by id, and the engine checks each id itself, with no model call. The result is a local record, `recorded` only when every citation was found, so a person who reads it can rely on what it points at. An analysis changes no file of the package, drafts no patch and calls no code host. Workflow authors and the people who work through the loop's clusters depend on it.

## Depends on

- `contracts.spec.md`: tool capabilities (CON-B11); exit codes (CON-B13)
- `gate-judgement-files.spec.md`: the judgement files a criterion cause offers the session (GJF-B6)
- `improvement-proposals.spec.md`: clusters and the backlog (PRP-B12); engine side (PRP-B10); change classes (PRP-B14); the digest of a package (PRP-B16); show a record (PRP-B22); the operator's setting that lowers the autonomy (PRP-B31)
- `loop-filing-state.spec.md`: the dry run setting (LFS-B1)
- `loop-limits.spec.md`: the analysis cap is a run setting with no default (LLIM-B1)
- `proposal-case-isolation.spec.md`: the files of `evals/` the session is not given (PCI-B5)
- `proposal-literal-check.spec.md`: literals and request words (PLC-B1)
- `security.spec.md`: readers of review evidence (SEC-B10)
- `self-improvement.spec.md`: the loop's alias and effort (SIL-B17)
- `session-contract.spec.md`: the confidence scale (SSN-B8)
- `session-review.spec.md`: kept review observations (SRV-B10); the re-ask of a reply that cannot be read (SRV-B20); the class of a failed session (SRV-B29)
- `cause-analysis-diagnosis.spec.md`: the reason of an unreadable reply and the second session that a repeating reason skips (CAD-B4, CAD-B5); the author of a record (CAD-B7)

## Does not own

- The reason an unreadable reply is refused for, the second session that a repeating reason skips, the author a caller gives, the entry that names a sub-cause left out and the count of analyses by cause kind: `cause-analysis-diagnosis.spec.md`
- Which clusters exist, how they are ranked and listed, and the change classes: `improvement-proposals.spec.md`
- What a literal is and what request words are: `proposal-literal-check.spec.md`
- Drafting, trialling and opening a change that a cause points at: `improvement-proposals.spec.md`
- What a run keeps of its gate's judgements and how it offers them as files: `gate-judgement-files.spec.md`
- How a session is launched, how its tools are mapped and how its cost is reported: `executor-interface.spec.md`

## Behaviours

### CAN-B1 A call starts an analysis

WHEN `improve analyse <workflow> <cluster> [--executor <name>] [--json]` runs on a cluster of the workflow's backlog THE engine SHALL run a model session on the cluster, on the executor `--executor` names or else the workflow's default and on the loop's alias and effort ([SIL-B17](self-improvement.spec.md)), and write one record of the result.

- GIVEN a listed cluster WHEN `improve analyse <workflow> <cluster>` runs THEN one record is written
- GIVEN a cluster analysed twice WHEN both runs end THEN two records exist, each with an `analysis_id` no other record holds

### CAN-B2 The record is printed

WHEN `improve analyse` ends with a record THE engine SHALL print the record with `--json` and else one line naming its `analysis_id`, `state` and `refusal`.

- GIVEN `--json` WHEN the verb ends THEN the output is the record as JSON

### CAN-B3 An unknown cluster is refused

WHEN `improve analyse` names a cluster that is not in the workflow's backlog, the twin that a listed cluster links in `twin_of` counting as listed ([PRP-B12](improvement-proposals.spec.md)), THE engine SHALL exit 2 ([CON-B13](contracts.spec.md)) before any session or write, with the message `improve propose` gives for the same cluster, which names the cluster and the workflow and points to `improve backlog <workflow>`.

- GIVEN an id that no cluster of the workflow has WHEN `improve analyse` runs THEN it exits 2 with that message, no session starts and the state root is unchanged
- GIVEN the id that a listed cluster holds in `twin_of` WHEN `improve analyse` runs THEN the analysis starts

### CAN-B4 The help lists the verb

WHEN `improve --help` is given THE engine SHALL list the action `analyse` with a one-line help.

- GIVEN `improve --help` WHEN it runs THEN it exits 0 and names `analyse`

### CAN-B5 The session can only read

WHEN the session starts THE engine SHALL give it the tools `read`, `search` and `list` ([CON-B11](contracts.spec.md)) in the package folder and no other tool, so that none writes or runs a command.

- GIVEN an analysis WHEN its session starts THEN its tools are `read`, `search` and `list` and none of `edit`, `write` or `shell`
- GIVEN a package with an `evals/` folder WHEN its session starts THEN its working folder holds no file under `evals/` ([PCI-B5](proposal-case-isolation.spec.md))

### CAN-B6 A changed package is refused

WHEN the package's digest after the session differs from its digest before it (the digest of [PRP-B16](improvement-proposals.spec.md), which leaves `evals/` out) THE engine SHALL record the analysis `refused` with `changed_package`.

- GIVEN a session that rewrote a package file WHEN it ends THEN the record is `refused` with `changed_package`
- GIVEN a session that wrote nothing WHEN it ends THEN the digest is as before and no `changed_package` refusal is made

### CAN-B30 A changed package is put back

WHEN the package's digest after the session differs from its digest before it THE engine SHALL put back every file the digest covers as it was before the session, removing a file the session created.

- GIVEN a session that rewrote a package file WHEN it ends THEN the file holds what it held before
- GIVEN a session that created a package file WHEN it ends THEN the file is gone

### CAN-B7 What the session is given

WHEN the session starts THE engine SHALL give it the cluster's cause, unit, side and counts as the backlog shows them, each member finding as it was recorded, the kept review observations of the cluster's unit from the member runs, datamarked as untrusted ([SRV-B10](session-review.spec.md), [SEC-B10](security.spec.md)), the evidence ids it may cite and, for a cluster whose cause names a criterion, the judgement files of its member runs ([GJF-B6](gate-judgement-files.spec.md)).

- GIVEN a cluster of three member findings WHEN the session starts THEN its prompt names each finding's id and each member run's id
- GIVEN a member run that kept an observation on the cluster's unit and one on another unit WHEN the session starts THEN the prompt holds the first, inside the datamarked part, and not the second
- GIVEN a cluster whose cause names a criterion and a member run that kept two blocking judgements of it at the cluster's unit WHEN the session starts THEN its prompt holds the index line of each of the two files

### CAN-B8 Citations are checked without a model

WHEN a reply cites an evidence id THE engine SHALL check it itself, with no model call, and accept `finding:<fingerprint>` only for a finding in the cluster's `findings[]`, `run:<task id>` only for a member run (a run that a member finding belongs to or names) and `file:<path>:<line>` only for an existing file inside the package folder that has that line, the first line being 1.

- GIVEN a reply that cites the fingerprint of a finding of another cluster WHEN it is checked THEN that id fails
- GIVEN a file of 40 lines WHEN a reply cites its line 40 THEN the id holds, and WHEN it cites line 41 THEN the id fails
- GIVEN a run that no member finding belongs to or names WHEN a reply cites its task id THEN the id fails

### CAN-B9 A failing id refuses the record

WHEN an id that a reply cites fails the check of CAN-B8, or has none of its three forms, THE engine SHALL refuse the record with `citation_missing` and list every such id, as the reply wrote it, in `missing[]`.

- GIVEN a reply that cites three ids, one of which fails WHEN it is checked THEN the record is `refused` with `citation_missing` and `missing[]` holds that id and no other

### CAN-B10 A reply that cites nothing is refused

WHEN a reply gives no evidence id, a candidate of a record whose place is a package file names no file, or a sub-cause that pairs cites no `run:` id, THE engine SHALL refuse the record with `uncited`.

- GIVEN a reply whose `evidence[]` is empty WHEN it is checked THEN the record is `refused` with `uncited`
- GIVEN place `request` and a candidate that names no file WHEN it is checked THEN the candidate is not refused for citing no file
- GIVEN a sub-cause whose `evidence[]` holds only a `file:` id WHEN it is checked THEN the record is `refused` with `uncited`

### CAN-B11 One to three candidates

WHEN a reply gives no candidate or more than three THE engine SHALL refuse the record with `candidates`.

- GIVEN a reply with four candidates WHEN it is checked THEN the record is `refused` with `candidates`
- GIVEN a reply with three candidates and no other fault WHEN it is checked THEN no `candidates` refusal is made

### CAN-B12 A path outside the package is refused

WHEN a reply names as a candidate's file, or as its place, a path outside the package folder, that is an absolute path or one that leaves the folder with `..`, THE engine SHALL refuse the record with `outside_package`.

- GIVEN a candidate file that leaves the package folder with `..` WHEN it is checked THEN the record is `refused` with `outside_package`
- GIVEN a candidate file inside the package folder WHEN it is checked THEN no `outside_package` refusal is made

### CAN-B13 No literal or request words in the sentences

WHEN the cause sentence, or a candidate's `change` or `test` sentence, holds a literal or request words as [PLC-B1](proposal-literal-check.spec.md) reads them for the cluster's member runs THE engine SHALL refuse the record with `literal`.

- GIVEN a cause sentence that holds a ticket id WHEN it is checked THEN the record is `refused` with `literal`
- GIVEN a `test` sentence that repeats four consecutive words of a member run's request WHEN it is checked THEN the record is `refused` with `literal`
- GIVEN sentences with no literal and no request words WHEN they are checked THEN no `literal` refusal is made

### CAN-B14 One refusal, in a fixed order

WHEN an analysis breaks more than one rule THE engine SHALL record one refusal only, the first in this order: `changed_package`, `session_failed`, `unparsed`, `candidates`, `sub_causes`, `uncited`, `citation_missing`, `shares`, `outside_package`, `literal`.

- GIVEN a reply with no candidate and an id that fails WHEN it is checked THEN the record is `refused` with `candidates`
- GIVEN a reply with a candidate file outside the package folder and a literal WHEN it is checked THEN the record is `refused` with `outside_package`
- GIVEN a reply with a share above what its sub-cause's cited runs allow and a candidate file outside the package folder WHEN it is checked THEN the record is `refused` with `shares`

### CAN-B15 No cause found is a result

WHEN a reply says that no cause was found THE engine SHALL record the state `no_cause_found`, which is no refusal, with no candidate and no cause, place, remedy class or evidence.

- GIVEN a reply that says no cause was found WHEN it is recorded THEN `state` is `no_cause_found`, `refusal` is null and `candidates` is empty

### CAN-B16 A reply that cannot be read is re-asked once

WHEN a session's reply holds no fenced JSON block that the engine can read as an analysis (CAN-B29, CAN-B18, CAN-B32) or as no cause found THE engine SHALL re-ask once, in a new session ([SRV-B20](session-review.spec.md)), unless [CAD-B5](cause-analysis-diagnosis.spec.md) starts none, and when that reply cannot be read either, record `refused` with `unparsed`.

- GIVEN a first reply with no block and a second with a valid one WHEN the verb ends THEN the record is `recorded` and `spend` counts two sessions
- GIVEN two replies with no block WHEN the verb ends THEN the record is `refused` with `unparsed`

### CAN-B17 Every analysis leaves a record

WHEN an analysis ends in any state THE engine SHALL write `improve/analyses/<analysis_id>.json` under the state root with the fields `analysis_id`, `workflow`, `cluster_id`, `base_version`, `author`, `at`, `state`, `refusal` and `spend`, `state` being `recorded`, `no_cause_found` or `refused` and `refusal` null unless the state is `refused`.

- GIVEN a refused analysis WHEN it ends THEN its record holds the cluster's id, the workflow's version, the author ([CAD-B7](cause-analysis-diagnosis.spec.md)), the time it was written, `state` `refused`, the refusal and `spend`
- GIVEN an analysis that is not refused WHEN it ends THEN its record holds `refusal` null

### CAN-B29 A recorded analysis holds the cause

WHEN a reply gives a cause, a place, a remedy class, one to three candidates, evidence and a confidence from 0 to 1 and no rule of this spec refuses it THE engine SHALL record it with state `recorded` and the fields `cause`, `place`, `remedy_class`, `evidence[]`, `candidates[]`, each candidate holding `files[]`, `change` and `test`, `confidence` and `sub_causes[]`, empty when the reply gives no sub-cause that pairs (CAN-B32).

- GIVEN a reply that gives all of them WHEN it is recorded THEN the record holds the cause, the place, the remedy class, the cited ids as `evidence[]`, each candidate's `files[]`, `change` and `test`, and the confidence
- GIVEN a reply that gives no sub-causes and no other fault WHEN it is recorded THEN `sub_causes[]` is empty and the other fields are as the reply gave them
- GIVEN a confidence above 1 on the anchored scale of [SSN-B8](session-contract.spec.md) WHEN the reply is read THEN it cannot be read as an analysis

### CAN-B18 Place and remedy class

WHEN a reply names a place THE engine SHALL take a place other than `engine`, `environment` and `request` for a path and accept its `remedy_class` only when that is a change class of [PRP-B14](improvement-proposals.spec.md), and accept the `remedy_class` of those three words only when it is the same word, reading any other pair given for the cause as no analysis.

- GIVEN a path of the package as place and the class `prompt` WHEN the reply is read THEN the pair is valid
- GIVEN place `engine` and remedy class `engine` WHEN the reply is read THEN the pair is valid
- GIVEN a reply whose cause has place `request` and remedy class `prompt` WHEN the reply is read THEN the reply cannot be read as an analysis

### CAN-B32 A record can hold sub-causes

WHEN a reply holds sub-causes THE engine SHALL read each as a sentence, a place, a remedy class, a share that is a number, taken rounded half up to a whole percent and then from 1 to 100, and a list of evidence ids, record those whose place and remedy class pair as CAN-B18 pairs them in the order given as `sub_causes[]` with the fields `cause`, `place`, `remedy_class`, `share` and `evidence[]`, leave the others out, and read a reply with a sub-cause of any other shape as no analysis.

- GIVEN a reply with two sub-causes of this shape, with shares written `28.0` and `12.5` WHEN it is recorded THEN `sub_causes[]` holds both in the order given, each with `cause`, `place`, `remedy_class`, `share` and `evidence[]`, the shares being 28 and 13
- GIVEN a sub-cause whose share is 0, 0.4, 100.5 or 101, is not a number, or whose remedy class is not a string WHEN the reply is read THEN the reply cannot be read as an analysis
- GIVEN a sub-cause with place `engine` and remedy class `lessons` that cites a fingerprint of another cluster, beside one that pairs WHEN the reply is recorded THEN `sub_causes[]` holds the one that pairs only and no `citation_missing` refusal is made, and WHEN every sub-cause is like the first THEN the reply is recorded with `sub_causes[]` empty

### CAN-B33 At most three sub-causes

WHEN a reply gives more than three sub-causes THE engine SHALL refuse the record with `sub_causes`.

- GIVEN a reply with four sub-causes WHEN it is checked THEN the record is `refused` with `sub_causes`
- GIVEN a reply with three sub-causes and no other fault WHEN it is checked THEN no `sub_causes` refusal is made
- GIVEN a reply with four sub-causes, one of which does not pair WHEN it is checked THEN the record is `refused` with `sub_causes`

### CAN-B34 A sub-cause is checked as the cause is

WHEN a sub-cause that pairs cites an evidence id, names a place or gives a sentence THE engine SHALL check the id, the place and the sentence as CAN-B8, CAN-B12 and CAN-B13 check those of the cause.

- GIVEN a sub-cause that cites the fingerprint of a finding of another cluster WHEN the reply is checked THEN the record is `refused` with `citation_missing` and `missing[]` holds that id
- GIVEN a sub-cause whose place leaves the package folder with `..` WHEN the reply is checked THEN the record is `refused` with `outside_package`
- GIVEN a sub-cause sentence that holds a ticket id WHEN the reply is checked THEN the record is `refused` with `literal`

### CAN-B35 Shares are checked against the cited runs

WHEN the shares of a record's sub-causes sum to more than 101, or one sub-cause's share is above the percentage of the cluster's member runs (CAN-B8) that the member runs named by its own `run:` ids make up, rounded half up to a whole percent, THE engine SHALL refuse the record with `shares`.

- GIVEN 40 member runs and a sub-cause that cites 11 of them (27.5 percent) WHEN it states a share of 28 THEN no `shares` refusal is made, and WHEN it states 29 THEN the record is `refused` with `shares`
- GIVEN 38 member runs and a sub-cause that cites 5 of them (13.16 percent) WHEN it states a share of 13 THEN no `shares` refusal is made, and WHEN it states 14 THEN the record is `refused` with `shares`
- GIVEN sub-causes with shares of 34, 34 and 33 (a sum of 101) WHEN the reply is checked THEN no `shares` refusal is made, and with shares of 34, 34 and 34 (a sum of 102) the record is `refused` with `shares`

### CAN-B19 An engine-side cluster is analysed like any other

WHEN the cluster's side is `engine` or `executor:<name>` THE engine SHALL analyse it as it analyses any cluster, making no `engine_side` refusal ([PRP-B10](improvement-proposals.spec.md)) and opening no file of the engine's own source for writing, and the record's place may be `engine`.

- GIVEN an engine-side cluster WHEN `improve analyse` runs THEN a record is written, and a reply with place `engine` is `recorded`
- GIVEN that analysis WHEN it ends THEN no file of the engine's source has changed

### CAN-B20 The engine's source is citable for an engine-side cluster

WHEN the cluster's side is `engine` or `executor:<name>` THE engine SHALL let the session read the engine's own source files, read-only, besides the package folder, and accept as a `file:` id a path relative to the root of that source and an existing line of the file; for a cluster of any other side such an id fails the check of CAN-B8.

- GIVEN an engine-side cluster and a `file:` id of an existing line of the engine's source WHEN the reply is checked THEN the id holds
- GIVEN an engine-side cluster and a line that the file does not have WHEN the reply is checked THEN the id fails
- GIVEN the same id in the reply to a workflow-side cluster WHEN the reply is checked THEN the id fails

### CAN-B21 No code host is called

WHEN `improve analyse` runs THE engine SHALL make no call to a code host and write a record with the same state, refusal, cause, place, remedy class, evidence and candidates whether the operator's setting lowers the autonomy to `record` ([PRP-B31](improvement-proposals.spec.md)) or not, and whether `loop_dry_run` is true ([LFS-B1](loop-filing-state.spec.md)) or not.

- GIVEN a code host that records its calls and an autonomy that nothing lowers WHEN an analysis runs THEN the host records no call
- GIVEN `TEMPERGRAPH_AUTONOMY` or `loop_autonomy` at `record` WHEN the same analysis runs THEN the host records no call and the record's state, refusal, cause, place, remedy class, evidence and candidates are the same
- GIVEN `loop_dry_run` true WHEN the same analysis runs THEN the host records no call and those fields are the same

### CAN-B22 Only the analyses folder is written

WHEN `improve analyse` ends THE engine SHALL have written in the state root only files under `improve/analyses/`, the files of its session among them.

- GIVEN a state root WHEN an analysis ends THEN every file that is new or changed lies under `improve/analyses/`

### CAN-B23 An analysis is shown by its id

WHEN `improve show <id>` is given the `analysis_id` of a record THE engine SHALL print that record, read-only, as it prints a proposal or a trial ([PRP-B22](improvement-proposals.spec.md)).

- GIVEN an analysis id WHEN `improve show` runs THEN it prints the record and writes nothing

### CAN-B24 The backlog names each cluster's newest analysis

WHEN `improve backlog` lists a cluster THE engine SHALL show its newest analysis record, the one with the latest `at` and, when equal, the greater `analysis_id`: with `--json` as `analysis`, an object holding the `analysis_id`, the `state`, the `refusal` and the `reason` ([CAD-B4](cause-analysis-diagnosis.spec.md)), each null where the record holds none, or null with no record; in text, on the cluster's line, its state, refusal and reason.

- GIVEN a cluster with a `recorded` record and a later `refused` one WHEN the backlog is listed THEN its `analysis` names the `refused` record
- GIVEN a cluster whose newest record is refused `unparsed` with the reason `pair` WHEN the backlog is listed THEN its `analysis` holds `refusal` `unparsed` and `reason` `pair`, and its line in text names `refused`, `unparsed` and `pair`
- GIVEN a cluster with no analysis record WHEN the backlog is listed THEN its `analysis` is null

### CAN-B25 The spend is on the record

WHEN an analysis ends in any state THE engine SHALL record in `spend` the number of sessions it started, the re-ask included, and their cost, the reported cost and the estimated cost apart.

- GIVEN a session that reported 0.20 USD WHEN the analysis ends THEN `spend` holds one session and 0.20 USD reported
- GIVEN a refused analysis WHEN it ends THEN its record holds `spend`

### CAN-B26 The cap limits the sessions of a verb

WHEN a session of `improve analyse` is about to start THE engine SHALL give it as its spend limit what `analysis_cap_usd` ([LLIM-B1](loop-limits.spec.md)) leaves after the verb's earlier sessions, where one is given, and give it no spend limit where none is.

- GIVEN a cap of 1.00 USD and no earlier session WHEN the first session is about to start THEN its spend limit is 1.00 USD
- GIVEN a cap of 1.00 USD and a first session that reported 0.60 USD WHEN a second session is about to start THEN its spend limit is 0.40 USD
- GIVEN no `analysis_cap_usd` WHEN a session is about to start THEN it has no spend limit

### CAN-B31 A spent cap starts no session

WHEN a session of `improve analyse` is about to start after an earlier session of the verb and a given `analysis_cap_usd` leaves nothing THE engine SHALL start none and record `refused` with `session_failed` and `error_class` `cap_reached`.

- GIVEN a first reply that cannot be read, from a session that reported the whole cap WHEN a re-ask would follow THEN none starts and the record is `refused` with `session_failed` and `error_class` `cap_reached`

### CAN-B27 A session that gives no reply

WHEN a session ends in failure without a reply, whether it failed, timed out, stalled, reached its spend limit or met a spent usage allowance, THE engine SHALL record `refused` with `session_failed` and an `error_class`, the class words of [SRV-B29](session-review.spec.md), and ask no second time.

- GIVEN a session that times out WHEN the verb ends THEN the record is `refused` with `session_failed` and `error_class` `timed_out`, and no second session started
- GIVEN a session that reached its spend limit WHEN the verb ends THEN `error_class` is `cap_reached`

### CAN-B28 A zero cap refuses first

WHEN `analysis_cap_usd` is given as zero THE engine SHALL exit 2 before any session, spending nothing and writing nothing.

- GIVEN `analysis_cap_usd` of zero WHEN `improve analyse` runs on a listed cluster THEN it exits 2, no session starts and the state root is unchanged

## Acceptance criteria

- CAN-AC1 (CAN-B1, CAN-B2, CAN-B4): A fixture cluster analysed with a scripted executor writes one record under `improve/analyses/`, `--json` prints that record, a second run writes a second record with another `analysis_id`, and `improve --help` names `analyse`
- CAN-AC2 (CAN-B3, CAN-B28): An id that no fixture cluster has, and a run with `analysis_cap_usd` given as zero, each exit 2 with no session started and the state root unchanged, the first with a message that names the cluster and `improve backlog`
- CAN-AC3 (CAN-B5, CAN-B6, CAN-B30): The request a scripted session receives names the tools `read`, `search` and `list` and no other; a session scripted to rewrite a package file gives `refused` with `changed_package` and leaves the file as it was, one scripted to create a file leaves none, and the package's digest after each of them equals its digest before
- CAN-AC4 (CAN-B7): The prompt a scripted session receives names each member finding and each member run of a fixture cluster of three runs and holds the unit's kept observation datamarked and none of another unit
- CAN-AC5 (CAN-B8, CAN-B9): A fixture reply that cites a fingerprint of another cluster, a run that is no member and a line past the end of a file is `refused` with `citation_missing` and `missing[]` holds exactly those ids, while a reply that cites a member finding, a member run and the last line of a file is not refused
- CAN-AC6 (CAN-B10, CAN-B11, CAN-B12, CAN-B13): Fixture replies with no evidence, with four candidates, with a candidate file that leaves the package folder and with a ticket id in the cause sentence are `refused` with `uncited`, `candidates`, `outside_package` and `literal` in turn, and a reply with place `request` and a candidate that names no file is not refused for it
- CAN-AC7 (CAN-B14): A fixture reply that breaks two rules gets the refusal that comes first in the order of CAN-B14
- CAN-AC8 (CAN-B15, CAN-B16): A fixture reply that says no cause was found gives state `no_cause_found` with no candidate and no refusal, a first reply with no block and a second with one is `recorded` with two sessions in `spend`, and two replies with no block are `refused` with `unparsed`
- CAN-AC9 (CAN-B17, CAN-B29, CAN-B18): A fixture cluster of three runs whose findings share one planted cause, with a valid reply that names the planted file as its place, gives a `recorded` record with every field of CAN-B17 and CAN-B29, a refused record holds the fields of CAN-B17 with `refusal` set, and a cause whose place and remedy class CAN-B18 does not pair gives no `recorded` record
- CAN-AC10 (CAN-B19, CAN-B20): An engine-side fixture cluster is analysed and a reply with place `engine` is `recorded`; a `file:` id of an existing line of the engine's source holds for it and fails for a workflow-side cluster; no file of the engine's source changes
- CAN-AC11 (CAN-B21, CAN-B22): A fixture analysis against a code host that records its calls leaves it none, and gives the same state, cause, place, remedy class, evidence and candidates with the autonomy unlowered, with `record` set by `TEMPERGRAPH_AUTONOMY` or `loop_autonomy` and with `loop_dry_run` true, and every file new or changed in the state root lies under `improve/analyses/`
- CAN-AC12 (CAN-B23, CAN-B24): `improve show` prints a fixture analysis record by its id and writes nothing, and `improve backlog --json` gives each fixture cluster the id, state, refusal and reason of its newest analysis record, or null, and the text backlog names its state, refusal and reason
- CAN-AC13 (CAN-B25, CAN-B26, CAN-B31, CAN-B27): A fixture session that reported 0.20 USD leaves one session and 0.20 USD reported in `spend`; a second session's spend limit is what a given `analysis_cap_usd` leaves after the first, and none starts when nothing is left, and with none given a session has no spend limit; a session that times out gives `refused` with `session_failed` and `error_class` `timed_out` and no second session
- CAN-AC14 (CAN-B7): A fixture cluster whose cause is `judge_blocked:c1` at unit `a`, with member runs that kept blocking judgements of `c1` and of `c2` at `a`, gives a prompt that holds the index line of each judgement file at `a` that holds `c1` and none of a file that holds only `c2`, and a fixture cluster whose cause names no criterion gives a prompt with no such line
- CAN-AC15 (CAN-B29, CAN-B32, CAN-B33, CAN-B34): Fixture replies with two valid sub-causes and with none are `recorded` with `sub_causes[]` of two entries in the order given and with `sub_causes[]` empty; a share written `28.0` or `12.5` is recorded as 28 or 13 with no second session; a share of 0, of 100.5, one that is not a number and a remedy class that is not a string in a sub-cause each cannot be read as an analysis; a sub-cause with place `engine` and remedy class `lessons` is left out with no refusal for the ids it cites, so that a reply with it beside one that pairs is `recorded` with `sub_causes[]` of that one, and a reply with every sub-cause so is `recorded` with `sub_causes[]` empty; four sub-causes, also when one of them does not pair, are `refused` with `sub_causes`; sub-causes that pair and cite another cluster's fingerprint, leave the package folder and hold a ticket id are `refused` with `citation_missing` (that id in `missing[]`), `outside_package` and `literal` in turn
- CAN-AC16 (CAN-B10, CAN-B14, CAN-B35): A fixture reply whose sub-cause that pairs cites no `run:` id is `refused` with `uncited`, and one whose sub-cause cites no `run:` id and does not pair is not refused for it; shares are `refused` with `shares` at 29 for 11 of 40 member runs, at 14 for 5 of 38 and at a sum of 102, and not at 28, 13 and a sum of 101; a reply with a share above what its cited runs allow and a candidate file outside the package folder is `refused` with `shares`, the first in the order of CAN-B14
