# Defects found after a run passed

## Purpose

A run can pass every gate and a later review still finds a defect in what it delivered. This capability records such a defect against the finished thread with no model call: its unit, the criterion that should have caught it, a kind, a severity, whether a program could have decided it, the commit that fixed it, and who wrote it, taken from the caller's provenance. A record is only appended, one is withdrawn by a second, many are imported from a file, and a free-text note stays on the machine. The loop reads each record as a finding of its thread, so that what reviews keep finding reaches the backlog, the cause analysis, the filing rules and the follow-up of a fix, and a person reads the records per finished run and per criterion, a person's and an agent's apart. The verbs are the record verb (one record, or many from a file), the withdraw verb and the reading verb (the records of a thread, or a workflow's table of criteria); the command reference names them. Reviewers of finished runs and the owners of workflows whose gates let a defect through depend on it.

## Depends on

- `caller-provenance.spec.md`: caller kinds, and a call with no signal is never a person (PRV-B8, PRV-B11)
- `cause-analysis.spec.md`: a cluster of the backlog is analysed (CAN-B3)
- `contracts.spec.md`: exit codes (CON-B13)
- `engine-cli.spec.md`: a mutating verb classifies its caller once (CLI-B16)
- `filed-finding-recurrence.spec.md`: the fix of a fingerprint, the runs and the sightings since it (FFR-B1, FFR-B4, FFR-B11, FFR-B12)
- `improvement-data.spec.md`: a record kind of its own (IMD-B8), a correction as a new record (IMD-B13), the loop report and its figures (IMD-B22, IMD-B27, IMD-B29), parameter records (IMD-B23)
- `improvement-proposals.spec.md`: clusters and the ranked backlog (PRP-B12)
- `loop-held-findings.spec.md`: a finding that one run saw is held (HLF-B1)
- `loop-issue-text.spec.md`: what an issue's text may show (LIT-B3)
- `loop-issues.spec.md`: one issue for each cause (ISS-B7)
- `loop-report-fields.spec.md`: the types that admit a value into a report (LRF-B3, LRF-B4, LRF-B9)
- `promotion-check.spec.md`: real runs (PRO-B12)
- `run-state-on-a-branch.spec.md`: what a carried thread holds (CAR-B7)
- `security.spec.md`: the publish boundary is a file boundary (SEC-B9)
- `self-improvement.spec.md`: the loop and its tickets (SIL-B1), final exits (SIL-B9), fault sides (SIL-B11), the pattern rule (SIL-B3), the escape finding (SIL-B33)
- `subworkflow-unit.spec.md`: what the loop learns from a child's unit is the child workflow's (SWF-B9)
- Outside: git's full commit id, 40 or 64 lowercase hexadecimal digits

## Does not own

- Reading a pull request for the reviews it holds, and the escape finding made from it: `pull-request-read.spec.md`
- What an issue holds, and one issue for each cause: `loop-issues.spec.md`
- Which findings the loop holds back and the reason words of a hold: `loop-held-findings.spec.md`
- The fix of a filed finding and the list of filed findings: `filed-finding-recurrence.spec.md`
- The label of a judge's grade and the grade of a judge: `feedback-and-judge-reliability.spec.md`

## Behaviours

### PPD-B1 A defect found after a pass is recorded against a finished thread

WHEN a caller gives a finished thread, one of its units, a criterion id or `none`, a kind, a severity, whether a program could have decided it and, optionally, the commit that fixed it THE engine CLI SHALL append one record that holds those ids and words, its writer (PPD-B4), the time and its own id, as a record kind of its own with `schema_version` ([IMD-B8](improvement-data.spec.md)), and start no model session.

- GIVEN a finished thread whose workflow version declares unit `a` and criterion `c1` WHEN a record names them with valid words THEN the store holds one more record that holds them and no session started
- GIVEN the call `improve defect <thread> --unit <unit> --criterion <id> --kind <kind> --severity <severity> --decidable <yes|partly|no> [--fix-commit <commit>] [--note <text>]` WHEN it runs THEN one record holds the unit, criterion, kind, severity, decidability and commit it names
- GIVEN the criterion `none` and no commit WHEN a record is given THEN it is stored with no criterion and no commit

### PPD-B2 Kind, severity and decidability come from closed lists

