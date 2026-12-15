# Filing state of the loop

## Purpose

At a thread's final exit the loop is in one of three states: it files its findings, it shows what it would file and files nothing (a dry run), or it only records them (held). This spec owns the run setting `loop_dry_run` that makes a dry run, what decides the state and in what order, and the two words, `filing` and `filing_source`, that the loop child's summary keeps for the exit. It also owns what a dry run leaves: the records of what it would file, comment on or pre-bind, and a draft of each write a filing would send, kept on the machine. Operators read the two words to see afterwards whether an exit filed, ran dry or was held, and which input decided it, and anyone who needs the text that a filing would send finds it in the drafts, with no code host to ask. It also owns what each report the loop writes leaves behind: the account that wrote it, the facts the machine keeps of it and the reasons a report is withheld.

## Depends on

- `cause-bindings.spec.md`: the open target of a closed duplicate (BND-B1) and a binding that cannot be read (BND-B6)
- `cause-prebinding.spec.md`: the comment a cause sent to an open issue gets (PBD-B4); what a dry run shows for such a cause (PBD-B9)
- `contracts.spec.md`: workflow fields (CON-B4)
- `improvement-proposals.spec.md`: autonomy level (PRP-B11); a trial's result comment (PRP-B25); the operator's setting lowers the autonomy at each final exit (PRP-B31)
- `local-observability-store.spec.md`: the run folder and the owner-only modes of what it holds (LOS-B7, LOS-B8)
- `loop-issue-cap.spec.md`: a create the cap keeps, or whose count cannot be read, waits in the outbox (ICAP-B5, ICAP-B7); with no cap, one whose issue list cannot be read waits (ICAP-B21); what a dry run shows for the cap (ICAP-B11); delivery by hand is a filing (ICAP-B13)
- `loop-issue-text.spec.md`: the first line of a write sent with no confirmation (LIT-B1)
- `loop-issues.spec.md`: the labels, the body and the comment on an open issue that a filing sends (ISS-B1, ISS-B2, ISS-B7); a mute (ISS-B3); the run-log excerpt with no free text (ISS-B10); the day's bound of comments to one issue (ISS-B13); a waiting entry that is too old (ISS-B18)
- `loop-report-fields.spec.md`: a report that would hold an undeclared field is withheld (LRF-B8)
- `loop-report-gate.spec.md`: a report that would hold a refused value is withheld (LRG-B2)
- `loop-summary-and-review-retries.spec.md`: the summary says how the exit filed (SIL-B52)
- `run-events.spec.md`: settings and workflow changes (EVT-B11)
- `run-options.spec.md`: dry run and no dry run on start and on resume (ROP-B9, ROP-B14)
- `run-settings-and-overrides.spec.md`: layers (RST-B22); snapshot and resume (RST-B26); the config verb (RST-B31); refusals before spend (RST-B32)
- `security.spec.md`: what a ledger row may hold (SEC-B9)
- `self-improvement.spec.md`: an open issue of the cause takes the comment (SIL-B2); filing by attribution or by count (SIL-B18); a code host that cannot be reached keeps the payload (SIL-B19); daily cap (SIL-B20); dry run files nothing (SIL-B6)
- Outside: the code host's command-line tool and the account signed in to it

## Does not own

- The settings catalog, its layers and the refusals before spend: `run-settings-and-overrides.spec.md`
- The options `--dry-run` and `--no-dry-run`: `run-options.spec.md`
- Which findings meet the filing rules, and that a dry run shows what it would file and files nothing: `self-improvement.spec.md`
- The labels, the sections of a body and the text of a comment: `loop-issues.spec.md`
- The layout of the run folder and the owner-only modes of its files: `local-observability-store.spec.md`
- Which autonomy levels exist and how a machine lowers one: `improvement-proposals.spec.md`
- How `status` shows the two words: `durability-and-resume.spec.md`
- What the summary of an exit holds of the reports it sent, the notice that goes with them and the verb that lists reports: `loop-summary-and-review-retries.spec.md`
- A finding held instead of filed, which is not an exit held at the level `record`, and the verb that lists held findings: `loop-held-findings.spec.md`

