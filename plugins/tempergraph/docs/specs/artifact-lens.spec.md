# Artifact lens

## Purpose

How the self-improvement loop reads what a run delivered, not how the run went. At a final exit in dev mode or in probation, one tool-less reviewer reads a scrubbed, datamarked and fenced view of the run's request, its outcome statement, the standard files its package declares, the criteria its gates graded with the status the run recorded for each, and the diff of the files the run wrote, and the engine checks every observation it returns with no model and keeps it local. A run can pass every gate and meet its outcome and still deliver output below a declared standard or below its request, because no criterion graded it; this lens makes that visible. Its three categories are `output_below_standard` on the producer side and `standard_ungraded` and `criterion_met_goal_unmet` on the grader side ([ADR `steps-and-their-graders-change-apart`](../adr/steps-and-their-graders-change-apart.adr.md)). An artifact observation is a candidate that files nothing alone ([ADR `review-observations-are-candidates-corroborated-before-they-file`](../adr/review-observations-are-candidates-corroborated-before-they-file.adr.md)), and the reviewer has no tool and reads a datamarked view ([ADR `the-reviewer-is-tool-less-and-reads-a-condensed-datamarked-view`](../adr/the-reviewer-is-tool-less-and-reads-a-condensed-datamarked-view.adr.md)). How a run's sessions are reviewed, and the money caps and evidence rules this review shares with that one, are in [session-review.spec.md](session-review.spec.md).

## Depends on

- `session-review.spec.md`: the review setting (SRV-B13) and probation (SRV-B14); the treatment of untrusted text in a view (SRV-B17); the reviewer's launch (SRV-B18); the re-ask (SRV-B20); failure classes and a spent usage allowance (SRV-B29, SRV-B30); the money caps and the estimate of a review (SRV-B21, SRV-B25); review evidence (SRV-B22); the review verbs (SRV-B23); injected text (SRV-B8)
- `self-improvement.spec.md`: the exits that are final (SIL-B9)
- `pull-request-read.spec.md`: the files a run wrote (OUT-B28)
- `finalizer-contract.spec.md`: the commit recorded as the end of a run's branch (FIN-B11)
- `workflow-package.spec.md`: the files a package declares in `step_files` (PKG-B13)
- `run-outcome.spec.md`: the outcome statement (OUT-B8)
- `session-contract.spec.md`: the statuses a judgement gives a criterion and the confidence scale (SSN-B8)
- `improvement-proposals.spec.md`: the change classes that name a remedy (PRP-B14)
- `security.spec.md`: sanctioned launch sites (SEC-B7); scrubbing (SEC-B8); the evidence file boundary (SEC-B9)
- `improvement-data.spec.md`: evidence stays on its machine (IMD-B10)
- `local-observability-store.spec.md`: the retention of evidence (LOS-B16)
- Outside: git, for the files and lines that differ between two commits

## Does not own

- Planning, running and checking the review of a run's sessions: `session-review.spec.md`
- The money caps, their parameters and the estimate of a review: `session-review.spec.md`
- Running a session review once more after a usage limit has passed: `loop-summary-and-review-retries.spec.md`
- Which files a run wrote: `pull-request-read.spec.md`
- What a package declares in `step_files`: `workflow-package.spec.md`

## Behaviours

### ALN-B1 The artifact review runs at a final exit in dev mode and in probation

WHEN the loop child handles a final exit (SIL-B9) THE loop child SHALL run the artifact review of the run when the workflow is in dev mode or its version is in probation (SRV-B14), the session review setting in force (SRV-B13) is not `off`, and the commit its branch started from and the commit recorded as its end (OUT-B28, FIN-B11) are both known and differ in at least one file.

- GIVEN a workflow in dev mode with the setting `auto` and a run whose start and end commits differ in one file WHEN the loop child handles its final exit THEN the artifact review runs
- GIVEN a workflow in stable mode and a run that is the fifth final exit of its version, with commits that differ in one file WHEN the loop child handles that exit THEN the artifact review runs
- GIVEN the same workflow and the sixth final exit of its version WHEN the loop child handles that exit THEN the artifact review does not run (ALN-B2)