WHEN a record is given THE engine CLI SHALL accept as its kind only `built_defect`, `trust_boundary`, `test_not_proving`, `assertion_weakened`, `document_gap`, `check_not_run`, `stray_file` or `task_text_fault`, as its severity only `blocked_merge`, `fixed_before_merge` or `noted`, and as whether a program could have decided it only `yes`, `partly` or `no`.

- GIVEN the kind `stray_file`, the severity `noted` and the decidability `partly` WHEN a record is given THEN it is stored
- GIVEN the kind `typo` WHEN a record is given THEN it is refused and nothing is written (PPD-B3)

### PPD-B3 What the engine cannot match is refused before any write

WHEN a word is outside its list, the thread is no finished one of the state root (its latest segment ended, not in a pause), the thread argument and `--thread` differ, the unit is not one of the thread's workflow version, the criterion is neither `none` nor one it declares, or the commit is not a full commit id THE engine CLI SHALL refuse with exit 2 ([CON-B13](contracts.spec.md)) before any write, naming the option, or both that differ, and printing no value.

- GIVEN a thread that paused at its last exit (exit 3, [SIL-B9](self-improvement.spec.md)) WHEN a record names it THEN the verb exits 2 naming the thread option and the store is unchanged
- GIVEN a criterion id that the thread's workflow version does not declare WHEN a record names it THEN the verb exits 2 naming the criterion option, the id is in no line printed and the store is unchanged
- GIVEN the unit `outcome` and the criterion `none` WHEN a record names them THEN it is stored

### PPD-B4 The writer comes from the caller's provenance

WHEN a record is written THE engine CLI SHALL classify its caller once before any write ([CLI-B16](engine-cli.spec.md)) and record the writer as `person` when the caller's kind is `person` and as `agent` for every other kind, never from an argument, so that a call with no signal is never a person ([PRV-B8, PRV-B11](caller-provenance.spec.md)).

- GIVEN a person who types the verb in a plain shell WHEN a record is written THEN its writer is `person`
- GIVEN a Claude Code tool child that calls the verb WHEN a record is written THEN its writer is `agent`
- GIVEN a detached script with no signal WHEN a record is written THEN its writer is `agent` and its caller block says `unknown`

### PPD-B5 Records are only appended

WHEN a record is written or withdrawn THE engine CLI SHALL append to the store and leave every line already in it as it was.

- GIVEN a store with records WHEN another record is written THEN the lines already there are unchanged, byte for byte
- GIVEN a store with a record WHEN it is withdrawn THEN its line is unchanged and a line that names it follows

### PPD-B6 A record is withdrawn by a second record

WHEN a caller withdraws a record by its id THE engine CLI SHALL append a withdrawal that names it, so that the record stays in the store and in the listing of its thread marked withdrawn ([IMD-B13](improvement-data.spec.md)), and refuse with exit 2 an id that names no record or a record already withdrawn.

- GIVEN a record WHEN it is withdrawn THEN the listing of its thread shows it marked withdrawn and the store holds the withdrawal after it
- GIVEN a record already withdrawn WHEN it is withdrawn a second time THEN the verb exits 2 and the store is unchanged

### PPD-B7 A note stays on the machine and out of every finding and report

WHEN a record is given a free-text note THE engine CLI SHALL keep the note in a local file of the state root outside every thread's own folder, print it only in the listing of the thread's records, and put it in no finding, issue, issue comment, pull-request text, report sent upstream, cluster name, aggregate record or file of a carried thread ([SEC-B9](security.spec.md), [CAR-B7](run-state-on-a-branch.spec.md)).

- GIVEN a note that holds a canary word WHEN the record is stored, its finding is filed to a fake code host and the backlog is listed THEN the canary is in the listing of the thread's records and in no issue, comment, report, finding, cluster name or aggregate row
- GIVEN that thread carried and pushed WHEN the state commit is read THEN it holds no canary
- GIVEN a record given no note WHEN its thread is listed THEN it shows none

### PPD-B8 A file of records is checked whole before any is written

WHEN a file of records is imported, one JSON object on each line with the members `thread`, `unit`, `criterion`, `kind`, `severity`, `decidable` and, optionally, `fix_commit` and `note`, THE engine CLI SHALL check every line before it writes any and, when a line fails a check of PPD-B2 or PPD-B3, refuse the whole file with exit 2, naming the number of the line, and write nothing.

