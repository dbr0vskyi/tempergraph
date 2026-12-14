# Script units and hybrid steps

## Purpose

Model-free work in a workflow: a script unit runs a declared command or a workflow callable with no model session, and a hybrid step runs `before` and `after` scripts around its one model session in the same attempt ([ADR `take-script-steps-attention-and-composition-from-archon`](../adr/take-script-steps-attention-and-composition-from-archon.adr.md)). Both run through the engine, never through an executor, so they behave the same whichever executor a workflow's model steps use; executor capability flags do not apply to them, the command rules of [SEC](security.spec.md) do. A script unit is still a gated unit: its gate holds the engine's built-in check, an optional author check and an optional judge ([ADR `new-node-kinds-keep-the-gated-unit`](../adr/new-node-kinds-keep-the-gated-unit.adr.md)). This spec also owns the per-thread result cache for scripts ([ADR `cache-only-model-free-script-results-per-thread`](../adr/cache-only-model-free-script-results-per-thread.adr.md)). It is LangGraph's function node in this engine's form ([research `node-types-against-langgraph`](../research/node-types-against-langgraph.rsrch.md) L1, L16). Workflow authors and the compiler depend on it; design notes are in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md).

## Depends on

- `audit-rule-catalog.spec.md`: audit rule catalog
- `budgets-and-failures.spec.md`: budgets, failures and timeouts
- `check-contract-and-command-runs.spec.md`: the base commit a check reads as `git.base` (CHK-B10, CHK-B19)
- `command-turns.spec.md`: the machine's turn that a script's long command takes, when a command is long (TRN-B25) and the bound of its wait (TRN-B7)
- `contracts.spec.md`: shared contracts
- `gate-and-human.spec.md`: gate and human nodes
- `local-observability-store.spec.md`: local observability store
- `overview.spec.md`: paths inside the workspace (OVR-B12)
- `run-detail-document.spec.md`: run detail document
- `run-events.spec.md`: run events for observers
- `security.spec.md`: launch rules (SEC-B5)
- `workspace-and-concurrency.spec.md`: the run's own base a check reads as `git.own_base` (WSP-B23)

## Does not own

- Which of a script's commands take the machine's turn and how long one waits for it: `command-turns.spec.md`

## Behaviours

### SCR-B5 Script declaration

WHEN a workflow declares a script THE engine SHALL read `ScriptSpec` with exactly one of `run` (a list of argv parts, a declared command prefix then arguments, each part a constant or exactly one template field `{name}` rendered to one argv element, never a shell string) and `call` (a callable in the package, `(ctx: ScriptContext) -> ScriptResult`); `produces` (map of key to `ArtifactKind`, for a hybrid `before` the keys the session may read); `inputs` (artifact keys and workspace paths, or `workspace`, required with a cache); `side_effects` (`none`, `workspace` or `external` when it changes something outside the workspace such as publishing, posting or uploading; default `workspace`); `timeout_s` (default 600); `cache` (`off` or `thread`, default `off`); `environmental_exit_codes` (exit codes meaning the environment, not the work, failed); and `summary` (60 characters at most, for diagrams); give a callable a `ScriptContext` of read-only `workdir`, `inputs`, `artifacts` and `request` inside the workspace (OVR-B12) and take back a `ScriptResult` of `ok`, `produces`, `environmental` and `message`, a `run` result derived from the exit code and the produced paths; and take `script` on a unit of kind `script` and `before` and `after` lists on a `StepSpec`, run in declaration order ([CON](contracts.spec.md)).

- GIVEN a script with both `run` and `call` WHEN validated THEN it is refused

### SCR-B6 What is refused

WHEN a workflow with scripts is validated THE engine SHALL refuse with an `error` both or neither of `run` and `call`; a `run` part that is not a constant or a single field, a constant with a shell metacharacter or a prefix outside the allow-list ([SEC-B5](security.spec.md)); `cache: thread` with `side_effects` other than `none` or with no `inputs`, since a cached side effect would be skipped; a `before` script with `side_effects: external`, which would publish before any judge saw the content; and a script unit with a judge and no `produces` of a readable kind; and SHALL warn on an `after` script with `side_effects: external` on a step whose gate has no approval and on a callable that imports beyond the engine's public interface.

- GIVEN a `before` script with `side_effects: external` WHEN validated THEN it is refused with its own finding code

### SCR-B7 One script unit attempt

WHEN a script unit attempt runs THE engine SHALL render the arguments, look up the cache, run the command or callable under the command rules of [SEC-B5](security.spec.md) and record exit code and duration; then grade with the built-in check (exit 0 or `ok`, and every `produces` key exists), the author's check and the judge if declared; then gate as any unit ([HUM](gate-and-human.spec.md)), a RETRY re-running the script under the same budget rules; and record each script as a `script` run event with phase `unit`, `before` or `after` ([EVT](run-events.spec.md)).