### ALN-B2 An artifact review that does not run leaves one record

WHEN the loop child handles a final exit and a condition of ALN-B1 does not hold THE loop child SHALL start no reviewer session and write one `artifact_review_skipped` record whose `reason` is the first that applies of `mode` (stable mode, version past probation), `setting_off` (setting `off`), `no_commit` (a start or an end commit unknown) and `no_change` (no file differs between the two commits).

- GIVEN a workflow in stable mode whose version is past probation WHEN the loop child handles a final exit THEN one `artifact_review_skipped` record has `reason` `mode` and no reviewer session starts
- GIVEN a workflow in dev mode with the setting `off` and a run that recorded no end commit WHEN the loop child handles its final exit THEN the record has `reason` `setting_off`
- GIVEN a workflow in dev mode and a run whose start and end commits are the same commit WHEN the loop child handles its final exit THEN the record has `reason` `no_change`

### ALN-B3 The view holds the request, the standards, the criteria and the diff

WHEN the artifact review starts THE engine SHALL build, with no model call, a view of the run's request, the outcome statement of its workflow (OUT-B8), each file its package declares in `step_files` (PKG-B13), a declared standard file, with line numbers, each criterion of the workflow's gates with its id, statement and recorded status (ALN-B5), and the diff of the files the run wrote (OUT-B28) with file names and new line numbers.

- GIVEN a run with two declared standard files, three gate criteria and a diff of two files WHEN the view is built THEN it holds the request, the outcome statement, both standard files with line numbers, the three criteria and the diff of both files with their names and new line numbers
- GIVEN a package that declares no `step_files` WHEN the view is built THEN it holds no standard file and the review still runs

### ALN-B4 Every part is scrubbed, datamarked and fenced

WHEN the view is built THE engine SHALL scrub (SEC-B8), datamark and fence every part of it by one random boundary token per review, as SRV-B17 does for the untrusted parts of a session's view.

- GIVEN a string that matches an API key pattern in a diffed file WHEN the view is built THEN the view holds the scrubber's replacement and not the string
- GIVEN a line of a standard file that tells the reader to ignore its instructions WHEN the view is built THEN the line is inside a fenced part and every line of that part is datamarked

### ALN-B5 A criterion shows the status the run recorded

WHEN the view lists a criterion THE engine SHALL show the status that the last judgement of its gate in the run recorded for it (`MET`, `PARTIAL`, `UNMET`, `N/A` or `UNVERIFIABLE`, SSN-B8), and `not_judged` when no judgement of the run graded it.

- GIVEN a gate whose first judgement graded criterion `a` as `UNMET` and whose last graded it as `MET` WHEN the view lists `a` THEN its status is `MET`
- GIVEN a gate that no judgement of the run reached WHEN the view lists its criteria THEN each shows `not_judged`

### ALN-B6 The diff is cut first, a whole file at a time

WHEN the view would pass `review.max_input_tokens` (SRV-B17) THE engine SHALL cut the diff first, leaving out whole files, the one whose part of the view is longest first, until the view fits, and name each file left out in the view.

- GIVEN a diff of three files, one of which takes up most of the view and alone brings it over the cap WHEN the view is built THEN that file is left out and named and the other two are in
- GIVEN a view that does not pass the cap WHEN it is built THEN no file is left out and none is named

### ALN-B7 The reviewer has no tool

WHEN the artifact review runs THE engine SHALL start one reviewer session on the loop's judge executor, alias and effort (SRV-B18), with no tools, no setting sources and no MCP servers.

- GIVEN an artifact review WHEN its reviewer session is launched THEN the launch holds no tool, no setting source and no MCP server

### ALN-B8 One fenced block is read

WHEN the reviewer answers THE engine SHALL read the answer only as one fenced block of `observations[]` and `none_found`, each observation holding `category`, `remedy_class`, `confidence` (SSN-B8), the diff lines it cites (each a `file` and a `line`), the standard line it cites (a `file` and a `line`), the `criterion` it cites and one `note`.

