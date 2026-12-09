# The loop's issues

## Purpose

A repository manages its work as issues: one triage queue, one set of labels, and a close reason that says whether a thing was done or declined. The loop files its findings there ([SIL-B18](self-improvement.spec.md)); this spec makes a loop issue a member of that queue and lets the owner's triage teach the loop. It states the labels a loop issue carries, the sections of its body and the run context they hold, which issue a finding goes to (one per cause, found from the loop's label list), and what the loop does when a finding returns after its issue was closed: nothing for a while after a close as not planned or as a duplicate that names no other issue, a comment on the named issue after a close as a duplicate that names one ([BND](cause-bindings.spec.md)), and a new issue that links the old one as a possible regression after a close as completed. It sits beside [SIL](self-improvement.spec.md), which keeps filing and de-duplication on open issues and is near its size budget, and beside [PRP](improvement-proposals.spec.md), which ties proposals and trials to the same issues. The mute period is a parameter record like the loop's other thresholds ([IMD-B23](improvement-data.spec.md)); the reasons for its value and for the mapping of close reasons are in [the decision record](../adr/a-closed-loop-issue-mutes-its-fingerprint-or-links-a-regression.adr.md) and [the record on a close as a duplicate](../adr/a-close-as-a-duplicate-mutes-a-loop-issues-cause.adr.md), and those for one issue per cause, the label list and the run context in [the second](../adr/one-loop-issue-per-cause-read-from-the-label-list.adr.md). Maintainers who triage the loop's issues and workflow owners who receive them depend on it.

## Depends on

- `cause-bindings.spec.md`: a close as a duplicate that names an issue binds the cause to it (BND-B1, BND-B2, BND-B5)
- `cause-prebinding.spec.md`: a cause's findings that go to an open issue (PBD-B4), the candidates a new issue lists (PBD-B7)
- `friction-causes.spec.md`: the causes whose issues say what was answered (FRC-B7 to FRC-B12)
- `improvement-data.spec.md`: parameters with provenance (IMD-B23)
- `loop-failure-facts.spec.md`: the records the run-log excerpt keeps first (LFF-B11)
- `loop-issue-cap.spec.md`: under a cap, a create is sent only below it (ICAP-B3) and one whose count cannot be read waits (ICAP-B7); under none, one whose issue list cannot be read waits (ICAP-B21)
- `loop-issue-text.spec.md`: the first line of a body (LIT-B1)
- `loop-report-fields.spec.md`: the types of the values a run-log line holds (LRF-B2)
- `runs-without-a-final-exit.spec.md`: the friction judge is told what answered a pause (SIL-B37)
- `self-improvement.spec.md`: de-duplication by cause (SIL-B2); pattern rule (SIL-B3); fault sides (SIL-B11); filing by attribution or by count (SIL-B18); code host unreachable (SIL-B19)

## Behaviours

### ISS-B1 Triage labels

WHEN the loop opens an issue THE loop SHALL give it the labels of `issue_labels` (default `tempergraph-loop` and `needs-triage`; for a workflow-side finding the list in the workflow's `improvement.issue_labels`, for an engine or executor finding the engine's own list), `tempergraph-loop` and `machine-filed` when that list omits them, and the finding's side label: `side:engine`, `side:workflow` or `executor:<name>` ([SIL-B11](self-improvement.spec.md)).

- GIVEN a workflow that declares no `issue_labels` WHEN a workflow-side finding files THEN the issue carries `tempergraph-loop`, `needs-triage`, `machine-filed` and `side:workflow`
- GIVEN a workflow that declares `improvement.issue_labels` as `["triage", "bot"]` WHEN a workflow-side finding files THEN the issue carries `triage`, `bot`, `tempergraph-loop`, `machine-filed` and `side:workflow`, and not `needs-triage`
- GIVEN that workflow WHEN an engine-side finding files THEN the issue carries `tempergraph-loop`, `needs-triage`, `machine-filed` and `side:engine`
- GIVEN a finding attributed to the executor `claude` WHEN it files THEN the issue carries `tempergraph-loop`, `needs-triage`, `machine-filed` and `executor:claude`
- GIVEN a workflow whose `improvement.issue_labels` is not a list of names WHEN a workflow-side finding files THEN the issue carries the default labels and `machine-filed`

