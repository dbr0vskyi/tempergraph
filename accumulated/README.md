# Accumulated run statistics

`runs.jsonl` holds one row per finished run segment, appended by `publish-stats.sh` after each landed run.
Rows are only ever added: a row is keyed by `machine` + `thread_id` + `segment`, a key already in the file is skipped, and no published row is rewritten. Each publication is one plain commit `chore(stats): add runs up to <date>`.

## Exclusion rule

Only rows of the engine's home stats files with `repo` equal to `tempergraph`, `kind` `run` and no `STANDIN` in `thread_id` are published. That leaves out the stand-in runs of the engine's verification command and the test runs of the engine's suite (the same rule as the raw files in `machines/`).

## Privacy rule

This repository is public. A field leaves the machine only when its name is on the allow-list below; a field that is not listed is dropped, whatever it holds. Listed fields are numbers, booleans, UTC times, ids, versions and enum words. Before a commit every outgoing value is checked: no string over 80 characters, no `@`, no home path or user name, only id and enum characters. One failing value stops the publication; nothing is committed. No prompt, model output, judge text, feedback text, request text, command line, command output or file path is published. Dropped on purpose from the engine's row: `user`, `state_root`, `machine_id`, `repo`, `label`, `alias`, `kind`, `escapes`.

## Sources

The engine's home stats rows (`stats/<month>.jsonl`, `stats/sessions/<month>.jsonl`), the thread's run records (`run.jsonl`: route, gate, check, budget, pause, human, finalize, outcome records of the segment), the reason word of an answer from the state root's ledger, and the duration and exit code of check commands (`command_runs.jsonl`, placed in a segment by the time their output was written; the command line is reduced to a class).

## Fields

`*` stands for one dynamic key (a unit name, a verdict, a command class); `[]` marks a list. A field that does not apply to a row is absent or null.