- GIVEN a file of three lines whose second names a criterion that its thread's workflow version does not declare WHEN it is imported THEN the verb exits 2 naming line 2 and the store is unchanged
- GIVEN a file of three valid lines WHEN it is imported THEN the store holds three more records, each with the writer of that call

### PPD-B9 A second import adds nothing

WHEN a file is imported whose lines match records already in the store, a withdrawn record counting, THE engine CLI SHALL add only the lines beyond the number of records that match them, a match being the same thread, unit, criterion, kind, severity, decidability and fix commit, the note not compared, so that a second import of the same file adds nothing.

- GIVEN a file imported once WHEN it is imported a second time THEN no record is added and the store is unchanged
- GIVEN a file of two identical lines WHEN it is imported twice THEN the store holds two records
- GIVEN a record that was imported and then withdrawn WHEN the same file is imported a second time THEN no record is added

### PPD-B10 The records of a thread are listed with their notes

WHEN the reading verb is given a thread THE engine CLI SHALL print, read-only, each record that names it, oldest first, with its id, unit, criterion, kind, severity, decidability, writer, fix commit, time, a mark when withdrawn and its note, in text or, with `--json`, as one document that holds `schema_version`, `count`, `writer` and `records`, with the counts of `person` and `agent` records apart, a withdrawn one counting, in the text too.

- GIVEN a thread with two records, a person's withdrawn and then an agent's WHEN it is listed THEN both show, the first marked withdrawn, `count` is 2 and `writer` holds `person` 1 and `agent` 1 with `--json`
- GIVEN a thread with no record WHEN it is listed THEN the output says 0 records, 0 of each writer, and lists none
- GIVEN a thread whose run folder was removed and that records name WHEN it is listed THEN its records show, as the table counts them

### PPD-B11 The criteria are tabled, the largest first

WHEN the reading verb is given a workflow THE engine CLI SHALL print, read-only, one row for each criterion id, `none` included, that a record of the workflow not withdrawn names, ordered by the number of those records, the most first and a tie by criterion id, each row with the counts by severity, by decidability and by writer, `person` and `agent` apart, whether or not the record's thread is still in the state root.

- GIVEN `c1` named by three records and `c2` by one WHEN the table is printed THEN `c1` comes first with 3 and `c2` follows with 1
- GIVEN two records of `c1`, a person's with severity `noted` and an agent's with `blocked_merge` WHEN the table is printed THEN the row of `c1` shows `person` 1, `agent` 1, `noted` 1 and `blocked_merge` 1
- GIVEN a withdrawn record of `c2` and a record of `c3` whose thread was removed WHEN the table is printed THEN `c2` is not counted and `c3` is

### PPD-B12 Records per finished run stand beside the report's figures

WHEN `report --loop` runs THE engine SHALL print for each workflow, beside its other figures ([IMD-B22](improvement-data.spec.md)), the number of its real runs ([PRO-B12](promotion-check.spec.md)) that finished inside the window, the number of records not withdrawn that name one of them and their quotient, with the counts of `person` and `agent` records, and `not enough runs` in place of the quotient when no real run finished inside it ([IMD-B27](improvement-data.spec.md)).

- GIVEN 40 real runs finished inside the window and 12 records not withdrawn that name them, 7 a person's WHEN `report --loop --json` runs THEN the workflow's figure holds `value` 0.3, 12 records, 7 `person`, 5 `agent`, 40 runs and `not_derived` null ([IMD-B29](improvement-data.spec.md))
- GIVEN no real run finished inside the window WHEN `report --loop --json` runs THEN the figure holds `value` null and `not_derived` `not enough runs`
- GIVEN a record that names a run finished before the window WHEN `report --loop` runs THEN it is not counted

### PPD-B13 The counts ask no host and start no session

WHEN the reading verb runs or `report --loop` counts records THE engine SHALL make no request to a code host, start no session and leave the state root unchanged.

- GIVEN a fixture state root with records and a code host that raises on any call WHEN each form of the reading verb runs, with and without `--json`, THEN the host received no call, no session started and the state root's hash is unchanged
- GIVEN the same state root WHEN `report --loop` runs THEN the same holds

### PPD-B14 The counts come within five seconds

WHEN the table of criteria, the listing of a thread or the per-run figure is computed on a state root of 600 finished runs and 400 records THE engine SHALL finish each of them within 5 seconds.

- GIVEN such a state root WHEN each of the three runs THEN each ends within 5 seconds

