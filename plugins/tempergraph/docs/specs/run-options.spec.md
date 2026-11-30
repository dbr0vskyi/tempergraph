# Run options

## Purpose

The options that `run`, `resume` and `rerun` take: the generic setting options, the named options that are spellings of them, the task id and inputs, and how a request becomes a thread id when the workflow has no resolver. People, skills and CI depend on the exact option names; the settings they set are the catalog of [RST](run-settings-and-overrides.spec.md). Split from the engine CLI spec ([CLI](engine-cli.spec.md)) when the specs moved to temperspec's format.

## Depends on

- `caller-provenance.spec.md`: classification (PRV-B13); decider (PRV-B14)
- `durability-and-resume.spec.md`: status document (DUR-B11)
- `executor-interface.spec.md`: strict permissions (EXI-B12)
- `feedback-and-judge-reliability.spec.md`: reliability figures (FBK-B11); grade rule (FBK-B12); grades and queue verbs (FBK-B13)
- `flow-extensions.spec.md`: operator breakpoints (FLX-B10)
- `improvement-proposals.spec.md`: proposer is gated like any workflow (PRP-B4); draft pull request, never a merge (PRP-B8); clusters and the ranked backlog (PRP-B12); trial record and arms (PRP-B18); a/A runs (PRP-B21); show a record (PRP-B22)
- `judge-calibration.spec.md`: score (JCL-B14); bar and label verbs (JCL-B18)
- `orchestration.spec.md`: the supervisor's mark (ORC-B17); status, wait and other verbs (ORC-B24); attention and hooks across the state root (ORC-B26)
- `run-settings-and-overrides.spec.md`: layers (RST-B22); workflow settings (RST-B7); snapshot and resume (RST-B26); effective settings record (RST-B27); tool grants (RST-B28); escalation for tool access (RST-B29); grants are tracked (RST-B30); refusals before spend (RST-B32)
- `schedule-ticks-and-unattended-fires.spec.md`: fire token and caller (TCK-B17)
- `security.spec.md`: security posture
- `self-improvement.spec.md`: code host unreachable (SIL-B19); daily cap (SIL-B20); dry run files nothing (SIL-B6)
- `workspace-and-concurrency.spec.md`: the state root outside git (WSP-B15); what needs git (WSP-B18)

## Behaviours

### ROP-B1 Generic setting options

WHEN `run`, `resume` or `rerun` is given `--set <key>=<value>` (repeatable), `--settings <file>` or `--profile <name>` (repeatable) THE engine CLI SHALL set those keys of the settings catalog on the `flag` and `profile` layers ([RST](run-settings-and-overrides.spec.md)), reading a settings file once and recording its keys as flags.

- GIVEN `--settings s.json` holding `{"steps.timeout_s": 900}` WHEN the run starts THEN the effective-settings record shows `steps.timeout_s` 900 from the `flag` layer
- GIVEN `--set steps.timeout_s=900 --profile slow` WHEN both set the key THEN the flag wins

### ROP-B2 Named options are spellings of `--set`

WHEN a named run option is given THE engine CLI SHALL set the catalog key it spells, exactly as `--set` would: `--executor` `steps.executor`, `--step-executor <step>=<name>` `<step>.executor`, `--judge-executor` `judges.executor`, `--model` `steps.model`, `--step-model <step>=<alias>` `<step>.model`, `--judge-model` `judges.model`, `--timeout` `steps.timeout_s`, `--judge-timeout` `judges.timeout_s`, `--idle` `steps.idle_s`, `--enforce-tools` `run.enforce_tools=true`, `--strict-permissions` `run.strict_permissions=true`, `--dry-run` `run.loop_dry_run=true`, `--no-dry-run` `run.loop_dry_run=false`, `--arm <switch>=<arm>` `<switch>.arm`, `--run-cost-cap` `run.run_cost_cap_usd`, `--daily-cap` `run.daily_cap_usd`, `--audit-rate` `run.audit_rate`, `--audit-executor` `run.audit_executor`, `--workspace auto|worktree|in_place` (and `--worktree`, `--in-place`) `run.workspace`, `--worktree-root`, `--worktree-base` and `--worktree-cleanup` `run.worktree.root`, `run.worktree.base` and `run.worktree.cleanup`, `--approve <step>` `<step>.approve=true`, and `--auto-reopen N` `run.auto_reopen`.