### ISS-B2 Body sections

WHEN the loop opens an issue THE loop SHALL write its body as the first line of LIT-B1, the hidden line of SIL-B18, the cause line of ISS-B7 and the hidden lines of other fingerprints, then `## Summary` (cause, side, workflow and every unit), `## Possibly related` (PBD-B7), `## Environment`, `## Run`, `## Steps to reproduce`, `## Run log` (ISS-B8, ISS-B10), `## Evidence` (ISS-B12), `## What was answered` (ISS-B19, for its causes), `## Fingerprint` and `## Suggested remedy`, in that order.

- GIVEN a filed workflow-side finding of a cause other than those of ISS-B19 WHEN its issue body is read THEN its first line is the line of LIT-B1, its second the hidden line, its third the cause line, and its headings are `## Summary`, `## Environment`, `## Run`, `## Steps to reproduce`, `## Run log`, `## Evidence`, `## Fingerprint` and `## Suggested remedy` in that order, each with text under it
- GIVEN that body WHEN its `## Fingerprint` section is read THEN it shows the fingerprint of the hidden line, and its `## Suggested remedy` section shows the cause's drafted remedy

### ISS-B3 A close as not planned or as a duplicate that names no target mutes the fingerprint

WHEN a finding that would file matches no open issue and the matching issue closed most recently was closed as not planned, or as a duplicate that binds its cause to no issue ([BND-B1, BND-B2](cause-bindings.spec.md)), less than `mute.days` (30) days ago THE loop SHALL open no issue and add no comment, and record the finding `muted` with that issue's URL.

- GIVEN an issue of the fingerprint closed as not planned, or as a duplicate whose comments name no target, 10 days ago and none open WHEN the finding files THEN no issue and no comment is made, and the finding is recorded `muted` with the closed issue's URL
- GIVEN that issue closed 31 days ago WHEN the finding files THEN a new issue opens and the finding is not muted
- GIVEN that issue closed 10 days ago and a second issue of the fingerprint open WHEN the finding files THEN the open issue gets one "seen again" comment ([SIL-B2](self-improvement.spec.md)) and the finding is not muted
- GIVEN an issue closed as completed 40 days ago and a later issue of the fingerprint closed as not planned 5 days ago WHEN the finding files THEN the finding is recorded `muted`
- GIVEN a cause's issue closed as not planned 5 days ago WHEN the cause files at units the issue does not name THEN each finding is recorded `muted`

### ISS-B4 A close as completed links a possible regression

WHEN a finding that would file matches no open issue and the matching issue closed most recently was closed as completed, and PBD-B4 does not send it to an open issue, THE loop SHALL open a new issue whose `## Summary` names the closed issue as a possible regression.

- GIVEN an issue of the fingerprint closed as completed and none open WHEN the finding files THEN a new issue opens with the labels of ISS-B1 and its `## Summary` names the closed issue (`#<n>`) as a possible regression, and the closed issue gets no comment
- GIVEN that issue closed as completed 200 days ago WHEN the finding files THEN a new issue opens with the same link
- GIVEN the new issue is open WHEN the fingerprint recurs THEN the new issue gets one "seen again" comment and no third issue opens

### ISS-B5 A close reason the loop does not read changes nothing

WHEN a finding that would file matches no open issue and the matching issue closed most recently has no close reason, or one other than not planned, a duplicate or completed, and PBD-B4 does not send it to an open issue, THE loop SHALL open a new issue that names no regression and mutes nothing.

- GIVEN an issue of the fingerprint closed with a reason the loop does not read and none open WHEN the finding files THEN a new issue opens whose `## Summary` names no regression and the finding is not muted
- GIVEN an issue of the fingerprint closed with no reason WHEN the finding files THEN a new issue opens whose `## Summary` names no regression and the finding is not muted