### PPD-B15 A record makes one finding of class fault

WHEN a record is stored THE engine SHALL make for it, with no model call, one finding of class `fault` on the workflow's side ([SIL-B11](self-improvement.spec.md)) that every reader of its thread's findings reads, naming the record's thread, unit and writer and holding a cause code that names its kind and its criterion id, `none` when it names none.

- GIVEN a record of thread `t`, unit `a`, kind `stray_file` and criterion `c1` WHEN it is stored THEN the findings of `t` hold one finding of class `fault` on unit `a` whose cause code names `stray_file` and `c1` and whose thread is `t`, and no session started
- GIVEN a record that names no criterion WHEN it is stored THEN its cause code names `none`
- GIVEN a record whose thread has been removed from the state root WHEN the findings are read THEN none is read for it

### PPD-B16 The fingerprint names the workflow, the kind and the criterion

WHEN the finding of a record is made THE engine SHALL give it a fingerprint that depends on the workflow the finding is of (PPD-B25), the kind and the criterion alone, so that records that agree in the three share it on any thread and unit and records that differ in one of them do not.

- GIVEN records of one workflow with kind `stray_file` and criterion `c1` on threads `t1` and `t2` and units `a` and `b` WHEN their findings are made THEN their fingerprints are equal
- GIVEN records that differ only in kind, only in criterion (`c1` and `none`) or only in workflow WHEN their findings are made THEN each pair has two fingerprints

### PPD-B17 A finding of a record is told apart from an escape

WHEN a listing shows a finding made from a record THE engine SHALL show it with a cause code and a lens that no finding read from a pull request holds ([SIL-B33](self-improvement.spec.md)), so that the two are told apart in every listing.

- GIVEN a thread that holds an escape finding and the finding of a record WHEN its findings are read THEN the two differ in cause code and lens, and `improve backlog` lists them as two clusters

### PPD-B18 A withdrawn record has no finding

WHEN a record is withdrawn THE engine SHALL read no finding for it from then on, and leave the findings of the thread's other records and every issue already filed as they are.

- GIVEN a record and its finding, held by no other finding WHEN the record is withdrawn THEN the findings of its thread hold none for it and `improve backlog` lists no cluster of its fingerprint
- GIVEN an issue filed for its fingerprint WHEN the record is withdrawn THEN the issue is not closed, edited or commented

### PPD-B19 The backlog lists a record's finding at its first sighting

WHEN `improve backlog` lists the clusters of a workflow THE engine CLI SHALL list a cluster that holds the finding of each record not withdrawn, though one thread alone holds it ([PRP-B12](improvement-proposals.spec.md)).

- GIVEN one record of one thread WHEN `improve backlog` runs THEN a cluster holds its fingerprint and says 1 run
- GIVEN a second thread's record of the same workflow, unit, kind and criterion WHEN `improve backlog` runs THEN one cluster holds the two findings and says 2 runs
- GIVEN that cluster WHEN `improve analyse` names it THEN it is not refused as unknown ([CAN-B3](cause-analysis.spec.md))

### PPD-B20 The loop decides a record's finding by the rules of any fault finding

WHEN a record is stored and `TEMPERGRAPH_LOOP` is not `off` THE loop SHALL decide its finding in a pass of its own, as it decides the findings of a final exit ([SIL-B1](self-improvement.spec.md)), with no model session and by the rules for any finding of class `fault` ([SIL-B3](self-improvement.spec.md), [HLF-B1](loop-held-findings.spec.md), [ISS-B7](loop-issues.spec.md)), so that it files, comments, is held or is only recorded as they say.

- GIVEN a person's record on one thread and none of its fingerprint on another WHEN the loop decides it THEN the finding is held `one_run` and no issue opens
- GIVEN a person's record on a second thread of the same workflow, kind and criterion inside `pattern_rule.window_days` WHEN the loop decides it THEN one issue opens for the fingerprint
- GIVEN `TEMPERGRAPH_LOOP` set to `off` WHEN a record is stored THEN the loop decides nothing

### PPD-B21 An agent's records follow the rules of a person's unless the switch is off

WHEN the loop decides a finding made from a record whose writer is `agent` THE loop SHALL decide it as PPD-B20 says while the parameter `defects.agent_may_file` is 1, its default with the provenance `owner_decision` ([IMD-B23](improvement-data.spec.md)), and file nothing for it and record it with the reason `agent_record` when the parameter is 0.

