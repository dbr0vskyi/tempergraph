# Bindings of a cause to an issue the loop did not open

## Purpose

A person or an agent who closes a loop issue and writes that it duplicates another says the cause is tracked there; this spec states how the loop learns that issue from the closing comment, keeps it in a record of the state root, and writes the cause's later sightings there instead of opening issues. The closed issue of a cause is the matching issue closed most recently ([ISS-B3](loop-issues.spec.md)); the cause is bound when a comment on it names the issue the cause is tracked in, the target, by writing `duplicate of #` and its number, whatever the close reason. A close that names no target is read by its reason ([ISS-B3, ISS-B4, ISS-B5](loop-issues.spec.md)), and a closed target decides as a closed loop issue does. Why the target is read from a comment and why a record is kept are in [the decision record](../adr/a-named-duplicate-binds-on-any-close-and-no-count-holds-a-sighting.adr.md). Maintainers who close the loop's issues and the people who own the issues they name depend on it.

## Depends on

- `loop-issues.spec.md`: the matching issue, the mute and the regression link (ISS-B3, ISS-B4, ISS-B5), the open issue of a cause and the "seen again" comment (ISS-B7), the run-log excerpt (ISS-B10), the delivery of a waiting create (ISS-B16)
- `loop-seen-again-comment.spec.md`: the running comment of an issue (SAC-B1, SAC-B2)
- `loop-event-reports.spec.md`: the questions that route a finding, in their order (OEV-B15)
- `local-observability-store.spec.md`: the state root's top level (LOS-B7)
- `loop-issue-text.spec.md`: the line every text of the loop begins with (LIT-B1)
- `pull-request-read.spec.md`: the accounts that count as a person's (OUT-B25)
- `security.spec.md`: sanctioned launch sites of the code host client (SEC-B7)
- `self-improvement.spec.md`: the hidden line of a finding (SIL-B18)
- Outside: the code host's REST interface for issues and their comments

## Does not own

- The order of the questions that route a finding: `loop-event-reports.spec.md`
- The mute after a close as not planned or as a duplicate that names no target, and the new issue that links a possible regression: `loop-issues.spec.md`
- The sections of a "seen again" comment: `loop-issues.spec.md`
- Keeping a payload the code host refused and delivering it with the next filing: `self-improvement.spec.md`
- Who counts as a person in the reviews, review comments and commits of a pull request: `pull-request-read.spec.md`
- The layout, the owner-only modes and the versioning of the state root: `local-observability-store.spec.md`
- Sending a cause's findings to an open issue that no close names, and what a dry run shows of it: `cause-prebinding.spec.md`

## Behaviours

### BND-B1 A closing comment names the target

WHEN a report reaches the duplicate question ([OEV-B15](loop-event-reports.spec.md)) and its cause has a closed issue, whatever its close reason, THE loop SHALL take as the cause's target the first number written as `duplicate of #<n>`, in any letter case, in the newest comment that counts (BND-B17) and holds such a number, and no target when none does.

- GIVEN a closed issue, closed as not planned, as completed or with no reason, whose counting comment writes `duplicate of #<n>` for one issue and later for a second WHEN the cause files THEN its sighting goes to the first issue and the second gets none
- GIVEN an older counting comment that names one issue, a newer that names another and a newest that names none WHEN the cause files THEN its sighting goes to the issue the newer one names
- GIVEN a comment that names an issue and an author the host does not give as an owner, member or collaborator WHEN the cause files THEN no target is named and ISS-B3, ISS-B4 or ISS-B5 decides

### BND-B2 A number that cannot be a target binds nothing

WHEN the number taken as a cause's target (BND-B1, BND-B9) is the number of the closed issue itself, of a pull request, or of an issue the code host does not hold (BND-B13) THE loop SHALL bind the cause to no issue and try no other number, so that the close is read as one that names no target (ISS-B3, ISS-B4, ISS-B5).

- GIVEN a closing comment that names the closed issue itself, on a close as a duplicate 10 days ago WHEN the cause files THEN no comment is added to any issue and the finding is recorded `muted`
- GIVEN a closing comment that names a pull request and then an open issue WHEN the cause files THEN the open issue gets no comment
- GIVEN a code host that answers `HTTP 404` or `HTTP 410` for the number a closing comment names, or for the closed issue's comments, the close 31 days ago WHEN the cause files THEN a new issue opens and no `binding_unreadable` record is written

