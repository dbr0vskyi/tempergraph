# Daily cap on the loop's new issues

## Purpose

The loop opens at most a set number of new issues in one repository in one UTC day, the issue cap, so that one filing run cannot flood a repository. The day's count is made on the code host, so every state root and every machine that files in the repository shares it. A create, the one issue that a cause key opens ([ISS-B7](loop-issues.spec.md)), that the cap does not allow is not lost: it waits in the filing outbox ([SIL-B19](self-improvement.spec.md)) with the time it was first queued, and a later filing sends it, before any new create, when the day's count allows. This spec states the run setting that holds the number and when a filing reads it, how the day's count is made, what a create over the cap and a create whose count cannot be read leave behind, the order in which waiting and new creates meet the cap, how an outbox listing and a dry run show the cap, how two filings on one machine share it and the verb that delivers the outbox by hand, with the notice it gives. Maintainers of a repository that the loop files in and operators who run the loop depend on it.

## Depends on

- `caller-provenance.spec.md`: the kinds of caller (PRV-B11)
- `cause-prebinding.spec.md`: what a dry run shows for a cause that goes to an open issue (PBD-B9)
- `engine-cli.spec.md`: the listing of the filing outbox (CLI-B21); mutating verbs record their caller (CLI-B16)
- `improvement-proposals.spec.md`: the operator's setting is read at each final exit (PRP-B31)
- `loop-filing-state.spec.md`: a cause that matches an open loop issue shows as a would-be comment (LFS-B8)
- `loop-issues.spec.md`: the loop's label (ISS-B1); one issue per cause (ISS-B7); the label list (ISS-B9); the bound of comments a day (ISS-B13); waiting creates delivered as comments, dropped as muted or as too old (ISS-B16, ISS-B17, ISS-B18)
- `loop-summary-and-review-retries.spec.md`: the notice an exit gives (SIL-B57)
- `run-settings-and-overrides.spec.md`: layers (RST-B22); the config verb (RST-B31); its rows, which are those of `settings_resolved` and exist only for keys that a layer above `engine` sets (RST-B9, RST-B27); refusals before spend (RST-B32)
- `self-improvement.spec.md`: a dry run files nothing (SIL-B6); a payload the code host refused waits in the outbox (SIL-B19)
- Outside: the code host's list of a repository's issues, with the time each was created

## Does not own

- Which findings file at all, and the rules a finding meets before it files: `self-improvement.spec.md`
- Whether a thread runs dry: `loop-filing-state.spec.md`
- The `loop_summary` record and its fields `capped` and `issue_cap`: `loop-summary-and-review-retries.spec.md`
- How `status` shows those two fields: `durability-and-resume.spec.md`
- The other fields of an outbox listing, and clearing the outbox: `engine-cli.spec.md`

## Behaviours

### ICAP-B1 The issue cap is a run setting

WHEN the settings catalog is read THE engine SHALL hold at scope `run` the key `loop_issue_cap`, a whole number from 0 to 50, default 3, which a settings file or a profile sets and the flag layer overrides like every run key ([RST-B22](run-settings-and-overrides.spec.md)).

- GIVEN no flag, profile or settings file sets `run.loop_issue_cap` WHEN `config show` runs ([RST-B31](run-settings-and-overrides.spec.md)) THEN it prints no row for the key, as for every key that no layer above `engine` sets ([RST-B9](run-settings-and-overrides.spec.md), [RST-B27](run-settings-and-overrides.spec.md)), and the key's value is its default, 3
- GIVEN a settings file that sets `run.loop_issue_cap` to 0 WHEN `config show` runs THEN the row shows 0 and the layer of that file's entry
- GIVEN `--set run.loop_issue_cap=51` WHEN `run --check`, `run` or `resume` is given it THEN each refuses it as `setting_value` in the same words before any spend ([RST-B32](run-settings-and-overrides.spec.md)), and `--set run.loop_issue_cap=50` is accepted