## Behaviours

### LFS-B1 The dry run is a run setting

WHEN the settings catalog is read THE engine SHALL hold at scope `run` the key `loop_dry_run`, `true` or `false`, default `false`, which a workflow declares as its default ([CON-B4](contracts.spec.md)), a settings file or a profile sets and the flag layer overrides, like every run key ([RST-B22](run-settings-and-overrides.spec.md)).

- GIVEN a workflow that declares `loop_dry_run` `true` WHEN `config show` runs for it ([RST-B31](run-settings-and-overrides.spec.md)) THEN the row of `run.loop_dry_run` shows `true` and the layer `workflow:default`
- GIVEN that workflow and a settings file whose `overrides` entry sets `run.loop_dry_run` `false` WHEN `config show` runs THEN the row shows `false` from that file, with the workflow's value shadowed
- GIVEN `--set run.loop_dry_run=maybe` WHEN `run --check`, `run` or `resume` is given it THEN each refuses it as `setting_value` in the same words before any spend ([RST-B32](run-settings-and-overrides.spec.md))

### LFS-B2 The improvement mode has no part in the filing state

WHEN the loop decides at a thread's final exit whether it files, runs dry or is held THE loop SHALL decide from the dry run, the autonomy level and the machine's hold alone, so that a workflow that declares none of them files in `dev` mode and in `stable` mode alike.

- GIVEN a `dev` workflow that declares no dry run and no autonomy level WHEN a thread with a finding that meets the filing rules of [SIL-B18](self-improvement.spec.md) reaches its final exit THEN the finding is filed
- GIVEN the same workflow declared `stable`, with room under its daily cap ([SIL-B20](self-improvement.spec.md)) WHEN a thread with that finding reaches its final exit THEN the finding is filed
- GIVEN either mode WHEN `loop_dry_run` is `true` for the thread THEN nothing is filed and each finding that would file is a `would_file` record, except the findings of a cause that a pre-bind would take, which leave one `would_bind` record (PBD-B9), and those of a cause that matches an open loop issue, each of which is a `would_comment` record (LFS-B8)

### LFS-B3 A dry run that only the log records holds

WHEN a thread's log holds `dry_run` on a `run_started` record and holds no `settings_resolved` record ([EVT-B11](run-events.spec.md)) with a row for `run.loop_dry_run` THE loop SHALL run the thread dry at its final exit.

- GIVEN a thread whose log shows a dry-run start and no row for the setting WHEN it is resumed with neither option and reaches its final exit THEN the loop runs dry at that exit
- GIVEN that thread WHEN a resume gives `--no-dry-run` and the thread reaches its final exit THEN the loop files at that exit
- GIVEN that thread resumed with `--no-dry-run` and later with `--unset run.loop_dry_run` WHEN it reaches its final exit THEN the loop files at that exit

### LFS-B4 An argument lifts a declared `record` for one thread

WHEN a workflow declares the autonomy level `record` and a thread's value of `run.loop_dry_run` is `false` from the flag layer THE loop SHALL run that thread at the level `file` in place of `record`, never above `file` and never over the machine's hold ([PRP-B31](improvement-proposals.spec.md)).

- GIVEN a workflow that declares `record` WHEN a thread started or resumed with `--no-dry-run` ([ROP-B9, ROP-B14](run-options.spec.md)) reaches its final exit THEN its findings are filed as at the level `file`, and no proposal is made and no trial runs
- GIVEN the same workflow WHEN a thread with no argument, or whose `false` comes from a settings file, a profile or the workflow's declaration, reaches its final exit THEN nothing is filed and each decided finding is recorded with the reason `autonomy_record`
- GIVEN a thread given `--no-dry-run` WHEN `loop_autonomy` is set to `record` in a settings file before its final exit, or `TEMPERGRAPH_AUTONOMY=record` is in the environment of the process that ends it THEN nothing is filed and each decided finding is recorded with the reason `autonomy_record`

### LFS-B5 The filing state of an exit

