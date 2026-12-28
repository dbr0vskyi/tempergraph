# Pre-binding of a cause to an open issue

## Purpose

When the findings of a cause would open a new issue and exactly one open issue that the loop did not open holds the `tempergraph:bind=` line that names the cause, the loop adds its "seen again" comment to that issue instead: a pre-bind. A new issue lists the issues, pull requests and earlier proposals that share a field with the cause and are never written on. This spec states how they are read, which of them are candidates (by token, by line or by shared field), when a cause is pre-bound, what its comment, its records and a new issue say, and how a failed search and a dry run behave. An open loop issue of the cause, a binding by a closed duplicate and a mute decide before it, and no pre-bind decides a later filing: each decides from the open issues it reads. Maintainers who file their own issues and the people who triage the loop's issues depend on it.

## Depends on

- `cause-bindings.spec.md`: a cause bound to a target by a closed duplicate (BND-B1), the sentences about such causes in a running comment (BND-B4), the REST read of the comments of one issue (BND-B12), the class of an author (BND-B14), the comment that is not a person's (BND-B15)
- `loop-filing-state.spec.md`: the draft a dry run keeps of a pre-bind's comment and the field that names it (LFS-B9, LFS-B10)
- `loop-issue-text.spec.md`: the line every text of the loop begins with (LIT-B1)
- `loop-limits.spec.md`: the count of related items is a run setting with no default (LLIM-B1)
- `loop-issues.spec.md`: the loop's label (ISS-B1), the body sections (ISS-B2), the mute (ISS-B3), the label list (ISS-B9), the run-log excerpt with no free text (ISS-B10)
- `loop-seen-again-comment.spec.md`: the running comment of an issue (SAC-B1, SAC-B2)
- `loop-event-reports.spec.md`: the events of a finding (OEV-B1); the questions that route a finding, in their order (OEV-B15)
- `filed-finding-recurrence.spec.md`: the fix recorded for a fingerprint (FFR-B1)
- `post-pass-defect-records.spec.md`: the fix commit of a defect record (PPD-B1)
- `security.spec.md`: sanctioned launch sites of the code host client (SEC-B7)
- `self-improvement.spec.md`: the dry run (SIL-B6), the criterion id of a cause (SIL-B12), a payload the code host refused waits in the outbox (SIL-B19)
- Outside: the code host's REST interface for the open issues of a repository and the comments of an issue

## Does not own

- The order of the questions that route a finding: `loop-event-reports.spec.md`
- The reads of the comments of one issue and of one issue by its number, and the class of a comment's author: `cause-bindings.spec.md`
- The sections of a "seen again" comment and the sections of a new issue's body: `loop-issues.spec.md`
- Whether a thread runs dry, the words the loop child's summary keeps for it, and where a dry run keeps its drafts: `loop-filing-state.spec.md`
- Keeping a payload the code host refused and delivering it with the next filing: `self-improvement.spec.md`

## Behaviours

### PBD-B1 The open issues without the loop's label are read through REST

WHEN the loop needs the open issues of a repository that carry no loop label (ISS-B1) THE loop SHALL read every page of the repository's open issues through the code host's REST interface, once per repository in one filing, with no search and no GraphQL request, leave out pull requests and the issues with the loop's label, and give each issue's number, title, body, author's kind (BND-B14) and number of comments.

- GIVEN a repository whose open issues fill three pages, some carrying the loop's label, and a pull request WHEN a filing of two causes needs them THEN every page is read once, no search and no GraphQL request is made, and the answer holds the issues without the loop's label, each with its number, title, body, author kind and comment count
- GIVEN a repository that is not `owner/name` WHEN the open issues are read THEN no request is made and the read fails (SEC-B7)

### PBD-B2 An open issue is a candidate by token

WHEN a finding would file, THE loop SHALL take as a candidate by token each open issue of the repository it would file to that is no pull request, carries no loop label and holds the cause code (the cause before its first `:`) or the criterion id of the cause (SIL-B12), or for a cause that names a review category (`review_repeat:<category>`, `artifact_observation:<category>`) that category alone, as a whole token, with no letter, digit, `_` or `-` directly before or after it and in the same letter case, in its title or body, unless it holds two or more different cause codes.