- GIVEN `run wf "x" --model small` and `run wf "x" --set steps.model=small` WHEN each is preflighted THEN both effective-settings records are the same
- GIVEN `--judge-executor antigravity` WHEN the run is preflighted THEN it is refused, because the judge executor must still declare `restricts_judge_tools`
- GIVEN `--auto-reopen 11` WHEN the options are checked THEN they are refused, because the range is 1 to 10
- GIVEN `--strict-permissions` and a step whose executor cannot enforce its declared tools WHEN the run is preflighted THEN it is refused ([EXI-B12](executor-interface.spec.md))
- GIVEN `--daily-cap 5` WHEN stable mode's self-improvement runs THEN its budget per day is 5 USD ([SIL-B19, SIL-B20](self-improvement.spec.md))

### ROP-B3 Tool grants

WHEN `run`, `resume` or `rerun` is given `--grant <unit>=<capability>[,…]` or `--allow-command <unit>=<prefix>` THE engine CLI SHALL add a person's grant for this run to `<unit>.tools.add` or `<unit>.commands.add`, or to `judge:<unit>.views.add` for a read-only view ([RST-B28, RST-B29, RST-B30](run-settings-and-overrides.spec.md)).

- GIVEN `--grant code=shell` WHEN unit `code` starts THEN its session has the shell capability and the grant is recorded with the caller

### ROP-B4 Alias and label

WHEN `run` is given `--alias <name>` or `--label <text>` THE engine CLI SHALL record the run's alias and label ([DUR-B11](durability-and-resume.spec.md)).

- GIVEN `--alias nightly` WHEN `status nightly` runs THEN it finds the thread

### ROP-B5 Caller options

WHEN a mutating verb is given `--caller person|agent|pipeline`, `--caller-app <name>`, `--as-agent` or `--relayed` THE engine CLI SHALL record the declared caller, which only lowers trust; `--as-agent` is `--caller agent`, and `--relayed` marks the decision as a person's carried by an agent ([PRV-B13, PRV-B14](caller-provenance.spec.md)).

- GIVEN a marked agent session WHEN it runs `resume --caller person` THEN the command is refused
- GIVEN `--relayed` from an agent WHEN the host shows no person turn THEN the decision is not counted as the person's

### ROP-B6 Operator breakpoints

WHEN `run` or `resume` is given `--pause-before <unit>` THE engine SHALL pause before that unit starts ([FLX-B10](flow-extensions.spec.md)).

- GIVEN `--pause-before code` WHEN the run reaches `code` THEN it pauses before the unit and exits 3
- GIVEN `--pause-before code.item1` WHEN the options are checked THEN they are refused `not_in_release`
- GIVEN `--pause-before nosuchunit` WHEN the options are checked THEN they are refused `breakpoint_unknown`

### ROP-B7 State root outside git

WHEN the global option `--state-root <dir>` is given before the verb outside a git repository THE engine CLI SHALL use that directory as the state root, and ignore it inside a git repository ([WSP-B15 to WSP-B18](workspace-and-concurrency.spec.md)).

- GIVEN a folder outside git WHEN `tempergraph --state-root /tmp/s run wf "x"` runs THEN the thread is written under `/tmp/s`

### ROP-B8 Options set by the engine's own supervisors

WHEN `--schedule <fire_id>` or `--parent <orchestration>/<node>[/<item>]` is given THE engine CLI SHALL accept it only from the schedule tick with its fire token ([TCK-B17](schedule-ticks-and-unattended-fires.spec.md)) or from the orchestration supervisor ([ORC-B17, ORC-B24, ORC-B26](orchestration.spec.md)), and record it as `schedule` or `parent` with the run options.

