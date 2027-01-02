# Running workflows

## The short version

Ask Claude in plain words: "run doc-refresh on docs/guide.md, the install section". The `run` skill picks the workflow from the catalog, asks for any value the workflow needs (it never guesses one), preflights the run, starts it, and reports how it ended. When the run pauses for a person, it explains the pause and waits for your decision. It never decides for you.

The rest of this guide is the CLI underneath, for when you want to drive runs yourself.

## Find and inspect a workflow

```sh
tempergraph list                       # the workflow catalog
tempergraph graph <workflow>           # the workflow diagram
tempergraph outcome show <workflow>    # what a good result is, and how runs measure against it
tempergraph config show <workflow>     # the settings a run would use
```

## Check, then start

```sh
tempergraph run <workflow> --check [--input key=value …] <request…>
tempergraph run <workflow> [--input key=value …] <request…>
```

`--check` spends nothing. It prints one JSON status: `ok`, `needs` (questions to answer first), `error` (refusals and how to fix them) or `broken` (the workflow did not load).

Useful options on `run`:

| Option | Does |
|---|---|
| `--run-cost-cap USD` | Start no new attempt once the run has spent this much; the attempt under way can end above it |
| `--auto-reopen N` | Retry the whole run up to N times after a failure |
| `--approve <step>` | Pause for your approval after that step |
| `--model`, `--judge-model` | Pick model aliases for steps and judges |
| `--json` | Machine-readable output, for scripts |
| `--continues <thread>` with `--changed LABEL=REASON` and `--left-out LABEL=REASON` (repeat each; at least one entry) | Start a new thread from the adjusted request at the tip of the earlier thread's branch, with that branch as the pull request base. The criteria left out are listed as not met and the verdict is `met_with_open`, never `met` |
| `--reason <word>` | With `--continues`, why an agent continues (one of `engine_defect`, `judge_error`, `environment`, `plan`, `request` or `other`); an agent's start without it is refused |

`--continues` refuses, with exit 2 and before any spend, a thread that does not exist or is running, an entry with no reason, and `--worktree-base` beside it. `run --check` gives the same refusals.

`--dry-run` is not a preview: every step still runs and spends. Only the issue filer stays quiet.

## How a run ends

![The states of a run. Running, with its state saved after every part, leads to finished with exit 0, to paused with exit 3 when a gate needs an answer, to unfinished after a crash, a stop request or the cost cap, or to stopped with exit 4 or 5 by a stop rule or failed tools. Paused goes on with an answer, unfinished with a plain resume, stopped with a retry.](diagrams/states.svg)