WHEN a loop child ends THE loop child SHALL give the `filing` of its `loop_summary` record ([SIL-B52](loop-summary-and-review-retries.spec.md)) the value `held` when the level the thread runs at ([PRP-B31](improvement-proposals.spec.md)) is `record`, otherwise `dry_run` when the thread runs dry ([SIL-B6](self-improvement.spec.md), LFS-B3), otherwise `file`.

- GIVEN the level `record` and `run.loop_dry_run` `true` WHEN the child ends THEN `filing` is `held`, each decided finding is recorded with the reason `autonomy_record` and no `would_file` record is written
- GIVEN the level `file`, `propose` or `trial` and `run.loop_dry_run` `true` WHEN the child ends THEN `filing` is `dry_run`
- GIVEN the level `file` and `run.loop_dry_run` `false` WHEN the child ends THEN `filing` is `file`

### LFS-B6 The source of a held exit

WHEN `filing` is `held` THE loop child SHALL give `filing_source` the value `machine_hold` when `loop_autonomy` or `TEMPERGRAPH_AUTONOMY` holds the level at `record`, and `declared_record` otherwise.

- GIVEN `loop_autonomy` set to `record` in a settings file WHEN a thread's loop child ends THEN `filing_source` is `machine_hold`
- GIVEN a workflow that declares `record`, no hold and a thread with no `--no-dry-run` WHEN the loop child ends THEN `filing_source` is `declared_record`
- GIVEN a workflow that declares `record` and a hold at `record` WHEN the loop child ends THEN `filing_source` is `machine_hold`

### LFS-B7 The source of an exit that files or runs dry

WHEN `filing` is `file` or `dry_run` THE loop child SHALL give `filing_source` the word for the layer that gave `run.loop_dry_run` its value for the thread: `argument` for the flag layer, `settings` for a settings file or a profile, `workflow` for the workflow's declaration and `default` for no layer, and `argument` for a dry run that only the log records (LFS-B3).

- GIVEN a workflow that declares `record` WHEN a thread given `--no-dry-run` files THEN `filing` is `file` and `filing_source` is `argument`
- GIVEN `run.loop_dry_run` `true` from a settings file or a profile, or from the workflow's declaration WHEN the loop child ends THEN `filing` is `dry_run` and `filing_source` is `settings` or `workflow` respectively
- GIVEN a workflow that declares no dry run and no autonomy level and a thread with no argument WHEN the loop child ends THEN `filing` is `file` and `filing_source` is `default`

### LFS-B8 A cause that matches an open loop issue shows as a would-be comment

WHEN the loop runs dry and a cause's findings match an open loop issue (SIL-B2) THE loop SHALL write, in place of the `would_file` record of each finding, one `loop_result` record with op `would_comment` that holds the repository (`repo`), the issue's number (`number`), the fingerprint and the reason.

- GIVEN an open loop issue of a cause that has findings at two units WHEN the loop child of a dry run ends THEN each of the two findings has one `would_comment` record that holds the repository, the issue's number, its fingerprint and its reason, and neither has a `would_file` record
- GIVEN a cause that no open loop issue holds WHEN the loop child of a dry run ends THEN its findings have `would_file` records and no `would_comment` record

### LFS-B9 A dry run keeps a draft of each write a filing would send

WHEN a thread's final exit runs dry (LFS-B5) and a filing would send a cause's findings as a new issue (at once, or kept in the outbox, ICAP-B5, ICAP-B7), as a comment on an open loop issue (ISS-B7) or as a pre-bind comment (PBD-B4) THE loop SHALL keep one draft of that write that holds, byte for byte, what the filing sends: the repository, title, labels and body of an issue (ISS-B1, ISS-B2), or the repository, number and text of a comment.

- GIVEN a dry run of a cause that no open issue holds WHEN a filing of the same findings then runs against the same code host THEN the host receives the title, labels and body that the draft holds, byte for byte, for the repository the draft names
- GIVEN a cause that an open loop issue holds and a second cause that a pre-bind would take WHEN a filing of the same findings then runs THEN each comment it sends has the text that its draft holds, byte for byte, on the issue the draft names
- GIVEN a create that the cap keeps (ICAP-B11) and a cause that a filing would mute (ISS-B3) WHEN the loop child of a dry run ends THEN the first has a draft of its issue and the second has no draft and holds `muted` `true`

