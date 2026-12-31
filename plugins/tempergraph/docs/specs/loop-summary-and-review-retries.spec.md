# Loop summary and review retries

## Purpose

Split from [self-improvement](self-improvement.spec.md) by capability, keeping its ids: what the loop child does when a session review it ran failed on a usage limit (a retry once the limit has passed, and no wait for a limit that will not pass soon), and the one `loop_summary` record it writes when it ends, with the findings it left, the filings it made and each report it sent, the numbers of reports waiting and withheld, the notice that goes with a send to another repository, the findings it held back, the observations it kept and the reviews that ended failed. Operators who read `attention` and the run's detail document depend on it. It also owns the verb that lists the loop's reports, so that a person who was not at an exit can see what the loop sent, kept waiting and withheld, and what the output of `run`, `resume` and `rerun` says of the reports of a final exit: the reports themselves when the loop ran inline, and one line when the loop files after the exit has printed. How a review is planned, run and classed is not owned here: that is [session review](session-review.spec.md).

## Depends on

- `caller-provenance.spec.md`: the kinds of caller (PRV-B8, PRV-B11)
- `central-run-stats.spec.md`: the machine index (CST-B8)
- `friction-filing-decisions.spec.md`: the reasons a finding is recorded without filing (FFD-B11, FFD-B17, FFD-B18)
- `improvement-data.spec.md`: parameters with provenance (IMD-B23)
- `durability-and-resume.spec.md`: the status row that shows how the loop filed (DUR-B17)
- `environment-causes.spec.md`: a cause of the environment recorded `local` (ENC-B2)
- `loop-filing-state.spec.md`: the words `filing` and `filing_source` (LFS-B5, LFS-B6, LFS-B7); the facts a report leaves and the reasons it is withheld (LFS-B16, LFS-B17)
- `loop-issue-cap.spec.md`: the issue cap an exit files under (ICAP-B2); the creates kept for it wait in the outbox (ICAP-B5, ICAP-B6)
- `loop-limits.spec.md`: the kinds of work that the loop's spend is counted by (LLIM-B7)
- `security.spec.md`: what an issue body may hold (SEC-B9)
- `self-improvement.spec.md`: the loop child's failure never changes the run's exit code, and the loop can run inline in the command's own process (SIL-B1); which exits are final (SIL-B9)
- `session-review.spec.md`: budget (SRV-B21); targets in priority order (SRV-B24); each review is paid for from what was reported (SRV-B25); a failed review names its error class (SRV-B29)

## Does not own

- The rest of the block that `attention` prints for a summary, and the listing of the filing outbox: `engine-cli.spec.md`
- The outcome line, the resume command and the next reads that `run`, `resume` and `rerun` print: `engine-cli.spec.md`

## Behaviours

### SIL-B25 A review that hit a usage limit is run again once the limit has passed

WHEN the loop child's session review has ended with reviews failed as `usage_limit` whose `resets_at` falls at most `review.retry_wait_hours` after that moment (6, provenance `default_no_data`, [IMD-B23](improvement-data.spec.md)) THE loop child SHALL run each of those reviews once more, in plan order ([SRV-B24](session-review.spec.md)) and within the money caps ([SRV-B21, SRV-B25](session-review.spec.md)), starting no earlier than the latest of those reset times and marking every record of a retry `retry` true ([the decision record](../adr/a-review-that-hit-a-usage-limit-is-run-again-once.adr.md)).

- GIVEN 16 reviews failed as `usage_limit` with `resets_at` 2 hours ahead WHEN the session review has ended THEN the child starts no retry before that instant, then runs the 16 once more in plan order, and every record of a retry has `retry` true
- GIVEN reviews failed as `usage_limit` with `resets_at` 1 hour and 2 hours ahead WHEN the session review has ended THEN every retry starts no earlier than the later instant
- GIVEN a retry that fails as `usage_limit` again WHEN it ends THEN its `review_failed` has `retry` true and the review is not run a third time
- GIVEN a retry whose estimate passes a money cap WHEN it is decided THEN it and every later retry are `review_skipped` with reason `budget` and stay failed