- GIVEN a cause `judge_blocked:c1` and open issues whose bodies hold `c1`, `judge_blocked` and `c10` WHEN a finding of the cause would file THEN the first two are candidates by token and the third is not
- GIVEN a cause `review_repeat:tool_thrash` and open issues whose bodies hold `tool_thrash` and `review_repeat` WHEN a finding of the cause would file THEN the first is a candidate by token and the second is not
- GIVEN an open issue filed by a bot account that holds `judge_blocked`, one that also holds `check_fail`, one that carries the loop's label, and a pull request, each holding `judge_blocked` WHEN a finding of that cause would file THEN only the first is a candidate by token

### PBD-B3 An open issue is a candidate by line

WHEN a finding would file, THE loop SHALL take as a candidate by line each open issue of the repository it would file to that is no pull request, carries no loop label and holds, as a line of its own, `tempergraph:bind=<workflow>/<cause code>` for the finding's workflow and cause code (`<cause code>:<category>` for a cause that names a review category), in its body or in a comment of a person (BND-B15) that is read, as BND-B12 says, only when the issue is a candidate by token or its body holds the text `tempergraph:bind=`.

- GIVEN an open issue that holds two cause codes and, in its body, the line `tempergraph:bind=<workflow>/<cause code>` of a finding that would file WHEN the finding would file THEN the issue is a candidate by line
- GIVEN two open issues that hold the cause code and, in a comment by a collaborator on the second, that line WHEN a finding would file THEN only the second is a candidate by line
- GIVEN an open issue that holds the cause code and whose only bind line is in a comment that starts with the marker line, and an open issue with no token of the cause and no `tempergraph:bind=` in its body whose comment holds the line WHEN a finding would file THEN neither is a candidate by line and the comments of the second are not read

### PBD-B4 A cause goes to the one open issue that is its candidate by line

WHEN a report reaches the person's-issue question ([OEV-B15](loop-event-reports.spec.md)) and exactly one open issue is a candidate by line (PBD-B3) THE loop SHALL open no issue and write the sighting on that issue's running comment (SAC-B1, SAC-B2).

- GIVEN an open issue with no loop label, filed by a bot account, that holds the line `tempergraph:bind=` of the cause, and no loop issue of the cause WHEN the cause files at two units THEN no issue opens and that issue gets one comment
- GIVEN two open issues that hold the bind line of the cause WHEN the cause files THEN neither gets a comment and a new issue opens

### PBD-B17 The comment says which causes a bind line sent there

WHEN the loop writes a running comment that holds a cause that a bind line sent there (PBD-B4) THE loop SHALL write below the line of LIT-B1, after the sentences of BND-B4, one sentence that says it comes from tempergraph's improvement loop and names each such cause with its workflow and units, with no free text of the run (ISS-B10).

- GIVEN a cause that files at two units on the one open issue that holds its bind line, and a run record that holds a canary in free text WHEN the comment is read THEN its first line is the line of LIT-B1, a sentence after it says it comes from the improvement loop and names the workflow, the cause and both units, and the canary is not in it
- GIVEN that comment WHEN a sighting of another cause rewrites it THEN that sentence is unchanged

### PBD-B5 A pre-bind is recorded

WHEN PBD-B4 applies to a cause THE loop SHALL write one `loop_result` record with op `prebound` that holds the cause key, the issue's number and the rule `line`, and no text.

- GIVEN a cause sent to an open issue by its line WHEN it files THEN there is one `prebound` record, holding its cause key, the issue's number and `line`, and no text

### PBD-B6 A pre-bind decides no later filing

WHEN a cause that went to an open issue by its line files at a later filing THE loop SHALL answer its person's-issue question from the open issues it reads then alone, taking nothing from the earlier pre-bind.

- GIVEN a cause pre-bound to one open issue by its line and, since then, a second open issue that holds the same line WHEN the cause files at the next exit THEN no comment is added and a new issue opens whose `## Possibly related` lists both numbers
- GIVEN a cause pre-bound to an open issue that a person has since closed WHEN the cause files at the next exit THEN that issue gets no comment and a new issue opens