### ISS-B6 A failed read of closed issues keeps the create waiting

WHEN the read of the loop's closed issues (ISS-B9) fails twice and PBD-B4 does not send the finding to an open issue THE loop SHALL open no issue for it and keep its create waiting, as [ICAP-B7](loop-issue-cap.spec.md) says under a cap and as [ICAP-B21](loop-issue-cap.spec.md) says under none.

- GIVEN a code host whose read of closed issues fails twice WHEN a finding that would file matches no open issue THEN no issue opens and its create waits in the outbox, with a `capped` result that carries the note `count_unreadable` under a cap and a `list_unreadable` result under none
- GIVEN a code host whose read of closed issues fails once WHEN the same finding files THEN the read is retried and the close reason of the matching issue applies

### ISS-B7 One issue per cause

WHEN findings would file THE loop SHALL make one issue, within any cap of [ICAP-B3](loop-issue-cap.spec.md), or one "seen again" comment for each cause key of the filing, listing every unit of the cause, on the oldest open loop issue whose body holds a finding's fingerprint line, else on the oldest that holds its cause line `<!-- tempergraph:cause=<key> -->`, the key being a digest of side, workflow and cause without the unit.

- GIVEN one run whose one cause would file at three units WHEN the loop files THEN one issue opens, titled with the workflow and the cause, whose Summary names the three units and whose body holds the three fingerprints' hidden lines, and the other two findings are recorded `grouped` with its URL
- GIVEN that issue open WHEN a later run's same cause files at a fourth unit THEN the issue gets one "seen again" comment naming that unit and no issue opens
- GIVEN an open issue that holds only a fingerprint's hidden line and no cause line WHEN that fingerprint files THEN it gets the comment, and WHEN another unit of its cause files THEN one new issue opens with a cause line

### ISS-B8 Environment

WHEN the loop opens an issue or adds a "seen again" comment THE loop SHALL write under `## Environment` the engine version of the run and of the loop, the workflow version, the executors and their CLI versions, the models, aliases and efforts of the units' sessions, the loop's judge executor, the improvement mode, and the machine's Python version, operating system with its release, and architecture, each as read from the run log and the machine and left out when unreadable.

- GIVEN a run whose log records engine 0.3.0, executor `claude` at CLI 2.1.330 and model `claude-opus-4-5` WHEN its finding files THEN `## Environment` shows each of them and the loop's own engine version
- GIVEN that issue open WHEN the finding files again THEN the comment holds `## Environment`, `## Run`, `## Steps to reproduce`, `## Run log` and `## Evidence`

### ISS-B11 Run and steps to reproduce

WHEN the loop opens an issue or adds a "seen again" comment THE loop SHALL write under `## Run` the run's thread, segment start, exit code and reason, run cost, the units' session cost and attempts, the request digest, the run it reran and the machine id, and under `## Steps to reproduce` the `tempergraph status`, `tempergraph logs` and `tempergraph rerun --check` commands for that thread and unit and where the request and session logs stay.

- GIVEN a run that exited 0 as `finished` at 1.25 USD WHEN its finding files THEN `## Run` shows the thread, the exit code, the reason and the cost, and `## Steps to reproduce` shows `tempergraph status <thread> --detail --unit <unit>`

### ISS-B9 The loop's issues are read from the label list

WHEN the loop looks for the issues of ISS-B7 THE loop SHALL read the repository's open, and when none matches its closed, issues that carry `tempergraph-loop` from the code host's full list of issues with that label, which holds an issue as soon as it exists, never from a search whose results can lag behind or be refused, once per repository and state in one filing, and match their hidden lines on the machine.

- GIVEN three findings of three causes in one filing WHEN the loop files THEN the open list and the closed list are each read once
- GIVEN an issue the loop opened in an earlier filing WHEN the same fingerprint files a moment later THEN it is found and commented on
- GIVEN a code host whose search is refused WHEN the loop reads its issues THEN the read still succeeds, holds every issue with the label in the asked state, and holds no pull request