- GIVEN agents' records on two threads and the parameter at its default WHEN the loop decides them THEN the first is held `one_run` and the second opens one issue, as a person's records do
- GIVEN the same records and the parameter at 0 WHEN the loop decides them THEN each finding is recorded `agent_record`, no issue opens and `improve backlog` lists their cluster
- GIVEN a person's record and the parameter at 0 WHEN the loop decides it THEN the parameter has no part in the decision

### PPD-B22 The backlog shows the two writers apart

WHEN `improve backlog` lists a cluster that holds the finding of a record THE engine CLI SHALL show the number of its records' findings that are a person's and the number that are an agent's, apart.

- GIVEN a cluster of one person's and two agents' records WHEN the backlog is listed THEN it shows `person` 1 and `agent` 2
- GIVEN a cluster that holds no record's finding WHEN the backlog is listed THEN it shows neither count

### PPD-B23 A finding takes its run's time and version

WHEN the finding of a record is made THE engine SHALL give it the time the recorded thread last ended and the workflow version that thread ran, while the record keeps the time it was written.

- GIVEN a fix recorded after a run ended WHEN a record about that run is written after the fix THEN it is no sighting since the fix
- GIVEN a run that ended after the fix WHEN a record about it is written THEN it is a sighting since the fix

### PPD-B24 A report names the kind and the criterion

WHEN the loop shows the cause of a record's finding THE loop SHALL show its kind as a word of PPD-B2 and its criterion as `none` or as the rule for an id admits it, each part admitted by a type of its own ([LRF-B3, LRF-B4, LRF-B9](loop-report-fields.spec.md), [LIT-B3](loop-issue-text.spec.md)).

- GIVEN a record of kind `stray_file` and a declared criterion WHEN its issue is filed THEN the title and the text show both
- GIVEN a criterion that nothing declares WHEN the issue is filed THEN the kind shows, a fixed word stands for the criterion and the id is in no title or text

### PPD-B25 A record on a child's unit is the child's finding

WHEN a record names a unit of a sub-workflow THE engine SHALL make its finding a finding of the child workflow that names the parent ([SWF-B9](subworkflow-unit.spec.md)), filed to the child's repository and never the parent's, while the thread's listing, the parent's table and its per-run figure still count the record.

- GIVEN a parent and a child that declare different repositories WHEN the loop files records on the child's unit THEN the issue opens in the child's repository under the child's name and none in the parent's
- GIVEN such a record WHEN the thread is listed and the parent's table is printed THEN both count it

### PPD-B26 An issue says who wrote the records that led to it

WHEN an issue is filed from the findings of records THE loop SHALL show in its summary, by a closed word of its own type, `person` or `agent` for the writer of the records that led to the filing, and show it in no title ([LRF-B4](loop-report-fields.spec.md), [LIT-B3](loop-issue-text.spec.md)).

- GIVEN a person's record on one thread and an agent's on a second WHEN the second leads to the issue THEN its summary says `agent` and its title says neither word
- GIVEN the same two records with the person's second WHEN the issue is filed THEN its summary says `person`

### PPD-B27 A finding of a record is not lost

WHEN a record is written while a pass of the loop or a review writes the findings of the same thread THE engine SHALL keep the finding of the record and the findings of the other writer, and WHEN a record is in the store with no finding THE engine SHALL give it its finding at the next write or import that names its thread, unless the record was withdrawn.

- GIVEN a record in the store with no finding and a withdrawn record in the store with none WHEN a second import of its thread runs THEN the first has its finding and the second has none
- GIVEN a pass that appends findings to a thread while records of it are written WHEN both end THEN every finding of both is in the document

### PPD-B28 One start of the loop for an import

WHEN a file of records of several threads is imported THE engine CLI SHALL give the loop one start for the whole import and not one for each thread.

- GIVEN an import of records of three threads in the detached mode WHEN it ends THEN the loop was started once

## Acceptance criteria