### PBD-B7 A new issue lists the candidates it leaves

WHEN a report reaches the new-issue question (OEV-B15) THE loop SHALL list under `## Possibly related` in its new issue (ISS-B2) its candidates (PBD-B3, PBD-B11), all of them or the first `loop_related_max` ([LLIM-B1](loop-limits.spec.md)) where that is given, in the order of PBD-B13, each as `#<n>` or a proposal id with its kind of source and the names of the shared fields and no other word of it, and record all of them, with those names, in `related` of its `issue_filed` record.

- GIVEN seven issues whose titles hold a canary word and whose bodies hold the failing criterion WHEN the cause files THEN `## Possibly related` lists the seven numbers with the shared field, the canary is in no part of the issue, and `related` holds the seven
- GIVEN one open issue that holds only the cause code and no bind line WHEN the cause files THEN a new issue opens with no `## Possibly related` and that issue gets no comment
- GIVEN no candidate and every source read WHEN the cause files THEN the new issue has no `## Possibly related` and `related` holds none

### PBD-B8 A failed search for candidates does not stop the filing

WHEN the read of the open issues without the loop's label (PBD-B1), or of the comments that PBD-B3 reads, fails twice for a report that reaches the person's-issue question (OEV-B15) THE loop SHALL file it with no pre-bind, listing the candidates of the sources it could read (PBD-B7), with the note `prebind_search_failed` on the records of its filing or, in a dry run, on its `would_file` records.

- GIVEN a code host whose read of the open issues fails twice and an open issue that holds the cause code WHEN the cause files THEN a new issue opens whose `issue_filed` record carries the note `prebind_search_failed` and no comment is added
- GIVEN that read failing once WHEN the cause files THEN the read is retried and the open issue gets the comment

### PBD-B9 A dry run shows the pre-bind

WHEN the loop runs dry (SIL-B6) and PBD-B4 would send a cause's findings to an open issue THE loop SHALL write one `loop_result` record with op `would_bind` that holds the cause key, the issue's number, the rule `line`, and the path of the draft of its comment (LFS-B9, LFS-B10), in place of the `would_file` records of those findings.

- GIVEN a dry run, a cause with an open issue that holds its bind line and a second cause with no candidate WHEN the loop child ends THEN the first cause has one `would_bind` record that holds the cause key, the issue's number, `line` and the path of its draft, and no `would_file` record, and the second has its `would_file` records

### PBD-B10 A dry run reads the issues and writes nothing

WHEN the loop runs dry THE loop SHALL read the open loop issues (ISS-B9), the closed loop issues of a cause that no open loop issue holds (ISS-B3), the comments and the target of a closing comment (BND-B1), the other issues and pull requests (PBD-B1, PBD-B15) and the comments of PBD-B3 as a filing does, and write nothing to the code host and keep no binding (LFS-B14).

- GIVEN a dry run and a repository with an open issue that holds the cause code WHEN the loop child ends THEN the code host has been asked for the open loop issues, the closed loop issues, the other open issues and the comments of the candidates, and no issue, comment, label or reopen has been sent to it
- GIVEN a dry run of a cause whose latest closed loop issue was closed as a duplicate of an open issue WHEN the loop child ends THEN the code host has been asked for that issue's comments and the target, and no file of bindings has been written

### PBD-B11 Candidates share a field with the cause

WHEN a new issue would be opened for a cause THE loop SHALL take as a candidate each open or closed issue of the repository, the loop's own and others, each open pull request and each earlier proposal that shares a criterion, check id or standard that the finding holds or its cause names, the unit, an event or the commit of a recorded fix with the finding, and none that shares only the cause code or a word of it.

- GIVEN a closed issue that a person wrote holding the failing criterion, and an open pull request that holds the commit of a recorded fix of the fingerprint WHEN the cause would open an issue THEN both are candidates
- GIVEN an open issue a person wrote that holds `c1` and no other field WHEN a cause `judge_blocked:c1` would open an issue THEN it is a candidate
- GIVEN an open issue whose only match is the cause code or a word of it WHEN the cause would open an issue THEN it is not a candidate