### ISS-B10 A run-log excerpt with no free text

WHEN the loop writes `## Run log` THE loop SHALL show the run-log records of the findings' units and the run's start and exit, one line each, at most 40 (saying how many were left out and from which end), each line holding only its time, kind, unit and the values of a fixed list of keys, each of a type of LRF-B2: a number, a boolean, or an id, enum, version or model name of at most 64 characters with no space, slash or `@`, or a list or map of those; changed paths show only as their number.

- GIVEN a run log whose records hold a canary in the request, a check's notes, a judge's gap, a session's transcript path and a changed path, and a model name that holds `@` WHEN its finding files THEN the canary is in no issue or comment and that model name is not shown
- GIVEN 55 records of the unit, none of which made its cause (LFF-B11) WHEN the excerpt is written THEN it holds the last 40 and says that the 16 earliest were left out (LFF-B13)
- GIVEN a record of another unit WHEN the excerpt is written THEN it is not shown

### ISS-B12 Pattern figures in the evidence

WHEN the loop opens an issue or adds a "seen again" comment for a finding that files by the pattern rule of [SIL-B3](self-improvement.spec.md) THE loop SHALL write, on the line of each unit of that finding under `## Evidence`, the numbers of runs, distinct requests and machines that the rule counted.

- GIVEN a finding that filed with its fingerprint in three runs with three distinct requests on two machines WHEN its issue body is read THEN the line of its unit under `## Evidence` shows 3 runs, 3 requests and 2 machines
- GIVEN that issue open WHEN a fourth run with a fourth request files a finding of the fingerprint THEN the "seen again" comment's `## Evidence` shows 4 runs and 4 requests
- GIVEN a friction finding attributed at 0.9 whose fingerprint is recorded in one run WHEN it files THEN the line of its unit under `## Evidence` shows its count and fingerprint and no figure of the pattern rule

### ISS-B13 An issue gets a bounded number of "seen again" comments a day

WHEN a finding would add a "seen again" comment to an open issue on which the loop has commented at least `seen_again.max_per_issue_per_day` times in the current UTC day (1, a parameter record with provenance `default_no_data`, [IMD-B23](improvement-data.spec.md)), as the `issue_commented` records of every workflow's runs show, THE loop SHALL replace the comment by one `loop_result` record with op `comment_capped` that holds the issue's number and no text.

- GIVEN one open issue of a cause and three exits of the workflow in one UTC day, each with a finding of that cause WHEN each files THEN the issue gets one comment, its `issue_commented` record holds the issue's number, and each of the other two exits leaves one `comment_capped` record that holds that number and no text
- GIVEN that issue commented on today WHEN the cause files at an exit on the next UTC day THEN the issue gets a second comment
- GIVEN that issue with its comment of the day made WHEN the cause files at a unit the issue does not name THEN no comment is added and no new issue opens

### ISS-B14 An issue shows the segment of its finding

WHEN the loop opens an issue or adds a "seen again" comment THE loop SHALL write `## Run` and `## Run log` from the segment in which the first finding listed under `## Evidence` was made: the last segment or, for a finding of a segment that ended in a pause, that segment, with its exit code 3 and the pause's reason.

- GIVEN a thread whose first segment paused at unit `a` with reason `unresolved_gap` and holds a finding of `a`, and that was resumed and finished with exit 0 WHEN that finding files THEN `## Run` shows the first segment's start, exit code 3 and the reason `unresolved_gap`, and `## Run log` shows that segment's records of `a` and none of the last segment's
- GIVEN that thread and a finding of its last segment WHEN it files THEN `## Run` shows exit code 0 and the last segment's start
- GIVEN one filing of a cause that holds a finding of the first segment and one of the last, the finding of the first segment listed first under `## Evidence` WHEN the issue opens THEN `## Run` and `## Run log` are those of the first segment

### ISS-B15 An issue says what answered the pause of its finding