### LFS-B10 A dry-run record names its draft

WHEN the loop child writes the records of a write that has a draft (LFS-B9) THE loop child SHALL give each of them a field `draft` that holds the draft's path relative to the thread's run folder, the same path for every finding of one cause.

- GIVEN a dry run of a cause with findings at three units and no open issue WHEN the loop child ends THEN its three `would_file` records hold the same `draft`, and that path leads to a file inside the thread's run folder
- GIVEN a cause that a pre-bind would take WHEN the loop child ends THEN its one `would_bind` record holds `draft` beside the cause key, the issue's number and the rule
- GIVEN a draft that cannot be written WHEN the loop child ends THEN each record of that write holds `draft_failed` `true` and no `draft`, and the records of the later causes are written

### LFS-B11 A dry-run record holds no text of its draft

WHEN the loop child writes the records of a write that has a draft (LFS-B9) THE loop child SHALL keep in them only what SEC-B9 allows in a ledger row, so that the body and the comment text are in the draft alone.

- GIVEN a run log whose records hold a canary in the request, a check's notes, a judge's gap, a session's transcript path and a changed path (ISS-B10) WHEN the loop child of a dry run ends THEN the canary is in no record of the dry run and in no draft
- GIVEN a dry run of a cause with no open issue WHEN a `would_file` record is read THEN it holds the title, which names the workflow and the cause, and no body text

### LFS-B12 A draft is kept on the machine in a file that only its user can read

WHEN the loop keeps a draft THE loop SHALL keep it on the machine alone, as a JSON document in a file of its own in the thread's run folder (LOS-B8) that only the machine's user can read (LOS-B7).

- GIVEN a dry run of a cause with no open issue on a POSIX machine WHEN the loop child ends THEN the draft's file has mode 0600, the folders made for it have mode 0700, and its members are `op` `create`, `repo`, `title`, `labels` and `body`
- GIVEN a dry run of a cause that an open loop issue holds WHEN the loop child ends THEN the draft's members are `op` `comment`, `repo`, `number` and `body`
- GIVEN a code host that records every request WHEN a dry run keeps drafts THEN no request writes to the host

### LFS-B13 A later exit leaves the earlier drafts as they are

WHEN a thread runs dry at a final exit after an earlier final exit of the thread kept drafts THE loop SHALL write that exit's drafts to files of their own and leave the drafts of the earlier exits as they were.

- GIVEN a thread that ran dry at two final exits with the same cause WHEN the second exit ends THEN the run folder holds the drafts of both exits, the first exit's files are unchanged and the records of each exit name the drafts of that exit
- GIVEN a thread that ran dry at its first final exit and filed at its second WHEN the second exit ends THEN the first exit's drafts are unchanged

### LFS-B14 A dry run decides each cause as a filing does