### ICAP-B2 The issue cap is read at each final exit

WHEN a thread reaches a final exit THE loop SHALL file under the `loop_issue_cap` that the thread's run settings resolve to with the settings files as they are at that moment, as it does for `loop_autonomy` ([PRP-B31](improvement-proposals.spec.md)), and under the default 3 when the settings cannot be resolved.

- GIVEN a thread started with no `loop_issue_cap` in any settings file WHEN a settings file sets it to 1 before the thread's final exit THEN that exit files under a cap of 1
- GIVEN a thread started with `loop_issue_cap` 1 in a settings file WHEN the line is removed before its final exit THEN that exit files under a cap of 3
- GIVEN a settings file that cannot be read WHEN a thread reaches its final exit THEN that exit files under a cap of 3

### ICAP-B3 A create is sent only under the cap

WHEN the loop would send a create (the one issue that a cause key opens, [ISS-B7](loop-issues.spec.md)) to a repository THE loop SHALL send it only while the repository's count for the UTC day (ICAP-B4), raised by one for each create this filing has sent, is below the issue cap in force.

- GIVEN a cap of 4, no loop issue created today and six causes that would each open an issue WHEN a filing runs THEN the issues of the first four causes open, in the order the filing is given its causes, and no other
- GIVEN a cap of 0 WHEN a filing has a create THEN it sends none
- GIVEN a cap of 1 and one cause with findings at three units WHEN it files THEN one issue opens and the three findings count as one create

### ICAP-B4 The day's count is the code host's

WHEN the loop counts a repository's issues for the cap THE loop SHALL count every issue that carries the loop's label ([ISS-B1](loop-issues.spec.md)), open or closed, whoever opened it and from whichever state root or machine, that the code host lists ([ISS-B9](loop-issues.spec.md)) with a creation time on the UTC day of the filing.

- GIVEN three loop issues opened today by a filing of another state root and one opened the day before WHEN a filing with four creates runs under a cap of 5 THEN two creates are sent
- GIVEN a loop issue opened today and closed today WHEN a filing with one create runs under a cap of 1 THEN none is sent
- GIVEN an issue without the loop's label opened today WHEN a filing with one create runs under a cap of 1 THEN it is sent

### ICAP-B5 A create over the cap waits in the outbox

WHEN a create is not sent because of the cap THE loop SHALL put its payload in the filing outbox ([SIL-B19](self-improvement.spec.md)) with the time it was first queued ([ISS-B18](loop-issues.spec.md)) and open no issue for it.

- GIVEN a cap of 1 and two causes that would each open an issue WHEN a filing runs THEN the second cause's payload is in the outbox with its queue time and the code host holds one new issue
- GIVEN a waiting create that the cap keeps at a later filing WHEN it is put back THEN it holds the queue time of its first queue
- GIVEN a create kept for the cap and first queued more than `outbox.max_age_days` days earlier WHEN the next filing delivers it THEN it is dropped as expired, as ISS-B18 says

### ICAP-B6 A create over the cap is reported as `capped`