- GIVEN `--schedule f1` without the fire token WHEN `run` starts THEN it is refused
- GIVEN the supervisor's `--parent o1/n2` WHEN the run's status is read THEN it shows `parent` `o1/n2`

### ROP-B9 Dry run and no dry run

WHEN `run` is given `--dry-run` or `--no-dry-run` THE engine CLI SHALL take it, listed in `run --help`, as the thread's value of `run.loop_dry_run` on the flag layer, which outranks the workflow's declaration, the settings files and the profiles ([RST-B22](run-settings-and-overrides.spec.md)).

- GIVEN a workflow that declares a dry run WHEN `run` is given `--no-dry-run` THEN the thread's loop files at its final exit
- GIVEN a workflow that declares none WHEN `run` is given `--dry-run` THEN nothing is filed and each finding that would file is a `would_file` record ([SIL-B6](self-improvement.spec.md))
- GIVEN `run --help` WHEN it is read THEN it lists both options

### ROP-B10 Task id and inputs

WHEN `run` is given `--task-id <id>` or `--input <k>=<v>` (repeatable) THE engine CLI SHALL use that task id, of 1 to 64 letters, digits, `.`, `_` or `-`, and pass each input to the workflow.

- GIVEN `--task-id T-12` WHEN the run starts THEN the thread's task id is `T-12`
- GIVEN `--task-id "a b"` WHEN the options are checked THEN they are refused

### ROP-B11 A request becomes a thread id without a resolver

WHEN a workflow has no resolver THE engine CLI SHALL resolve the request read-only by its declared input kind: `text` and `any` give `t-<first 10 hex of the SHA-256 of the whitespace-normalised request>`, `tracker_key` takes the key as the id, and `file` gives `f-<stem>-<6 hex of the path>`.

- GIVEN the request `fix  the bug` and later `fix the bug` WHEN each is resolved THEN both give the same `t-` id and find the same thread
- GIVEN an empty request WHEN it is resolved THEN the result is `needs` with the question `request`

### ROP-B12 Options are checked before spend

WHEN `run --check`, `run`, `resume` or `rerun` is given options THE engine CLI SHALL validate every option by the same rule before any spend ([RST-B32](run-settings-and-overrides.spec.md)), and no typed text reaches a launch: an option value selects a constant or is a checked number ([SEC](security.spec.md)).

- GIVEN `--timeout abc` WHEN `run --check` runs THEN it refuses the option, and `run` refuses it in the same words

### ROP-B13 Self-improvement verb options

WHEN the self-improvement verbs are given THE engine CLI SHALL take these synopses ([JCL-B14, JCL-B18](judge-calibration.spec.md), [FBK-B11, FBK-B12, FBK-B13](feedback-and-judge-reliability.spec.md), [PRP-B4, PRP-B12, PRP-B18, PRP-B21, PRP-B8, PRP-B22](improvement-proposals.spec.md)): `evals score <workflow> <gate> [--executor <name>] [--repeat k] [--variants <kinds>|none] [--cap <usd>] [--level <risk level>] [--json]`, `evals bar [<workflow>] [--json]`, `evals run <workflow> --kind check|judge|step|workflow [--role regression|capability] [--trials k] [--executor <name>] [--cap <usd>] [--json]`, `evals report <workflow> [--json]`, `evals grade <result> --pass|--fail --reason <text> [--json]`, `evals harvest <workflow> <gate> [--json]`, `evals replay <workflow> [--executor <name>] [--cap <usd>] [--json]`, `evals label <workflow>/<gate>/<case> --criterion <id> --expected <status> --reason <text> [--reviewer <handle>] [--json]`, `labels queue|grades <workflow> [--json]`, `label <thread> <gate> [--criterion id] [--attempt n] --value agree|disagree`, `improve backlog [<workflow>]`, `improve propose <workflow> <cluster> [--patch <file> --rule <sentence>] [--executor <name>]`, `improve trial <proposal> [--target <metric>] [--cap <usd>] [--executor <name>]`, `improve aa <workflow> [--cap <usd>]`, `improve open <proposal>` and `improve show <proposal|trial>`, each with `--json` except `show`, which prints JSON.