### BND-B3 A bound cause comments on its open target

WHEN the target that BND-B1 takes for a report's cause is open THE loop SHALL open no issue and write the sighting on the target's running comment ([SAC-B1, SAC-B2](loop-seen-again-comment.spec.md)), whether the close was less or more than `mute.days` days ago.

- GIVEN a closed issue closed 10 days ago, or 31 days ago, whose comment names an open issue that carries no loop label WHEN the cause files THEN that issue gets one comment, no issue opens and the `issue_commented` record holds that issue's number
- GIVEN that closed issue reopened WHEN the cause files THEN it gets the "seen again" comment ([ISS-B7](loop-issues.spec.md)) and the target gets none
- GIVEN two causes bound to one target WHEN both file THEN the target holds one running comment of the loop that counts both sightings

### BND-B4 A comment on a target says where it comes from

WHEN the loop writes a running comment that holds a cause that a named duplicate sent there (BND-B3) THE loop SHALL write below the line of LIT-B1 that it comes from tempergraph's improvement loop and, for each such cause, a sentence that names the cause, its workflow, its units and the closed issue (`#<n>`) whose closing comment sent it and says that reopening `#<n>` ends the sightings that `#<n>` sends there, with no `duplicate of #<n>` and no text of the run (ISS-B10).

- GIVEN a bound cause with findings at two units and a run record that holds a canary in free text WHEN its comment on the target is read THEN its first line is the line of LIT-B1, it says it comes from the improvement loop, one sentence names the cause, the workflow, both units and the closed issue's number and says that reopening that issue ends those sightings, and neither a `duplicate of #<n>` nor the canary is in it
- GIVEN two causes bound to one target by two closed issues WHEN both have filed THEN the target's one comment holds a sentence for each cause, each naming its own closed issue
- GIVEN a target that is a loop issue whose running comment holds a bound cause WHEN a sighting of the target's own cause rewrites the comment THEN the bound cause's sentence is unchanged and no such sentence names the target's own cause

### BND-B5 A closed target decides as a closed issue does

WHEN the target that BND-B1 takes for a report's cause is closed THE loop SHALL take that target's close as the one that decides the cause ([ISS-B3](loop-issues.spec.md)), whatever the target's comments say, and ask no person's issue.

- GIVEN a target closed as completed, however long ago WHEN the cause files THEN one new issue opens whose `## Summary` names the target as a possible regression, the target gets no comment and the next finding of the cause comments on the new issue
- GIVEN a target closed as not planned, or as a duplicate of a third issue, 10 days ago WHEN the cause files THEN no issue opens, no comment is added and each finding is recorded `muted` with the target's URL
- GIVEN that target closed 31 days ago WHEN the cause files THEN a new issue opens that names no regression

### BND-B6 A binding that cannot be read stops the filing of its cause

WHEN the read of the comments of a cause's closed issue, or of the target they name, fails twice for a reason other than that the code host holds no such issue (BND-B13), and BND-B16 does not apply, THE loop SHALL open no issue, add no comment and write one `loop_result` record with op `binding_unreadable` that holds the cause key and no text.

- GIVEN a code host whose read of the comments, or of the target, fails twice WHEN the cause files THEN no issue opens, no comment is added and one `binding_unreadable` record holds the cause key and no text
- GIVEN that host and a waiting create of the cause WHEN the next filing delivers it THEN nothing is sent and it stays in the outbox
- GIVEN a code host whose read of the target fails once WHEN the cause files THEN the read is retried and the comment is added

### BND-B7 A learned binding is recorded

WHEN the loop learns a cause's target from the code host THE loop SHALL write one `loop_result` record with op `bound` that holds the cause key, the number of the closed issue and the number of the target, and no text.

- GIVEN a cause whose closed issue holds a person's comment that names an issue, and no record WHEN the cause files THEN one `bound` record holds the cause key and the two numbers and no text
- GIVEN that cause filing at the next exit with a record that matches the host (BND-B9) WHEN it files THEN no second `bound` record is written
- GIVEN a newer comment by a person that names another issue WHEN the cause files THEN one `bound` record holds the new target

### BND-B8 A binding is kept in a record of the state root

WHEN the loop learns a cause's target from the code host, or the read of a cause's binding fails twice, THE loop SHALL keep the target, or the day of the failure, in `filing-bindings.json` at the top level of the state root ([LOS-B7](local-observability-store.spec.md)), owner-only, in a record keyed by repository and cause key that holds the numbers of the closed issue and of the target, times the host gave, the UTC days of its failed reads in a row (BND-B16) and no text.

