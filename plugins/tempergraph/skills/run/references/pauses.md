# Walking a person through a pause (exit 3)

Read the JSON the run printed (`payload`). Show, in this order:

1. **Which unit paused and why**: `payload.kind` and `payload.reason`. Tell apart the common kinds, because most
   pauses are not judgement calls:
   - a review or approval gate: the person judges the output;
   - a spent retry or loop budget: the step could not satisfy its gate; say what kept failing;
   - a tool or permission refusal: the workflow did not declare what the step needed;
   - a usage-limit pause (reason `usage_limit`): the account's limit ended a session and nothing was spent or
     judged; say the reset instant from `payload.usage_limit_resets_at` (null when none was reported);
   - a command-killed pause (reason `command_killed`): a command of the gate's check passed its time limit and was
     killed; show each entry of `payload.command_killed` with its `waited_s` (seconds waited), `overlapped`
     (another run held the turn), `reported_failure` (its output already showed a failure) and `output_path`, and
     say how they tell the commands apart: too slow now (ran alone, last finished run close to the limit),
     overlapped (another run's command held the turn) or hung (alone, far past its last run or none, or it
     reported a failure); say that nothing was judged; say which seconds the command was given: read them from the
     entry's `limit_s`, with its `gate_limit_s` and its `limit_read_from` (`learned`: 1.25 times its longest
     recorded run alone, never above `run.check_timeout_ceiling` (default 2) times the gate's limit; `configured`:
     the gate's limit); use the `longer_limits` of the gate's `check` record only for the number the limit was read
     from (`limit_read_from_s`);
   - a machine-busy pause (reason `machine_busy`): a long command waited for another run's command on the machine
     for `command_turn_wait_s` seconds in which the turn passed to no other run and was not started; show each entry of `payload.turn_spent` and say that nothing
     was judged;
   - an environmental pause of a script (reason `environmental`, one blocker of criterion `script`): a script's
     long command waited `command_turn_wait_s` seconds in which the turn passed to no other run; the blocker's
     place is the command's prefix and its problem those seconds; say that the command did not start and nothing was judged;
   - an answers-undelivered pause (reason `answers_undelivered`): the answers of an ask unit could not be read, no
     session started and nothing was judged; show the blocker's problem word (`missing`, `unreadable` or
     `malformed`) and the ask unit it names;
   - a not-decided pause (reason `not_decided`): a check returned `MAYBE` and neither the environmental route nor a
     judge of its criterion applied; nothing was judged and no retry was spent; show each blocker's problem, which
     is the check's reason;
   - a no-place pause (reason `no_place`): the judge could not tell whose artifact holds the defect, so a retry
     could not act on it; no retry was spent; show each blocker;
   - an unread-place pause (reason `unread_place`): the judge did not open the places its grades rest on; no retry
     was spent; show the question and each blocker with the files not opened;
   - a repeated-block pause (reason `block_repeat`): the gate would send the run back for a criterion an earlier
     visit also ended blocked on; no loop count was charged; show each entry of `payload.block_repeat` with its
     visits and cost;
   - a cannot-be-met pause (reason `cannot_be_met`): the judge or the check says a criterion cannot be met as written;
     no retry was spent; show `payload.question` and each entry of `payload.cannot_be_met` (criterion, fact and
     source, `judge` or `check`), and say
     that the run changed no criterion;
   - a `BLOCKED` line: only a person can provide what the step asks for.
2. **The blockers**, one line each, with the criterion they fail, as the payload gives them.
3. **Where the output is**: the workspace path and the artifact keys.
4. **The decisions** the payload lists in `payload.decisions`, and only those:
   - `proceed`: accept the output and go on;
   - `retry`: run the step again, optionally with `--feedback '…'` from the person; at a `command_killed` pause it runs the killed commands alone
     and starts no step, at a `machine_busy` pause it runs the listed commands and starts no step, and a `retry` refused with exit 2 means the cap `command_killed_retries` is spent; at an `answers_undelivered` pause it reads the answers file again and starts no session when the file is still unreadable;
   - `back:<unit>`: send the run back to an earlier unit;
   - `stop`: end the run.

   At an escalation, budget or approval pause of a unit whose published list a map reads, when the unit has published
   no list, `proceed` is absent from `payload.decisions`: offer only the words the payload lists.

Then wait for the person's word. Do not recommend `proceed` for a pause that follows an infra failure: nothing
was judged.

When they decide, resume with their word, `--relayed` and why they decided as `--reason` (one of
`engine_defect`, `judge_error`, `environment`, `plan`, `request` or `other`; `other` when none fits):

```
tempergraph resume <workflow> <thread> --decision <word> --reason <word> --relayed
```

A decision the engine cannot tie to a turn of the person counts as an agent's, and an agent's decision at a
pause with no `--reason` is refused with exit 2 (`reason_missing`) before any change.

A usage-limit pause is answered with no decision: `tempergraph resume <workflow> <thread> --relayed`, once the
person says to go on (before or after the reset instant). It runs only the session the limit ended again. No
decision word is recommended.

Feedback for the next attempt goes in `--feedback '…'` (or `--feedback-file <path>` for long text). A ruling
that should hold on every later attempt is `--ruling`. A ruling may say how to read a criterion or settle a dispute between judges; it does not change what a run must deliver. A criterion is left out or changed by starting a continued thread: tempergraph run <workflow> <request> --continues <workflow>/<task id> --left-out <label>=<reason> (--changed for a change). Pass the person's text as one quoted word.

If the resume exits 3 again, start over from the top of this page for the new pause.