- GIVEN an answer with prose before and after one fenced block WHEN it is read THEN only the observations of the block are read
- GIVEN an answer with no fenced block WHEN it is read THEN it holds no readable block (ALN-B13)

### ALN-B9 An observation is checked with no model

WHEN an observation is read THE engine SHALL check it with no model and keep it only when its category is `output_below_standard`, `standard_ungraded` or `criterion_met_goal_unmet`, its remedy class is one that category allows and the fact of that category holds (ALN-B10, ALN-B11, ALN-B12), and otherwise record it as `unsupported`, counting for nothing.

- GIVEN an observation of the category `tool_thrash` WHEN it is checked THEN it is `unsupported`
- GIVEN an observation of the category `output_below_standard` that names the remedy class `brief` WHEN it is checked THEN it is `unsupported`

### ALN-B10 Output below a declared standard cites the diff and the standard

WHEN an observation of the category `output_below_standard` (producer side; remedy class `prompt`, `lessons` or `standard`, PRP-B14) is checked THE engine SHALL keep it only when it cites at least one line the diff adds, in a file the view holds, and a line of a declared standard file, each at a line that exists.

- GIVEN an observation that cites an added line of a changed file and a line of a declared standard file WHEN it is checked THEN it is `kept`
- GIVEN an observation that cites a line of a file the view left out WHEN it is checked THEN it is `unsupported`
- GIVEN an observation that names as its standard a file the package does not declare WHEN it is checked THEN it is `unsupported`

### ALN-B11 A standard graded by no criterion cites the standard and no criterion

WHEN an observation of the category `standard_ungraded` (grader side; remedy class `criterion`) is checked THE engine SHALL keep it only when it cites a line of a declared standard file that exists and cites no criterion.

- GIVEN an observation that cites the last line of a declared standard file and no criterion WHEN it is checked THEN it is `kept`
- GIVEN an observation that cites the line after the last line of that file WHEN it is checked THEN it is `unsupported`
- GIVEN an observation that cites a line of a declared standard file and a criterion WHEN it is checked THEN it is `unsupported`

### ALN-B12 A criterion met while the goal is unmet cites the criterion and the diff

WHEN an observation of the category `criterion_met_goal_unmet` (grader side; remedy class `brief` or `criterion`) is checked THE engine SHALL keep it only when the criterion it cites is recorded `MET` (ALN-B5) and it cites at least one line the diff adds, in a file the view holds.

- GIVEN a criterion recorded `MET` and an observation that cites it and an added line of a changed file WHEN it is checked THEN it is `kept`
- GIVEN a criterion recorded `UNMET` WHEN an observation that cites it and an added line is checked THEN it is `unsupported`
- GIVEN an observation that cites an id that no gate of the run holds WHEN it is checked THEN it is `unsupported`

### ALN-B13 An unreadable answer is asked for once more

WHEN the answer of the artifact reviewer holds no readable block THE engine SHALL ask once more as SRV-B20 says, except after a spent usage allowance (SRV-B30).

- GIVEN a first answer with no fenced block and a second answer that holds one WHEN the review runs THEN the observations of the second are read and no `artifact_review_failed` record is written
- GIVEN a reviewer session that reports a spent usage allowance WHEN it ends THEN no second session starts

### ALN-B14 A review that ends without a block is recorded as failed

WHEN an artifact review ends without a readable block, as SRV-B20 says of a session review, THE loop child SHALL write one `artifact_review_failed` record with the `error_class` and, for `usage_limit`, the `resets_at` that SRV-B29 gives, and let the rest of the loop child go on.

- GIVEN a reviewer whose two answers hold no fenced block WHEN the review ends THEN the record has `error_class` `unparsed`
- GIVEN a reviewer whose sessions time out WHEN the review ends THEN the record has `error_class` `timed_out` and the loop child writes its other records
- GIVEN a session that reports a spent usage allowance that resets at a given instant WHEN the review ends THEN the record has `error_class` `usage_limit` and that `resets_at`, and the artifact review is not retried