- GIVEN a bound cause WHEN the state root is read THEN `filing-bindings.json` holds one record for the repository and the cause key with the two numbers and times and no word of any comment, and on POSIX the file is 0600
- GIVEN the same cause key bound in two repositories WHEN the file is read THEN it holds one record for each repository
- GIVEN a cause whose read failed twice on one UTC day and that has no record WHEN the state root is read THEN `filing-bindings.json` holds one record for the repository and the cause key with that day and no word of any comment

### BND-B9 A record that matches the host saves the read of the comments

WHEN the record of a cause names the cause's closed issue with the close time the host now gives for it, and that issue has had no comment since the record was made, THE loop SHALL take the target from the record and read no comment of the closed issue.

- GIVEN a record made at the last exit and a closed issue unchanged since WHEN the cause files THEN the comments of the closed issue are not read and the comment goes to the record's target
- GIVEN a comment by a person on the closed issue after the record was made WHEN the cause files THEN the record is not taken and BND-B10 applies

### BND-B10 A record that does not match the host is replaced from the host

WHEN the record of a cause is missing, cannot be read or does not match the host (BND-B9) THE loop SHALL learn the target from the comments of the cause's closed issue as BND-B1 says, write the record and go on with the filing.

- GIVEN a cause bound on one machine and a second state root with no record WHEN the cause files there THEN the same issue gets the comment and the same record is written
- GIVEN a record whose closed issue was reopened and closed a second time, or that has a newer comment by a person that names another issue WHEN the cause files THEN the newer target gets the comment and the record names it
- GIVEN a record file that cannot be read WHEN the cause files THEN the filing goes on, the target is learned from the host and the file is rebuilt

### BND-B11 A waiting create reads its target at delivery

WHEN the loop delivers a waiting create ([ISS-B16](loop-issues.spec.md)) THE loop SHALL take its cause's target (BND-B1) from the closing comments as they stand then, whatever stood when the create was queued.

- GIVEN an entry queued before its cause's loop issue was closed with a comment that names an open issue as its duplicate WHEN the next filing delivers it 31 days after the close THEN that issue gets one comment, no issue opens and the entry has left the outbox

### BND-B12 The comments of one issue are read through REST

WHEN the loop reads the comments of one issue THE loop SHALL read every page of them through the code host's REST interface, whatever labels the issue carries, with no search and no GraphQL request, and give each comment's text with its author's kind (BND-B14).

- GIVEN an issue that carries no loop label and has comments on three pages WHEN its comments are read THEN every page is read, no search and no GraphQL request is made and each comment comes back with its text and its author's kind
- GIVEN a repository that is not `owner/name`, or an issue number that is not a whole number WHEN the comments are read THEN no request is made and the read fails ([SEC-B7](security.spec.md))

### BND-B13 One issue is read by its number

WHEN the loop reads one issue by its number THE loop SHALL read it through the code host's REST interface, whatever labels it carries, with no search and no GraphQL request, learn its state, close reason, close time, address and whether it is a pull request, and tell an issue the host does not hold (`HTTP 404` or `HTTP 410`) from a read that failed.

- GIVEN a closed issue that carries no loop label, and a pull request WHEN each is read by its number THEN the first comes back with its state, close reason, close time and address and is not a pull request, and the second is reported as a pull request
- GIVEN a number the host answers `HTTP 404` or `HTTP 410` for WHEN it is read THEN the answer is that no such issue exists, and a read that fails for another reason is an error
- GIVEN a repository that is not `owner/name`, or a number that is not a whole number WHEN an issue is read THEN no request is made and the read fails (SEC-B7)

### BND-B14 The author of an issue or a comment is a person, a bot or other

WHEN the loop reads an issue or a comment of one THE loop SHALL class its author as a bot when the code host classes the account as one, else as a person when the host gives the account as an owner, member or collaborator of the repository (the accounts [OUT-B25](pull-request-read.spec.md) counts), and as other in every other case.

- GIVEN a comment by an account the host gives as a collaborator and does not class as a bot WHEN the comments are read THEN its author is a person
- GIVEN a comment by an owner whose account the host classes as a bot, and one by a contributor WHEN the comments are read THEN the first author is a bot and the second is other
- GIVEN a comment whose author the host gives no account for WHEN the comments are read THEN its author is other