WHEN the loop opens an issue or adds a "seen again" comment for a finding of a segment that ended in a pause THE loop SHALL write under `## Run` the facts that [SIL-B37](runs-without-a-final-exit.spec.md) tells the friction judge for that finding, and no word of any feedback or ruling.

- GIVEN a thread that paused at unit `a` with reason `unresolved_gap`, was resumed by an agent with `retry`, a feedback text and `--reason judge_error`, and finished WHEN a finding of the paused segment files THEN `## Run` holds unit `a`, the reason `unresolved_gap`, the decision `retry`, the caller kind `agent`, that feedback was given, the operator reason `judge_error` and the workspace and next gate facts, and no word of the feedback
- GIVEN a finding of the last segment WHEN it files THEN `## Run` holds none of those facts

### ISS-B16 A waiting create is delivered as a comment when its cause has an open issue

WHEN the loop delivers an entry of the outbox ([SIL-B19](self-improvement.spec.md)) that would open an issue, and an open loop issue of its repository holds one of its fingerprint lines or its cause line (ISS-B7), THE loop SHALL deliver it as one "seen again" comment on that issue and open no issue, within the bound of ISS-B13.

- GIVEN an entry that would open an issue and an open loop issue that holds its fingerprint line WHEN the next filing delivers the entry THEN that issue gets one comment, no issue opens and the entry has left the outbox
- GIVEN an open loop issue that holds only the cause line of the entry WHEN the next filing delivers it THEN that issue gets the comment
- GIVEN that issue with its comment of the UTC day made WHEN the next filing delivers the entry THEN no comment is added, one `loop_result` record with op `comment_capped` holds the issue's number and no text, and the entry has left the outbox

### ISS-B17 A waiting create whose cause is muted is dropped

WHEN the loop delivers an entry of the outbox that would open an issue, no open loop issue holds its fingerprint lines or its cause line, and its cause is muted (ISS-B3, [BND-B5](cause-bindings.spec.md)), THE loop SHALL drop the entry, sending nothing and writing one `loop_result` record with op `outbox_dropped` and reason `muted` that holds its fingerprint and no text.

- GIVEN an entry whose fingerprint an issue closed as not planned 10 days ago holds, and no open issue WHEN the next filing delivers the entry THEN nothing is sent, the entry has left the outbox and one `loop_result` record with op `outbox_dropped` and reason `muted` holds its fingerprint and no text
- GIVEN that issue closed 31 days ago WHEN the next filing delivers the entry THEN a new issue opens
- GIVEN a code host whose read of closed issues fails twice WHEN the entry is delivered THEN no issue opens and the entry stays in the outbox, as ISS-B6 says

### ISS-B18 A waiting entry that is too old is dropped

WHEN the loop delivers an entry of the outbox that was first queued more than `outbox.max_age_days` days earlier (30, a parameter record with provenance `default_no_data`, [IMD-B23](improvement-data.spec.md)) THE loop SHALL drop it, sending nothing and writing one `loop_result` record with op `outbox_dropped` and reason `expired` that holds the entry's kind, repository and fingerprint or issue number and no text.

- GIVEN an entry that would open an issue, comment or reopen one, first queued 31 days earlier, and an open issue that holds its cause line WHEN the next filing delivers it THEN nothing is sent and one `loop_result` record with op `outbox_dropped` and reason `expired` holds its kind, repository and fingerprint or issue number and no text
- GIVEN an entry first queued 29 days earlier WHEN the next filing delivers it THEN it is delivered
- GIVEN an entry that holds no time of its first queue WHEN the next filing delivers it THEN it is not dropped for its age

### ISS-B19 An issue says what was answered

WHEN the loop opens an issue for a finding of cause `answer_overrode`, `upstream_confirmed`, `retry_passed_unchanged`, `retry_same_failure` or `resume_no_progress` ([FRC-B7 to FRC-B12](friction-causes.spec.md)) THE loop SHALL write after `## Evidence` a section `## What was answered` that shows, for each unit, its decisions by word, operator reasons by word, criterion ids with counts, numbers of items and of runs and the median wait, as ids, enums and numbers only.