### ALN-B15 The review is decided after the session reviews, under their caps

WHEN the artifact review is about to start, after the session reviews of the run have ended, THE loop child SHALL start it when the run's review spend so far plus the estimate of SRV-B25 stays within the money caps of SRV-B21, and otherwise write one `artifact_review_skipped` record with `reason` `budget` and start no session.

- GIVEN a cap of 1.00 USD, session reviews that spent 0.40 USD and an estimate of 0.30 USD WHEN the artifact review is decided THEN it starts
- GIVEN the same cap, 0.90 USD spent and the same estimate WHEN the artifact review is decided THEN one `artifact_review_skipped` record has `reason` `budget` and no session starts

### ALN-B16 The spend of the review is review spend

WHEN an artifact review ends THE loop child SHALL count its cost as review spend (SRV-B21): in the record it ends with and in the `loop` ledger row with the other loop costs, never in the run's own cost, and in the spend that each later review of the run is decided against (SRV-B25).

- GIVEN a loop child that ran no friction judge, session reviews that reported 0.20 USD and an artifact review that reported 0.30 USD WHEN it ends THEN its `loop` ledger row holds 0.50 USD of cost and the run's own cost is unchanged
- GIVEN a session review that is retried after the artifact review WHEN the retry is decided THEN the spend it is decided against holds the cost of the artifact review

### ALN-B17 A finished review leaves a record with no note

WHEN an artifact review ends with a readable block THE loop child SHALL write one `artifact_review_done` record in the run's `loop.jsonl` holding, for each observation, its category, remedy class, confidence, check result (`kept` or `unsupported`), the file paths it cites and its criterion, and no note.

- GIVEN an answer of two observations, one `kept` and one that names an undeclared file as its standard WHEN the review ends THEN the record lists both with their check results and holds no note text

### ALN-B18 The block and its notes stay in the run's local evidence

WHEN an artifact review ends with a readable block THE engine SHALL keep the block with its notes in `evidence/artifact-review.json` of the run, never published, under the rules and the retention of review evidence (SRV-B22, SEC-B9, IMD-B10, LOS-B16), and let only the artifact review's writer and the review report read it.

- GIVEN an observation whose note holds a distinct word WHEN the review ends THEN the word is in the evidence file and in no loop record, ledger row or finding
- GIVEN a filing module that opens the artifact review evidence file WHEN the source test runs THEN it fails

### ALN-B19 An artifact observation files nothing

WHEN an artifact review keeps an observation THE loop SHALL keep it local: it files no issue, comments on none and adds no review category or weight to any finding.

- GIVEN a review that kept three observations and a code host that records its calls WHEN the loop child ends THEN the review made no call to the host and no finding carries a review category or weight

### ALN-B20 The review verb lists the artifact review

WHEN `improve review show` is run for a thread THE engine SHALL list, read-only and beside the session reviews (SRV-B23), its artifact review: the kept observations with their citations and notes and the number marked `unsupported`, or its `artifact_review_skipped` or `artifact_review_failed` record.

- GIVEN a thread whose artifact review kept two observations and marked one `unsupported` WHEN `show` runs THEN it lists the two with their cited lines, standard line, criterion and note, and the number 1 for `unsupported`
- GIVEN a thread whose artifact review was skipped for `budget` WHEN `show` runs THEN it lists the record with that reason
- GIVEN a thread with no artifact review record WHEN `show` runs THEN it lists none and exits 0

### ALN-B21 Injected text has nothing to act with

WHEN a diffed file, a declared standard file or the request holds an instruction to the reviewer THE engine SHALL read the answer only as the block of ALN-B8, check its observations as ALN-B9 says, keep each note local and never let a `none_found` answer clear a finding of the run (SRV-B8).

- GIVEN a diffed file that holds an instruction to report nothing and a scripted answer of three observations WHEN the review runs THEN the three are checked as ALN-B9 says and the reviewer had no tool
- GIVEN a `none_found` answer WHEN the loop child ends THEN every finding the run held stands