- GIVEN a script unit WHEN its run event is read THEN it has phase `unit`, the exit code and the duration

### SCR-B1 Script unit, no model call

WHEN a script unit runs THE engine SHALL start no executor and pass the built-in check only when every `produces` key exists.

- GIVEN a script unit `export` running `["make", "docs"]` that produces `site` (kind `file`) WHEN it runs THEN no executor starts, the step record shows `model_calls = 0`, the duration and exit code, and the built-in check passes only if `site` exists

### SCR-B2 Hybrid order

WHEN a hybrid step attempt runs THE engine SHALL run its `before` scripts, then the model session, then its `after` scripts only if the session ended `ok`, all in one attempt, a failed script failing the attempt and charging the retry budget and an environmental failure escalating without charging it.

- GIVEN `before: [fetch]` and `after: [publish]` with `fetch` exiting 0 and the session `ok` WHEN it runs THEN the log reads `script(before, fetch)`, `session_opened(step)`, `result`, `script(after, publish)` and the attempt is judged as usual
- GIVEN `fetch` exiting 2 WHEN it runs THEN no session starts, `publish` does not run, and the attempt fails with the retry budget charged
- GIVEN `fetch` exiting 75 listed in `environmental_exit_codes` WHEN it runs THEN no session starts and the attempt escalates without charging the budget
- GIVEN `fetch` exiting 0 and the session timing out WHEN it runs THEN `publish` does not run and the attempt is a timeout attempt ([BUD](budgets-and-failures.spec.md))

### SCR-B8 Script failures

WHEN a script fails THE engine SHALL fail the attempt hard when the prefix's program is not found (audit rule `check-program-missing` covering it before a run, [ARC](audit-rule-catalog.spec.md)), fail it as a timeout and kill the process group when `timeout_s` passes, and fail it with the exception type only, never crashing the run, when a callable raises.

- GIVEN a callable that raises WHEN the unit runs THEN the attempt fails naming the exception type and the run goes on

### SCR-B9 Cache

WHEN a script with `cache: thread` runs THE engine SHALL key it by a digest of the resolved argv (after `command_resolver`) or the callable reference with the workflow's content digest, the rendered arguments, and the content digest of each declared input (for `workspace`, the tree hash of tracked and untracked files outside the state root); on a hit restore the recorded `produces` files from `<thread folder>/cache/` and the recorded result, write the `script` event with `cached: true` and run nothing; treat an unreadable cache folder as a logged miss; and keep the cache with the thread ([LOS](local-observability-store.spec.md)).

- GIVEN an unreadable cache folder WHEN the script runs THEN it runs as a miss and the miss is logged

### SCR-B3 Cache hit on a trip back

WHEN a gate sends a run back past a cached script unit THE engine SHALL restore its outputs on the new visit when its inputs did not change, and run it again when one changed.

- GIVEN unchanged inputs WHEN revisited THEN outputs are restored, `cached: true` is logged and no time is spent beyond the digest
- GIVEN one input file changed WHEN revisited THEN it runs again

### SCR-B4 Executor-neutral

WHEN a script unit runs in a workflow whose model steps use any executor THE engine SHALL run it with the same argv, environment rules and records.

- GIVEN one workflow run with every model step on `claude` and again on `antigravity` WHEN a script unit runs THEN its argv, environment rules and records are identical

### SCR-B10 A callable is given the run's base commit

WHEN the engine calls the callable of a script, whether of a script unit or of a `before` or `after` script of a step, THE engine SHALL give it the run's base commit as `git.base`, the commit that a check of the same run reads as `git.base` ([CHK-B10](check-contract-and-command-runs.spec.md)), and the empty string when the run has no base commit ([CHK-B19](check-contract-and-command-runs.spec.md)).

- GIVEN a worktree run that started at commit A WHEN a script unit's callable and the check of a later gate each read `git.base` THEN both read A
- GIVEN a hybrid step in the same run WHEN the callables of its `before` and `after` scripts read `git.base` THEN each reads A
- GIVEN a run in place or outside git WHEN a callable reads `git.base` THEN it reads the empty string

### SCR-B11 A callable is given the run's own base

WHEN the engine calls the callable of a script, whether of a script unit or of a `before` or `after` script of a step, THE engine SHALL give it `git.own_base`, set as for a check ([WSP-B23](workspace-and-concurrency.spec.md)) from the workspace as it is when the callable is called, and the empty string when the run has no base commit.

