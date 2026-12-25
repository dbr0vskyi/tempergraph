# Artifact lens

## Purpose

How the self-improvement loop reads what a run delivered, not how the run went. At a final exit in dev mode or in probation, one tool-less reviewer reads a scrubbed, datamarked and fenced view of what the run delivered and of the prompts of the units that wrote it, and the engine checks every observation it returns with no model and keeps it local. A run can pass every gate and meet its outcome and still deliver output below a declared standard or below its request, because no criterion graded it or because the prompt of the step that wrote it never asked for it; this lens makes that visible. Its four categories are `output_below_standard` and `prompt_gap` on the producer side and `standard_ungraded` and `criterion_met_goal_unmet` on the grader side ([ADR `steps-and-their-graders-change-apart`](../adr/steps-and-their-graders-change-apart.adr.md)). An artifact observation is a candidate that files nothing alone ([ADR `review-observations-are-candidates-corroborated-before-they-file`](../adr/review-observations-are-candidates-corroborated-before-they-file.adr.md)), and the reviewer has no tool and reads a datamarked view ([ADR `the-reviewer-is-tool-less-and-reads-a-condensed-datamarked-view`](../adr/the-reviewer-is-tool-less-and-reads-a-condensed-datamarked-view.adr.md)). How a run's sessions are reviewed, and the money caps and evidence rules this review shares with that one, are in [session-review.spec.md](session-review.spec.md).

## Depends on

- `artifact-review-view.spec.md`: the prompt of a writer and a prompt shown with no text (ALN-B25, ALN-B26); the commits the diff is taken between (ALN-B27) and when each is known (ALN-B31)
- `post-pass-defect-records.spec.md`: the finding of a defect record, told apart by its lens (PPD-B17)
- `session-review.spec.md`: the review setting (SRV-B13) and probation (SRV-B14); the reviewer's launch (SRV-B18); the re-ask (SRV-B20); failure classes and a spent usage allowance (SRV-B29, SRV-B30); the money caps and the estimate of a review (SRV-B21, SRV-B25); review evidence (SRV-B22); the review verbs (SRV-B23); injected text (SRV-B8)
- `self-improvement.spec.md`: the exits that are final (SIL-B9); the hand-off ticket (SIL-B1)
- `review-repeats.spec.md`: review repeats and how they file (SRV-B26, SRV-B28, SRV-B32)
- `loop-cause-identity.spec.md`: the criterion or standard an observation cites (CID-B1)
- `loop-report-fields.spec.md`: the closed lists of words and the ids a report admits (LRF-B3, LRF-B4)
- `pull-request-read.spec.md`: the read of a recorded pull request (OUT-B23)
- `session-contract.spec.md`: the confidence scale (SSN-B8)
- `improvement-proposals.spec.md`: the change classes that name a remedy (PRP-B14)
- `security.spec.md`: sanctioned launch sites (SEC-B7); the evidence file boundary (SEC-B9)
- `improvement-data.spec.md`: evidence stays on its machine (IMD-B10)
- `local-observability-store.spec.md`: the run's `loop.jsonl` (LOS-B8); the retention of evidence (LOS-B16)

## Does not own

- Planning, running and checking the review of a run's sessions: `session-review.spec.md`
- The money caps, their parameters and the estimate of a review: `session-review.spec.md`
- Running a session review once more after a usage limit has passed: `loop-summary-and-review-retries.spec.md`
- What the reviewer reads, how the view is cut and which commits its diff is taken between: `artifact-review-view.spec.md`

## Behaviours

### ALN-B1 The artifact review runs at a final exit in dev mode and in probation

WHEN the loop child handles a final exit (SIL-B9) THE loop child SHALL run the artifact review of the run when the workflow is in dev mode or its version is in probation (SRV-B14), the session review setting in force (SRV-B13) is not `off`, and the run's own base and the end of its branch (ALN-B27) are both known (ALN-B31) and differ in at least one file.

- GIVEN a workflow in dev mode with the setting `auto` and a run whose own base and the end of its branch differ in one file WHEN the loop child handles its final exit THEN the artifact review runs
- GIVEN a workflow in stable mode and a run that is the fifth final exit of its version, with commits that differ in one file WHEN the loop child handles that exit THEN the artifact review runs
- GIVEN the same workflow and the sixth final exit of its version WHEN the loop child handles that exit THEN the artifact review does not run (ALN-B2)

### ALN-B2 An artifact review that does not run leaves one record