### PBD-B12 How a shared field is read

WHEN the loop compares a field with a source THE loop SHALL count it as shared when the source holds it as a whole token (PBD-B2): a criterion or check id, the file of a standard, a unit written `<workflow>/<unit>`, or the first 7 or more characters of a fix commit ([FFR-B1](filed-finding-recurrence.spec.md), [PPD-B1](post-pass-defect-records.spec.md)); a loop issue and a proposal also share the units that their sections and records hold.

- GIVEN an issue text that holds `c10` and a finding whose failing criterion is `c1` WHEN the fields are compared THEN no field is shared
- GIVEN one issue text that holds the first 6 characters of a recorded fix commit and one that holds the first 7 WHEN the fields are compared THEN only the second shares the commit

### PBD-B13 The order of candidates

WHEN the loop orders candidates THE loop SHALL put first those whose strongest shared field is a criterion, check id, standard or bind line, then a fix commit, then an event, then the unit, and among equals those that share more fields, then open before closed, a live proposal counting as open, then the lowest number, a proposal after an issue or pull request that ties and proposals by id.

- GIVEN a closed issue that shares the failing criterion and an open one that shares the unit WHEN they are listed THEN the first is listed first

### PBD-B16 An event is shared through the loop's own records

WHEN the loop looks for the events a source shares with a finding THE loop SHALL take each event of the finding ([OEV-B1](loop-event-reports.spec.md)) that the machine's records tie to the source, a loop issue by the reports filed on it and a proposal by its findings, and no event from a source's text.

- GIVEN an open loop issue that this machine filed for an engine-side finding of a pause, in the repository a workflow-side cause of that pause files to, WHEN the cause would open an issue THEN that issue shares the event
- GIVEN an issue a person wrote about the same run WHEN the fields are compared THEN it shares no event

### PBD-B14 What was searched and could not be read

WHEN the loop has looked for candidates for a new issue THE loop SHALL record in its `issue_filed` record (in a dry run, its `would_file` records) which sources of PBD-B11 it searched and which it could not read after two tries, name each unread source under `## Possibly related` and go on with the filing.

- GIVEN a code host whose read of open pull requests fails twice WHEN the cause files THEN a new issue opens whose `## Possibly related` names pull requests as not read, and its `issue_filed` record holds them as not read

### PBD-B15 Closed issues and pull requests are read through REST

WHEN the loop needs the closed issues without the loop's label or the open pull requests of a repository THE loop SHALL read every page of them through the code host's REST interface, once per repository in one filing, with no search and no GraphQL request.

- GIVEN a repository whose closed issues fill two pages WHEN a filing of two causes needs them THEN both pages are read once and no search or GraphQL request is made

## Acceptance criteria