- GIVEN a worktree run whose branch merged the head of its base branch WHEN the callable of a `before` script and the check of the step's gate each read `git.own_base` THEN both read the merged commit
- GIVEN a run that merged nothing WHEN a callable reads `git.own_base` THEN it reads the commit it reads as `git.base`
- GIVEN a run in place or outside git WHEN a callable reads `git.own_base` THEN it reads the empty string

### SCR-B12 A script unit whose callable raised pauses naming the exception type

WHEN the callable of a script unit raises THE engine SHALL pause the run as an escalation of reason `environmental` whose `blockers` hold one entry of criterion `script`, the unit as its place and the type of the exception as its problem, and no text of the exception.

- GIVEN a script unit whose callable raises a `TypeError` with a message WHEN the unit runs THEN the run pauses with reason `environmental` and one blocker that names `TypeError` and holds no word of the message

### SCR-B13 A script whose command could not start for a busy machine pauses naming the command

WHEN the wait of a long command ([TRN-B25](command-turns.spec.md)) of a script for the machine's turn is spent ([TRN-B7](command-turns.spec.md)) THE engine SHALL pause the run as an escalation of reason `environmental`, charging no budget (SCR-B2), whose `blockers` hold one entry of criterion `script`, the command's declared prefix as its place and a problem that holds the seconds of `command_turn_wait_s`, and no argument text.

- GIVEN a script unit whose command waits `command_turn_wait_s` of 5 s for another run's long command WHEN the wait is spent THEN no process starts for the command and the run pauses with reason `environmental` and one blocker that names the declared prefix, holds 5 and holds no argument text
- GIVEN a step whose `before` script's wait is spent WHEN the step runs THEN no session starts and the attempt escalates without charging the retry budget
- GIVEN a script unit whose command is not long ([TRN-B25](command-turns.spec.md)) and another run's long command holding the machine's turn WHEN the unit runs THEN the command starts without a wait and the run does not pause

### SCR-B14 A script's artifacts join the unit's

WHEN a `before` or `after` script of a hybrid step ends ok THE engine SHALL add the artifacts it produces to the unit's artifacts for the attempt, a key that the step's session also published keeping the session's value.

- GIVEN an `after` script that produces the file artifact `report` and a session that published no `report` WHEN the attempt ends THEN the unit's artifacts hold `report` with the script's value
- GIVEN a `before` script and a session that both publish `report` WHEN the attempt ends THEN the unit's `report` holds the session's value

## Acceptance criteria

- SCR-AC1 (SCR-B6, SCR-B5): Every refusal of SCR-B6 has a fixture workflow that fails validation with its own finding code
- SCR-AC2 (SCR-B1, SCR-B4): A script unit run starts no executor (scripted executor records zero calls)
- SCR-AC3 (SCR-B2, SCR-B7, SCR-B8): Every scenario of SCR-B2 holds in an offline test
- SCR-AC4 (SCR-B9, SCR-B3): A cache hit and a miss are told apart in the run log, and a changed input always misses
- SCR-AC5 (SCR-B7): The run detail document shows each script with phase, exit code, duration and `cached` ([RDD](run-detail-document.spec.md))
- SCR-AC6 (SCR-B10): In an engine fixture run on a git repository, the callable of a script unit, the callables of a step's `before` and `after` scripts and a gate's check each read the same `git.base`, the commit the run's worktree started from, and in a run in place a callable reads an empty `git.base`
- SCR-AC7 (SCR-B11): In an engine fixture run on a git repository whose branch merged the head of its base branch before a step's `before` script ran, the callable of that script and the check of the step's gate read the same `git.own_base`, the merged commit, while `git.base` is still the commit the run's worktree started from; in a run that merged nothing a callable reads a `git.own_base` equal to `git.base`, and in a run in place an empty one
- SCR-AC8 (SCR-B12): An engine fixture run whose script unit's callable raises pauses with reason `environmental` and one blocker of criterion `script` that names the unit and the exception type and holds no text of the exception
- SCR-AC9 (SCR-B13): An engine fixture run whose script unit's command waits for another run's long command until `command_turn_wait_s` passes starts no process for the command, charges no budget and pauses with reason `environmental` and one blocker of criterion `script` that names the command's declared prefix and the seconds of the bound and holds no argument text; the `before` script of a fixture step in the same case starts no session; and a fixture script unit whose command is not long starts it without a wait and does not pause while another run's long command holds the turn ([TRN-B25](command-turns.spec.md))
- SCR-AC10 (SCR-B14): An engine fixture hybrid step whose `after` script produces a file artifact that its session did not publish leaves that artifact in the unit's artifacts, where the gate's check reads it, and a key that a script and the session both publish holds the session's value