### SIL-B26 A usage limit that will not pass soon is not waited for

WHEN a review failed as `usage_limit` with no `resets_at` or one later than `review.retry_wait_hours` after its session review ended, or ran in the foreground (a person's `improve review`, or the loop run inline with `TEMPERGRAPH_LOOP=inline`), THE engine SHALL leave it failed and start no wait for it.

- GIVEN a review failed as `usage_limit` with `resets_at` 40 hours ahead WHEN the session review has ended THEN the child starts no wait and no retry, and its summary counts the review under `usage_limit`
- GIVEN a review failed as `usage_limit` with no `resets_at` WHEN the session review has ended THEN the child starts no wait and no retry
- GIVEN reviews failed as `usage_limit` with `resets_at` 2 hours and 40 hours ahead WHEN the session review has ended THEN the first is retried after its reset and the second stays failed
- GIVEN `improve review` run by a person whose reviews fail as `usage_limit` WHEN it ends THEN it returns at once with `review_failed` records of that class and no retry
- GIVEN `TEMPERGRAPH_LOOP=inline` and reviews failed as `usage_limit` with `resets_at` 2 hours ahead WHEN the run exits THEN the loop starts no wait and returns

### SIL-B22 The loop's summary

WHEN the loop child ends THE loop child SHALL write one `loop_summary` record to the thread's `loop.jsonl` with `recorded` (the findings the thread holds), `filed` (the issues this child opened or commented on) and `top[]`, at most three kept review observations of the thread, the highest `confidence` first and ties in plan order ([SRV-B24](session-review.spec.md)), each with `category`, `unit` and `confidence` and no note text.

- GIVEN a child that leaves 14 findings, files none and keeps five observations with confidence 0.7, 0.7, 0.55, 0.5 and 0.45 WHEN it ends THEN `loop_summary` has `recorded` 14, `filed` 0 and `top[]` of the first three, each with category, unit and confidence and none with a note
- GIVEN a child that keeps no observation WHEN it ends THEN `loop_summary` has an empty `top[]`

### SIL-B24 The summary counts the reviews that failed

WHEN the loop child ends, which is after the last retry of SIL-B25, THE loop child SHALL write in its `loop_summary` record `review_failed`, the number of reviews that ended failed counted by `error_class` ([SRV-B29](session-review.spec.md)) and empty when none did, a review having ended failed when the latest `review_done` or `review_failed` record of its reviewed session is `review_failed`, and a `review_failed` record that names no session counting as one review.

- GIVEN a child that finds nothing and whose 16 reviews all end `review_failed` as `usage_limit` WHEN it ends THEN `loop_summary` has `review_failed` with `usage_limit` 16, `recorded` as the thread holds and an empty `top[]`
- GIVEN two reviews failed as `unparsed` and one as `timed_out` WHEN the child ends THEN `review_failed` holds `unparsed` 2 and `timed_out` 1
- GIVEN a review that failed as `usage_limit` and ended `review_done` on its retry WHEN the child ends THEN `loop_summary` does not count it
- GIVEN a child whose review raised before any session ended WHEN it ends THEN `review_failed` holds `error` 1
- GIVEN a child none of whose reviews failed WHEN it ends THEN `review_failed` is empty

### SIL-B52 The summary says how the exit filed

WHEN the loop child ends THE loop child SHALL write in its `loop_summary` record `filing` and `filing_source`, the two words that [LFS-B5, LFS-B6, LFS-B7](loop-filing-state.spec.md) give the thread's final exit.

- GIVEN a child of a thread whose final exit the machine's hold held WHEN it ends THEN `loop_summary` has `filing` `held` and `filing_source` `machine_hold`
- GIVEN a child of a thread that was given `--no-dry-run` and filed WHEN it ends THEN `loop_summary` has `filing` `file` and `filing_source` `argument`

### SIL-B53 The summary says how many creates the cap kept

WHEN the loop child ends THE loop child SHALL write in its `loop_summary` record `capped`, the number of creates it kept for the issue cap ([ICAP-B6](loop-issue-cap.spec.md)), `issue_cap`, the cap it filed under ([ICAP-B2](loop-issue-cap.spec.md)), or the word `none` when no cap was in force, and, when it kept any create because an issue list could not be read ([LFS-B18](loop-issue-cap.spec.md)), their number as `list_unreadable`.

- GIVEN a child that sent four creates and kept two under a cap of 4 WHEN it ends THEN `loop_summary` has `filed` 4, `capped` 2 and `issue_cap` 4
- GIVEN a child that kept no create WHEN it ends THEN `loop_summary` has `capped` 0 and `issue_cap` as the cap in force, `none` when no cap was in force
- GIVEN a child of a dry run that shows two creates over the cap WHEN it ends THEN `loop_summary` has `capped` 0
- GIVEN a child under no cap that kept two creates because the open issues could not be read WHEN it ends THEN `loop_summary` has `list_unreadable` 2, `capped` 0 and `issue_cap` `none`, and a child that kept none has no `list_unreadable`

### SIL-B54 The summary counts the findings held back, by reason

WHEN the loop child ends THE loop child SHALL write in its `loop_summary` record `held_back`, the number of the findings it recorded instead of filing at this exit, counted by the reason of that decision ([FFD-B11, FFD-B17, FFD-B18](friction-filing-decisions.spec.md), [ENC-B2](environment-causes.spec.md)) and empty when none, in a dry run as in a filing.

- GIVEN a child that records two findings `below_count`, one `polish`, one `undecided`, one `local`, one `designed` and one `no_failing_thing` and files one WHEN it ends THEN `loop_summary` has `held_back` with `below_count` 2, `polish` 1, `undecided` 1, `local` 1, `designed` 1 and `no_failing_thing` 1, and `recorded` counts the finding recorded `polish` with the others
- GIVEN the same findings in a dry run WHEN the child ends THEN `held_back` is the same and `filed` is 0
- GIVEN a child that records no finding WHEN it ends THEN `held_back` is empty

### SIL-B55 The summary names each report sent at the exit

WHEN the loop child ends THE loop child SHALL write in its `loop_summary` record `sent`, one entry for each report it sent at this exit, a trial's result comment included, in the order it sent them, each with the kind, repository, issue number and link that [LFS-B16](loop-filing-state.spec.md) keeps, and an empty `sent` when it sent none.

- GIVEN a child that opens one issue and comments on one open issue WHEN it ends THEN `sent` holds two entries in that order, a `new issue` and a `comment`, each with its repository, issue number and link
- GIVEN a child that sends a create that waited since an earlier exit WHEN it ends THEN `sent` holds that report
- GIVEN a child that sends nothing WHEN it ends THEN `sent` is empty

### SIL-B56 The summary counts the reports waiting and withheld

WHEN the loop child ends THE loop child SHALL write in its `loop_summary` record `waiting`, the number of reports in the state root's filing outbox when it ended, and `withheld`, the number of reports it withheld at this exit ([LFS-B17](loop-filing-state.spec.md)), a report counted once however many findings it carries.

- GIVEN a child that keeps two creates for the cap ([ICAP-B5](loop-issue-cap.spec.md)) while a third waits from an earlier exit WHEN it ends THEN `waiting` is 3 and `withheld` is 0
- GIVEN the child of a dry run with three findings of one cause and two findings of another, neither cause holding an open issue WHEN it ends THEN `withheld` is 2
- GIVEN a child that sends every report and finds the outbox empty WHEN it ends THEN `waiting` and `withheld` are 0

### SIL-B57 The summary of an exit that sent to another repository holds the notice

WHEN the loop child has sent a report to a repository other than the run's own THE loop child SHALL write in its `loop_summary` record `notice`: what a report holds ([SEC-B9](security.spec.md)), the repositories the reports went to, that the code-host account signed in on the machine authors each issue or comment, the verb that lists reports and how to turn reporting off or keep it from publishing with the switches the engine has: `--dry-run`, `loop_dry_run`, `TEMPERGRAPH_AUTONOMY=record`, `TEMPERGRAPH_LOOP=off` and `loop_autonomy` at `record`.

- GIVEN two exits that each send one report to another repository WHEN both loop children have ended THEN the summary of each holds `notice`, so the notice is given twice and not once for the machine
- GIVEN an exit whose reports all go to the repository the run worked in, and an exit that sends none WHEN each child ends THEN its summary holds no `notice`
- GIVEN a run whose repository cannot be read WHEN its child sends a report THEN the report counts as sent to another repository and the summary holds `notice`
- GIVEN a ticket that names no repository of the run, written by an earlier engine WHEN its child sends a report THEN the run's repository is read from the state root's checkout, whatever directory the child runs in

### SIL-B58 The notice never holds up the loop

WHEN a notice is due THE loop child SHALL give it with no wait for input and with no delay to, and no stop of, a send, an exit or a run, also when the notice cannot be written.

- GIVEN a loop child with no terminal and standard input closed WHEN it sends a report to another repository THEN it sends the report, writes the notice and ends with no wait for an answer
- GIVEN a loop log that cannot be written WHEN the child sends a report to another repository THEN the report is on the code host and the thread's exit code is the one it had before the child started ([SIL-B1](self-improvement.spec.md))

### SIL-B59 The notice is the same for every kind of caller

WHEN a notice is given THE loop child SHALL give the same words whichever kind of caller ([PRV-B11](caller-provenance.spec.md)) started the run, naming only the repositories its reports went to.

- GIVEN a thread that a person started and one that a pipeline job started, each sending to the same other repository WHEN both loop children end THEN the two `notice` values are equal
- GIVEN a thread whose caller is `unknown` ([PRV-B8](caller-provenance.spec.md)) WHEN its child sends to another repository THEN its summary holds the notice that a person's thread gets

### SIL-B60 The reports of the machine are listed

WHEN `improve reports [--json] [--all-roots]` is given THE engine CLI SHALL list each report of the state root (of every state root in the machine index with `--all-roots`) once, newest first by the time and not by its text, with its state (`sent`, `waiting` or `withheld`), kind (`new issue`, `comment` or `result comment`), repository, cause, unit, thread and time, and its issue number and link when sent or its reason when withheld, followed by the numbers sent, waiting and withheld, in text or in one `--json` document holding the same facts (`reports` and `counts`).

- GIVEN a report sent at 10:00, one waiting since 09:00 and one withheld at 11:00 as `muted` ([LFS-B17](loop-filing-state.spec.md)) WHEN `improve reports` runs THEN it lists the withheld report, the sent one and the waiting one in that order, each with its state, kind, repository, cause and time, the sent one with its issue number and link and the withheld one with its reason
- GIVEN a create that waited in the outbox at one exit and was sent at the next WHEN `improve reports` runs THEN it is listed once, as `sent`
- GIVEN a report that a thread's loop log says was sent and that the ledger does not hold, as one sent before the ledger existed WHEN `improve reports` runs THEN it is listed as `sent` with its link, thread and time
- GIVEN reports in two state roots of the machine index ([CST-B8](central-run-stats.spec.md)) WHEN `improve reports --all-roots` runs THEN it lists the reports of both roots in one newest-first list, and without the option it lists those of the current root only

### SIL-B61 The listing of reports writes nothing

WHEN `improve reports` runs THE engine CLI SHALL make no request to a code host and leave the state root unchanged.

- GIVEN a code host that records every request and a fixture state root that holds a sent, a waiting and a withheld report WHEN `improve reports` runs, with and without `--json`, THEN the host received no request and the state root's hash is unchanged

### SIL-B62 `attention` names the reports an exit sent

WHEN `attention` prints the loop summary of an exit THE engine CLI SHALL add to its block each report sent at that exit, with its kind, repository, issue number and link, the numbers waiting and withheld and the notice when the summary holds one, in the words of SIL-B60, and in `--json` as `sent`, `waiting`, `withheld` and `notice` of its `loop[]` entry.

- GIVEN a thread whose loop child sent a new issue and a comment to another repository and left one report waiting WHEN `attention` runs, with `--json` too, THEN its block names the two reports with their links, shows 1 waiting and 0 withheld and shows the notice (SIL-B55, SIL-B56, SIL-B57), and with `--json` its `loop[]` entry holds `sent`, `waiting`, `withheld` and `notice`
- GIVEN a thread whose loop child sent nothing and found nothing waiting or withheld WHEN `attention` shows its block THEN it names no report and no notice, and with `--json` its `loop[]` entry holds an empty `sent`, `waiting` 0 and `withheld` 0

### SIL-B63 The output of an exit whose loop ran inline names its reports

WHEN `run`, `resume` or `rerun` ends in a final exit ([SIL-B9](self-improvement.spec.md)) whose loop ran inline in the command's own process ([SIL-B1](self-improvement.spec.md)) THE engine CLI SHALL print on standard error, after the outcome line, each report that loop sent with its kind, repository, issue number and link, the numbers waiting and withheld and the notice when the exit's summary holds one, in the words of SIL-B60, and in `--json` as `loop`.

- GIVEN `TEMPERGRAPH_LOOP=inline` and a loop that sent a new issue and a comment to another repository and left one report waiting WHEN `run` ends in a final exit THEN standard error holds, after the outcome line, the two reports with their links, 1 waiting, 0 withheld and the notice, and `--json` holds `loop` with `sent`, `waiting`, `withheld` and `notice`
- GIVEN a loop started detached, as it is by default, that has not ended when `resume` prints its outcome WHEN the output is printed THEN it names no report of that exit, because none is sent yet, and says what SIL-B64 states
- GIVEN `TEMPERGRAPH_LOOP=inline` and a loop that sent nothing and found nothing waiting or withheld WHEN `rerun` ends in a final exit THEN the output holds no line about reports and `--json` holds no `loop`

### SIL-B64 The output of a final exit says that the loop files after it

WHEN `run`, `resume` or `rerun` ends in a final exit ([SIL-B9](self-improvement.spec.md)) that handed the loop a ticket whose `filing` is `file` ([LFS-B5](loop-filing-state.spec.md)) and whose loop child ends after the command has printed THE engine CLI SHALL print on standard error, after the outcome line, one line saying that the improvement loop runs after this exit, that unless turned off (`--dry-run`, `TEMPERGRAPH_LOOP=off`) it may file reports to the named repositories from the code-host account signed in on the machine, and that `improve reports` lists what was filed, and SHALL hold the same in `--json` as `loop` with `after_exit` `true`, `repositories` and `notice`, with no wait for input and no change to the exit when the line cannot be made or printed.

- GIVEN a loop started detached, as it is by default WHEN `resume` ends in a final exit that files THEN standard error holds the line once, naming the engine's repository and the workflow's issue repository, and `--json` holds `loop` with `after_exit`, `repositories` and `notice`
- GIVEN an exit that is a dry run, an exit held at the level `record`, a process with `TEMPERGRAPH_LOOP=off` and a pause WHEN each prints its output THEN none holds the line and `--json` holds no `loop`
- GIVEN a line that cannot be made WHEN the exit prints THEN the outcome line and the exit code are those the run had

### SIL-B65 `status` names the reports of a thread's newest exit

WHEN `status` shows the row of a thread whose loop child has ended THE engine CLI SHALL hold in the row `reports`, with `sent`, each report of the newest `loop_summary` with its kind, repository, issue number and link, and the numbers `waiting` and `withheld` (SIL-B55, SIL-B56).

- GIVEN a thread whose detached loop child sent one new issue after the exit printed WHEN `status <thread>`, `attention` and `improve reports` run THEN each names that report with its link, and the three agree on 0 waiting and 0 withheld
- GIVEN a thread with no loop child WHEN `status` shows its row THEN the row holds no `reports`

### SIL-B66 The summary counts what the child spent, by kind

WHEN the loop child ends THE loop child SHALL write in its `loop_summary` record `spend`, the cost of its work counted by the kinds of [LLIM-B7](loop-limits.spec.md), each with its `reported` and its `estimated` cost in USD, whether a cap is in force or not, leaving out a kind that cost nothing and holding an empty `spend` when the child spent nothing.

- GIVEN a child whose friction judge reported 0.50 USD and whose reviews reported 1.00 USD WHEN it ends THEN `loop_summary` has `spend` with `judges` 0.50 reported and `reviews` 1.00 reported and no other kind
- GIVEN a child whose proposer session reported 0.40 USD under a `daily_cap_usd` that the day's spend then reached WHEN it ends THEN `spend` holds `proposals` 0.40 reported
- GIVEN a child that spent nothing WHEN it ends THEN `spend` is empty

### SIL-B67 The output of an exit whose loop ran inline names what it spent

WHEN `run`, `resume` or `rerun` ends in a final exit whose loop ran inline (SIL-B63) and the loop spent more than 0 USD THE engine CLI SHALL print on standard error, after the outcome line, one line with the total in USD and the cost of each kind of [LLIM-B7](loop-limits.spec.md), and hold the same as `spend` in `loop` with `--json`.

- GIVEN `TEMPERGRAPH_LOOP=inline` and a loop whose judges reported 0.50 USD and whose reviews reported 1.00 USD WHEN `run` ends in a final exit THEN standard error holds after the outcome line a line that names 1.50 USD with 0.50 USD for judges and 1.00 USD for reviews, and `--json` holds `loop` with `spend`
- GIVEN `TEMPERGRAPH_LOOP=inline` and a loop that spent nothing WHEN `rerun` ends in a final exit THEN no line names a spend and `--json` holds no `spend`
- GIVEN a loop started detached that has not ended when `resume` prints its outcome WHEN the output is printed THEN it names no spend, because none is spent yet

## Acceptance criteria

- SIL-AC14 (SIL-B22): A fixture loop child leaves one `loop_summary` record with the counts of findings recorded and filed and at most three kept observations by confidence, each with category, unit and confidence and none with note text
- SIL-AC16 (SIL-B24): A fixture loop child that finds nothing and whose reviews all end `review_failed` as `usage_limit` leaves a `loop_summary` with `review_failed` holding `usage_limit` and their number, a review that failed and then ended `review_done` on its retry is not counted, and a child with no failed review has an empty `review_failed`
- SIL-AC17 (SIL-B25, SIL-B26): A fixture loop child on a fake clock whose reviews all return `usage_limit` true with `resets_at` 2 hours ahead starts no retry before that instant, runs each review once more in plan order with `retry` true on every record of a retry, never a third time, and writes its summary after the last retry; with `resets_at` 40 hours ahead or none, from `improve review`, or inline, it starts no wait and no retry
- SIL-AC63 (SIL-B52): A fixture loop child's one `loop_summary` record holds `filing` and `filing_source`, and `status <thread> --detail` shows the same two words in its `loop` block ([DUR-B17](durability-and-resume.spec.md))
- SIL-AC64 (SIL-B53): A fixture loop child that sent four creates and kept two under a cap of 4 leaves one `loop_summary` with `filed` 4, `capped` 2 and `issue_cap` 4, a child that kept none, or that ran dry, leaves `capped` 0, a child that filed or ran dry under no cap leaves `issue_cap` `none`, a child that kept two creates for an issue list it could not read leaves `list_unreadable` 2 and `capped` 0 and one that kept none leaves no `list_unreadable`, and `status <thread> --detail` shows `capped` and `issue_cap` in its `loop` block
- SIL-AC65 (SIL-B54): A fixture loop child that records findings for `below_count`, `polish`, `undecided`, `local`, `designed` and `no_failing_thing` and files one leaves one `loop_summary` whose `held_back` holds each reason with its number and whose `recorded` counts every finding of the thread, the same child in a dry run leaves the same `held_back`, a child held by autonomy `record` leaves `held_back` with `autonomy_record` and the number of its findings, and a child that records none leaves it empty
- SIL-AC66 (SIL-B55, SIL-B56): A fixture loop child against a memory code host leaves a `loop_summary` whose `sent` holds each report it sent, in order, with its kind, repository, issue number and link, whose `waiting` is the number of entries in the fixture outbox when it ended and whose `withheld` is the number of reports it withheld, a report counted once for its several findings, and `status <thread> --detail` shows the three in its `loop` block
- SIL-AC67 (SIL-B57): Two fixture exits that each send one report to another repository leave two `loop_summary` records that each hold `notice` naming the repository, the signed-in account, the verb `improve reports` and the switches `--dry-run`, `loop_dry_run`, `TEMPERGRAPH_AUTONOMY=record` and `TEMPERGRAPH_LOOP=off`, a fixture exit that sends only to the run's own repository or sends nothing leaves none, a run whose repository cannot be read gets the notice, and `status <thread> --detail` shows it in its `loop` block
- SIL-AC68 (SIL-B58): A fixture loop child with standard input closed, and one whose loop log cannot be written, each send a report to another repository against a memory code host, end with no wait for input, leave the report on the host and leave the thread's exit code as it was
- SIL-AC69 (SIL-B59): Fixture threads started by a person, an agent, a pipeline job and a caller of kind `unknown`, each sending to the same other repository, leave equal `notice` values
- SIL-AC70 (SIL-B60): `improve reports` on a fixture state root that holds a sent, a waiting and a withheld report prints them newest first by the time, in text and in `--json` with the same facts, lists the reports of real fixture exits with their unit and thread and with `counts` equal to the newest summary's `waiting`, lists a report that waited and was then sent once, lists a send that only a loop log holds, and with `--all-roots` lists the reports of every root of a fixture machine index
- SIL-AC71 (SIL-B61): `improve reports`, in both forms, on a fixture state root against a code host that records every request, leaves the state root's hash unchanged and sends the host no request
- SIL-AC72 (SIL-B62): After a fixture loop child has ended having sent two reports to another repository and left one waiting, `attention` shows both reports with their links, 1 waiting, 0 withheld and the notice, carries `sent`, `waiting`, `withheld` and `notice` in its `loop[]` entry with `--json`, and leaves the state root unchanged
- SIL-AC73 (SIL-B63): A fixture `run`, `resume` and `rerun` with `TEMPERGRAPH_LOOP=inline` that each end in a final exit whose loop sent two reports to another repository and left one waiting print, after the outcome line, each report with its link, `1 waiting, 0 withheld` and the notice, and hold them as `loop` with `--json`
- SIL-AC74 (SIL-B63): A fixture `resume` with `TEMPERGRAPH_LOOP=inline` whose loop sent nothing and left nothing waiting or withheld, and one whose only summary is of an earlier exit, print no line about reports, hold no `loop` with `--json` and exit with the code the run had
- SIL-AC75 (SIL-B64): A fixture `run` paused and resumed to a final exit that files, with the loop detached by default, prints the one line once on standard error after the outcome line, in the text form and with `--json`, naming the repositories, the signed-in account, `--dry-run`, `TEMPERGRAPH_LOOP=off` and `improve reports`, holds `loop` with `after_exit`, `repositories` and `notice`, prints none at the pause, and exits with the run's code when the line cannot be made
- SIL-AC76 (SIL-B64): The same fixture thread ended with `--dry-run`, with a declared `loop_dry_run`, with `loop_dry_run` or `loop_autonomy` at `record` in a settings file, with `TEMPERGRAPH_AUTONOMY=record`, with a declared level `record` and with `TEMPERGRAPH_LOOP=off` prints no such line and holds no `loop`
- SIL-AC77 (SIL-B65, SIL-B62, SIL-B60): After the detached loop child of a fixture exit has sent one new issue to another repository against a memory code host, `status <thread>` holds `reports` with that report and its link, `attention` shows the report, `0 waiting, 0 withheld` and the notice, and `improve reports` lists it with its thread and equal `counts`
- SIL-AC78 (SIL-B66): A fixture loop child whose judges, reviews, proposer and trial each report a cost leaves one `loop_summary` whose `spend` holds each kind with its reported and its estimated cost, with no cap given and with a cap set and reached, and a child that spent nothing leaves an empty `spend`
- SIL-AC79 (SIL-B67): A fixture `run` with `TEMPERGRAPH_LOOP=inline` whose loop spent 1.50 USD prints after the outcome line one line with that total and the cost of each kind and holds `spend` in `loop` with `--json`, and one whose loop spent nothing, and one with the loop detached, print no such line and hold no `spend`