- GIVEN `evals run wf --kind check` with a failed regression case WHEN it ends THEN it exits 1

### ROP-B14 Dry run on resume

WHEN `resume` is given `--dry-run` or `--no-dry-run` THE engine CLI SHALL take it, listed in `resume --help`, as the thread's value of `run.loop_dry_run` from that call on, the value given last winning and a resume that gives neither keeping it ([RST-B26](run-settings-and-overrides.spec.md)).

- GIVEN a thread started with `--dry-run` WHEN `resume --no-dry-run` runs it to its final exit THEN the loop files at that exit
- GIVEN a thread paused at a gate with a friction finding that would file WHEN `resume --dry-run` runs it, a second pause follows and a resume with neither option runs it to its final exit THEN no issue and no comment is made and the thread's `loop.jsonl` holds a `would_file` record for the finding
- GIVEN a thread started with `--dry-run` WHEN `resume --unset run.loop_dry_run` runs it to its final exit THEN the value in force is the one the workflow, a settings file or a profile gives, else `false`

### ROP-B15 Both options in one call are refused

WHEN `run`, with or without `--check`, or `resume` is given both `--dry-run` and `--no-dry-run` THE engine CLI SHALL exit 2 before any file is created under the state root.

- GIVEN `run wf "x" --dry-run --no-dry-run` WHEN it runs THEN it exits 2 and the state root is unchanged
- GIVEN `resume wf t --no-dry-run --dry-run` WHEN it runs THEN it exits 2 and nothing is written

### ROP-B16 `--delivery` spells the setting `delivery`

WHEN `run` or `resume` is given `--delivery <value>` and the workflow declares a setting `delivery` THE engine CLI SHALL take it, listed in `run --help` and `resume --help`, as the thread's value of `settings.delivery` on the flag layer, exactly as `--set settings.delivery=<value>` does ([RST-B7](run-settings-and-overrides.spec.md)).

- GIVEN a workflow that declares a choice setting `delivery` WHEN `run --check` is given `--delivery a` and, in another call, `--set settings.delivery=a` THEN both effective-settings records show `settings.delivery` `a` from the `flag` layer
- GIVEN a workflow whose `delivery` declares the choices `a` and `b`, and another whose `delivery` declares `c` and `d` WHEN each is given `--delivery` with a choice only it declares THEN each takes it and refuses the other's
- GIVEN `--delivery z`, a value the workflow does not declare WHEN `run --check` runs THEN it exits 2 before any file is created under the state root and the message lists the declared choices

### ROP-B17 `--delivery` on a workflow without the setting is refused

WHEN `run`, with or without `--check`, or `resume` is given `--delivery` and the workflow declares no setting `delivery` THE engine CLI SHALL exit 2 before any file is created under the state root, with a message that names the workflow.

- GIVEN a workflow `wf` that declares no setting `delivery` WHEN `run wf "x" --delivery a` runs THEN it exits 2, the state root is unchanged and the message names `wf`
- GIVEN a thread of that workflow WHEN `resume wf <thread> --delivery a` runs THEN it exits 2 and nothing is written

### ROP-B18 `--delivery` and another flag of the setting must agree

WHEN `run`, with or without `--check`, or `resume` is given `--delivery <value>` and a different value of `settings.delivery` by `--set` or in a `--settings` file THE engine CLI SHALL exit 2 before any file is created under the state root, as a usage error.

- GIVEN `--delivery a --set settings.delivery=b` WHEN `run --check` runs THEN it exits 2 and the state root is unchanged
- GIVEN `--delivery a` and a `--settings` file that holds `{"settings.delivery": "b"}` WHEN `resume` runs THEN it exits 2 and nothing is written
- GIVEN `--delivery a --set settings.delivery=a` WHEN `run --check` runs THEN the options are accepted

### ROP-B19 A delivery value given on `resume` replaces the earlier one

