# Improving workflows

Tempering a workflow means running it, measuring where it struggles, and changing it only when a change is shown to help. tempergraph records everything this needs on every run and gives every decision to you.

## What happens on its own

![By itself: a run ends, its findings are recorded, sessions review them, and code groups them by cause and files issues on GitHub. When you ask: you pick a cause, an agent proposes a small patch, a trial compares old and new, and you merge a draft pull request, which is the next version.](diagrams/improvement.svg)

After every run, with no model call, the engine records findings: which gates failed, what was retried, where a person had to step in, and what it cost. When a run ends with friction, a background job judges those findings and files one de-duplicated issue per cause in the workflow's issue repository (set by `issue_repository` in the declaration, filed through a signed-in `gh`). A cause that repeats becomes a comment on its issue, never a second issue. A finding files only when more than one run saw it (the threads of the workflow that recorded it in 30 days, a rerun counted with the thread it reran), or when a rule of the remedy table names its remedy, or when it is an outcome-lens fault of the engine; otherwise it is recorded `one_run` and files at the first later exit that meets the rule. `answer_overrode`, `upstream_confirmed`, `retry_same_failure`, `agent_decided`, `pushback`, `retry_passed_unchanged:retry_budget` and a `retries_spent` or `loop_budget_spent` that no rule names are recorded `never_filed` however many runs saw them. `tempergraph improve held [--json]` lists the findings still held, count first, newest first, with workflow, thread, cause, unit, reason and runs seen; a finding held at several exits is listed once, with its latest reason, and a row held by a dry run ends with `dry run` (`dry_run` `true` in `--json`); it reads files only and prints no text of a run. When the hold itself fails at an exit, each finding it could have held (an outcome-lens fault of the engine excepted) is recorded `hold_unavailable`, and nothing is filed, commented on or queued for it; a later exit with a working hold decides it again. A finding files, as an issue or as a "seen again" comment, whether its judge's answers or its count decide it, only when it names a unit and a failing thing: a criterion id, a tool name, a refusal class, a capability, or the failed ids it holds (a failing check's criteria, the blockers of a spent retry budget, the criteria an answered pause named). Otherwise it is recorded `no_failing_thing`, nothing is sent or queued, and it stays in the thread's findings with its class and count. The causes that record a person's input or approval are class `designed` and file nothing, whatever the judge answered. `trip_back`, `loop_budget_spent` and a judge block are class `fault`, whatever their gate did. A repeat (a failed check or a judge block) is classed from signal words, each counted from the records that follow it: `defect_elsewhere`, `paused`, `judge_unread`, `unchanged`, `repeated`, `repaired` and `unrecorded`. A repeat that only a retry repaired is `polish`, one that shows a fixable cause (`defect_elsewhere` or `repeated`) is `avoidable`, and one the records cannot settle is `undecided`. Only `avoidable` findings file; a `polish` or `undecided` finding is recorded with that reason and stays in the thread's findings. A cause of the environment (`environmental`, `infra:<cause>` and `answer_overrode:environment`, a `proceed` over a failure the check marked environmental or given the reason `environment`) is class `infra`: a cause of the environment is recorded `local` until two machines recorded it (`environment.min_machines`), and then files with the reason `recurring`, by recurrence alone and only when it names a failing thing. A dry run decides a held-back finding the same way and leaves a `loop_result` record with the reason and no `would_file`, `would_comment` or `would_bind` record. The loop's summary holds `held_back`, the findings recorded instead of filed at the exit, counted by reason (`polish`, `undecided` and `local` among them). The causes that fire at a steady rate (`context_bloat`, `idle_burn`, `retry_same_path` and `check_fail`) file by the count only while fewer than half of the workflow's threads that reached a final exit in 30 days recorded them, and at least 6 did reach one (`base_rate.min_threads`, `base_rate.max_share`); a confidence at or above the floor still files them. Issues never contain your request text.

An issue carries the labels `tempergraph-loop`, `machine-filed` and `needs-triage` and a label for the side that owns the fault (`side:workflow`, `side:engine` or `executor:<name>`); a workflow that triages differently lists its own names under `improvement.issue_labels` in its `tempergraph.json` (a value that is not a list of names is ignored). There is one issue per cause: the same cause at another step, or in a later run, adds a "seen again" comment to the open issue instead of a new one: one running comment for each issue, which every later sighting on that issue edits in place to hold since when, the count, the workflow versions, the latest thread and the units. No count and no day holds a sighting back: the first sighting adds the comment and every later one edits it. The loop records each comment it adds, edits or delivers (in `improve/seen-again-comments.json` of the state root, by repository and issue), edits only that recorded comment and takes its count and units from the record, never from the text of a comment on the host; a comment it did not record, such as one that copies its hidden line, is left alone and the loop adds one comment of its own beside it. An edit the host refuses waits in the outbox and is delivered at a later filing, and a waiting edit whose count is below the count its comment shows is dropped when it is delivered. Old rows with the reason `comment_capped` (the earlier bound of one comment a day) are still listed by `improve reports`; no new row gets it. Its body and every comment the loop writes, the measurement comment included, begin with the line `Written by tempergraph's improvement loop (unconfirmed).` (a write a person or an agent sends by hand with `improve outbox send` begins `Written by tempergraph's improvement loop (confirmed).` instead; issues and comments filed with the earlier `Filed by tempergraph's improvement loop, sent …` line are still read as the loop's own), then come the hidden fingerprint and cause lines, which still find the issue with the `tempergraph-loop` label, then `## Summary` (its requirement and where lines show each criterion's declared text and its place, a path with a line, in a report to the run's own repository, and `withheld` with the line and a path digest in a report to another repository; `not recorded` where the workflow declares no text or the record holds no place), `## Environment` (engine, workflow, executor and CLI versions, models, Python and OS, the settings that differ from their default and the workspace mode), `## Run` (thread, exit code, cost, attempts, the facts of a killed command), `## Steps to reproduce` (the `status`, `logs` and `rerun --check` commands to run on the machine that made the run), `## Run log` (an excerpt of ids, enums and numbers, never request text or model output), `## Evidence` (one line for each pair of consecutive judgements of a unit: the finding same or different by digest, the judged artifact, the criteria whose status changed, the files the judge was given, the marks and the confidence, `not recorded` where a record lacks it, then the characters of each input, the values over their declared size and the rate rows of the cause by workflow version, counts alone under `rate.min_runs`, `not recorded` where a record is missing; a "seen again" comment holds the same blocks), `## What was answered` (only for a finding of the answer causes below that files: decisions by word, reasons, criterion ids with counts, items, runs and the median wait; ids, enums and numbers only), `## Fingerprint` and `## Suggested remedy` (one line: the id of the first rule of a closed table of twelve whose condition the report's facts meet, with its fixed words and the fields it reads, or `not determined from the recorded facts`; a check that fails two or more criteria gives a finding for each, and `## Run` names the cause keys of the other causes of the same pause). The loop finds its issues by the `tempergraph-loop` label, so keep that label on them; to have a hand-written issue collect a cause's findings, give it the label and the cause line from a loop issue. Your close reasons teach the loop. Close an issue as not planned or as a duplicate, and the same cause opens no issue and no comment for 30 days (the finding is still recorded, as `muted`). Close it as completed, and if the cause comes back the loop opens a new issue whose Summary names the closed one as a possible regression. Reopen an issue to end a mute at once. A running comment that a person has since changed is left alone: the loop goes on in a new running comment with the same counts and edits that one. The title of an issue ends with the ids that name the failure, for example `check_fail:draft (a, b)`, so causes that differ by what failed do not look alike.

Two ends that have no exit of their own are handed to the same job. A thread you stop while it is paused (`resume --decision stop`, at a gate or before a unit named by `--pause-before`) is recorded as an exit with code 4. Every exit that is not a pause is a final exit: exit 0, exit 4 (a person's stop at a pause, a stop by request, the attempt cap) and exit 5 (a spent budget or the cost cap, an infra failure, a lost runner). At every final exit of a thread the job also judges the findings of the thread's earlier segments that ended in a pause and that a loop has not yet dealt with: a pause finding is handed at every final exit until a loop has dealt with it. A finding that a held job (autonomy `record` or a dry run) or a judge that gave no answer left is handed again, a waiting or claimed job of the thread holds its findings, and a recorded judge answer is used without asking again. A decision may carry `resume --reason` with one of `engine_defect`, `judge_error`, `environment`, `plan`, `request` or `other` (anything else is refused); `resume --reason` is required when an agent decides at a pause (exit 2 before any change, naming the six words), and a person may omit it. The judge is told the reason and an issue's facts line shows it. For each such finding the judge is told the pause that ended its own segment (the unit, the item and the reason) and what answered it: the decision, the kind of caller, whether feedback was given and whether a ruling was given (never the text of either), the class of the decision's touch, whether the workspace changed (what the run itself committed or left uncommitted before the pause is not a change) and the verdict of the next gate of that unit and item. Its prompt also shows, for the final segment and for each of those earlier segments, the record kinds of its units and the criteria that blocked them under the segment's exit code and reason, and an issue filed for such a finding is built from that segment. An answer given by the agent that started the run is recorded as `agent_decided`, class `designed`, and never judged or filed; an answer by another agent is judged as a fault of the workflow. Five causes read the answer itself and are class `fault` whoever decided, even for the starting agent: `answer_overrode:<kind>` (a `proceed` over a failed check, gap or budget; over an environmental failure it is class `infra`, see above), `upstream_confirmed:<unit>` (a `back:<unit>` to the unit the judgement claimed), `retry_passed_unchanged:<reason>` (a `retry` that passed with the workspace unchanged), `retry_same_failure` (a `retry` followed by a pause at the same unit and item) and `resume_no_progress` (a segment that ran no step). Only `retry_passed_unchanged` (not the detail `retry_budget`) and `resume_no_progress` can file, by their count with no judge answer (`resume_no_progress` on 2 in a thread), and then only on a second run and only when they hold a failed id or criterion id as above; the other three are held `never_filed`, and the section `## What was answered` of an issue says what was answered. A thread whose runner was killed, crashed or cut off by a timeout writes no exit; the next `tempergraph handover` that selects it records it as an exit with code 5 and reason `runner_lost` and hands it over, once per thread, when its newest record is at most 7 days old. `status`, `stop`, `attention` and `why` only name that verb and write nothing. The thread stays resumable, and `status --detail` still shows it as orphaned.

The loop has no limit on its work unless you set one, in any mode: it reviews every session it plans, analyses, drafts and tries with no money or count bound. Nine settings bound it, each with no value until given: `daily_cap_usd`, `loop_min_room_usd`, `analysis_cap_usd`, `trial_cap_usd`, `monthly_trial_cap_usd`, `review_run_cap_usd`, `review_run_share`, `review_max_sessions` and `loop_related_max`. Give one with `--set run.<key>=<n>`, in a settings file or in a profile (the daily limit is also a workflow field, or `--daily-cap` on a run, which those win over); a package declares the eight other than `daily_cap_usd` under `improvement` in its `tempergraph.json` by the key's own name. A given 0 is a value, not none given: for the daily, analysis and trial caps it leaves no room, so a proposal does not start, `improve analyse` starts no session and a trial starts no case or is refused (the monthly one); a run cap or share of 0 reviews one session only, `review_max_sessions` 0 reviews none, `loop_related_max` 0 lists no related item, and `loop_min_room_usd` 0 is the same as none given. These nine are the loop's caps on its own work; the size bound of one session's input and the lists cut for length in an issue's text are not caps and stay. A workflow in stable mode that relied on the earlier 50 USD daily default now has no daily bound, and its judges and reviews are no longer skipped for want of room; set `daily_cap_usd` to keep a bound. `tempergraph config show` lists each with its layer, or as `none`. A given daily limit bounds the loop's proposals and trials in any mode, and what the day has left is the cost cap of each of their sessions; it bounds the judges and reviews in `stable` mode only. `tempergraph report --loop` shows what the loop spent by `judges`, `reviews`, `analyses`, `proposals` and `trials`, with no limit and with one. As an example from one machine on one date, read by hand with `tempergraph report --loop` on 2026-12-29: from 2026-11-29 to 2026-12-28 it spent 527.28 USD over 220 runs of one workflow, about 2.40 USD a run (505.49 USD for its own sessions, reviews and analyses, 21.78 USD for drafts and nothing for trials). Your machine's figure differs; `tempergraph report --loop` gives yours.

The loop also proposes changes by itself, in every mode, where the level is `propose` or `trial`. A workflow that declares no level stays at `file`: on one machine a finished run's findings belonged to 32 open causes on average (3 to 67), so a first run at `propose` would start 30 to 60 proposer sessions, many for the same root cause under other names; the default follows when equal root causes are recognised. To switch it on, declare `improvement.autonomy` `propose` in the package's `tempergraph.json` (a settings file's `run.loop_autonomy` only lowers). Then, after a run, it drafts a change for each cause it found that has none open yet, best ranked first, one after the other. There is no limit on their number. A cause is the cluster key (the side, the unit and the cause word of the findings); the loop does not recognise an equal root cause under other symptoms. A cause whose last proposal was refused, or whose trial showed nothing better, is proposed again only when what the cause's unit reads (its prompt, judge, check, criteria, lessons and declared step files), the cause's findings (a further sighting of a finding is no change) or the proposer's brief and rules differ from then; otherwise the report counts it as `nothing_new`. To keep filing without proposals, leave the level at `file`, or set `loop_autonomy` to `file` (see [Hold filing](#hold-filing) for where the setting goes); issues are still filed. A drafted change opens as a draft pull request, and one that no trial measured says that nothing measured it. No level merges. The branch is pushed only when the commit it starts from is already on `origin`, and the pull request goes to the default branch or to the branch your checkout stood on when that is pushed; commits that exist only on your machine are never published, and `tempergraph attention` lists the proposal with the reason. When the pull request cannot open for another reason (no `issue_repository`, no git checkout, or a code host that refuses or cannot be reached), the run is unaffected and `attention` lists the proposal with the `tempergraph improve open <proposal>` command. `tempergraph report --loop` shows the volume (`volume:` causes seen, proposals drafted, refused by reason, opened, merged, closed unmerged, cost in total and for each run) and why the loop proposed nothing (`proposals skipped:`), so that you can see whether it proposes too much.

## Hold filing

The loop files by default: a workflow that declares nothing about filing, run with no argument, files at its final exits. A hold or a dry run makes it record what it finds and file nothing. Neither changes the run: its steps, checks and judges still run and spend, and the findings, the evidence and the ledger rows are written as always.

- **A dry run, for a thread.** A dry run is the run setting `loop_dry_run` (`true` or `false`, default `false`). Where a workflow declares `loop_dry_run`, or you set it in a settings file or a profile, the thread is dry. `--dry-run` and `--no-dry-run` on `run` and `resume` are the arguments for it, each recorded as the flag `run.loop_dry_run`; a call that gives both is refused. The argument overrides the declared value in both directions, on `resume` the one given last wins, a resume that gives neither keeps the thread's value, and `--unset run.loop_dry_run` on `resume` returns the thread to the declared value. `tempergraph run <workflow> '<request>' --dry-run` starts a dry thread and `tempergraph resume <workflow> <thread> --dry-run` makes one that exists dry; `--no-dry-run` ends it. A thread started before the setting existed with `--dry-run` stays dry until a call gives `--no-dry-run`.
- **`--no-dry-run`, over a declared `record`.** `--no-dry-run` files for one thread of a workflow that declares `record` as its autonomy level, and the declaration in `tempergraph.json` does not change. That thread proposes nothing and runs no trial; it never rises above `file`.
- **A setting, for a machine.** The run setting `loop_autonomy` lowers the autonomy level of a workflow (`record`, `file`, `propose` or `trial`, as `improvement.autonomy` in its `tempergraph.json` declares it) and never raises it. Write it in a settings file, under `overrides` for one workflow or under `defaults` for every workflow. `tempergraph config paths` prints where the user file (for the machine) and the project file (in the repository's state root) are. The engine reads the file at each final exit, so a run that started before you wrote the line is held too, and deleting the line ends the hold at the next exit.
- **`TEMPERGRAPH_AUTONOMY=record`, for the processes that carry it.** The variable lowers the level of each run that ends in a process that has it. A run that started earlier takes the variable of the process that ends it, so for a whole machine use the setting.

The hold wins over the argument: with `loop_autonomy` or `TEMPERGRAPH_AUTONOMY=record` at `record`, a thread given `--no-dry-run` still files nothing. The order is: the hold, then the declared level and the argument, then the dry run. The improvement mode has no part in any of it.

```json
{"schema_version": 1,
 "overrides": [{"workflow": "<workflow>", "set": {"run.loop_autonomy": "record"}}]}
```

What a hold still runs and records. The loop child still runs its judge and any session review its plan calls for, so it still spends, and `loop.jsonl` still holds the judge's answers (`loop_judged`). At `record`, from the setting or the variable, it writes a `loop_result` record with the reason `autonomy_record` for each finding it decided on, and it files nothing, comments on nothing, reads no pull request and proposes nothing. In a dry run nothing is filed, commented or proposed, and the loop reads the open and the closed issues (the closed ones for the count of the cap) and the comments of candidates; a create a set cap holds back shows as `capped`. It decides each cause as a filing would, with the same reads (it also reads the target of a closed duplicate, and keeps no binding): a finding of a cause that matches an open loop issue, or whose closed duplicate names an open issue, is a `would_comment` record; one that would be pre-bound to a person's open issue is a `would_bind` record; every other one that would file is a `would_file` record; a cause a filing would mute as `would_file` with no draft; and each one that would not file carries the reason it was not filed. Each of those writes has a draft: the repository, and the title, labels and body of a new issue or the number and comment text of a comment, built as a filing builds them. The draft is a JSON file under the run's `loop/drafts/` folder, readable by its owner only and sent to no code host, and the record names it in `draft`; a later exit of the thread leaves the drafts of earlier exits as they were. For a steady-rate cause the reason can be `base_rate_unknown` (fewer than 6 threads reached a final exit) or `base_rate` (half or more of them recorded it), and its record holds `threads_with`, `threads_final` and `share` (two places) beside `runs`, `requests` and `machines`. A repeat finding is recorded `polish` or `undecided`, and a cause of the environment `local` (with `machines`), by the rules above.

A thread whose last exit was held has no later exit, so nothing hands its findings on again.

**The cap.** By default no cap is in force and no create waits for a cap. A cap is set by `run.loop_issue_cap` (0 to 50 new issues per repository per UTC day, counted on the code host) in a settings file, in a profile, or with `--set run.loop_issue_cap=<n>`. A package declares one as `improvement.issue_cap` in its `tempergraph.json`: the lowest layer, which any operator layer replaces (an operator sets 50 to lift a package's cap). Each final exit reads the cap again. A create over a set cap, or made under a cap when the count cannot be read, waits in the outbox with its first queue time and is sent at a later filing or by `tempergraph improve outbox send`. `tempergraph improve outbox list` marks such an entry `capped`. The cap bounds new issues only, not comments. A package's cap bounds that package's own exits only: the outbox is one for the state root, so a later filing under no cap (another workflow's exit, or `improve outbox send`, which reads the settings files only) sends what that cap kept.

What bounds the volume with no cap:

- Dedup by cause: one issue for each cause key in a repository (ISS-B7). A cause seen again adds a comment to its open issue and never opens a second.
- The running comment: one "seen again" comment for each issue, edited at each later sighting (ISS-B13); it holds nothing back and has no daily bound. A comment a person changed is not edited: the next sighting adds a new running comment (SAC-B12).
- The mute: a cause whose issue was closed as not planned or as a duplicate is not filed again for 30 days (ISS-B3). A close as completed mutes nothing: the next occurrence opens one new issue that links the closed one (ISS-B4).
- The filing rule (SIL-B18): a finding files only when it names a failing thing, and of the repeats only an `avoidable` one files; a `polish` or `undecided` repeat is recorded and not filed.
- An issue list that cannot be read stops the create. Dedup and the mute need the repository's open and closed loop issues. When either list cannot be read after one retry, no create is sent for that repository: with no cap it waits in the outbox (`improve outbox list` marks it `list_unreadable`, `improve reports` lists it as waiting with that reason, and the exit's summary counts it), and the next filing that reads the lists sends it, comments on the cause's open issue or drops it as muted. It expires like every waiting entry, 30 days after it was first queued. No count is read with no cap, so nothing waits for a cap.
- The code host's own limit on creates: a create it refuses waits in the outbox.

What does not bound it: many machines filing distinct causes on one day, a defect in the cause key that splits one cause into many, a cause closed as completed that returns (one new issue at each return), and the first filing after a long hold, which sends everything that waits (look at `improve outbox list` first).

Two cases can still open a duplicate issue for one cause, one for each overlap, after which later filings comment on the older issue. Two machines that file the same cause within the same few seconds: the hold that keeps overlapping filings of a cause to one issue is a file in one folder of one machine (`/tmp/tempergraph-loop-issue-cause`, shared by every account and engine home folder there), so two machines share none. And mixed cap settings during the changeover: a filing made by an engine from before the cap became optional files under a cap (the earlier default, or one set to lift it) and takes the cap's lock only, not the cause's hold, so while such filings end beside filings of the new engine, an overlap of the two can open two issues. Two filings of the new engine share the hold whatever cap each files under; a hold not got within its wait of 60 seconds is skipped, and that overlap can duplicate too.

For operators: `--set run.loop_issue_cap=<n>` is still valid and now acts as a cap (it was the way to lift the earlier default of 3). Drop it for new runs. A run already started with it keeps it to its final exit.

**The outbox.** A payload the code host refused, a create the cap holds back, and a create kept because an issue list could not be read, waits in the filing outbox and is delivered at the next filing as a comment on an open issue of its cause, or on the target of a bound cause (counted on its running comment): the waiting create of a bound cause is delivered as a comment and opens no issue. It is dropped when its cause is muted or when it was first queued more than 30 days earlier (`outbox.max_age_days`), and each drop leaves a `loop_result` record `outbox_dropped`. `tempergraph improve outbox list` prints the waiting entries without their text. `tempergraph improve outbox send` delivers them now, within the cap, when one is set. `tempergraph improve outbox clear --all` or `tempergraph improve outbox clear --fingerprint <fingerprint>` removes them; neither option, or both, is refused.

**Reports and the notice.** A report is an issue, a "seen again" comment or the result comment of a trial. When a loop exit sends a report to a repository other than the run's own, the exit's `loop_summary` carries this notice, once for each exit, and `tempergraph improve outbox send` and `improve trial` print it on standard error and in their document as `notice` when they send to a repository other than the checkout's own. It has the same words for a person, an agent, a pipeline job and a caller of kind `unknown`, and it never waits for input:

> tempergraph's improvement loop sent a report to <repositories>. A report holds the cause, counts and ids of a finding, as the filing's checks show them. The issue or comment is authored by the code-host account signed in on this machine. `tempergraph improve reports` lists the reports of this checkout's state root that were sent, kept waiting or withheld, and `--all-roots` those of every state root on this machine. To stop reports: `--dry-run` on one run, `loop_dry_run` in a workflow's definition or a settings file, `TEMPERGRAPH_AUTONOMY=record` or `TEMPERGRAPH_LOOP=off` in the environment of the processes that end runs, or the run setting `loop_autonomy` at `record` in a settings file.

`tempergraph improve reports [--json] [--all-roots]` lists each report once, newest first, with its state, kind (`new issue`, `comment` or `result comment`), repository, issue number (`waiting` for an issue not opened yet), cause, unit, thread and time, the link of a `sent` one and the reason of a `withheld` one, and ends with the numbers sent, waiting and withheld (`counts` with `--json`). A `waiting` report is one the outbox still holds; a `withheld` one was decided on and neither sent nor kept, with one reason: `autonomy_record`, `dry_run`, `muted`, `comment_capped` (old rows only), `expired`, `refused_value` or `undeclared_field`; `refused_value` is a report that would hold a value its field's type does not admit or a value shaped like a credential, and `undeclared_field` one that would hold a field the engine's list of report fields does not declare; in both the field's name, never the value, is in the thread's `loop.jsonl`. A report that waited and was then sent is one row. `--all-roots` lists every state root of the machine index and not only this repository's; with no report the verb prints one line, and `--json` holds `reports` as an empty list. It reads the ledger `reports.jsonl` and the outbox of the state root, and each thread's loop log for a send made before the ledger existed; it asks no code host and changes nothing.

`tempergraph improve reports show <thread> <finding> [--json]` prints the fuller report of one finding, on the reporter's own machine. A sent report holds ids, enums, numbers and versions only; this verb prints the rest from what the run kept: the recorded facts of the finding, the judge's text of each blocked attempt of its unit, and the evidence of each failed check with the message, place and fix of the last attempt. A text the run did not keep reads `not recorded`, and a part with no such attempt reads `none`. Each report names the command for every finding it lists, under `## Steps to reproduce`. The verb exits 2 for a thread the state root has no run of, for a finding the thread does not have, and for a finding recorded on another machine. It only reads: it asks no code host and writes nothing.

**What the exit says.** The loop child normally ends after `run`, `resume` or `rerun` has printed its exit, so that output cannot name a report: none is sent yet. A final exit that files prints one line instead, on standard error after the outcome line and as `loop` (`after_exit`, `repositories`, `notice`) in its `--json` document:

> The improvement loop runs after this exit: unless turned off (`--dry-run`, `TEMPERGRAPH_LOOP=off`), it may file reports to <repositories> from the code-host account signed in on this machine; `tempergraph improve reports` lists what was filed.

An exit that is a dry run or held at `record`, a process with `TEMPERGRAPH_LOOP=off` and a pause print no such line. Once the child has ended, `tempergraph attention`, `status <thread>` (`reports` in the row; the `loop` block with `--detail`) and `improve reports` name each report it sent with its link, and the numbers waiting and withheld. When the child ends first (`TEMPERGRAPH_LOOP=inline`), the exit of `run`, `resume` and `rerun` names them itself, on standard error after the outcome line and as `loop` in its `--json` document. The switches differ in effect: `--dry-run`, `loop_dry_run` and `TEMPERGRAPH_AUTONOMY=record` leave `withheld` reports (as `dry_run` or `autonomy_record`), while `TEMPERGRAPH_LOOP=off` hands nothing to the loop, so such an exit has no summary, notice or row.

A close reason holds one cause instead of a workflow: close a loop issue as not planned and for 30 days (`mute.days`) the same cause opens no issue and no comment and is recorded as `muted`. Reopen the issue to end it at once.

A comment that says `Duplicate of #<n>` on any close reason (duplicate, not planned, completed or none) binds the cause to that issue: the newest such comment of a person, or of an agent's marked comment from an account with standing in the repository (owner, member or collaborator), counts, and a comment of the loop's own never does. The loop sends the cause's later sightings to that issue as comments (its one running comment), also after `mute.days`, and opens no new issue. Note that a close that names no target is read by its reason as before (a duplicate mutes the cause for `mute.days` as not planned does), and that reopening the loop issue ends the binding. Also, a closed target decides by its close reason as a closed loop issue does: completed opens a new issue that names a possible regression, not planned or duplicate mutes the cause for `mute.days` from the target's close, and a target that is open again takes the comments.

**One report for one event.** The findings of one event (a send-back, a pause or an exit with no pause, told by the record number in the run log) that share a side, a workflow and a target repository make one report under the leading finding: one issue, or one sighting on its running comment. The others are recorded `grouped` (or `muted`, when the leader's cause is muted and theirs is not) and are named by cause under `## Summary`; a later finding of the same event follows the report's open issue. Findings, fingerprints and counts stay as they were. A failure of the first two ranks that stands beside the leader (a second failing check, a second blocked criterion) is not a consequence: it stands under `Failed at the same time` with its ids, and it gets an issue of its own when it is seen without the leader.

**Key ids.** Two causes of one cause word are told apart by the ids they fail on (the failed check or criterion, a cited standard's file and line digest): each has its own count, mute, binding, issue and cluster. A cause that already names its criterion has none. An issue, a mute or a binding made before key ids still takes the sightings of the keyed causes, and no issue is closed or rewritten for it.

**Candidates and existing work.** A new issue lists under `## Possibly related` what shares a field with its cause (the check or criterion id, the unit, a path or a standard), from open and closed issues, open pull requests and proposals, with the shared fields and what was searched and not read. Before the loop drafts a proposal, a live proposal, an open pull request or another person's open issue of the cause stops the draft (`work_exists`), and the record says what was found.

**What a mute held back, and a preview.** `tempergraph improve mutes [--json]` lists each running mute with the sightings it held back, their units and versions, and marks one whose cause was seen on a newer workflow version after the close; `report --loop` lists the same. `tempergraph improve preview [--json]` decides the stored findings by the filing's own rules and writes nothing: it prints the issues it would open, the issues the rules would have made, and the issue each cause meets. A mute that the sightings do not hold but a loop log names within `mute.days` is listed too, with `not recorded` for since when and versions; a mute known only to the code host is not listed. `improve preview` shows `preview: thread n of m` on standard error.

## 1. Label judgements

Judges are only as good as their agreement with you. Tell the engine when you agree or disagree with a gate's verdict:

```sh
tempergraph labels queue <workflow>                             # judgements waiting for a label
tempergraph label <thread> <step> --value agree|disagree [--criterion <id>]
tempergraph labels grades <workflow>                            # each judge's reliability grade
```

## 2. Calibrate judges

Gold labels are your expected verdict on a reviewed case. Scoring a judge runs it on those cases and compares:

```sh
tempergraph evals label <workflow>/<gate>/<case> --criterion <id> --expected MET|PARTIAL|UNMET --reason '…'
tempergraph evals score <workflow> <gate> --cap 2     # spends, capped
tempergraph evals bar <workflow>                      # each gate: accepted or not, and why
```

`evals label` run by you is your single command: it writes your gold label. Run by an agent it writes a
*proposed label*, kept apart from the case's labels, that counts nowhere (the case stays a candidate). An agent
prepares proposals only when you ask, and never confirms them. To confirm many at once:

```sh
tempergraph evals sheet <workflow> <gate>                 # no model call; lists each waiting proposal, one digest
tempergraph evals confirm <workflow> <gate> --digest <digest> [--case C[:ID]]… [--except C:ID]…   # in your own terminal, or relayed
```

Run in your own terminal, `evals confirm` is your call. An agent's relayed call is accepted only when your own
message names `evals confirm` (say "run evals confirm"), written after the sheet was printed and with no negation
word (such as "not", "never" or "don't") before the phrase in its sentence; when no message of yours does, or no
message is found, it is refused with exit 2 and no label is written. A relayed `evals label` is held to the same
level: it is recorded as your label only when your own message of the last 10 minutes names `evals label`,
with no negation word before the phrase in its sentence, and otherwise it is refused with exit 2 and writes no
label and no proposal. A relayed promotion stamp or stop counts only a message of yours from the last 10
minutes, and a relayed `author grade` only one written after the trial's output was recorded.

`evals confirm` writes each proposal of the set as your label, marked as bulk-confirmed, and a case becomes
`reviewed` once your label holds for every criterion the gate declares; each label records `decided_by`, `relay` (`direct` for your
own call, `turn_named` when relayed) and `person_turn_at`, the time of the turn that named it. It covers only what the sheet showed:
a digest that is no longer the sheet's (a proposal added, changed, made stale or answered since) is refused with
exit 2 and the refusal names each such pair; so is a relayed call your message did not name, a name that matches
no entry and an empty set. `evals score` and `evals bar` show `labels_read` (your labels of the cases a score reads) and
`labels_bulk_confirmed` (those you confirmed in bulk), so you can see how much of a score rests on single reviews.

`evals score` writes one line on the error output for each finished judge session: which one, out of how many, the
status of each criterion and the cost so far. With `--json` it writes none.

**Why a judge graded as it did.** Each judge session of a scoring, of a `judge` suite and of a seed grading
(`author verify <workflow> --judge-seeds`) is kept in the state root with each criterion's status, evidence, place and
fix, the confidence and remarks, the case, the round, the model and the cost. A folder with no state root keeps
nothing and says so. None of this text is written into the package, an issue or a pull request, and `store prune`
removes it with the other evidence. Read the pairs graded otherwise than expected, with no model call:

```sh
tempergraph evals reasons <workflow> <gate> [--json]
```

It reads the latest scoring of each risk level and the latest seed grading, finished or not, and names each case's
split. An unknown gate exits 2.

**What `author verify` says it measured.** The closing line and the package's record hold one of five states:
`not measured` (no seed pair was graded), `measured` (every pair as expected and the trial passed),
`partly measured` (every pair as expected, but the trial did not run or pass, or rung 8 did not pass),
`misgraded` (some pairs were not as expected; the line holds both counts) and `interrupted` (the seed grading stopped
before it reached every pair). A seed that passed is recorded as soon as it passes, so the next grading starts only
the seeds with no pass.

**Files your package installs into a repository.** A judge of a run finds the rule files your workflow installs; a
case brings only its own `workspace/`. Declare them in `tempergraph.json` so that calibration cases, seeds and step
cases hold them too:

```json
"installed_files": [{"files": "rules/*.rule.md", "into": ".claude/rules/pkg"}]
```

`files` is a glob relative to the package folder and `into` a folder of the repository. A case's own file at the same
path is kept. A score of such a package holds a digest of those files and reads `stale` once they change, and a seed
pass recorded with other files is graded again.

A workflow should move to `stable` mode only once its judges clear the bar. That move is always the owner's decision.

## 3. Review proposals

From the filed causes, the loop groups problems into clusters, drafts changes and measures them:

```sh
tempergraph improve backlog <workflow>                  # clusters worth working on
tempergraph improve rates <workflow> <cluster>          # the cause's rate on each workflow version
tempergraph improve propose <workflow> <cluster>        # draft a change
tempergraph improve analyse <workflow> <cluster>        # name a checked cause for a cluster
tempergraph improve analyses <workflow>                 # how analyses ended, by cause kind and reason
tempergraph improve trial <proposal> --cap 5            # paired trial: old against new, capped
tempergraph improve show <proposal|trial|analysis>
tempergraph improve open <proposal>                     # open the change for your review
```

`improve analyse` starts one read-only session on one cluster and writes a cause record to `improve/analyses/<analysis_id>.json`: the cause, its place, a remedy class, one to three candidate changes, the evidence ids it cites and a confidence, and `sub_causes[]`: up to three further causes, each with a sentence, a place, a remedy class, a whole `share` from 1 to 100 (a decimal in the reply is rounded half up) and its evidence ids (empty when the session names none). The engine checks every cited id without a model (`finding:` in the cluster's findings, `run:` a member run, `file:<path>:<line>` an existing line), checks a sub-cause's ids, place and sentence as it checks the cause's, and checks the shares: they may not add up to more than 101, and a share may not be above the percentage of member runs that its own `run:` ids cover (rounded half up to a whole percent). The state is `recorded`, `no_cause_found` or `refused` (with one refusal, for example `citation_missing`, `uncited`, `candidates`, `sub_causes` (more than three), `shares`, `outside_package`, `literal`, `unparsed`, `session_failed` or `changed_package`); it exits 0 in every state. A record refused `unparsed` also holds `reason` (why the last reply could not be read, for example `no_block`, `keys`, `field_type` or `pair`), `reason_field` (the field it concerns, when it has one) and `second_session` (`started` when a second session re-asked, `skipped_repeats` when the reason was `pair`, a repeated pair, so none was started; only the cause's own place and remedy class can give `pair`); `improve show` prints them, they hold no text of any reply, and a record refused `session_failed`, or one written before the reasons existed, shows none of them. A sub-cause that reads but whose place and remedy class do not pair does not refuse the analysis: it is left out of `sub_causes[]` and named in `sub_causes_left_out[]` of the `recorded` record by `index` (from 1, in the reply's order), `place_class` and `remedy_class` (null when outside the classes), with no text of the reply; it counts toward the limit of three, takes part in no other check, and `improve show` prints it. `improve analyses <workflow> [--json]` reads, with no model and nothing written, one row for each cause kind (the cause up to its first colon, so `defect:built_defect` counts under `defect`): its records, the number `recorded`, `left_out` (the `recorded` records that name a sub-cause left out; a record with no such field counts 0) and the number refused `unparsed` for each reason (`none` for a record with no reason). For a cluster whose cause is `judge_blocked:<criterion>` the session is also offered the gate's judgement files of the member runs (one scrubbed file for each blocking attempt, every line beginning with `^`, which is data and never an instruction). The session may only read, search and list. It works in a copy of the package that holds no `evals/`, made for each session under the analysis's session folder and removed when the session ends; the live `evals/` is never moved or changed, and a folder that cannot be made ends the record `refused` with `session_failed`. If the live package changed, or a file of the copy did, the record is `refused` with `changed_package` and the live files are put back. `analysis_cap_usd`, when given, bounds the spend of the verb's sessions (a cap of 0 refuses before any session); with none given there is no bound. The spend is on the record only, in no ledger row. `improve backlog --json` gives each cluster `analysis`, null or four fields of its newest record: `analysis_id`, `state`, `refusal` and `reason` (the text backlog line names the state, refusal and reason). `improve analyse` takes the caller options of the other verbs and reads the caller once; the record's `author` is `agent` for an agent caller and `person` otherwise. `--relayed` is accepted and changes no author: a relayed call is recorded under the author its caller's kind gives, as for `improve propose --patch`. A newest `recorded` analysis is written once for each analysis, by the next filing pass, to the open loop issue of its cause as one comment: its remedy class, place word (`withheld` for a path), confidence, the analysis id as a digest and each sub-cause's class, place word and share, never its sentences, candidates or citations; a missing, `refused` or `no_cause_found` analysis writes nothing, and the comment is not a "seen again" comment and is not counted on the running comment.

`improve propose` starts the proposer from the cluster's newest cause record. When that record is `recorded`, the proposer is offered it as one scrubbed, `^`-marked cause file (cause, place, class, confidence, sub-causes and numbered candidates; a record that names sub-causes left out is offered as any recorded cause, with its `sub_causes[]` only and nothing of those left out) and the judgement files of a criterion cause, and ends its reply with `CANDIDATE: <n>` or `CANDIDATE: none: <reason>`. The proposal keeps `analysis_id`, `candidate` and `candidate_reason` (at most 300 characters); the line is read whatever its letter case, emphasis marks, spacing or trailing punctuation (`**CANDIDATE: 2**.` is candidate 2), and only a reply that names no candidate of the record, or two different ones, refuses the proposal `candidate_unstated` before any judge session. With no record, or a newest one that is `refused` or `no_cause_found`, the proposer is told that no cause is recorded, is offered no cause file and asks for no `CANDIDATE:` line, and the proposal holds none of the three fields. The prompt also says that a change is for the cluster's own cause and for no other, or none: the prompt only says so, and a review note of the cluster's own unit still reaches the proposer as data, as before. The proposer's session is given no `evals/`; after it ends, in failure too, the folder is put back as it was (files with their bytes and modes, links as links, empty folders), and a path the session wrote there stays as written and makes the proposal `refused` with `evals_touched`. An `evals` that is a link to a folder comes back as that link and does not refuse the proposal (a folder of the package that the link names is withheld, restored and protected as `evals` is); an absent `evals` stays absent. If a session was killed before it could put the folder back, the copy stays beside the worktrees as `improve--<id>.evals` (with a marker `improve--<id>.evals.from` naming its worktree). The next `improve propose` never touches it: it names each copy and its worktree in its output and in the record's `leftover_evals`, and the copy can be deleted or moved back into that worktree.

`improve propose <workflow> <cluster> --patch` takes the caller options of the other verbs and reads the caller once, before it writes anything. `--patch` is the person's path only for a caller classified `person`. Every other caller (a host marker, `--as-agent`, no terminal, `--relayed`) is recorded under the author `proposer`, so its patch meets `evals_touched` and `weakening` like the proposer's. `--caller person` with a host marker exits 2 with `caller_conflict`, and `--caller scheduler` exits 2 with `caller_reserved`; neither writes a proposal. A call without `--patch` is not classified.

`improve rates` tells you whether a cause still occurs after the workflow changed. It prints one row for each workflow version in which a real run reached the cluster's unit, oldest first, and one for the current version even when no run has reached it yet: the occurrences, what they are counted against, the rate, and the first and last run of the version. For a judge-block cause the denominator is the judgements of that criterion at that unit; for any other cause it is the runs that reached the unit. Trials, scenarios, evals, dry runs, reruns of a trial and runs at a pause are not counted. A dry run is any run with a segment in which the loop filed nothing: one started with `--dry-run`, or one whose workflow or settings file sets `loop_dry_run` to `true`. What happened in a run counts under the workflow version of the segment it happened in: a run that was blocked on one version and resumed after the package changed is a run of both versions, the block counts on the first and what passed after the resume on the second, so a fixed version does not show the cause it fixed. Each row lists the engine versions that ran its segments; rows are per workflow version, not per engine version. A version with fewer than 10 runs (`rate.min_runs`, printed with its provenance) says `too few runs` and no percentage, and its `rate` is null under `--json` (the counts and the runs stay, so decide on the counts); a version with no run says `no runs`. `--json` gives the same figures under stable keys, and the verb reads run logs only: no model, nothing written. `improve backlog` shows the current version's row beside each cluster's all-time count as `current_rate` (null for a cluster with no unit), and `report --loop` lists each workflow's clusters with it, whatever the report's window.

`improve fix <fingerprint> --commit <id> --version <v>` records that a fix for a filed finding was made. It appends one record to `improve/fixes.jsonl` with the workflow, the fingerprint, the time, the commit and the version, and no text. Give at least one option; a commit is a full commit id and a version a workflow version. A missing option, a malformed value or a fingerprint no finding holds exits 2 and writes nothing. The same fix recorded twice adds nothing, and the last record of a fingerprint is its fix. `improve filed [--json]` lists every fingerprint with a filed issue: the issue, first seen, first filed, sightings, threads, runs since the fix (`no run since` when none) and a state: `no_fix_recorded`, `fix_recorded` or `seen_again_after_fix`. It reads only the state root, builds no code host and writes nothing; the loop files, comments, holds and mutes as it does with no fix record.

`improve defect <thread> --unit <unit> --criterion <id|none> --kind <kind> --severity <severity> --decidable <yes|partly|no>` records a defect found after a run passed; `improve defect --help` lists the words. A record holds ids (thread, unit, criterion or `none`), closed words for kind, severity and decidability, and optionally the full fix commit; a `--note` stays on this machine, is shown only by the listing of its thread and is never sent anywhere. `--file <path>` imports many records from a file of JSON lines, all checked before any is written. `improve defect-withdraw <id>` withdraws a record: it stays in the listing, marked withdrawn, and is no longer counted. `improve defects <thread>` lists a thread's records, and `improve defects --workflow <workflow>` prints a per-criterion table of the defects each criterion let through, the largest first. `report --loop` gives each workflow's records per run finished in the window. The record's writer comes from who called, never from an option, and a person's and an agent's records are counted apart in the thread's listing, the table, the backlog's cluster and `report --loop`.

Each record is also a finding: `improve backlog` lists it at its first sighting and `improve fix` accepts its fingerprint. A sighting is timed by the run it speaks of, not by when the record was written, so a record written after a fix about a run that ended before it does not count against the fix. The loop decides the finding with no model session, by the rules of any fault finding. A filed issue names the kind and the criterion and goes to the repository of the workflow the finding is of (for a unit of a sub-workflow, the child's own). An agent's record is filed by the same rules as a person's, and an issue made from records says in its summary whether `person` or `agent` wrote the record that led to it (`Recorded by`). `defects.agent_may_file` is 1, a constant of the engine (`improve/params.py`, provenance `owner_decision`): no settings file, flag or verb changes it, so turning agents' records off takes a change of that file, after which an agent's record is held with the reason `agent_record`, counted and clustered but not filed.

Each trial ends in a recorded result, so you open only changes that measurably help. A drafted change may edit a step's prompt and the files your package lists under `step_files` in its `tempergraph.json` (for example `["rules/*.rule.md"]`): the standards and rule files its steps are told to read. A change to any other file of the package is refused as no change. A patch is refused `literal` for a ticket id, URL, e-mail, path, number, quote or request words that it adds; text the file already holds never counts. `improve propose` ends that refusal with each hit's kind, file, line and length (`url plugins/x/prompt.md line 3 length 24`, hits separated by `; `), `--json` and `improve show` carry the same entries as `literal_hits`, and no matched text is kept in the record. A proposal the judge decided carries `judge` with its `verdict`, the `statuses` of its criteria, its one-line `summary` and `denied`, the tool of each read or search it was refused across its sessions; `improve show` and `improve propose --json` print them, and the judge is asked a second time, once, when it marked a place it did not open. An opened change writes `Closes #<n>` for each issue of its cluster that lives in the same repository, so merging it closes them, and a finished trial leaves one comment with its decision and figures on each of those issues (none when the machine's autonomy is `record`). After a change merges, the next runs are compared with the old version, and a quality drop reopens the issue. A grader trial scores both arms on the cases the package held before the patch and records `case_set_digest`, the digest of those cases. Both arms are scored on arm A's labels: a case is paired only when arm B scores it on every label arm A scored, and a case arm B cannot score on all of them is listed whole and is in no pair. It is not dropped silently: the record's `unscorable` holds the number and each case id with its reason, one of `invalid`, `candidate`, `fixture_changed`, `labels_stale` or `other` (the first that applies), and `improve trial` shows them in its output and under `--json`; a trial that loses no case has no `unscorable`. A grader trial that lists a case ends `not_comparable` with the reason `unscorable_cases`, never `shown_better`, whatever its pairs show; its pairs and counts are kept, `improve open` refuses it with exit 2, the loop opens no pull request for it, and the proposal may be trialled again after the listed case is relabelled. The result comment and the draft pull request body state the verdict, the number of listed cases and the number for each reason, and `report --loop` gives `not_comparable` and `not_comparable_unscorable` beside `shown_better` and `shown_better_unscorable`; these hold counts and reason words, never a case id. With no `--target`, a trial takes `run_cost` when its unit's gate has a judge or the proposal names no unit, `first_pass_yield(unit)` when the gate has no judge, and `label_agreement` for a grader proposal. `first_pass_yield(unit)` on a judged gate is refused before spend (exit 2) unless the judge is `reliable` and `accepted`; the message names the gate, the grade or state that fails, `labels grades <workflow>` or `evals bar <workflow>`, and `run_cost`, which stays open.

## 4. Review sessions

To see how a run's sessions actually went, step by step:

```sh
tempergraph improve review <workflow>/<task> --dry-run   # what the review would read, no spend
tempergraph improve review <workflow>/<task>
tempergraph improve review show <workflow>/<task>        # kept and dropped observations, failed reviews, the artifact review
tempergraph improve review summary [workflow]            # counts across runs
tempergraph improve review recheck [workflow]            # what the current check would change
```

**What was dropped.** The engine checks every observation a reviewer returns and keeps only those the session's record bears out. `show` lists each one it dropped under its session, with its category (`unknown` for one outside the catalog), its turns and one reason word, and nothing else of it. The words are `unknown_category`, `turn_not_in_view` (a cited turn the view did not hold, or none cited), `remedy_not_allowed` (a remedy the category or the session's side does not take) and `fact_not_held` (the category's fact did not hold). A review stored without a reason reads `not_recorded`.

**Counts across runs.** `summary` also gives, per category and side (`judge` or `step`), the observations made, kept and dropped for each reason word, and for judge and step sessions apart the share of reviewed sessions with nothing kept. `--window 30d|7d|24h|all` (default `all`) takes the reviews done in that window, and `--version <v>` one workflow version. It reads stored reviews and calls no model.

**Checking stored reviews again.** `tempergraph improve review recheck [workflow] [--version <v>] [--window <w>] [--json]` applies the current check to every stored observation and prints, per category, how many would change from dropped to kept, how many from kept to dropped, and counts apart, as no move, those it cannot check: `not checked` when the session has no digest or the check needs session logs that have been pruned, and `view_unknown` when the observation would be kept only if the review's view held a turn that the stored review cannot show it held (a review stored before the engine kept the turns of its view may have cut the earliest ones for size). It calls no model and writes nothing: `show` still lists the stored result.

**A judge that could not reach.** The category `judge_out_of_reach` is kept for a judge session that graded a criterion UNVERIFIABLE or reported a gap, and whose record shows a limit: a refused call, a call outside its workspace that failed, or a web address it cites while it had no web tool. A call outside the workspace that succeeded, such as a read of a folder the judge was granted, is no limit. Its remedy is what the gate gives its judge: its tools and what it is given to read. A kept one reaches the loop only as any kept observation does, by corroborating a finding of its unit and run or, kept often enough, as a repeat finding; it files nothing on its own, and no filing rule or cause code is specific to it.

A review can fail, for example because the signed-in account has used up its allowance. A failed review is never silent:

- `tempergraph improve review show <workflow>/<task>` lists the reviews that failed. It also lists the artifact review of a final exit (dev mode or probation): its kept observations with citations and notes and the number `unsupported`, or why it was skipped or how it failed. The artifact review files nothing and its notes stay on the machine.
- `tempergraph attention` shows a loop whose reviews failed, with the failed reviews counted by class (`usage_limit`, `unparsed`, and so on), even when the loop found nothing. A loop that read nothing is not shown as a loop that found nothing. A workflow whose hold was unavailable on 2 or more passes in a row (counted over all its threads, ended by the first good pass) shows one `hold` line with the count and the time of the oldest of those passes, and `attention --json` carries `hold_unavailable` (`passes`, `since`) in its `loop` entry, never in `items`.
- When a review failed on a usage limit and the reset the executor reported is within six hours, the background loop waits for the reset and runs that review once more. The retry is recorded, and the loop's summary is written after it.
- A review that is not retried stays failed: when no reset time was reported, when the reset is more than six hours away, and always when you run `tempergraph improve review` yourself, which never waits. After the reset, run `tempergraph improve review <workflow>/<task>` again.

`tempergraph improve review summary [workflow] [--version <v>]` counts the observations the reviews kept, and under `rates` gives, per workflow version and category, the sessions reviewed and the share that kept the category. One category, `false_completion`, is a step that claimed success after a failed write, edit or shell call that nothing after it repaired; a reviewer reads such a session's last 10 turns because its digest records how it ended (finding `unverified_end`, recorded only). A reviewer also sees what each unit is for: its intermediate outcome in `outcome.json`, each criterion with the final criteria it `serves`, and the unit's declared aims below.

**Declare what the workflow aims for.** An optional block `improvement.aims` in `tempergraph.json` gives the loop your figures in place of the engine's defaults:

```json
"improvement": {"aims": {
  "targets": {"cost_usd": 4, "wall_minutes": 60, "touches": 1, "met_share": 0.8},
  "units": {"plan": {"purpose": "Turn the request into a plan the code can follow", "cost_share": 0.2}},
  "invariants": ["docs/specs/*.spec.md", "docs/adr/*.adr.md"]
}}
```

Every part is optional, and an unknown key or a value out of range refuses the package with the key's path. The cost lens then records `run_over_target`, `wall_over_target` and `unit_over_share`, each with the declared field as its provenance; a unit's purpose and share reach the session reviewer, and the patterns, with the files they match, reach the artifact reviewer as the places your repository declares its boundaries. `tempergraph run <workflow> --check …` warns `aims_invariant_unmatched` for a pattern that matches no file and `aims_target_stale` for a target that no run of the last 30 days came under: set targets from what recent runs achieved, and revise them when they stop being met.

## 5. Revise the outcome

Runs also collect evidence that the outcome itself is wrong: a criterion that never fails, one people keep overriding, or a gap that keeps showing up. When a run's finalizer opened a pull request, the loop also reads the review of an owner, member or collaborator of the repository through `gh` (not a bot, and not the loop's own marked comments; counts and kinds only; review text stays in the run's local evidence), and a `met` run that was sent back (rerun, a `changes_requested` review, or a follow-up commit on a file the run wrote; the files the run wrote are those that differ between its branch start and its end commit, whatever tool or command changed them) is shown as an escape by `outcome show` and `outcome candidates`. See it with `tempergraph outcome candidates <workflow>`, then revise the outcome as described in [Authoring workflows](authoring-workflows.guide.md#revise-a-workflow).

## How much babysitting

The aim is a workflow that needs less of you over time:

```sh
tempergraph report --supervision     # how often runs needed a person, and for what
tempergraph report --loop            # what the self-improvement loop did and spent, and each cluster's current rate and defects per run
tempergraph report --judges <workflow> [window]   # how each judged criterion was graded, paused, re-read and flipped
tempergraph supervision show         # the cost of supervising runs
```

`report --loop` gives issue precision (filed findings with a recorded fix), the effect of fixes (the share not seen again within `effect.window_runs` real runs, printed with its provenance) and time to fix. Filed findings with no fix recorded print `precision: no fix recorded yet (N filed)`, not a percentage. A figure with nothing to state otherwise says `not enough runs` with its counts and no rate (so does precision with no filed finding). The same `hold` line as in `attention` appears under a workflow whose hold failed on 2 or more passes in a row, whatever the window; held after release and estimated saving stay not derived. It also gives each workflow `judge_faults`, the three judged criteria with the largest fault share.

`report --judges <workflow> [window]` prints one row for each gate and criterion a judge graded in the window (`30d` by default, `7d` or `all`), largest fault share first: how often it was graded and with which statuses, unsure grades, pauses for an unread place, re-read changes, flips (a non-met grade followed, with the files it names unchanged, by a met grade), judge-error answers to the pauses a gate's blockers caused, and met grades that a later gate failed (UNMET or PARTIAL) or a person did (a `disagree` label or a send-back). Each figure is a count with its denominator; under `judge_counts.min_cases` (10, printed with its provenance) it says `too few cases` and shows no percentage, and a fact an older record lacks reads `not recorded`. It reads run logs only, starts no session and calls no code host, and it is labelled `count from runs, not a calibration`: `evals bar` says what it said before.

A pause for an unread place, a grade that could not be verified, a repeated block and a flip each make a finding whose cause (`judge_unread_place`, `judge_unverifiable`, `judge_repeated_block`, `judge_flip`) names the gate's unit and the criterion id. These file by the pattern rule alone: the friction judge is not asked and no answer can set them aside. A named finding joins the issue already filed under the pause's general cause (`gap_escalation`, `escalation:unread_place`, `escalation:block_repeat`), so no second issue opens. A repeated block's finding carries `repeat_facts` (whether the blocker text was the same on both visits, whether the files it names changed, and how the answer was recorded), and `improve backlog` gives its cluster their sums. No text a judge wrote is in a finding, an issue or a report.

Hand over in steps, and only as far as the records support. Automation research describes a range of levels "from fully manual to fully automatic", and notes that automation "changes human activity and can impose new coordination demands on the human operator" ([Parasuraman, Sheridan and Wickens, 2000](https://pubmed.ncbi.nlm.nih.gov/11760769/)). The aim there is reliance that matches how good the automation is, not as much reliance as possible ([Lee and See, 2004](https://pubmed.ncbi.nlm.nih.gov/15151155/)). Lowering supervision because the measured figures say a workflow needs less of it is tempergraph's own approach, not a research finding: the engine gives you the figures above and the switches (the `dev` and `stable` modes, the loop's autonomy levels `record`, `file`, `propose` and `trial`), and the decision to move stays yours.

Keep a way back in. Handing work over has a known cost: "Automation complacency is found in both naive and expert participants and cannot be overcome with simple practice" ([Parasuraman and Manzey, 2010](https://pubmed.ncbi.nlm.nih.gov/21077562/)). So a run that needs less of you still shows you everything: a gate pauses only on what its rules and judge could not settle, `tempergraph attention` lists every pause oldest first, every check, judgement and pause is in `tempergraph events <thread>`, and you can `tempergraph stop` a run, start one with `--pause-before <step>`, or hold the loop at `record` with the `loop_autonomy` setting.

## 6. Run the eval suite

Cases live in the package's `evals/`. A regression case must pass; a capability case measures.

```sh
tempergraph evals run <workflow> --kind check        # no model
tempergraph evals run <workflow> --kind judge --cap 2
tempergraph evals report <workflow>
tempergraph evals harvest <workflow> <gate>          # candidates: label disagreements, trip backs, escapes (ids only, no text)
tempergraph evals harvest <workflow> outcome         # also a candidate for each escape (no text)
```

**Interrupted and continued runs.** A live suite run records each trial and judge session as it ends, with its cost,
and writes a progress line for it on the error output (none with `--json`). `evals report` shows a suite that a run
did not finish as `interrupted`, or `running` while its process runs, with the finished trials of the planned ones,
the cost and the run id. Its rates are partial, and it adds `stale` when a finished trial's prompt, model or judge has
changed since. Continue an interrupted run under the same id:

```sh
tempergraph evals run <workflow> --continue <run id> [--cap <usd>]
```

Only the trials with no result run, with the run's own kind, role, unit, trials and executor, and what was already
spent counts against the cap (the new one, else the run's). The continuation is refused with exit 2 while the run is
running, or after a change to a planned case or to the prompt, model or judge it measures, naming what changed.

**Results that wait for a person.** A `needs_person` trial or bench cell keeps what the step was given, what it
returned, the files it changed and the judge's words in the state root. `evals report` says where to read it and
`evals grade` prints the folder. Once that material is gone, the report says so with no grade command and
`evals grade` refuses the result.

### Step cases

A step case tries one unit alone, a model step or a script unit: `evals/steps/<unit>/<case>/case.json`, with an
optional `workspace/` folder beside it that each trial starts from in a fresh repository.

```json
{"inputs": {"request": "Release 1.2 notes"},
 "artifacts": {"a": {"notes": "docs/notes.md", "part": {"x": "parts/x.md", "y": "parts/y.md"}}},
 "expect": [{"path": "out/{task_id}.md"}, {"value": "verdict", "pattern": "^yes$"}],
 "expect_end": "back:a"}
```

- `inputs` are the start values.
- `artifacts` names files of `workspace/` as the artifacts of earlier units, by unit and key; a mapped unit's
  files are given by item id. The step, its check and its judge read them as in a run.
- `expect` asserts on the result. `value` reads what the step returned under that key, and `{task_id}` in a
  `path` is the trial's task id.
- `expect_end` says the right end is to stop (`blocked`) or to send the work back to an earlier unit
  (`back:<unit>`, one the unit's gate can reach). `blocked` is not for a script unit.

A script unit whose script declares `side_effects: external` gets no trial. A case that cannot run is listed
invalid with its reason.

```sh
tempergraph evals run <workflow> --kind step --cap 5
tempergraph evals run <workflow> --kind step --unit <unit> --cap 5   # one unit's cases; the record names it
```

Code alone grades a unit with no judge and a case with `expect_end`. A trial is `paused` when it stops at a pause
that is no end of its step (fix the case, or have it expect that end), and `infra_failed` when infrastructure
failed (run it again); neither counts in a rate.

### Judge cases

A candidate is no label and not in the package. The path from a judged visit to a case:

```sh
tempergraph evals draft <thread> <gate> --attempt <n>                  # rebuild what the judge was given (no model call)
# rewrite the draft's fixture in your own words; no line of the thread's text may stay in any form
tempergraph evals add <workflow>/<gate>/<case> --draft <draft> --fixture <folder>   # a candidate holdout case
tempergraph evals reach <workflow>/<gate>/<case> --criterion <id> --reference <key> # the reference a judged blocker depends on
tempergraph evals label <workflow>/<gate>/<case> --criterion <id> --expected <status> --reason '…'   # a person's label; an agent's call is only a proposal
tempergraph evals sheet <workflow> <gate>                                           # the proposals that wait, one digest
tempergraph evals confirm <workflow> <gate> --digest <digest> [--case C[:ID]] [--except C:ID]   # a person; relayed only when their message names it
```

`evals add` refuses a fixture that still holds a line of the thread's text, also in another presentation
(letter case, spacing, punctuation, a list marker, a broken line) or inside a string of a JSON file, a file that
is not UTF-8 text and a name that holds such a line. It names each file and line, or the folder of a refused
name, and never the text. The comparison is a net for copied text and no proof that a rewrite is neutral: it
compares no line under 20 characters of plain form and no record outside the thread's checkpoint history,
`evidence/` and `answers/`, so the person who reviews the case remains the control. A line broken inside a word
at one or two breaks is compared as one line. A line that is only an email address, a long mixed token or a known
credential prefix is refused whatever its length; an address or a token inside a line of other words is not looked
at. `evals add` names a reach it left out, and `evals bar` names the reviewed holdout cases that still
lack a reach.

### Compare setups on the same cases

A bench suite names workflow cases and the setups to run them under, so two models, two efforts or two
profiles meet the same tasks. It is a file of the package, `evals/suites/<name>.json`:

```json
{"cases": ["case-a", "case-b"], "k": 1,
 "setups": [{"name": "small", "model": "small"},
            {"name": "deep", "profile": "thorough", "effort": "high"}]}
```

A setup takes a `profile`, a `settings` map of `--set` keys, and the shorthands `executor`, `model` and `effort`
(`steps.executor`, `steps.model`, `steps.effort`). One setup alone is a baseline. Check it before any spend:

```sh
tempergraph evals suite check <workflow> <suite>     # no model; exit 2 names each fault
```

The check refuses a suite with no case, a case that is not a reviewed case of `evals/cases.json`, a case whose
base commit the repository does not hold, a profile no settings file or the workflow holds, a setup name given
twice, a key or value the settings catalog refuses, a setup that sets `run.workspace` or the worktree base, and an
executor that is not registered.

Then run it. Each cell (one case under one setup, once per repetition) is a dry-run workflow trial in a worktree of
its own at the case's base, with the setup applied as `--profile` and `--set` would apply it:

```sh
tempergraph evals bench run <workflow> <suite> --check          # the cells and an estimate; starts nothing
tempergraph evals bench run <workflow> <suite> --cap 60          # spends; exit 5 when the cap stopped it
```

The estimate is the median cost of the workflow's ended runs times the cells to run, or `unknown` with no run
recorded. The cap binds the whole run: before each cell, the spend so far plus that median must stay within it, and
each cell left is a row `not_run`. A rerun of the same suite runs only cells without a row (a `not_run` or
`invalid` row does not count, and a changed setup is a new cell); `--again` runs them all. A cell that ends at a
pause with no recorded answer left is `paused`, one that fails for infrastructure `infra_failed`: neither is
counted as a failed case. Each cell is one row of kind `bench` in `evals/results.jsonl` with ids, the setup's
name and digest, statuses, cost and wall time, never the case's text; `evals report` leaves these rows out.

Read the comparison with no model call:

```sh
tempergraph evals bench report <workflow> <suite>                    # one line per setup
tempergraph evals bench report <workflow> <suite> --pair <a> <b>     # b against a, case by case
```

For each setup it reads the latest row of each cell and prints the cases run, the end-state pass rate (cells whose
run finished with every `end_state` assertion holding), the share whose outcome was met, the pass rate, the
median and total wall time, the cost and the cost per pass, and the spread across repetitions: the pass rate of
each repetition and the cases whose repetitions disagree. A `paused`, `infra_failed`, `not_run`, `invalid` or
`needs_person` cell is listed under its setup and counted in no rate. `--pair` scores each case both setups
completed by its share of passing repetitions and decides `b` against `a` by the rule of `improve trial`: under 8
cases that are not tied it says `not_shown` and prints the counts, never a verdict. `--json` prints the same
figures.

## 7. Promote a workflow

A workflow starts in the `local-dev` stage, where the engine offers a stronger model and you decide. When it has earned it, promote it:

```sh
tempergraph promote-check <workflow> --to local-stable            # read-only: each criterion, met or not
tempergraph promote-check <workflow> --to local-stable --stamp    # write the stamp when all are met
```

The check reads your runs: enough of them, judges accepted by calibration, the suite passing, and how much of a person's time a run still takes.

## 8. Keep up with the engine

```sh
tempergraph update --check          # is a newer engine staged?
tempergraph update                  # install it beside the current one and switch; --rollback goes back
tempergraph upgrade <workflow> --check
tempergraph upgrade <workflow>      # on a branch: deterministic rewrites first, a gated workflow for the rest
```

A paused run stays on the engine it started on unless the new one can resume it.