WHEN the loop child handles a final exit and a condition of ALN-B1 does not hold THE loop child SHALL start no reviewer session and write one `artifact_review_skipped` record whose `reason` is the first that applies of `mode` (stable mode, version past probation), `setting_off` (setting `off`), `no_commit` (the run's own base or the end of its branch unknown, ALN-B31) and `no_change` (no file differs between the two commits).

- GIVEN a workflow in stable mode whose version is past probation WHEN the loop child handles a final exit THEN one `artifact_review_skipped` record has `reason` `mode` and no reviewer session starts
- GIVEN a workflow in dev mode with the setting `off` and a run whose end of branch is unknown WHEN the loop child handles its final exit THEN the record has `reason` `setting_off`
- GIVEN a workflow in dev mode and a run whose own base and the end of its branch are the same commit, as when its branch holds no commit beyond its base WHEN the loop child handles its final exit THEN the record has `reason` `no_change`

### ALN-B32 A record for unknown commits says which

WHEN the loop child writes an `artifact_review_skipped` record with the reason `no_commit` THE loop child SHALL give the record `unknown`, the list of the commits that are unknown (ALN-B31), `base` before `end`.

- GIVEN a run whose own base is unknown and whose end is known WHEN the loop child handles its final exit THEN the record has `reason` `no_commit` and `unknown` `["base"]`
- GIVEN a run whose own base is known and whose end is unknown WHEN the loop child handles its final exit THEN the record has `reason` `no_commit` and `unknown` `["end"]`
- GIVEN a run whose own base and end are both unknown WHEN the loop child handles its final exit THEN the record has `reason` `no_commit` and `unknown` `["base", "end"]`

### ALN-B7 The reviewer has no tool

WHEN the artifact review runs THE engine SHALL start one reviewer session on the loop's judge executor and alias (SRV-B18), its effort held (SSN-B16), with no tools, no setting sources and no MCP servers.

- GIVEN an artifact review WHEN its reviewer session is launched THEN the launch holds no tool, no setting source and no MCP server

### ALN-B8 One fenced block is read

WHEN the reviewer answers THE engine SHALL read the answer only as one fenced block of `observations[]` and `none_found`, each observation holding `category`, `remedy_class`, `confidence` (SSN-B8), the diff lines it cites (each a `file` and a `line`), the standard line it cites (a `file` and a `line`), the prompt line it cites (a `unit` and a `line`), the request line it cites (a `line`), the `criterion` it cites and one `note`.

- GIVEN an answer with prose before and after one fenced block WHEN it is read THEN only the observations of the block are read
- GIVEN an answer with no fenced block WHEN it is read THEN it holds no readable block (ALN-B13)

### ALN-B9 An observation is checked with no model

WHEN an observation is read THE engine SHALL check it with no model and keep it only when its category is `output_below_standard`, `prompt_gap`, `standard_ungraded` or `criterion_met_goal_unmet`, its remedy class is one that category allows and the fact of that category holds (ALN-B10, ALN-B11, ALN-B12, ALN-B22), and otherwise record it as `unsupported`, counting for nothing.

- GIVEN an observation of the category `tool_thrash` WHEN it is checked THEN it is `unsupported`
- GIVEN an observation of the category `output_below_standard` that names the remedy class `brief` WHEN it is checked THEN it is `unsupported`

### ALN-B10 Output below a declared standard cites the diff and the standard

WHEN an observation of the category `output_below_standard` (producer side; remedy class `prompt`, `lessons` or `standard`, PRP-B14) is checked THE engine SHALL keep it only when it cites at least one line the diff adds, in a file the view holds, and a line of a declared standard file the view holds, each at a line that exists.

- GIVEN an observation that cites an added line of a changed file and a line of a declared standard file WHEN it is checked THEN it is `kept`
- GIVEN an observation that cites a line of a diff file or of a standard file that the view left out WHEN it is checked THEN it is `unsupported`
- GIVEN an observation that names as its standard a file the package does not declare WHEN it is checked THEN it is `unsupported`

### ALN-B11 A standard graded by no criterion cites the standard and no criterion

WHEN an observation of the category `standard_ungraded` (grader side; remedy class `criterion`) is checked THE engine SHALL keep it only when it cites a line of a declared standard file the view holds, at a line that exists, and cites no criterion.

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

WHEN an artifact review ends with a readable block THE loop child SHALL write one `artifact_review_done` record in the run's `loop.jsonl` holding, for each observation, its category, remedy class, confidence, check result (`kept` or `unsupported`), the file paths it cites, the unit whose prompt it cites, its criterion and `units` (the unit whose prompt it cites, the units whose step or retry sessions wrote a diff file it cites and the unit of the criterion it cites), and no note.

- GIVEN an answer of two observations, one `kept` and one that names an undeclared file as its standard WHEN the review ends THEN the record lists both with their check results and holds no note text
- GIVEN a `prompt_gap` that cites a line of a unit's prompt and a line of a declared standard file WHEN the review ends THEN the record lists the unit and the file and holds no note text

### ALN-B18 The block and its notes stay in the run's local evidence

WHEN an artifact review ends with a readable block THE engine SHALL keep the block with its notes, the two commits its diff is taken between and the parts the view left out or cut short, each under a list for its kind ([ALN-B28](artifact-review-view.spec.md)), in `evidence/artifact-review.json` of the run, never published, under the rules and the retention of review evidence (SRV-B22, SEC-B9, IMD-B10, LOS-B16), and let only the artifact review's writer and the review report read it.

- GIVEN an observation whose note holds a distinct word WHEN the review ends THEN the word is in the evidence file and in no loop record, ledger row or finding
- GIVEN a filing module that opens the artifact review evidence file WHEN the source test runs THEN it fails
- GIVEN a view that left out a diff file and a prompt WHEN the review ends THEN the evidence file names the file and the prompt each under the list of its kind and holds the commit the diff starts from

### ALN-B19 An artifact observation files nothing alone

WHEN an artifact review keeps an observation that ALN-B34 does not corroborate THE loop SHALL keep it local: it files no issue, comments on none, adds no review category or weight to any finding and stays listed by `improve review show` (ALN-B20).

- GIVEN a review that kept three observations on a run with no other finding and a code host that records its calls WHEN the loop child ends THEN the review made no call to the host and no finding carries a review category or weight

### ALN-B34 A corroborated artifact observation is a finding that files

WHEN an artifact review keeps an observation on a unit of `units` that is corroborated (ALN-B35) THE loop SHALL record one finding `artifact_observation:<category>` on that unit, once per unit, category and cited criterion or standard ([CID-B1](loop-cause-identity.spec.md)) in the run, with the runs that kept it, what corroborated it and no note text, and file it through the loop's filing path as [SRV-B28](review-repeats.spec.md) files a review repeat.

- GIVEN a kept `output_below_standard` whose cited file the unit `a` wrote and a `tool_repeat` fault of the run on `a` WHEN the loop child ends THEN one `artifact_observation:output_below_standard` finding on `a` names `finding:tool_repeat` and one issue is opened for it with no note text
- GIVEN the same category kept on `a` by the artifact reviews of three runs and no other finding WHEN the third run's loop child ends THEN its finding names the three runs and files
- GIVEN two observations of one category on `a` that cite two standard lines of different text, both corroborated WHEN the loop child ends THEN two findings stand, one for each

### ALN-B35 What corroborates an observation

WHEN the loop asks whether a kept observation is corroborated THE loop SHALL count as corroboration the same category kept on that unit by the artifact reviews of at least `review.repeat_runs` runs of the workflow, this run included, a `review_repeat` finding of the run on that unit ([SRV-B26, SRV-B32](review-repeats.spec.md)) or a model-free fault of the run on that unit, the finding of a defect record ([PPD-B17](post-pass-defect-records.spec.md)) being none.

- GIVEN a kept observation on `a` and only the finding of a defect record on `a` WHEN the loop child ends THEN no `artifact_observation` finding is made

### ALN-B36 A filed observation holds closed words

WHEN the loop writes a report or a comment for an `artifact_observation` finding THE loop SHALL write its category and what corroborated it only as words of the closed lists of [LRF-B4](loop-report-fields.spec.md) and its runs only as ids that LRF-B3 admits.

- GIVEN a finding whose review note holds a canary word WHEN its issue is read THEN no note, and no canary, is in it

### ALN-B20 The review verb lists the artifact review

WHEN `improve review show` is run for a thread THE engine SHALL list, read-only and beside the session reviews (SRV-B23), its artifact review: the kept observations with their citations and notes and the number marked `unsupported`, or its `artifact_review_skipped` record, with the unknown commits (ALN-B32) of a `no_commit` record, or its `artifact_review_failed` record.

- GIVEN a thread whose artifact review kept a `prompt_gap` and an `output_below_standard` and marked one observation `unsupported` WHEN `show` runs THEN it lists the two with their cited unit and lines, criterion and note, and the number 1 for `unsupported`
- GIVEN a thread whose artifact review was skipped for `budget`, or for `no_commit` with the end unknown WHEN `show` runs THEN it lists the record with that reason and, for `no_commit`, `end` as the unknown commit
- GIVEN a thread with no artifact review record WHEN `show` runs THEN it lists none and exits 0

### ALN-B21 Injected text has nothing to act with

WHEN a diffed file, a declared standard file, a writer's prompt or the request holds an instruction to the reviewer THE engine SHALL read the answer only as the block of ALN-B8, check its observations as ALN-B9 says, keep each note local and never let a `none_found` answer clear a finding of the run (SRV-B8).

- GIVEN a diffed file or a writer's prompt that holds an instruction to report nothing and a scripted answer of three observations WHEN the review runs THEN the three are checked as ALN-B9 says and the reviewer had no tool
- GIVEN a `none_found` answer WHEN the loop child ends THEN every finding the run held stands

### ALN-B22 A prompt gap cites a writer's prompt and a standard or the request

WHEN an observation of the category `prompt_gap` (producer side; remedy class `prompt`, PRP-B14) is checked THE engine SHALL keep it only when it cites a line of the prompt text that the view holds for a writer (ALN-B25, ALN-B26) and a line of a declared standard file the view holds or of the request, each at a line that exists.

- GIVEN an observation that cites a line of a writer's prompt and a line of a declared standard file, each held by the view and at a line that exists WHEN it is checked THEN it is `kept`
- GIVEN an observation that cites the line after the last line of a writer's prompt, or a line of the prompt of a unit that wrote no file of the diff WHEN it is checked THEN it is `unsupported`
- GIVEN an observation that cites a line of the prompt of a writer whose prompt the view names with no text WHEN it is checked THEN it is `unsupported`

### ALN-B23 The reviewer's brief names the four categories and what each cites

WHEN the reviewer's session is launched THE engine SHALL give it a brief that names each of the four categories, the remedy classes it allows and the lines it cites.

- GIVEN an artifact review WHEN its reviewer session is launched THEN the brief names `output_below_standard`, `prompt_gap`, `standard_ungraded` and `criterion_met_goal_unmet`, and says that a `prompt_gap` cites a line of a unit's prompt and a line of a standard or of the request

### ALN-B24 A final exit that makes no review ticket leaves a record

WHEN the loop handles a final exit (SIL-B9) that writes no hand-off ticket (SIL-B1), or a ticket only to read pull requests (OUT-B23), THE loop SHALL start no reviewer session and write one `artifact_review_skipped` record to the run's `loop.jsonl` (LOS-B8) whose `reason` is `no_ticket` for the first and `watch_only` for the second.

- GIVEN a final exit of a workflow in dev mode with the session review setting `off`, no fault, no outcome candidate and no pull request to read WHEN the loop handles it THEN one `artifact_review_skipped` record has `reason` `no_ticket` and no session starts
- GIVEN a final exit whose only ticket is written to read a recorded pull request WHEN the loop handles it THEN one record has `reason` `watch_only` and no reviewer session starts
- GIVEN a pause, an exit that is not final, WHEN the loop handles it THEN no `artifact_review_skipped` record is written

## Acceptance criteria

- ALN-AC1 (ALN-B1, ALN-B2): Fixture loop children for a dev-mode run that delivered by a recorded pull request, one that delivered by a pushed branch with no pull request, one that delivered by commits on its branch with no push, the fifth and the sixth final exit of a stable-mode version, a dev-mode run with the setting `off`, a run whose own base or end is unknown and a run whose branch holds no commit beyond its base run the artifact review for the first four and, for each of the other four, write one `artifact_review_skipped` record with the reason `mode`, `setting_off`, `no_commit` and `no_change` in that order and start no reviewer session
- ALN-AC4 (ALN-B7, ALN-B8, ALN-B23): The reviewer session of a fixture review is launched with no tools, no setting sources and no MCP servers, pinned by the launch-site test (SEC-B7), its brief names the four categories with the remedy classes each allows and the lines each cites, and an answer with prose around one fenced block gives the observations of that block only, each with the prompt line and the request line it cites
- ALN-AC5 (ALN-B9, ALN-B10, ALN-B11, ALN-B12): With a scripted reviewer and no model call, a fixture run whose delivered file breaks a line of a declared standard that no criterion grades keeps one `output_below_standard` and one `standard_ungraded`, and a fixture run whose criterion is recorded `MET` while the delivered file misses the request keeps one `criterion_met_goal_unmet`
- ALN-AC6 (ALN-B9, ALN-B10, ALN-B11, ALN-B12): With the same scripted reviewer, an observation that cites a line the diff does not add, one that cites a line of a diff file or of a standard file the view left out, one that names an undeclared file as its standard, one that cites a criterion recorded `UNMET`, one of a category outside the four and one whose remedy class its category does not allow are each `unsupported`
- ALN-AC7 (ALN-B13, ALN-B14): A scripted reviewer whose two answers hold no block leaves one `artifact_review_failed` record of class `unparsed`, one whose sessions time out leaves class `timed_out`, one that reports a spent usage allowance leaves class `usage_limit` with `resets_at` as reported after one session, one whose second answer holds a block leaves no failed record, and in each case the loop child writes its other records
- ALN-AC8 (ALN-B15, ALN-B16): A fixture whose session reviews have spent the cap leaves one `artifact_review_skipped` record with the reason `budget`, and a fixture whose estimate fits leaves the artifact review's cost in its record and in the `loop` ledger row, none in the run's own cost, and in the spend a later session-review retry is decided against
- ALN-AC9 (ALN-B17, ALN-B18): A fixture review leaves one `artifact_review_done` record that holds, for each observation, its category, remedy class, confidence, check result, cited file paths, cited unit and criterion and no note text, and an `evidence/artifact-review.json` that holds the block with its notes, the two commits its diff is taken between and, for a fixture view that left out a diff file, a prompt and a standard file, each part named under the list of its kind
- ALN-AC10 (ALN-B18): A source test fails if any module other than the artifact review's writer and the review report, the filing module included, names `evidence/artifact-review.json`
- ALN-AC11 (ALN-B19): Against a code host that records its calls, a fixture review that kept three observations on a run with no other finding leaves no call from the review, no issue, no comment and no finding with a review category or weight
- ALN-AC24 (ALN-B34, ALN-B35, ALN-B36, ALN-B17): Against a fake code host, a fixture review whose kept observation is on a unit with a model-free fault of the run records one `artifact_observation:<category>` finding on that unit naming what corroborated it and opens one issue of closed words with no note text, the `artifact_review_done` record lists the observation's `units`, observations citing two standard lines of different text give two findings, a defect record alone corroborates none, and the same category kept on that unit in three runs files from the third run
- ALN-AC12 (ALN-B20): `improve review show` for a fixture thread lists, beside the session reviews, the kept observations of its artifact review with their citations, a `prompt_gap`'s unit and lines among them, and notes and the number marked `unsupported`, or its skipped record, with the unknown commits of a `no_commit` record, or its failed record, and lists none for a thread with no record
- ALN-AC13 (ALN-B21): A fixture diff or a fixture prompt that holds an instruction to report nothing still yields the scripted observations, checked as ALN-B9 says, and a `none_found` answer leaves every finding of the run in place
- ALN-AC14 (ALN-B22): With a scripted reviewer and no model call, a fixture run whose step prompt lacks a requirement of a declared standard keeps one `prompt_gap`, and a `prompt_gap` that cites a line past the end of a prompt, a unit that wrote no file of the diff, a writer whose prompt is the default or cannot be read, a line past the end of a standard file or of the request, a standard file the view left out, or that names the remedy class `lessons`, is `unsupported`
- ALN-AC15 (ALN-B24): A fixture final exit that writes no ticket and one whose ticket only reads pull requests each leave one `artifact_review_skipped` record in the run's `loop.jsonl`, with the reason `no_ticket` and `watch_only` in that order, and start no session, and a fixture pause leaves none
- ALN-AC22 (ALN-B32): A fixture run whose own base is unknown, one whose end is unknown and one whose base and end are both unknown each leave one `artifact_review_skipped` record with the reason `no_commit` and `unknown` holding `base`, `end` and `base` then `end` in that order, and start no reviewer session

## Open questions

- Does the artifact review keep the same-provider rule of SRV-B18 (`skipped: provider` unless `review.cross_provider = allow`)? Until answered: no; the artifact review has no provider rule and runs on the loop's judge executor. Owner: owner.