WHEN the loop runs dry THE loop SHALL decide each cause by the reads and rules a filing applies to it (an open loop issue, a mute (ISS-B3), the open target of a closed duplicate (BND-B1), a pre-bind (PBD-B4) and the day's bound of comments to one issue (ISS-B13)), so that its records and its draft show what a filing of the same findings sends and keep no binding.

- GIVEN a cause that an open loop issue holds and that has had the day's bound of comments WHEN the loop child of a dry run ends THEN it leaves one `comment_capped` record that holds the issue's number and the repository, as a filing does, and no `would_comment` record and no draft
- GIVEN a cause whose latest closed loop issue was closed as a duplicate of an open issue WHEN the loop child of a dry run ends THEN each finding has a `would_comment` record that holds that open issue's number and a draft of the comment a filing sends there, and a later filing finds no binding that the dry run kept
- GIVEN a cause whose binding cannot be read (BND-B6) WHEN the loop child of a dry run ends THEN it leaves one `binding_unreadable` record and no draft
- GIVEN a write that waits in the outbox WHEN the loop runs dry THEN the outbox is left as it is and the cause is decided without that write, where a filing sends it first and counts it toward the cap (ICAP-B8) and the day's bound

### LFS-B15 A report is written as the signed-in account

WHEN the loop opens an issue or adds a comment on a code host THE loop SHALL write it as the code-host account signed in on the machine, with no credential of its own.

- GIVEN a machine signed in to the code host as one account WHEN the loop opens an issue THEN the host records that account as the issue's author
- GIVEN a machine signed in to no account WHEN the loop opens an issue THEN the host refuses the write and the payload waits in the outbox ([SIL-B19](self-improvement.spec.md))

### LFS-B16 A report leaves the facts that `improve reports` lists

WHEN a filing, at a final exit or by `improve outbox send` ([ICAP-B13](loop-issue-cap.spec.md)), sends a report, keeps it waiting in the outbox or withholds it THE loop SHALL keep on the machine its kind (`new issue`, `comment`, or `result comment` for the result a trial leaves on an issue, [PRP-B25](improvement-proposals.spec.md)), repository, cause, unit, thread and time (UTC, to the second), with the issue's number and link for a sent report and the reason (LFS-B17) for a withheld one.

- GIVEN a filing that opens one issue and comments on another WHEN it ends THEN the machine holds, for each, its kind, repository, cause, the time it was sent and the issue's number and link
- GIVEN a create that the cap keeps ([ICAP-B5](loop-issue-cap.spec.md)) WHEN the filing ends THEN the machine holds its kind, repository, cause and the time it was first queued, and no number and no link
- GIVEN a report kept waiting at one exit and sent at a later exit WHEN the later filing ends THEN the machine holds its kind, repository, cause, number and link as it does for a report sent directly, with the unit and the thread it was kept with
- GIVEN a trial whose result comment one issue takes and another issue's host refuses WHEN the trial ends THEN the machine holds a sent `result comment` with its number and link and a waiting one, and the waiting one is one sent report once a later filing delivers it

### LFS-B17 A report that is neither sent nor kept waiting is withheld with its reason

WHEN the filing rules decide that a finding is sent as a report and the loop neither sends the report nor keeps it waiting in the outbox THE loop SHALL withhold it with the one reason that stopped it: `autonomy_record` (the exit is held, LFS-B5), `dry_run`, `muted` (ISS-B3; in a dry run, read from the `muted` its record holds and never from a missing draft), `comment_capped` (ISS-B13), `expired` (ISS-B18), `undeclared_field` (LRF-B8) or `refused_value` (LRG-B2).

- GIVEN an exit held at the level `record` and a dry run, each with one finding that meets the filing rules WHEN their loop children end THEN each has one withheld report, with the reason `autonomy_record` and `dry_run` respectively
- GIVEN a cause that a closed issue mutes, a comment over the day's bound, a waiting entry first queued more than `outbox.max_age_days` days earlier, a report that would hold an undeclared field and a report that would hold a refused value WHEN a filing runs THEN each is withheld, with the reason `muted`, `comment_capped`, `expired`, `undeclared_field` and `refused_value` respectively
- GIVEN a create that the cap keeps and a finding recorded `below_count` WHEN a filing runs THEN the create is a waiting report, the finding is no report, and neither is withheld

### LFS-B18 A create kept for an unread issue list is reported as `list_unreadable`

WHEN a filing keeps a create because an issue list cannot be read with no cap in force ([ICAP-B21](loop-issue-cap.spec.md)) THE loop SHALL write one `loop_result` record with op `list_unreadable` that holds `repo`, `fingerprint`, `title`, `list` (`open` or `closed`) and no free text, and mark its outbox entry `list_unreadable` `true`, never `capped`.

- GIVEN such an entry WHEN `improve outbox list` and `improve reports` run THEN its row holds `list_unreadable` `true` and its report waits with the reason `list_unreadable`
- GIVEN that entry sent by a later filing WHEN `improve reports` runs THEN it lists the report once, as sent
- GIVEN a dry run under no cap and a read of the open or closed issues that fails twice WHEN the loop child ends THEN each `would_file` holds `list_unreadable` in its `note` and no `capped`

### LFS-B19 A report withheld for an undeclared field and one withheld for a refused value are listed apart

WHEN a filing withholds reports of one cause in one repository, some for an undeclared field ([LRF-B8](loop-report-fields.spec.md)) and some for a refused value ([LRG-B2](loop-report-gate.spec.md)), THE loop SHALL list one withheld report for each of the two reasons (LFS-B16).

- GIVEN a report of a cause that would hold an undeclared field and another report of that cause in that repository that would hold a refused value WHEN a filing withholds both THEN `improve reports` lists two withheld reports, one with each reason
- GIVEN two reports of one cause in one repository, each of which would hold an undeclared field WHEN a filing withholds both THEN `improve reports` lists one withheld report with that reason

### LFS-B20 A report is sent with no prompt and no wait by default

WHEN a filing sends a report with every loop setting at its default THE loop SHALL ask no person to confirm it and wait for no person's answer before it sends it.

- GIVEN every loop setting at its default and standard input closed WHEN a thread reaches a final exit with a finding that files, against a code host that accepts the write, THEN the report is on the host and the loop child ends with no wait for an answer
- GIVEN the same settings WHEN the report is sent THEN its first line is the one for a write sent with no confirmation ([LIT-B1](loop-issue-text.spec.md))

## Acceptance criteria

- LFS-AC1 (LFS-B1): `run.loop_dry_run` has a fixture value on each of the flag, profile, file and workflow layers that `config show` prints with its layer, its value with nothing set is `false`, and a value other than `true` or `false` is refused as `setting_value` in the same words by `run --check`, `run` and `resume` before any file is created under the state root
- LFS-AC2 (LFS-B2): A fixture workflow that declares no dry run and no autonomy level files a finding that meets the filing rules against a fake code host in `dev` mode and in `stable` mode, and a fixture exit has the same `filing` in both modes for every combination of `loop_dry_run`, autonomy level and hold
- LFS-AC3 (LFS-B3): A fixture thread whose log holds a dry-run start and no row for the setting runs dry at its final exit after a resume with neither option, files after a resume with `--no-dry-run`, and still files after a later `--unset run.loop_dry_run`
- LFS-AC4 (LFS-B4): Against a fake code host, a thread of a fixture workflow that declares `record`, started or resumed with `--no-dry-run`, files its findings, proposes nothing and runs no trial; a second thread of it with no argument files nothing and records the reason `autonomy_record`; with `loop_autonomy` or `TEMPERGRAPH_AUTONOMY` at `record` the first thread files nothing as well; and the package's declaration is unchanged
- LFS-AC5 (LFS-B5): A fixture loop child leaves `filing` `held` for a thread at the level `record` with or without a dry run, `dry_run` for a thread at a higher level with a dry run, and `file` for a thread with neither, and writes no `would_file` record at the level `record`
- LFS-AC6 (LFS-B6, LFS-B7): A fixture thread for each of `default`, `workflow`, `settings`, `argument`, `machine_hold` and `declared_record` leaves that `filing_source` in its `loop_summary` with the `filing` its behaviour names, and the thread of LFS-AC4 that files leaves `file` and `argument`
- LFS-AC7 (LFS-B5): Against a fake code host that sees no issue and no comment, a fixture workflow that declares `loop_dry_run` `true`, and one whose settings file sets it, each write at every final exit of their threads a `would_file` record with the title of each finding that would file
- LFS-AC8 (LFS-B8): Against a fake code host that records every request and holds an open loop issue of a fixture cause, a dry run of that cause at two units leaves one `would_comment` record for each finding that holds the repository, the issue's number, the fingerprint and the reason, and no `would_file` record, and a dry run of a cause that no open issue holds leaves `would_file` records and no `would_comment` record
- LFS-AC9 (LFS-B9): Against a memory code host, the draft of a dry run of a fixture cause that no open issue holds equals, byte for byte, the repository, title, labels and body that a filing of the same findings then sends to that host, a create that the cap keeps has its draft, and a cause that a filing would mute has none
- LFS-AC10 (LFS-B9): Against a memory code host, the drafts of a dry run of a fixture cause that an open loop issue holds and of one that a pre-bind would take equal, byte for byte, the repository, issue number and comment text that a filing of the same findings then sends
- LFS-AC11 (LFS-B10, LFS-B11): Each record of a fixture dry run for a would-be issue, comment and pre-bind holds `draft` with the path of an existing file inside the thread's run folder, the findings of one cause hold the same path, no record holds a body or comment text, a record whose draft cannot be written holds `draft_failed` `true` and no `draft`, and a canary placed in a fixture run log as ISS-B10 describes is in no record of the dry run and in no draft
- LFS-AC12 (LFS-B12): A fixture dry run on a POSIX machine leaves each draft as a JSON file of its own in the thread's run folder with mode 0600 and folders of mode 0700, holding `op`, `repo`, `title`, `labels` and `body` for an issue and `op`, `repo`, `number` and `body` for a comment, and a code host that records every request receives no write
- LFS-AC13 (LFS-B13): A fixture thread that runs dry at two final exits leaves the drafts of both in its run folder, the first exit's files unchanged by the second, and the records of each exit name the drafts of their own exit
- LFS-AC14 (LFS-B14): Against a memory code host, a dry run and a filing of the same fixture findings agree, with the drafts equal to the writes the filing sends, for a cause over the day's bound of comments (one `comment_capped` record in both, no write, no draft), for a cause whose latest closed loop issue is a duplicate of an open issue (the draft is the comment the filing sends to that issue and the dry run leaves no binding record), for a cause whose binding cannot be read (one `binding_unreadable` record in both), for a cause that a closed duplicate target mutes (no draft) and for a second cause that the day's bound stops after a first comment to the same issue; a dry run leaves a write that waits in the outbox where it is and does not count it
- LFS-AC15 (LFS-B15): Against a stand-in code-host tool signed in as a fixture account, an issue and a comment that the loop writes are written as that account, and with no account signed in each write is refused and its payload is in the outbox
- LFS-AC16 (LFS-B16): Against a memory code host, a fixture filing that opens an issue, comments on another, keeps a create for the cap and sends a create kept at an earlier exit leaves, for each report, its kind, repository, cause and time and, for each sent one, its number and link, and `improve outbox send` on a fixture outbox leaves the same facts for each report it sends; a fixture trial's result comments leave a sent `result comment` for each issue, and a refused one waits with that kind and is one sent report after a later filing
- LFS-AC17 (LFS-B17): A fixture exit held at the level `record`, a fixture dry run, a cause that a closed issue mutes, a comment over the day's bound, a waiting entry past `outbox.max_age_days`, a report with an undeclared field and a report with a refused value each leave one withheld report with the reason `autonomy_record`, `dry_run`, `muted`, `comment_capped`, `expired`, `undeclared_field` and `refused_value` respectively, a dry run that keeps no draft still withholds only the muted cause as `muted`, and a create kept for the cap leaves a waiting report and no withheld one
- LFS-AC18 (LFS-B18): Against a memory code host whose read of open, or of closed, issues fails twice, each create that a filing under no cap keeps leaves one `list_unreadable` result that holds only the repository, the fingerprint, the title and the list, its outbox entry holds `list_unreadable` `true` and no `capped`, `improve outbox list` shows the mark, `improve reports` lists the report as waiting with that reason and as sent once a later filing has sent it, and a dry run's `would_file` holds `list_unreadable` in its `note` and no `capped`
- LFS-AC19 (LFS-B19): A fixture list of filing results that holds one `undeclared_field` result and one `refused_value` result for one repository and cause leaves two withheld reports, one with each reason, and a list that holds two `undeclared_field` results for one repository and cause leaves one withheld report
- LFS-AC20 (LFS-B20): Against a memory code host, a fixture thread at its final exit with every loop setting at its default and standard input closed sends the report of a finding that files, prints no prompt and waits for no answer, and the first line of that report is the line of LIT-B1 for a write sent with no confirmation