### BND-B15 A comment of an agent or of the loop is not a person's

WHEN the loop takes a comment of an issue as a person's THE loop SHALL do so only when its author is a person (BND-B14) and its text neither starts, blank space aside, with the marker line of the agent comment format (OUT-B25) nor holds a hidden line of the loop (SIL-B18, ISS-B7).

- GIVEN a closed issue whose newest comment, by a collaborator, starts with the marker line and names an issue, and an older comment by a collaborator that names another WHEN the cause files THEN the other issue is the target
- GIVEN a closed issue whose only `duplicate of #<n>` is in a collaborator's comment that holds a hidden line of the loop WHEN the cause files THEN no target is named and ISS-B3 decides

### BND-B16 A binding that stays unreadable for three days is given up

WHEN the read of the comments of a cause's closed issue, or of the target they name, fails twice on a UTC day after it failed twice on each of two earlier UTC days, with no read of the binding answered by the host between the three, THE loop SHALL bind the cause to no issue as BND-B2 says and put the note `binding_given_up` on each record of the cause's filing.

- GIVEN a code host whose reads of a cause's binding fail twice at a filing on each of three UTC days, the close being 31 days old WHEN the cause files on each day THEN nothing opens and one `binding_unreadable` record is written on the first two, and a new issue opens on the third whose `issue_filed` record carries the note `binding_given_up`
- GIVEN reads that fail twice on two UTC days, then a read the host answers, then reads that fail twice on two more WHEN the cause files on each THEN each day leaves one `binding_unreadable` record and nothing opens
- GIVEN reads that fail twice on UTC days 1, 3 and 6 with no filing on the days between, and two failed filings on day 1 WHEN the cause files on day 6 THEN the binding is given up, the two filings on day 1 having counted as one day

### BND-B17 Whose comment names a duplicate

WHEN the loop reads a comment of a closed issue for a named duplicate THE loop SHALL count it only when the code host gives its account as an owner, member or collaborator, it holds no hidden line of the loop (SIL-B18, ISS-B7), and it is a person's (BND-B15) or starts, blank space aside, with the marker line of the agent comment format ([OUT-B25](pull-request-read.spec.md)).

- GIVEN a closed issue whose newest comment, by a collaborator, starts with the marker line and writes `duplicate of #<n>` WHEN the cause files THEN issue `n` is the target
- GIVEN a comment by a bot account with no marker line, or one that holds a hidden line of the loop, that names an issue WHEN the cause files THEN it is not counted

### BND-B18 Words that do not name a duplicate

WHEN the loop looks in a counting comment (BND-B17) for `duplicate of #<n>` THE loop SHALL pass over a line that starts with `>` (a quote), a line that ends with `?` and a `duplicate of #<n>` that `not`, `isn't` or `is not` comes before within the same line, and read the other lines of the comment.

- GIVEN a closed issue whose only counting comment writes `this is not a duplicate of #<n>`, or quotes `> duplicate of #<n>` of an earlier comment, or asks `is this a duplicate of #<n>?` WHEN the cause files THEN no target is named and ISS-B3, ISS-B4 or ISS-B5 decides
- GIVEN a comment with a quoted line that names one issue and a line of its own `duplicate of #<m>` WHEN the cause files THEN issue `m` is the target

## Acceptance criteria