| field | type | meaning |
|---|---|---|
| `machine` | enum | Machine id chosen by the operator (`pi5-a`); part of the row key. |
| `thread_id` | id | `<workflow>/<task id>`; part of the row key. |
| `segment` | int | Segment number of the thread, from 0; a resume starts a new segment. Part of the row key. |
| `format` | int | Version of this row format (1). |
| `row_id` | id | The engine's id of the stats row (UUID). |
| `schema_version` | int | Schema version of the engine's stats row. |
| `workflow` | enum | Workflow name. |
| `workflow_version` | version | Workflow version of the segment. |
| `content_version` | version | Workflow version plus content digest (`0.5.0+<12 hex>`). |
| `engine_version` | version | Engine version the segment started on. |
| `ticket` | id | Task id. |
| `origin` | enum | How the segment was started (`cli`, ...). |
| `parent` | id | Parent thread, when the run was forked. |
| `schedule_id` | id | Schedule that fired the run, if any. |
| `dry_run` | bool | The run_started record's `dry_run` flag (the improvement loop did not file). |
| `workspace_mode` | enum | Workspace mode (`worktree`, ...). |
| `executors[]` | enum | Executors used. |
| `models[]` | id | Model ids used. |
| `exit_code` | int | Exit code of the segment: 0 finished, 3 paused, 4 stopped, 5 budget or infrastructure. |
| `reason` | enum | Exit reason (`pushed`, `escalation`, `budget`, `input`, `stopped_by_request`, ...). |
| `completeness` | enum | Whether every session's cost was measured. |
| `started_at` | time | UTC time of the segment's run_started record. |
| `ended_at` | time | UTC time the segment ended. |
| `wall_s` | number | Wall seconds of the segment. |
| `agent_s` | number | Seconds inside agent sessions. |
| `person_wait_s` | number | Seconds the segment waited for a person. |
| `sessions` | int | Agent sessions in the segment. |
| `reported_sessions` | int | Sessions with an executor-reported cost. |
| `estimated_sessions` | int | Sessions with an estimated cost. |
| `unmeasured_sessions` | int | Sessions with no cost figure. |
| `units_run` | int | Distinct units that ran. |
| `reported_cost_usd` | number | Cost reported by the executor, USD. |
| `estimated_cost_usd` | number | Cost estimated from tokens, USD. |
| `tokens.*` | int | Token counts: input, output, cache_read, cache_write, thinking. |
| `gate_verdicts.*` | int | Gate verdicts by kind (PROCEED, RETRY, BACK, ESCALATE). |
| `repeats.*` | int | Repeated attempts by cause (proceed, retry, back). |
| `level` | enum | Supervision level (observer, approver, consultant, collaborator). |
| `level_by` | enum | Who set the level (none, agent, person). |
| `touches_by_decider.*` | int | Supervision touches by decider. |
| `touches_undesigned` | int | Touches outside designed pauses. |
| `agent_own_rescues` | int | Rescues an agent decided on its own. |
| `callers_unknown` | int | Touches whose caller could not be classified. |
| `has_run_records` | bool | False when the thread's run records were gone, so the fields below are absent. |
| `route.arms[]` | enum | Route decisions in order, `<unit>:<arm>` (`triage:read_gap`, `code_mode:phases`). |
| `route.signals.route[]` | enum | Triage lane as recorded (`quick`, `plan`, `discovery`); each distinct value in the order recorded, so a second triage shows as a second value. |
| `route.signals.gaps[]` | enum | Triage signal `gaps`, distinct values in order. |
| `route.signals.covered[]` | enum | Triage signal `covered`, distinct values in order. |
| `route.signals.complexity[]` | enum | Code-mode signal `complexity`, distinct values in order. |
| `route.signals.settled[]` | enum | Signal `settled`, distinct values in order. |
| `route.signals.tests_passed[]` | enum | Signal `tests_passed`, distinct values in order. |
| `by_unit.*.sessions` | int | Sessions of the unit. |
| `by_unit.*.step_sessions` | int | Sessions of kind `step`. |
| `by_unit.*.judge_sessions` | int | Sessions of kind `judge`, `judge_reread`, `judge_reask`. |
| `by_unit.*.retry_sessions` | int | Sessions of kind `retry`. |
| `by_unit.*.failed_sessions` | int | Sessions whose outcome was not `ok`. |
| `by_unit.*.reported_cost_usd` | number | Reported cost of the unit's sessions, USD. |
| `by_unit.*.estimated_cost_usd` | number | Estimated cost of the unit's sessions, USD. |
| `by_unit.*.duration_s` | number | Seconds of the unit's sessions. |
| `by_unit.*.tool_calls` | int | Tool calls in the unit's sessions. |
| `by_unit.*.gates.*` | int | Gate verdicts of the unit by kind. |
| `by_unit.*.checks_pass` | int | Gate checks with result PASS. |
| `by_unit.*.checks_fail` | int | Gate checks with result FAIL. |
| `by_unit.*.checks_maybe` | int | Gate checks with result MAYBE. |
| `by_unit.*.checks_environmental` | int | Gate checks marked environmental. |
| `by_unit.*.self_checks` | int | Self-checks a step ran. |
| `by_unit.*.self_check_s` | number | Seconds of those self-checks. |
| `by_unit.*.script_s` | number | Seconds of the unit's scripts. |
| `retries` | int | Retry sessions in the segment (sum of `retry_sessions`). |
| `budgets[].unit` | enum | Unit of a budget counter that moved in the segment. |
| `budgets[].counter` | enum | Counter (`retries`, `loops:<unit>`). |
| `budgets[].used` | int | Last used value in the segment. |
| `budgets[].limit` | int | Limit of the counter. |
| `budgets[].cause` | enum | Cause of the last increment. |
| `pause.unit` | enum | Unit of the pause that ended the segment (exit 3). |
| `pause.kind` | enum | Pause kind (`escalation`, `budget`, `input`). |
| `pause.reason` | enum | Pause reason (`blocked`, `tool_access`, `retry_budget`, ...). |
| `pause.questions` | int | Number of questions of an input pause. |
| `answered.unit` | enum | Unit of the pause whose answer started this segment. |
| `answered.pause_kind` | enum | Kind of that pause. |
| `answered.cause` | enum | Reason of that pause. |
| `answered.decision` | enum | Decision word (`proceed`, `retry`, `stop`, `back:<unit>`). |
| `answered.operator_reason` | enum | Reason word given with the decision (six fixed words), or null. |
| `answered.wait_s` | number | Seconds the pause waited for its answer. |
| `answered.feedback_given` | bool | Whether a feedback text came with the answer (never the text). |
| `answered.ruling_given` | bool | Whether the answer was a lasting ruling. |
| `answered.caller_kind` | enum | Who called (`agent`, `person`, ...). |
| `answered.decided_by` | enum | Who decided (`agent`, `person`). |
| `answered.relay` | enum | How a person's decision was relayed. |
| `stop_requested` | enum | Mode of a stop request in the segment (`drain`, `now`). |
| `engine_errors[]` | enum | Engine errors in the segment, `<unit or scope>:<error class>`. |
| `finalize.outcome` | enum | Delivery outcome (`pushed`, `opened`). |
| `finalize.duration_s` | number | Seconds of the finalizer. |
| `outcome.verdict` | enum | Run outcome verdict (`met`, `met_with_open`, `unmet`). |
| `outcome.revision` | int | Revision of the outcome record. |
| `commands.*.starts` | int | Check commands started in the segment, by class: `full_suite` (pytest with no test path), `pytest_selected`, `ruff`, `mypy`, `git`, `other`. Reused results are not starts. |
| `commands.*.seconds` | number | Seconds of those commands. |
| `commands.*.failed` | int | Those with a non-zero exit code. |
| `commands.*.timed_out` | int | Those that timed out. |