WHEN `resume` is given `--delivery <value>` THE engine CLI SHALL take it as the thread's value of `settings.delivery` from that call on, the value given last winning and a resume that gives none keeping the earlier value ([RST-B26](run-settings-and-overrides.spec.md)).

- GIVEN a thread started with `--delivery a` WHEN `resume --delivery b` runs it THEN the segment that follows resolves `settings.delivery` to `b`
- GIVEN that thread paused again WHEN `resume` runs it with no `--delivery` THEN the segment that follows resolves `settings.delivery` to `b`
- GIVEN that thread WHEN its run log is read THEN it holds a `settings_resolved` record for each segment, in order, the first with `settings.delivery` `a`, the second with `b` and `settings.delivery` in its `changed_keys`, the third with `b` and no such entry ([RST-B27](run-settings-and-overrides.spec.md))

## Acceptance criteria

- ROP-AC1 (ROP-B1, ROP-B2): For every named option, a run given the option and a run given the `--set` it spells have equal effective-settings records
- ROP-AC2 (ROP-B3): A grant given on `run`, `resume` or `rerun` reaches the named unit's session and is recorded with the caller
- ROP-AC3 (ROP-B4, ROP-B10): A run's alias, label and task id are found by `status` and `facts`
- ROP-AC4 (ROP-B5): `--caller person` from a marked agent session is refused, and a declared caller never raises trust above the classified one
- ROP-AC5 (ROP-B6): A breakpoint on a unit pauses before it; one on a map item is refused `not_in_release` and one on an unknown unit `breakpoint_unknown`
- ROP-AC6 (ROP-B7): `--state-root` outside git puts the thread under the given folder, and inside git changes nothing
- ROP-AC7 (ROP-B8): `--schedule` without its fire token is refused, and `--parent` is recorded and shown
- ROP-AC8 (ROP-B9): A fixture thread of a workflow that declares a dry run, started with `--no-dry-run`, files at its final exit; one of a workflow that declares none, started with `--dry-run`, files nothing and holds a `would_file` record for each finding that would file; and `run --help` lists both options
- ROP-AC9 (ROP-B11): Two requests that differ only in whitespace resolve to the same thread id, and an empty request gives `needs`
- ROP-AC10 (ROP-B12): `run --check`, `run`, `resume` and `rerun` refuse the same invalid options in the same words, before any spend
- ROP-AC11 (ROP-B13): Every synopsis in ROP-B13 parses with the built CLI's argument definitions
- ROP-AC12 (ROP-B14): `resume --help` lists both options; a fixture thread started with `--dry-run` and resumed with `--no-dry-run` files at its final exit; one started with `--no-dry-run` and resumed with `--dry-run` has no issue and no comment on a fake code host and a `would_file` record in its `loop.jsonl`, also after a later resume that gives neither option; and `resume --unset run.loop_dry_run` returns a thread to the declared value
- ROP-AC13 (ROP-B15): `run --check`, `run` and `resume` given both options each exit 2 before any file is created under the state root
- ROP-AC14 (ROP-B16): A fixture workflow that declares a choice setting `delivery` of its own gives equal effective-settings records for `--delivery <choice>` and `--set settings.delivery=<choice>`, a second fixture workflow with other choices takes its own and refuses the first's with exit 2 before any file is created under the state root, the message listing its choices, and `run --help` and `resume --help` list the option
- ROP-AC15 (ROP-B17): `run --check`, `run` and `resume` given `--delivery` on a fixture workflow that declares no setting `delivery` each exit 2 before any file is created under the state root, with a message that names the workflow
- ROP-AC16 (ROP-B18): `run --check`, `run` and `resume` given `--delivery` with a different value of `settings.delivery` by `--set`, and by a `--settings` file, each exit 2 before any file is created under the state root, and the same value in both is accepted
- ROP-AC17 (ROP-B19): A fixture thread started with `--delivery a`, resumed with `--delivery b` and resumed again with no option resolves `settings.delivery` to `b` in both segments after the first, and its run log holds three `settings_resolved` records in order for `a`, `b` and `b`, the second with `settings.delivery` in its `changed_keys` and the third without