- BND-AC1 (BND-B1, BND-B3): Against a fake code host that holds a person's issue with no loop label and a loop issue of a cause closed as a duplicate, as not planned, as completed or with no reason, by a comment of a collaborator that names that issue, a finding of the cause opens no issue and adds one comment to the person's issue when the close was 10 days ago and when it was 31 days ago, and a reopened loop issue takes the comment itself
- BND-AC2 (BND-B1, BND-B14, BND-B17): Against a fake code host, a comment that writes `duplicate of #<n>` for two issues binds the cause to the first, a newer comment that counts and names another issue replaces the target, a newer one that names none changes nothing, and a comment by an author the host does not give as an owner, member or collaborator, or classes as a bot and that has no marker line, binds nothing
- BND-AC3 (BND-B2): Against a fake code host, on a close as a duplicate, a closing comment whose first `duplicate of #<n>` is for the closed issue itself, a pull request or a number the host holds no issue for (`HTTP 404` or `HTTP 410`) binds nothing, also when the number comes from a record, so the finding is recorded `muted` while the close is under `mute.days` old and a new issue opens after it, and a later `duplicate of #<n>` in that comment is not tried
- BND-AC4 (BND-B6): Against a fake code host whose read of the comments, or of the target, fails twice, a finding of the cause on the first or the second UTC day of its failures opens no issue, adds no comment and leaves one `loop_result` record with op `binding_unreadable` that holds the cause key and no text, a waiting create of the cause stays in the outbox, and with one failure the read is retried and the comment is added
- BND-AC5 (BND-B4): The comment on a target begins with the line of LIT-B1, says it comes from the improvement loop and names, for each cause a named duplicate sent there, that cause, its workflow, its units and its closed issue's number, saying that reopening that issue ends its sightings; two causes bound by two closed issues get a sentence each, an edit that a sighting of another cause makes keeps each sentence, no `duplicate of #<n>` is in the comment, and a canary placed in a fixture run's free text is not in it
- BND-AC6 (BND-B3): Against a fake code host, two causes bound to one target with an exit of each on one UTC day leave one running comment on the target that counts both and no result that says a comment was held back ([ISS-B13](loop-issues.spec.md))
- BND-AC7 (BND-B3, BND-B5): Against a fake code host, a target closed as completed gives one new issue whose `## Summary` names it as a possible regression and the next finding comments on that issue; a target closed as not planned or as a duplicate of a third issue 10 days ago mutes the cause, with the third issue not read, and a new issue that names no regression opens when the close was 31 days ago; a target closed with no reason or another reason gives a new issue that names no regression; a reopened target takes the comments; and a person's issue that holds the bind line of a cause with a closed target gets no comment
- BND-AC8 (BND-B7, BND-B8): The first filing of a bound cause leaves one `loop_result` record with op `bound` that holds the cause key and the two numbers and no text, and one record in `filing-bindings.json`, owner-only and keyed by repository and cause key, that holds numbers and times and no text, and a later filing with a record that matches the host leaves no second `bound` record
- BND-AC9 (BND-B9, BND-B10): A second state root with no record and the same fake host comments on the same target and writes the same record, a record whose closed issue was reopened and closed a second time is not used, a newer comment by a person that names another issue replaces the target in the record, a record file that cannot be read is rebuilt from the host with the filing going on, and a record that matches the host leaves the comments of the closed issue unread
- BND-AC10 (BND-B3, BND-B11): Against a fake code host, an outbox entry that would open an issue, queued before its cause's loop issue was closed with a comment naming an open issue and delivered 31 days after the close, is delivered as one comment on that issue and opens no issue, with a running comment of the same day it is counted there ([ISS-B13](loop-issues.spec.md)), and the entry has left the outbox in each case
- BND-AC11 (BND-B12, BND-B13, BND-B14): A GitHub client with a replaced `gh` reads the comments of an issue with no loop label, and an issue by its number, through read-only REST requests, makes no search and no GraphQL request, refuses a repository that is not `owner/name` and a number that is not a whole number before any request, classes comment authors as a person, a bot or other, and tells `HTTP 404` and `HTTP 410` from another failure; the fake code host answers the same two reads
- BND-AC12 (BND-B1, BND-B3): Through the loop child with a scripted judge and a fake code host, a fixture workflow with one cause bound to a person's open issue and one whose loop issue was closed as a duplicate with no comment that names an issue, exiting on two UTC days, opens no issue, keeps one running comment on the person's issue that counts each sighting ([ISS-B13](loop-issues.spec.md)), and records each finding of the second cause `muted` while its close is under `mute.days` old
- BND-AC13 (BND-B15, BND-B17, BND-B1): Against a fake code host, a closed issue whose `duplicate of #<n>` is in a collaborator's comment that starts with the marker line binds, one in a comment that holds a hidden line of the loop or comes from a bot with no marker line binds nothing, and an older comment that counts and names another issue is taken in its place
- BND-AC14 (BND-B16, BND-B6, BND-B8): Against a fake code host whose read of a cause's binding fails twice at a filing on each of three UTC days, the first two leave one `binding_unreadable` record each and open nothing, the third decides as for a close that names no target and gives the records of the cause's filing the note `binding_given_up`, a read the host answers ends the run of days, days with no filing neither add to it nor end it, and `filing-bindings.json` holds the failed days and no text
- BND-AC15 (BND-B18): Against a fake code host, a closed issue whose counting comment denies, quotes or asks about a duplicate names no target and is decided as a close that names none, while a line of its own after a quote binds