| Exit | Meaning | What to do |
|---|---|---|
| 0 | Finished: every step passed its gate, or someone accepted it at a pause | Read the outcome verdict, cost and branch |
| 2 | Refused; nothing ran or was spent | Follow the message; `run --check` shows the same refusal |
| 3 | Paused for a person | Decide, then resume (below) |
| 4 | Stopped or drained | Resume with the command the message gives |
| 5 | The cost cap, failed tools, or a budget of tries whose gate is set to stop; by default spent tries pause with 3 (never a `wait`'s time limit) | Not a success. At the cost cap, resume with a higher cap; otherwise read the logs, then rerun or fix the workflow |
| 124 | A `wait` whose time limit passed with a thread still running (`wait` alone) | The run did not fail. Wait again, or tell the person; `--timeout 0` waits with no limit |
| 127 | Engine not installed | See [Getting started](getting-started.guide.md) |

At exit 3, 4 and 5 the command also prints the stop document (the text `tempergraph why <thread>` prints) after the resume command and before the `next` reads, as `stop` with `--json`; exit 4 prints no `next` read. `tempergraph attention` prints each paused thread's stop document once, beneath the thread's first item (`stop` on each item with `--json`). `tempergraph status <thread> --detail [--unit <unit>]` holds each unit's `answered_pauses` (the blockers, questions, refused tool access, guard, the answer and its reason word) and each attempt's `check.duration_s` and `self_checks`. At exit 3 and exit 5 the run also prints the reads that explain it, after the resume command: `tempergraph status <thread> --detail --unit <step>` and `tempergraph attention` for a pause, `tempergraph status <thread> --detail` and `tempergraph logs <thread>` for exit 5 (as `next` with `--json`). For a paused thread `tempergraph status <thread> --detail` always holds a `pause` block (the unit, the kind, the reason, each blocker, the refused tool access and the guard's facts, and `grades`: each grade that is not met, blocker or warning, with its reason, place and fix, `the judge gave none` where the judge left a text empty and `not recorded` where the run did not keep it) with a `lines` list that reads as the pause's facts, one numbered line each.

## Answer a pause

![A step's output goes to a check. If the check fails, no judge runs. If it passes, a judge grades it. A rule in code then picks: the next step, the same step again with the reasons, an earlier step when the fault is there, or asking you when there is no clear answer or the tries are spent.](diagrams/gate.svg)

A pause says which step paused, why, the failing criteria, where the output is, and which decisions it accepts:

| Decision | Does |
|---|---|
| `proceed` | Accept the output and go on |
| `retry` | Run the step again, optionally with your feedback |
| `back:<step>` | Send the run back to an earlier step |
| `stop` | End the run |

```sh
tempergraph attention                                     # everything waiting on a person, oldest first
tempergraph resume <workflow> <thread> --decision retry --feedback 'Keep the table, shorten the intro'
```

`proceed` is not offered at a pause of a unit whose published list a map reads when that unit has published no list: the pause lists only the decisions that can go on, so the `proceed` that the escalation rows below say acts "as at any escalation" is not among them at such a pause. Do not send it anyway: the engine accepts the word, and the map then stops with reason `map` because it has no list to read.

Add `--reason <word>` to say why you decided: one of `engine_defect`, `judge_error`, `environment`, `plan`, `request` or `other`. It is recorded on the decision's ledger row and counted in the findings of the improvement loop. A person may leave it out; an agent that decides at a pause (a gate, an ask or a wait) must give it, and the engine refuses its decision without one (exit 2, `reason_missing`, nothing changed). A breakpoint, a usage-limit resume and `--apply-deadline` need none.

Use `--ruling` with your feedback when it should hold on every later attempt, not just the next one. A ruling may say how to read a criterion or settle a dispute between judges; it does not change what a run must deliver. A criterion is left out or changed by starting a continued thread: tempergraph run <workflow> <request> --continues <workflow>/<task id> --left-out <label>=<reason> (--changed for a change). Don't `proceed` after an infrastructure failure: nothing was judged. The same holds for `proceed` at a usage-limit pause (below). `retry` at a `command_killed` or `machine_busy` pause (below) starts no step session: it runs the killed or unstarted commands, then the check.

### Questions, events and breakpoints

Some pauses are not about a failed gate. They show their kind in `tempergraph attention`:

| Kind | What it waits for | How to answer |
|---|---|---|
| `input` | Answers to the questions of an ask step | `--answers <file>` (a JSON object of name and value), or `--decision answer:<name>=<value>` once per answer. Partial answers are kept; the run goes on when the set is complete |
| `event_wait` | A value from an outside system | `--decision event:<name>=<value>`. The step's own check decides; `proceed` is refused |
| `breakpoint` | You asked for it | `--decision proceed` or `stop` |
| `escalation`, reason `usage_limit` | The account's usage limit ended a session. Nothing was spent and nothing was judged. The pause gives the reset instant as `usage_limit_resets_at` (also in the `tempergraph status` row; null when none was reported) | `tempergraph resume <workflow> <thread>` with no `--decision`. It runs only the session the limit ended again, under the same attempt, before or after the reset |
| `escalation`, reason `command_killed` | A command a gate's check ran passed its time limit and was killed. Nothing was judged. The pause names each command's prefix, folder, base or not, limit, the gate's limit (`gate_limit_s`), whether the seconds were `learned` from a recorded run or `configured` (`limit_read_from`), seconds run, last finished duration, seconds waited for the machine's turn, whether another run held the turn (overlapped), whether it had reported a failure and where its output is, never its arguments | `retry` runs each killed command alone under the seconds the gate's check gives it (the gate's limit, or 1.25 times the command's recorded duration when that is above the limit, up to `run.check_timeout_ceiling` times the limit, default 2), starts no step session, then runs the check; it is refused with exit 2 when `command_killed_retries` is spent. `proceed`, `back:<unit>` and `stop` act as at any escalation. `run --check` and `config show` print `command_limits`: for each gate that ran a recorded command, its limit and the longest recorded duration of those commands, with a notice when that duration is above `run.self_check_defer_share` of the limit; neither verb changes its exit code |
| `escalation`, reason `machine_busy` | A long command waited `run.command_turn_wait_s` seconds (default 3,600), seconds in which the turn passed to no other run, for another run's long command on the machine and was not started. Runs are served in the order they asked. A command is long, and takes the machine's turn, when the repository lists it under `long_commands` in `tempergraph.commands.json` (the first start of such a command can wait for another run's command) or when the thread's records show it killed or over `run.command_turn_short_share` of the seconds it can be given (default 0.25, above 0 and at most 1). A command with no record and no declaration starts at once. A call that a declared outside source answers (`outside_sources` in `tempergraph.commands.json`, switched on by `run.outside_results`, default `false`) takes no turn, and a result the source gives that is not tied to the tree is not used: the command then runs on the machine and takes its turn as above. `run.command_turn_wait_s` (default 3,600) bounds each wait, counting only seconds in which the turn passed to no other run, from the ask or from the last time it passed, so a run that moves up the queue is not paused. This holds for a check's commands and for those of a script unit, of a `before` or `after` script and of a script's callable. Nothing was judged. The pause lists each unstarted command by prefix and folder, never its arguments | `retry` runs each listed command in its turn, starts no step session, then runs the check, and spends no retry, infra try or kill count. `proceed`, `back:<unit>` and `stop` act as at any escalation |
| `escalation`, reason `environmental`, from a script | A script's long command waited `run.command_turn_wait_s` seconds in which the turn passed to no other run for another run's long command and was not started: no process started and nothing was judged. One blocker of criterion `script` names the command's declared prefix and the seconds waited, never its arguments; no budget is spent | `proceed`, `retry`, `back:<unit>` and `stop` act as at any escalation |
| `escalation`, reason `not_decided` | A check returned `MAYBE` and neither the environmental route nor a judge of its criterion applied. Nothing was judged and no budget was spent. The pause lists each not-decided finding with its reason. A `maybe` finding on a criterion that was not selected for this run also pauses with this reason: no judge starts, and that entry's `problem` says the criterion was not selected | `proceed`, `retry`, `back:<unit>` and `stop` act as at any escalation |
| `escalation`, reason `no_place` | A judge's block names no place in the step's artifact (each failing blocker is marked `owner_unknown`: the judge could not tell whose artifact holds the defect), so a retry could not act on it. No retry was spent. The pause lists each failing blocker | `proceed`, `retry`, `back:<unit>` and `stop` act as at any escalation |
| `escalation`, reason `unread_place` | Every failing blocker of a judge's block rests on a place the judge did not open (by its mark or the engine's count of opened cited files). No retry was spent. The pause gives the question and, for each blocker, the files not opened | `proceed`, `retry`, `back:<unit>` and `stop` act as at any escalation |
| `escalation`, reason `block_repeat` | A gate would send the run back for a criterion that an earlier visit of the same unit also ended blocked on. No loop count was charged. The pause names each repeating criterion, its visits and their cost (a cost not reported is shown as not complete, never as 0) | `proceed`, `retry`, `back:<unit>` and `stop` act as at any escalation. No decision changes a criterion; an adjustment is made outside the run |
| `escalation`, reason `cannot_be_met` | The judge or the check says a criterion cannot be met as written. The pause gives each statement's criterion, the fact that prevents it and its source (`judge` or `check`), and the question. Nothing was retried, and the grades stand as the judge gave them | `proceed`, `retry`, `back:<unit>` and `stop` act as at any escalation. No decision changes a criterion; an adjustment is made outside the run |
| `escalation`, reason `answers_undelivered` | The answers file of an ask unit is missing, unreadable or malformed. No session started and nothing was judged. The pause lists one blocker with criterion `answers`, the ask unit as place and the problem (`missing`, `unreadable` or `malformed`) | Restore the answers file or answer the ask again, then `retry`: it reads the file again and starts the step. `proceed`, `back:<unit>` and `stop` act as at any escalation |

While a run waits for the machine's turn, `status` and `wait` show `turn_wait` (the command's prefix, its folder and the instant the wait began, and also its place in the queue, the number of runs ahead, the holder of the turn and the holder's prefix, and `holder_no_live_command`, shown only while the run that holds the turn has no live command) on its row, and `why` says that it waits and shows the place and the holder; `why --json` holds `holder_no_live_command` too and its text line is unchanged; the row holds nothing once the wait ends. Runs take the turn in the order they asked.

To have the first start of a command wait for another run's command on the machine, list its command prefix under `long_commands` in `tempergraph.commands.json` at the repository root, next to `commands` (`{"schema_version": 1, "commands": ["python -m pytest"], "long_commands": ["python -m pytest"]}`). A prefix matches whole words at the start of a command, `python3 -m pytest` is a prefix of its own, and a file that is not valid, has another `schema_version` or lists no such key marks nothing. A prefix that is not listed keeps the meaning it had; a command nobody lists starts at once and waits only after its records in the thread show it killed or over `run.command_turn_short_share` of its limit. List under `history_commands` in `tempergraph.commands.json` a command prefix that reads history without naming it, and its results are tied to `HEAD`.

A repository may also declare an outside source of results per command prefix, under `outside_sources` in `tempergraph.commands.json` (each entry has `prefix`, `command`, `name` and `bound_s`, the most seconds the source may take). `run.outside_results` (default `false`) switches it on. With it on, a check's command that is run with reuse on a clean workspace at a commit asks the source first, and its result is used only when it is tied to the tree: the answer must name the commit the engine asked about (the head commit), the same command and a commit whose tree ties to the workspace's. An answer for any other commit is not used. Otherwise, or when the source is absent, slow or unreadable, the command runs on the machine as before and its run says why; a run the machine made after a source gave no answer is reused as any run of the machine. A source's call takes no turn of the machine. The source's declaration and program are those of the run's base commit: a later change in the workspace has no effect and is shown as `declaration_differs`. A program of the repository starts only when it is unchanged from the base commit (otherwise the run says `source program changed`), a program outside the repository only by an absolute path under a folder of `run.outside_program_folders`, and a run with no base commit asks no source (`no base commit`). A source starts in a layout of the base commit's files, kept in the state root's folder `outside` away from the workspace and removed when the run ends (a pause keeps it), in the folder the workspace's folder has in the repository. A source can rely on those files, read as the base commit has them, and on the four variables the engine hands it. It cannot rely on anything of the workspace: no file a step wrote or changed, no virtual environment and no search-path entry that lies in the workspace, and no variable that names the workspace. When the layout cannot be made, no source starts, the command runs on the machine as before and the run says `no base layout`; that includes a run whose state root lies inside its workspace (a run in the main checkout, as opposed to a run in a worktree), because a step could write there, so outside results need a run in a worktree. A run whose source started records `isolation` `base layout`. With no declaration or the setting off, no source is asked.

```sh
tempergraph run <workflow> 'the request' --pause-before <step>   # stop before a step, with nothing spent on it
tempergraph resume <workflow> <thread> --answers answers.json
tempergraph resume <workflow> <thread> --apply-deadline          # take an overdue wait's declared way out
tempergraph resume <workflow> <thread> --decision proceed --unit <step>   # when two parallel gates wait
```

A run that took a gate's fallback finishes with `degraded: true` in its status. Read why before you trust the result.

## Watch and inspect

```sh
tempergraph status [<thread>] [--detail]       # one row per run, or one run in detail
tempergraph wait <thread>                      # block until the run ends or pauses
tempergraph wait <thread> <thread> --any      # block until the first of them ends or pauses
tempergraph status <thread> <thread> [--short|--full] [--finished]   # one line for each thread; finished threads are left out of a list unless --finished
tempergraph status --turn                      # who holds the machine's turn, and the runs waiting for it
tempergraph why <thread> --decisions [--last n]   # the last gate decisions (five by default)
tempergraph events <thread> [--follow] [--record <kind>] [--unit <unit>] [--last n]   # the run log, record by record
tempergraph logs <thread> --kind raw|check|stderr|engine   # raw session and check output; --last n prints the last n lines
tempergraph logs <thread> --kind run [--record <kind>] [--unit <unit>] [--last n]   # the run log's lines
tempergraph facts <thread>                     # read-only facts about a run
tempergraph stop <thread> [--now]              # drain after the current step, or stop now
tempergraph handover [<thread>]                # record a lost runner and hand it to the improvement loop
```

`status` shows `hand_over` for a lost runner that awaits `handover` and writes nothing itself.

A thread is named `<workflow>/<task id>` or by its alias; a bare task id is refused with the threads it could mean. `wait` also returns when a running thread records a new gate verdict; `wait --any` returns only when a thread pauses or ends.

A `wait` whose time limit passes with a thread still running exits 124, not 5: 5 is a run's own spent budget or infrastructure failure, so the exit code alone tells a timed-out wait from a failed run. `--timeout 0` waits with no time limit, and a negative `--timeout` is refused with exit 2. `wait --any --skip-stopped` leaves out the named threads that were not running when the wait began, so it ends on the first of the others. A caller that wraps `wait` in `timeout(1)` gets 124 from either command, so read the document `wait` prints to tell them apart.

A thread stopped by `stop` (drain or `--now`) shows in `tempergraph status` as `unfinished` with its `resume` command, and `tempergraph resume <workflow> <thread>` with no `--decision` continues it from the interrupted or next attempt. A thread stopped by a person's decision or a spent budget is refused that plain resume: the message names the unit and the reason, and it re-opens only with `--decision retry`, `back:<unit>` or `rewind:<unit>`.

A thread keeps the package content it started on, and the content of each child workflow it runs, when the package is registered again while the thread waits: a plain `resume` runs on the held content, whatever is registered since. `tempergraph status` and `tempergraph why` show `workflow_version` (the version the thread's latest process ran on) and `registered_version` (the registered one); they differ when a newer version is registered. To move the thread to the registered content, run `tempergraph resume <workflow> <thread> --use-registered`. The move runs under the tests of a changed workflow: it is refused with exit 2 and nothing written when the registered content breaks the thread's path, and on a pass it records the old version and who asked, and one `workflow_changed` notice. A move loads the registered package whole: the files a package keeps outside its content (a switch's rules file, a check's fixtures) are read from the registered folder, by a move and by a plain `resume`, as for a thread that started on that version, so an edit to them reaches a thread that is not moved (a repository override of a rules file comes first). A move refused because the registered package lacks a file, or does not load, names the registered folder and the file or the reason. A thread that holds no content (started by an earlier release) takes the registered content at its next resume.

With the `tempergraph-monitor` plugin installed, Claude Code also shows running and paused runs, alerts and cost while you work.

## Rerun from a step

```sh
tempergraph rerun <workflow> <thread> --from <step> --feedback 'Use the 2.x changelog format'
```

A rerun is a new run linked to the old one, starting at the step you name. It asks before repeating anything with an external effect.

`resume`, a rewind (`resume --decision rewind:<step>`) and `rerun` never change the task: given a request, `--input`, `--continues`, `--changed` or `--left-out`, or when the request file has changed since the start, they exit 2 and write nothing. To adjust a task, start a new thread with `run --continues`.

## Run one reading unit on `antigravity`

```sh
tempergraph run <workflow> --check --set <unit>.executor=antigravity
```

An operator can move one unit onto the Antigravity tool (`agy`) with `--set <unit>.executor=antigravity`, a profile, or a `defaults`/`overrides` entry in a settings file. Workflow data, an alias or the engine's defaults cannot choose it: they get exit 2 as an unknown executor. With no such setting nothing starts or probes `agy`. It is not a shipped executor, and the run's record and `status --detail` say so. A rerun, a resume and a retry stay on it.

It admits only a step that declares reading capabilities. A unit's check and judge run on their own executor. `check` refuses, at exit 2 and before any spend, with one closed word and a line of what to do, for the reasons below. A tool whose version cannot be read, or whose model listing times out, is refused with the general reason `executor-probe-failed` and no closed word:

- `not_read_only` and `capability_unmapped`: a writing, shell or unmapped capability.
- `restricts_judge_tools`: a judge, reader or re-read on `agy`.
- `confinement_unavailable`: the step requires confinement to the workspace.
- `missing` and `signed_out`: the tool is not installed or is signed out.
- `model_unlisted`, `effort_unlisted` and `model_family`: the model or effort is not in the tool's listing, or is not a Gemini model.

What is weaker is named in one line in the check output, in each session record and in the unit's status entry: reads outside the workspace are not blocked, and each tool the launch cannot deny is listed. The size names `small`, `medium` and `large` bind to listed Gemini models and a name of another family is refused, but `inherit` passes no model, so the tool's own default runs with no family check; the effort is the suffix of the model name, and the model the stream reports is recorded; a session asked for a Gemini model that ran on another family is marked `family_mismatch`, and one on `inherit` records the model it ran on and no mark. The engine compares the workspace before and after the session, and a changed file fails the session with the class `workspace_changed`; a change to a file the version control ignores is not found. The tested version is 1.6.0; another version warns and names the range.

## Cost and supervision

```sh
tempergraph report [7d|30d|all] [--by unit|executor|workflow]   # cost and friction
tempergraph report --supervision                                 # how often runs needed a person
tempergraph supervision show                                     # what supervising them cost
```

Every model call is costed. Where Claude Code does not report a cost, the engine estimates it and marks it as an estimate. It never counts it as zero.

## Read a run as a trace

A run can be sent as a trace to an OpenTelemetry receiver on the same machine, while it runs or afterwards from what is stored. No text goes with it. Every workflow is exported with nothing declared by its author, and a thread is one trace.

1. **Start a trace browser on your own machine.** Phoenix is the example: `pip install arize-phoenix`, then `phoenix serve`. It listens on `127.0.0.1`: port 6006 for the web page and OTLP over HTTP, port 4317 for gRPC. Leave `PHOENIX_HOST` at its default. Never set it to `0.0.0.0` or a public address.
2. **Add the export extra.** `python -m pip install 'tempergraph[otel]'`, with the Python that runs the engine. A managed install does not take the extra by itself: run `<its python> -m pip install 'tempergraph[otel]'`, and run it again after an engine update. Without the extra a run starts, exports nothing, and its first warning gives the command with the right Python in it.
3. **Name it as a sink.** In `config/sinks.json` of your home folder or state root:

   ```json
   {"schema_version": 1, "sinks": [{"name": "phoenix", "kind": "otlp",
     "endpoint": "http://localhost:6006/v1/traces", "conventions": "both"}]}
   ```

   For gRPC the endpoint is `grpc://localhost:4317`. `conventions` `both` adds the names Phoenix reads for a span's kind, input and output; the default `genai` sends the OpenTelemetry GenAI names only. With this one entry, every run is sent as it executes.

   A receiver that asks for a header takes it from a file, never from `sinks.json`: set `"headers_profile": "phoenix"` and write `config/headers/phoenix` in your home folder, one `Name: value` per line (`#` starts a comment line). When that file is missing or a line cannot be read, nothing is sent to the sink and the run says `no_headers`.
4. **Export what is already stored.** `tempergraph stats export <workflow>/<task id> --sink phoenix` sends one thread; `tempergraph stats export --since 2026-12-16 --sink phoenix` sends the threads that ended, not paused, on or after that date. `--sink` may be left out while there is one `otlp` sink. It needs no model, and writes nothing into the run. A value the store no longer holds is not sent, and the span lists what is missing. The answer says how many spans were sent, kept waiting, rejected by the receiver and lost (`spans_failed`: not encodable, or not writable to the outbox). The thread's workflow need not still be registered. A run whose process was killed sends no more spans and writes no `export` record; `tempergraph stats export <thread>` sends what its records hold, and `stats --drops` names such a thread under `unexported`. `stats --drops` also lists, under `waiting`, the spans an outbox holds and whether their sink is still configured; `stats forget` removes the waiting spans of a state root that is gone, and says how many.
5. **Look.** Open `http://localhost:6006`. Each thread is one trace: its segments, units, attempts, sessions, tool calls, checks, gates, verdicts, criteria, pauses, answers and outcome, in the order they ran. What leaves, and nothing else: the workflow's, units', criteria's, aliases' and tool names (MCP tool names too), model names, the workflow version with its commit hash, engine words (verdicts, reasons, results, exit codes), numbers (tokens, costs, times, counts) and digests. A decision leaves as its keyword (`proceed`, `retry`, `stop`, `answer`, `event`, `back:<unit>`), never what a person typed after it; any other value is sent as `withheld`. The user and the repository are hashes unless the sink's `user` or `repo` is set to `name`. No prompt, reply, request, tool argument or result, note, path or host name leaves. A thread that paused sends its `thread` span at the end of each segment with the same id. Phoenix keeps the first copy it got, so a paused and resumed thread shows its top span ending with the first segment and without the outcome event; the segments, units and sessions below it hold the real times.
6. **See what did not arrive.** Spans the receiver did not take wait in your home folder, and `tempergraph stats flush` sends them when it is back. `tempergraph stats --drops` shows, for each run and sink, how many spans were sent, dropped and kept waiting, and why. A receiver that is down or silent changes no run's result, and a run waits for it at most `max_wait_s` (15 seconds by default).

**What arrives and what does not.** Names, times, numbers, verdicts and digests arrive. No text does: no prompt, reply, tool argument or result, request, feedback or file. A credential-shaped value is replaced and a value is cut at 256 characters. The trace is a one-way copy and the run's own records stay the truth. A session is one span with its tool calls; the model requests inside it are not sent.

Not in this release: text (`content` above `none`), metrics, and a receiver anywhere but on the same machine (loopback). A sink that asks for one of these, or sets `local_only` or `private_hosts`, gets nothing, and the run's first warning says `not_in_release`. An `otlp` entry you wrote before, which an earlier release refused, is used from now on if nothing in it asks for these.

## When something goes wrong

Ask Claude: "why did my doc-refresh run fail?" The `troubleshoot` skill reads the run's state and logs without changing anything, and gives you ranked causes with the next command to run.

## Outside a git repository

A plain folder can hold runs too. The state goes to `.tempergraph/` in the folder you start in, or the nearest one above it that already has one; `--state-root <dir>` (before the verb) or `TEMPERGRAPH_STATE_ROOT` names another place. Runs work in place only, and what needs git is refused before anything is spent: worktrees, `--carry`, trials, a concurrent map whose step writes (declares `write` or `edit`), and rules that count changed lines. A concurrent map that only reads still runs there.

## Suite results from this repository's CI

This repository declares one source for its whole-suite test commands: the program `.github/ci-suite-source.py`. A gate that asks for a suite result may take it from the repository's CI, for exactly the commit it judges, instead of running the suite for 30 to 67 minutes on your machine.

- **Switch it on.** Pass `--set run.outside_results=true` to `tempergraph run`. The setting is off by default, and nothing in the repository switches it on.
- **Worktree only.** It works for a run in a worktree. A run in place has no base layout and gets `no base layout`, so its commands run on the machine.
- **What it answers.** It answers the whole-suite commands of the engine, the site and each workflow package, each from its own jobs; the machine runs every other command. It reads the newest run of a push or a manual dispatch for the commit that is ready for the command, from the jobs that run the command's tests; the command is answered once its own jobs have ended, while other jobs of the run still work. A pass or a fail from a job that runs only that command's tests is used. Every other case leaves the command to the machine, and the run's `check` entry says `not finished`. The program prints one word for the case, and the engine keeps it nowhere: `not a suite command`, `CI file differs`, `not pushable`, `host unavailable`, `no answer in time`, `job still running`, `run cancelled`, `job missing`, `job skipped`, `other commit` or `failure not attributable`. A single-file command also starts the program and is answered `not a suite command`. The text of a failed answer names its failing tests: after the job lines, one line for each failing test, read from the logs of the failed jobs, with nothing else of a log. A failed job's log is read once the job has ended, while its run works too. A test line holds the id only: a path inside the command's folder with test parts and parameters, with no whitespace or control character, no `..` part, no absolute or home path and at most 300 characters; a line whose id breaks this names no test. The text holds at most 100 test lines. A failed job whose log cannot be read, is too long or names no test ends its line with a word (`(log unreadable)`, `(log too long)`, `(no failing test named)`). The text ends with a count line of the tests named, written only when every failed job named a test, no line was refused and no test was left out.
- **What it publishes.** When the CI holds no run of the commit that is ready for the command, the program pushes one ref `tg-ask/<commit>-<digits>` that names the commit and asks for one manual run on it. The commit is then readable by anyone who can read the repository, before any review of it, together with the commits the remote lacks that lead to it. The program removes the ref when it answers and also when it is told to end (SIGTERM); a removal that fails, or a program that is killed (SIGKILL, which is how the engine ends a source at its bound), leaves the ref. Find a ref that is left with `git ls-remote origin 'refs/heads/tg-ask/*'` and remove it with `git push origin --delete tg-ask/<name>`; the CI run it started stays and is read by the next ask for the same commit. It makes no pull request, issue, comment, tag or release.
- **The CI file must match.** The run follows the commit's own CI file only when that file is, byte for byte, the one in the base layout. Otherwise the answer is `CI file differs`.
- **What it costs.** An ask costs CI minutes: one manual run, which starts the `lint` job, the six `suite` jobs, the two `engine` jobs, the `package` jobs (one for each workflow package on each Python version), the `site` job and the `monitor` job. The `versions` and `tags` jobs are skipped on a manual run and no answer reads them. A commit with a run that is ready for the command costs no new run, and one whose run is still on its way is waited for, not asked a second time. A run the program asked for and answered from before it ended is left to end: it is not cancelled, so that the next command asked of the same commit reads it, and that command is not answered run cancelled. A run the program asked for that is not ready when its wait ends is cancelled (only that run). Two programs that ask about one commit at the same moment, with no run of it yet, each ask for a run; there is no limit on how often a commit is asked about.
- **Sign-in.** The program holds no sign-in of its own and reads no credential file. It asks the code host for the one repository it names (`dbr0vskyi/tempergraph`) through the command-line tool. It pushes to that repository's own addresses, never to a remote of the checkout: first the HTTPS address, then the SSH address (`git@github.com:dbr0vskyi/tempergraph.git`), and it uses the first at which a push (checked with `--dry-run`, which writes nothing) is taken, without any prompt. The removal of its ref uses the same address. If neither is taken the answer is `not pushable`. HTTPS needs the machine's own git credential setup (for example `gh auth setup-git`); SSH needs a key that `ssh` reads on its own (`~/.ssh`, with `BatchMode`, so no passphrase prompt; the engine drops `SSH_AUTH_SOCK` from a source's environment). The ssh program and its options are fixed by the program (`ssh -o BatchMode=yes`): `GIT_SSH`, `GIT_SSH_COMMAND`, `GIT_ASKPASS` and `SSH_ASKPASS` are dropped, and a remote, an address rewrite, a hook, an ssh command or a credential setting written into the checkout's git configuration is not read. What stays in play is the operator's own: `~/.ssh` and `~/.gitconfig` and the system configuration (a same-user writer can alter them, as the limits below say), and the source's environment.
- **Limits.** A writer with the same operating-system user outside the workspace can alter the kept layout or the reuse store. The source's environment is the operator's.

## Be told when a run ends

A hook is a command of yours that the engine starts on a run event (`started`, `unit_entered`, `gate_verdict`, `paused`, `resumed`, `stop_requested`, `finished`, `failed`). It gets the event's facts as a JSON file named in `TEMPERGRAPH_HOOK_FACTS`, never the run's text, and its failure never changes a run.

```sh
tempergraph hooks add paused -- notify-send 'A run is waiting'
tempergraph hooks test paused      # run it once against made-up facts
tempergraph hooks list
```

## Carry a run to another machine

`--carry` on `run` keeps the run's scrubbed state on its own branch, so a paused run can be resumed elsewhere: `tempergraph carry pull <workflow> <thread>` on the other machine, then `resume`. The branch is deleted when the run finishes.