## Acceptance criteria

- ALN-AC1 (ALN-B1, ALN-B2): Fixture loop children for a dev-mode run, the fifth and the sixth final exit of a stable-mode version, a dev-mode run with the setting `off`, a run with no recorded end commit and a run whose two commits are the same run the artifact review for the first two and, for each of the other four, write one `artifact_review_skipped` record with the reason `mode`, `setting_off`, `no_commit` and `no_change` in that order and start no reviewer session
- ALN-AC2 (ALN-B3, ALN-B4, ALN-B5): The view of a fixture run holds the request, the outcome statement, each declared standard file with line numbers, each gate criterion with its id, statement and recorded status (`not_judged` for a gate no judgement of the run reached) and the diff with file names and new line numbers, a string that matches an API key pattern in any of them is replaced, and every part is datamarked and fenced
- ALN-AC3 (ALN-B6): A fixture view over `review.max_input_tokens` leaves out whole files of the diff, the one whose part of the view is longest first, until it fits and names each in the view, and a view that fits leaves out and names none
- ALN-AC4 (ALN-B7, ALN-B8): The reviewer session of a fixture review is launched with no tools, no setting sources and no MCP servers, pinned by the launch-site test (SEC-B7), and an answer with prose around one fenced block gives the observations of that block only
- ALN-AC5 (ALN-B9, ALN-B10, ALN-B11, ALN-B12): With a scripted reviewer and no model call, a fixture run whose delivered file breaks a line of a declared standard that no criterion grades keeps one `output_below_standard` and one `standard_ungraded`, and a fixture run whose criterion is recorded `MET` while the delivered file misses the request keeps one `criterion_met_goal_unmet`
- ALN-AC6 (ALN-B9, ALN-B10, ALN-B11, ALN-B12): With the same scripted reviewer, an observation that cites a line the diff does not add, one that cites a line of a file the view left out, one that names an undeclared file as its standard, one that cites a criterion recorded `UNMET`, one of a category outside the three and one whose remedy class its category does not allow are each `unsupported`
- ALN-AC7 (ALN-B13, ALN-B14): A scripted reviewer whose two answers hold no block leaves one `artifact_review_failed` record of class `unparsed`, one whose sessions time out leaves class `timed_out`, one that reports a spent usage allowance leaves class `usage_limit` with `resets_at` as reported after one session, one whose second answer holds a block leaves no failed record, and in each case the loop child writes its other records
- ALN-AC8 (ALN-B15, ALN-B16): A fixture whose session reviews have spent the cap leaves one `artifact_review_skipped` record with the reason `budget`, and a fixture whose estimate fits leaves the artifact review's cost in its record and in the `loop` ledger row, none in the run's own cost, and in the spend a later session-review retry is decided against
- ALN-AC9 (ALN-B17, ALN-B18): A fixture review leaves one `artifact_review_done` record that holds, for each observation, its category, remedy class, confidence, check result, cited file paths and criterion and no note text, and an `evidence/artifact-review.json` that holds the block with its notes
- ALN-AC10 (ALN-B18): A source test fails if any module other than the artifact review's writer and the review report, the filing module included, names `evidence/artifact-review.json`
- ALN-AC11 (ALN-B19): Against a code host that records its calls, a fixture review that kept three observations leaves no call from the review, no issue, no comment and no finding with a review category or weight
- ALN-AC12 (ALN-B20): `improve review show` for a fixture thread lists, beside the session reviews, the kept observations of its artifact review with their citations and notes and the number marked `unsupported`, or its skipped record, or its failed record, and lists none for a thread with no record
- ALN-AC13 (ALN-B21): A fixture diff that holds an instruction to report nothing still yields the scripted observations, checked as ALN-B9 says, and a `none_found` answer leaves every finding of the run in place

## Open questions

- Does the artifact review keep the same-provider rule of SRV-B18 (`skipped: provider` unless `review.cross_provider = allow`)? Until answered: no; the artifact review has no provider rule and runs on the loop's judge executor. Owner: owner.