- PBD-AC1 (PBD-B1): A GitHub client with a replaced `gh` reads the open issues of a repository through read-only paged REST requests, makes no search and no GraphQL request, leaves out pull requests and issues with the loop's label, gives each issue its number, title, body, author kind and comment count, and refuses a repository that is not `owner/name` before any request; the fake code host answers the same read, and a filing of two causes reads it once for each repository
- PBD-AC2 (PBD-B2): Against a fake code host, an open issue with no loop label whose title or body holds the cause code or the criterion id of the finding's cause as a whole token is a candidate by token whoever filed it, and one that holds only a longer word or another letter case, holds a second cause code, carries the loop's label or is a pull request is not
- PBD-AC3 (PBD-B3): Against a fake code host, an open issue whose body holds the line `tempergraph:bind=<workflow>/<cause code>` of the finding is a candidate by line whatever else it holds, and so is an open issue that holds the cause code and has that line in a comment of a collaborator; that line in a comment of a contributor, or in one that starts with the marker line, makes no candidate; and the comments of an issue that is no candidate by token and has no `tempergraph:bind=` in its body are not read
- PBD-AC4 (PBD-B4, PBD-B17): Against a fake code host, a cause with exactly one candidate by line opens no issue and adds one comment to that issue whoever filed it, that begins with the line of LIT-B1 and holds, after it and any sentences of BND-B4, a sentence that says it comes from the improvement loop, names the workflow, the cause and the units, holds no canary placed in the run's free text and stays when a later sighting of another cause rewrites the comment; an open loop issue of the cause, or the open target of a named duplicate, takes the comment in its place; and a cause that is muted, or whose read of the loop's open issues fails twice, adds no comment to a candidate
- PBD-AC5 (PBD-B4): Against a fake code host, two exits of causes pre-bound to one issue in one UTC day leave one running comment on it that counts both ([ISS-B13](loop-issues.spec.md)), and a comment or an edit that the code host refuses waits in the outbox on the issue's number and is sent with the next filing (SIL-B19)
- PBD-AC6 (PBD-B5, PBD-B6): Against a fake code host, a cause sent to an open issue by its line leaves one `loop_result` record with op `prebound` that holds the cause key, the issue's number and the rule `line` and no text, and the same cause, filing at the next exit after a second candidate by line appeared or after the issue was closed, opens a new issue and adds no comment
- PBD-AC7 (PBD-B7, PBD-B8, PBD-B11): Against a fake code host, a cause with two issues that hold its failing criterion opens one issue whose `## Possibly related` lists their numbers, each with its kind of source and the shared field and no word of its title, and whose `issue_filed` record holds them in `related`; a cause with an open issue that holds only its code lists nothing and adds no comment; a cause with no candidate and every source read has no such section; a read of the open issues, or of a candidate's comments, that fails twice opens the issue with the note `prebind_search_failed` and adds no comment; and a read that fails once is retried
- PBD-AC8 (PBD-B9, PBD-B10): Against a fake code host that records every request, a dry run reads the open loop issues, the closed loop issues, the other open and closed issues, the open pull requests, the closing comment and its target and the comments of the candidates and leaves the host holding no new issue, comment, edit, label or reopen; a cause that would be pre-bound leaves one `would_bind` record that holds the cause key, the issue's number, the rule `line` and the path of its draft and no `would_file` record, every other cause that a filing would open an issue for or mute leaves its `would_file` records, and with a read that fails twice they carry the note `prebind_search_failed`
- PBD-AC9 (PBD-B2, PBD-B3, PBD-B4, PBD-B5, PBD-B7): Against a fake code host that holds an open issue with a criterion id and a bind line, one with a cause code and a bind line, one with neither and one that lists three cause codes, a filing of three groups gives `prebound` for the first two and a new issue with an empty `related` for the third, and a fourth group whose cause code only the listing issue holds opens a new issue
- PBD-AC10 (PBD-B2, PBD-B3): Against a fake code host, for a finding `review_repeat:<category>` or `artifact_observation:<category>` an open issue that holds the category as a token is a candidate by token and one that holds only `review_repeat` is not, and an open issue whose body holds `tempergraph:bind=<workflow>/review_repeat:<category>` is a candidate by line while one that holds the line for another category is not
- PBD-AC11 (PBD-B11, PBD-B12, PBD-B16, PBD-B7): Against a fake code host, open and closed loop issues, issues a person and an agent wrote, an open pull request and a proposal record that share a criterion, check id or standard that the finding holds or its cause names, the unit, an event or a recorded fix commit are candidates with those fields named, a person's issue that names only the criterion of a `judge_blocked` cause is one, only a source that the machine's records tie to an event of the finding shares one, a longer word than an id is no match, and a source that shares only the cause code is none
- PBD-AC12 (PBD-B13, PBD-B14, PBD-B7): Against a fake code host, candidates are listed by strongest shared field, then number of fields, then open before closed, a live proposal counting as open, then number, a proposal after an issue or pull request that ties and proposals by id, all of them in the issue, or the first `loop_related_max` of them where that is given, and all in `related`, and a read that fails twice leaves a new issue that names the unread source, whose `issue_filed` record holds the sources searched and those not read
- PBD-AC13 (PBD-B15, PBD-B10): A GitHub client with a replaced `gh` reads the closed issues without the loop's label and the open pull requests through read-only paged REST requests once per repository, with no search and no GraphQL request, and the fake code host answers the same reads in a filing and a dry run