- GIVEN a filed issue for an `answer_overrode:check` finding of two `proceed` decisions, one with the operator reason `plan` and one with none, over the criteria `c1` twice and `c2` once, on two items in three runs, whose pauses waited 60 and 100 seconds WHEN its body is read THEN the section shows decisions `proceed` 2, reasons `plan` 1 and `not given` 1, criteria `c1` 2 and `c2` 1, 2 items, 3 runs and a median wait of 80
- GIVEN a decision whose feedback text and ruling text hold a canary word WHEN the issue files THEN the canary is in no section of its body
- GIVEN a filed issue for a finding of another cause WHEN its body is read THEN it has no `## What was answered`

## Acceptance criteria

- ISS-AC1 (ISS-B1): Against a fake code host, a workflow-side, an engine-side and an executor-side finding each open an issue with the default labels, `machine-filed` and their side label, a workflow's declared `issue_labels` replaces the default list for its workflow-side findings only, and a declared value that is not a list of names leaves the default labels
- ISS-AC2 (ISS-B2): Against a fake code host, the body of a filed issue starts with the first line of LIT-B1, the hidden line and the cause line and holds `## Summary`, `## Environment`, `## Run`, `## Steps to reproduce`, `## Run log`, `## Evidence`, `## Fingerprint` and `## Suggested remedy` in that order, with the fingerprint under `## Fingerprint` and the cause's drafted remedy under the last
- ISS-AC3 (ISS-B3): Against a fake code host that holds an issue closed as not planned or as a duplicate whose comments name no target, a finding of its fingerprint opens no issue, adds no comment and is recorded `muted` when the close was 10 days ago, opens a new issue when the close was 31 days ago, comments on a second, open issue of the fingerprint instead of muting, and is muted by a later close as not planned over an earlier close as completed
- ISS-AC4 (ISS-B4): Against a fake code host that holds an issue closed as completed, a finding of its fingerprint opens one new issue whose `## Summary` names the closed issue as a possible regression, on any close date, and the next occurrence comments on that new issue and opens no third
- ISS-AC5 (ISS-B5): Against a fake code host that holds an issue closed with no reason, or with a reason the loop does not read, a finding of its fingerprint opens a new issue that names no regression and is not muted
- ISS-AC6 (ISS-B6): Against a fake code host whose read of closed issues fails twice, a finding that would open an issue opens none and waits in the outbox, with the note `count_unreadable` under a cap and the result `list_unreadable` under none, and with one failure the read is retried and the close reason applies
- ISS-AC7 (ISS-B7): Against a fake code host, one cause at three units in one filing opens one issue naming the three units with their three hidden lines, a later unit of the cause comments on it, an issue with only a fingerprint line takes that fingerprint's comments, another cause opens its own issue, and a cause closed as not planned 5 days ago is muted at other units
- ISS-AC8 (ISS-B8, ISS-B11): Against a fake code host and a fixture run log, an issue shows the run's and the loop's engine versions, the workflow version, executor, CLI version, model, alias, mode, Python and OS, the thread, exit code, reason and cost, and the status, logs and rerun commands of its thread and unit, and a "seen again" comment holds the same sections; end to end, a loop child's issue shows the engine version, the thread and run-log lines
- ISS-AC9 (ISS-B9): Against a fake code host, one filing of three causes reads the open and the closed list once each, and an issue opened by one filing is commented on by the next; the GitHub client reads the list of issues by the loop's label and state, makes no search, and leaves out pull requests
- ISS-AC10 (ISS-B10): A canary placed in a fixture run log's request, notes, evidence, gap, transcript, changed paths and in free-text values of listed keys reaches no issue or comment, a value of a listed key that holds `@` is left out, the excerpt keeps 40 lines, the last 40 when no record made the cause (LFF-B11), and counts the rest as the earliest (LFF-B13), and another unit's records are not shown
- ISS-AC11 (ISS-B12): Against a fake code host, the issue of an outcome finding and the issue of a friction finding that each file by the pattern rule from three runs with three distinct requests show 3 runs, 3 requests and the machines counted under `## Evidence`, the "seen again" comment of a fourth run shows 4 runs and 4 requests, and the issue of a friction finding attributed at 0.9 from one run shows no figure of the pattern rule
- ISS-AC12 (ISS-B13): Against a fake code host, three exits of one workflow in one UTC day with one open issue of the cause leave one comment on it and two `loop_result` records with op `comment_capped` that hold its number and no text, no second issue opens, and an exit on the next UTC day adds a second comment
- ISS-AC13 (ISS-B14): Against a fake code host and a fixture thread that paused, was resumed and finished, the body of the issue for a finding of the paused segment shows under `## Run` that segment's start, exit code 3 and the reason of its pause, which differs from the reason of its exit record, also when no row of facts was made for the finding, and under `## Run log` that segment's records of the finding's unit and none of the last segment's, and the body for a finding of the last segment shows exit code 0 and the last segment's start
- ISS-AC14 (ISS-B15): The body of the issue for that paused segment's finding holds under `## Run` the facts that the friction judge is told for it and no word of a fixture feedback text, and the body for a finding of the last segment holds none of them
- ISS-AC15 (ISS-B16): Against a fake code host, an outbox entry that would open an issue is delivered as one comment on the open issue that holds its fingerprint line, and on the open issue that holds only its cause line, and opens no issue; with that issue's comment of the UTC day made it leaves one `loop_result` record with op `comment_capped` that holds the issue's number and no text; the entry has left the outbox in each case
- ISS-AC16 (ISS-B17): Against a fake code host that holds an issue of the entry's fingerprint closed as not planned or as a duplicate whose comments name no target 10 days earlier and none open, an outbox entry that would open an issue is dropped with one `loop_result` record with op `outbox_dropped` and reason `muted` that holds its fingerprint and no text, and nothing is sent; with the close 31 days earlier it opens a new issue, and with a read of closed issues that fails twice it opens none and stays in the outbox
- ISS-AC17 (ISS-B18): Against a fake code host, an outbox entry of each kind (one that would open an issue, a comment, a reopen) first queued 31 days earlier is dropped with one `loop_result` record with op `outbox_dropped` and reason `expired` and sends nothing, also when an open issue holds its cause; one first queued 29 days earlier is delivered; one that a refused delivery put back keeps its first time; and one that holds no time is not dropped for its age
- ISS-AC18 (ISS-B19): Against a fake code host, the issue of a fixture `answer_overrode:check` finding shows under `## What was answered` its decisions by word, its operator reasons with `not given` for a decision that gave none, its criterion ids with counts, its numbers of items and runs and its median wait; the issue of each of the other four causes holds the section; an issue of another cause holds none; and a canary in a decision's feedback or ruling text is in no issue body

## Open questions

- Is 30 days the right mute period (`mute.days`)? Until answered: 30, a parameter record with provenance `default_no_data`, the length of the pattern rule's window ([SIL-B3](self-improvement.spec.md)), so that a new issue after a mute rests on runs made after the close. Owner: owner.
- Should a recurrence after a close as completed also record `regressed_after_release` on the merged proposal whose pull request closed the issue ([PRP-B9](improvement-proposals.spec.md))? Until answered: no, ISS-B4 only links, and PRP-B9 records it from its own comparison. Owner: engine owner.
- Should an operator set `issue_labels` per machine, as a run setting ([RST-B20](run-settings-and-overrides.spec.md))? Until answered: no, only a workflow's `improvement.issue_labels` and the engine's own list set it. Owner: owner.
- Not built yet: ISS-B8 and ISS-B11 change with request `f1a`: a report holds the same run fields whichever repository it is filed in ([the decision record](../adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md)). Owner: engine owner.
- Not built yet: ISS-B10 changes with request `f2a`: the one free-text field of a report is a cause sentence that a deny-scan checks first ([the decision record](../adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md)). Owner: engine owner.