WHEN a create is not sent because of the cap THE loop SHALL write one `loop_result` record with op `capped` that holds `repo`, `fingerprint`, `title`, `issue_cap` (the cap in force) and `day_count` (the repository's count when the create was decided), and no free text.

- GIVEN a cap of 4 and six causes that would each open an issue WHEN a filing runs THEN it leaves four `filed` results and two `capped` results, in the order the filing is given its causes, and each `capped` result holds the repository, the fingerprint, the title, `issue_cap` 4 and `day_count` 4
- GIVEN a cap of 0 and no loop issue created today WHEN a filing has one create THEN its `capped` result holds `issue_cap` 0 and `day_count` 0
- GIVEN seven waiting creates for one repository and a cap of 2 WHEN a filing runs THEN it leaves five `capped` results, one for each waiting create that stays

### ICAP-B7 A count that cannot be read keeps the creates

WHEN the read of a repository's open or closed loop issues ([ISS-B9](loop-issues.spec.md)) fails twice and the loop would send a create to that repository THE loop SHALL send no create to it in that filing and keep each one as ICAP-B5 says, with a `capped` result that carries the note `count_unreadable` and no `day_count`.

- GIVEN a code host whose read of the closed issues fails twice WHEN a filing has a cause that matches no open issue THEN no issue opens, its create is in the outbox and its `capped` result carries the note `count_unreadable`
- GIVEN a code host whose read of the open issues fails twice WHEN a filing has two creates THEN no issue opens and each create is in the outbox with its `capped` result
- GIVEN a read that fails once WHEN a filing has a create under the cap THEN the read is retried and the create is sent

### ICAP-B8 Waiting creates meet the cap before new creates

WHEN a filing sends creates to a repository THE loop SHALL send the creates waiting in the outbox before its new creates, the oldest queue time first and those with no queue time last ([CLI-B21](engine-cli.spec.md)), then the new ones in the order the filing is given their causes, each only while the day's count is under the cap and each waiting create only after it has been matched as [ISS-B16, ISS-B17, ISS-B18](loop-issues.spec.md) say.

- GIVEN seven waiting creates for one repository and a cap of 2 WHEN a filing runs THEN the two with the oldest queue times are sent and five stay in the outbox, and a second filing on the same UTC day sends none
- GIVEN one waiting create, one new create and a cap of 1 WHEN a filing runs THEN the waiting create is sent and the new create waits in the outbox
- GIVEN a cap of 1, a waiting create whose cause is muted and a later waiting create of another cause WHEN a filing runs THEN the first is dropped as `muted` and the second is sent

### ICAP-B9 A comment is not bounded by the cap

WHEN the loop would add a comment to an open issue, a waiting create delivered as a comment included, THE loop SHALL send it whatever the day's count and the cap, within the bound of [ISS-B13](loop-issues.spec.md).

- GIVEN a cap of 0 and a cause with an open issue WHEN it files THEN the issue gets one comment
- GIVEN the day's count at the cap and a waiting create whose cause has an open issue WHEN the next filing delivers it THEN that issue gets one comment and the entry leaves the outbox

### ICAP-B10 A listed entry says it waits for the cap

WHEN `improve outbox list` ([CLI-B21](engine-cli.spec.md)) lists an entry that its latest delivery attempt kept for the cap THE engine CLI SHALL add `capped` `true` to that entry's row.

- GIVEN an outbox with a create kept for the cap and a comment that a refused delivery put back WHEN `improve outbox list` runs THEN the row of the create holds `capped` `true` and the row of the comment holds no `capped`
- GIVEN a create kept for the cap at one filing and sent at the next WHEN `improve outbox list` runs THEN no row names it
- GIVEN a create kept for the cap at one filing and put back at the next because the code host refused its delivery WHEN `improve outbox list` runs THEN its row holds no `capped`

### ICAP-B11 A dry run shows the cap

WHEN the loop runs dry ([SIL-B6](self-improvement.spec.md)) THE loop SHALL count each create it shows against the repository's day count and the cap as a filing does, from reads only, and show each finding of a create that the cap would keep as `would_file` with `capped` `true`, and with `count_unreadable` in its `note` when the count cannot be read.

- GIVEN a dry run, a cap of 4 and six causes that would each open an issue WHEN the loop child ends THEN the findings of the first four causes give `would_file`, those of the other two give `would_file` with `capped` `true`, and the code host holds no new issue
- GIVEN a dry run whose read of the closed issues, or of the open issues, fails twice WHEN the loop child ends THEN each `would_file` carries `capped` `true` and `count_unreadable` in its `note`
- GIVEN a dry run and a cause that a pre-bind would take ([PBD-B9](cause-prebinding.spec.md)) or one that matches an open loop issue or whose closed duplicate names an open target ([LFS-B8, LFS-B14](loop-filing-state.spec.md)) WHEN the loop child ends THEN it leaves one `would_bind` record, or a `would_comment` record for each finding, and counts as no create
- GIVEN a dry run, a cap of 2 and three causes that would each show `would_file`, the first of which a filing would mute ([ISS-B3](loop-issues.spec.md)) WHEN the loop child ends THEN the muted cause takes no place under the cap and no `would_file` carries `capped`

### ICAP-B12 Two filings share the cap

WHEN a filing counts a repository's issues and sends its creates THE loop SHALL do both under one lock for that repository, kept in the engine's home folder, so that filings on one machine, whatever their state roots, together send no more creates than the cap allows.

- GIVEN two filings with state roots of their own against one code host, a cap of 2 and three creates in each, the second started before the first has ended WHEN both end THEN the code host holds two new issues and four creates wait in the outboxes
- GIVEN two filings with state roots of their own that each send three creates to a repository of their own under a cap of 2, the second started before the first has ended WHEN both end THEN each repository holds two new issues
- GIVEN a filing that cannot get a repository's lock within its wait WHEN it has creates for that repository THEN it sends none of them and keeps each as ICAP-B7 says, with the note `count_unreadable`

### ICAP-B13 The outbox is delivered by hand under the cap

WHEN `improve outbox send` is given THE engine CLI SHALL deliver the waiting entries of the state root's filing outbox as a filing does, under the `loop_issue_cap` that the settings files give when it runs, and print how many it sent, how many stayed and how many it dropped, with its caller block ([CLI-B16](engine-cli.spec.md)).

- GIVEN seven waiting creates for one repository, a cap of 2 in a settings file and a reachable code host WHEN `improve outbox send` runs THEN it prints `sent` 2, `stayed` 5 and `dropped` 0, and `improve outbox list` shows five entries
- GIVEN the day's count at the cap WHEN `improve outbox send` runs THEN it sends no create and prints `stayed` as the number of entries waiting
- GIVEN an entry first queued more than `outbox.max_age_days` days earlier WHEN `improve outbox send` runs THEN it prints `dropped` 1 and the entry has left the outbox

### ICAP-B14 A delivery by hand gives the notice

WHEN `improve outbox send` sends a report to a repository other than the one of the checkout it runs in THE engine CLI SHALL print the notice of [SIL-B57](loop-summary-and-review-retries.spec.md) on standard error and carry it as `notice` in the document it prints, with the same words for every kind of caller ([PRV-B11](caller-provenance.spec.md)) that ran it.

- GIVEN a waiting create for another repository and a reachable code host WHEN `improve outbox send` runs THEN standard error holds the notice and the document holds `notice`, each naming that repository and the switches that SIL-B57 names
- GIVEN waiting entries that all stay in the outbox or are dropped WHEN `improve outbox send` runs THEN the document holds no `notice`
- GIVEN the same outbox sent once by a person's call and once by an agent's call to the same other repository WHEN both end THEN the two notices are equal

## Acceptance criteria

- ICAP-AC1 (ICAP-B1): On a fixture workflow, `run.loop_issue_cap` has the value 3 and no row in `config show` when no flag, profile or settings file sets it, has a row of 0 with the layer of the file's entry when a settings file sets it to 0 and a row of 7 from `flag` for `--set run.loop_issue_cap=7`, and is refused at 51 as `setting_value` in the same words by `run --check`, `run` and `resume` before any file is created under the state root, while 50 is accepted
- ICAP-AC2 (ICAP-B2): A fixture thread whose settings file gains `loop_issue_cap` 1 after its start files at its final exit under a cap of 1, one whose file value is removed before its final exit files under a cap of 3, and one whose settings file cannot be read files under a cap of 3
- ICAP-AC3 (ICAP-B3): Against a fake code host, a filing of more causes than the cap allows, each of which would open an issue, opens as many issues as the cap allows, those of the first causes in the order the filing is given them, a filing under a cap of 0 opens none, and three findings of one cause under a cap of 1 open one issue
- ICAP-AC4 (ICAP-B4): Against a fake code host that lists the creation time of each issue, a filing sends as many creates as the cap leaves after the loop issues created today by another state root, one created the day before does not count, a loop issue created and closed today counts, and an issue created today without the loop's label does not
- ICAP-AC5 (ICAP-B5): Against a fake code host, a create over the cap is in the outbox with a queue time and the host holds no issue for it, one that the cap keeps at a later filing holds its first queue time, and one first queued more than `outbox.max_age_days` days earlier is dropped as expired
- ICAP-AC6 (ICAP-B6): Against a fake code host, a filing of more causes than the cap allows, each of which would open an issue, leaves one `filed` result for each create sent and one `capped` result for each create kept, in the order the filing is given its causes, each `capped` result holding the repository, the fingerprint, the title, the cap in force as `issue_cap` and the count at that create as `day_count`, and each waiting create that stays leaves one `capped` result
- ICAP-AC7 (ICAP-B7): Against a fake code host whose read of closed issues, or of open issues, fails twice, a filing sends no create to the repository and leaves each create in the outbox with a `capped` result that carries the note `count_unreadable` and no `day_count`, and a read that fails once is retried and the create is sent
- ICAP-AC8 (ICAP-B8): Against a fake code host, when more creates wait than the cap allows the first filing sends those with the oldest queue times, as many as the cap allows, and leaves the rest waiting, a second filing on the same UTC day sends none, a waiting create is sent before a new create, and a waiting create whose cause is muted is dropped and takes no place under the cap
- ICAP-AC9 (ICAP-B9): Against a fake code host, a cause with an open issue gets its comment under a cap of 0, and a waiting create whose cause has an open issue is delivered as a comment when the day's count is at the cap
- ICAP-AC10 (ICAP-B10): `improve outbox list` on a fixture outbox that holds a create kept for the cap and a comment that a refused delivery put back marks the create with `capped` `true` and the comment with none and leaves the state root unchanged, and against a fake code host a create that the cap kept at one filing and that a refused delivery put back at the next is listed with no `capped`
- ICAP-AC11 (ICAP-B11): Against a fake code host that records every request, a dry run of more causes than the cap allows, each of which would open an issue, gives `would_file` for each finding, with `capped` `true` on the findings of the creates beyond the cap, and sends no write, and with a read of closed issues, or of open issues, that fails twice each carries `capped` `true` and `count_unreadable` in its `note`, and a cause that a filing would mute, one that matches an open loop issue (`would_comment`) and one that a pre-bind would take each take no place under the cap
- ICAP-AC12 (ICAP-B12): Two filings with state roots of their own, the second started before the first has ended, against one fake code host, each with more creates than the cap allows, leave the host holding as many new issues as the cap allows, and two such filings that send to different repositories leave that many new issues in each, and a filing that cannot get a repository's lock keeps each create of that repository with the note `count_unreadable`
- ICAP-AC13 (ICAP-B13): `improve outbox send` on a fixture outbox that holds more creates than the cap in a settings file allows sends as many as the cap allows, prints `sent` as that number, `stayed` as the number left in the outbox and `dropped` 0 with its caller block, a second run on the same UTC day sends none, and an entry first queued more than `outbox.max_age_days` days earlier is counted under `dropped`
- ICAP-AC14 (ICAP-B14): `improve outbox send` on a fixture outbox that holds a create for another repository, against a memory code host, prints the notice of SIL-B57 on standard error and carries `notice` in its document, each naming that repository and each switch that SIL-B57 names, equal for a person's call and an agent's call, and a send that sends no report carries none

## Open questions

- Not built yet: ICAP-B1 and ICAP-B2, and the Purpose's reason for a cap, change with request `f9`: no daily cap is in force by default, and a cap stays a setting ([the decision record](../adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md)). Owner: engine owner.