- PPD-AC1 (PPD-B1, PPD-B2, PPD-B3): On a fixture state root with a finished thread, one call of the record verb stores one record that holds the ids and words given and starts no session, and each of a word outside its list, a thread that is unknown, paused or running again, a unit or a criterion that the thread's workflow version does not declare and a commit that is not a full commit id exits 2, names the option, prints none of the values and leaves the store unchanged, as does a thread argument and a `--thread` that name different threads, naming both
- PPD-AC2 (PPD-B4): A record written by a fixture caller classified `person` holds the writer `person`, one written by a caller classified `agent`, `pipeline` or `unknown` holds `agent`, and the record verb has no option that sets the writer
- PPD-AC3 (PPD-B5, PPD-B6): After each write and each withdrawal on a fixture store the lines already there are unchanged, byte for byte, a withdrawn record is listed marked withdrawn, and a withdrawal of an id that no record holds or of a record already withdrawn exits 2 and leaves the store unchanged
- PPD-AC4 (PPD-B7): A canary planted in a note is in the listing of its thread's records and in no finding, issue body, comment, report to a fake code host, cluster name, `report --loop` line or aggregate row, and in no file of the state commit made when the thread is carried and pushed
- PPD-AC5 (PPD-B8, PPD-B9): A fixture file with a bad line exits 2 naming its number and writes nothing, a valid file adds its records with the writer of the call, a second import of the same file adds none, a file of two identical lines adds two once, and a record withdrawn after its import is not added by a second import
- PPD-AC6 (PPD-B10, PPD-B11): On fixture records the listing of a thread shows each record oldest first with a mark on a withdrawn one and the counts of `person` and `agent` records, and the table of a workflow lists each criterion, `none` included, with the most records first and a tie by id and with the counts by severity, decidability and writer, leaving out a withdrawn record and counting one whose thread was removed, and the listing of a thread whose folder was removed shows its records
- PPD-AC7 (PPD-B12, PPD-B13, PPD-B14): `report --loop` on fixture runs and records prints the quotient with its counts and the two writers' counts, in JSON with `value` and `not_derived`, and prints `not enough runs` when no real run finished inside the window; with the reading verb it makes no host call, starts no session and leaves the state root unchanged; and the table, the listing and the figure each end within 5 seconds on 600 finished runs and 400 records
- PPD-AC8 (PPD-B15, PPD-B16, PPD-B17, PPD-B18): A fixture record gives its thread one finding of class `fault` that holds its cause code, unit and thread and starts no session, records of one workflow, kind and criterion on two threads share a fingerprint and records that differ in one of the three do not, an escape finding of the same thread differs in cause code and lens, and a withdrawn record gives none
- PPD-AC9 (PPD-B19, PPD-B22): `improve backlog` on fixture records lists a cluster for a record of one thread and one cluster of two runs for two threads' records of one workflow, unit, kind and criterion, each cluster of records showing the counts of `person` and `agent` apart, and `improve analyse` with a stand-in executor is not refused for that cluster
- PPD-AC10 (PPD-B15, PPD-B16, PPD-B23): `improve fix` naming the fingerprint of a fixture record's finding records the fix, and once an issue is filed for the fingerprint `improve filed` shows its runs since the fix and one sighting since it for a record of another real run that ended after the fix, with no sighting for a record about a run that ended before it ([FFR-B1, FFR-B4, FFR-B11, FFR-B12](filed-finding-recurrence.spec.md))
- PPD-AC11 (PPD-B20, PPD-B21): Against a fake code host and a stand-in executor that fails on any call, a person's record is held `one_run` and a second thread's record of its fingerprint opens one issue, `TEMPERGRAPH_LOOP` set to `off` decides nothing, an agent's records are decided the same way while `defects.agent_may_file` is at its default 1, are recorded `agent_record` and open no issue at 0, and `report --loop` lists the parameter with its provenance
- PPD-AC12 (PPD-B24): The title and the text of an issue filed for a fixture record to a fake code host show its kind and its declared criterion, records of two kinds give two different titles, and a criterion that nothing declares is in neither, a fixed word standing for it
- PPD-AC13 (PPD-B25): A record on a fixture child's unit gives a finding of the child workflow that names the parent, and the loop files it to the child's repository under the child's name and files nothing to the parent's
- PPD-AC14 (PPD-B26): The text of an issue filed for fixture records to a fake code host says in one line which of `person` and `agent` wrote the record that led to it, and its title names neither
- PPD-AC15 (PPD-B27, PPD-B28): With a record whose store line was written and whose finding was not, a second import or another record of its thread gives it its finding again and a withdrawn record gets none, a pass of the loop that writes findings of the thread meanwhile loses none, and an import of records of many threads gives the loop one start
