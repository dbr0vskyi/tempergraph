# Antigravity step admission and launch

## Purpose

The `antigravity` executor is not a shipped executor ([EXI-B32](executor-interface.spec.md)), and an operator who chooses it for a unit gets one kind of session on it: a step whose declared capabilities all read. This spec says which steps preflight admits and which it refuses before any spend, the one line that says what is weaker on this executor, how an admitted session is launched and what its result, usage and records are, and how the workspace is compared around it. The comparison sees what the workspace fingerprint sees, so a change to a file the version control ignores is not found.

## Depends on

- `executor-interface.spec.md`: the opt-in of an executor outside the shipped set (EXI-B32), the time and idle limits (EXI-B3, EXI-B4), the caller variables (EXI-B22) and launcher-owned paths (EXI-B30)
- `executor-antigravity.spec.md`: prompt framing (EAG-B1), launch (EAG-B12), usage without a cost (EAG-B24), scrubbed stream text (EAG-B31), the judge refusal (EAG-B3) and the preflight refusals (EAG-B15)
- `executor-antigravity-command.spec.md`: what a session is given (AGC-B1), the `unenforced` entries (AGC-B13, AGC-B19), the confinement refusal (AGC-B16) and the credentials never handled (AGC-B17)
- `executor-antigravity-outcome.spec.md`: the outcome of a session (AGO-B1), a process the engine stopped (AGO-B13) and a changed workspace (AGO-B22)
- `executor-antigravity-models.spec.md`: the refusals of a name of another family and of an effort the tool does not list (EAM-B2, EAM-B4)
- `independence-guard.spec.md`: the workspace fingerprint (GRD-B3)
- `session-contract.spec.md`: the session result (SSN-B5)
- Outside: the `agy` command-line tool, whose arguments, listing and streams are the facts given

## Does not own

- When an executor outside the shipped set starts, is probed and is marked: `executor-interface.spec.md`
- The arguments, deny rules and `unenforced` entries of a session: `executor-antigravity-command.spec.md`
- The class word and marks of an outcome: `executor-antigravity-outcome.spec.md`
- The models it binds and the effort in a model's name: `executor-antigravity-models.spec.md`
- What pauses the run when the allowance is spent or the sign-in expired, and what each spends: `budgets-and-failures.spec.md`
- What the gatekeeper hook of an isolated session denies and logs: `executor-antigravity-gatekeeper.spec.md`

## Behaviours

### EAD-B1 A step that only reads is admitted

WHEN a step on `antigravity` declares only capabilities among `read`, `search`, `list`, `web_fetch` and `web_search` THE engine SHALL admit it, refusing it only for a reason that EAD-B5 lists.

- GIVEN a step that declares `read` and `search` WHEN it is preflighted THEN it is admitted
- GIVEN a step that declares `read` and `web_fetch` WHEN it is preflighted THEN it is admitted
- GIVEN a step that declares `read` and `edit` WHEN it is preflighted THEN it is refused (EAD-B2)

### EAD-B2 A step that writes or runs commands is refused

WHEN a step on `antigravity` declares `edit`, `write` or `shell` THE engine SHALL refuse the start at preflight with the reason `not_read_only`, naming the step and the capability.

- GIVEN a step that declares `shell` with a command prefix WHEN it is preflighted THEN it exits 2 with `not_read_only`, naming the step and `shell`
- GIVEN a step that declares `write` WHEN it is preflighted THEN it exits 2 with `not_read_only`
- GIVEN a step that declares `read` and `list` WHEN it is preflighted THEN no refusal has the reason `not_read_only`

### EAD-B3 A capability with no tool is refused

WHEN a step on `antigravity` declares `subagent`, a skill or an MCP tool THE engine SHALL refuse the start at preflight with the reason `capability_unmapped`, naming the step and the capability.

- GIVEN a step that declares `subagent` WHEN it is preflighted THEN it exits 2 with `capability_unmapped`
- GIVEN a step that declares a skill WHEN it is preflighted THEN it exits 2 with `capability_unmapped`
- GIVEN a step that declares an MCP tool WHEN it is preflighted THEN it exits 2 with `capability_unmapped`

### EAD-B4 A confinement requirement is refused

WHEN a step on `antigravity` has a declaration that requires its reach to stay inside the workspace THE engine SHALL refuse the start at preflight with the reason `confinement_unavailable`, the refusal that [AGC-B16](executor-antigravity-command.spec.md) gives.

- GIVEN a step that declares `read` and a declaration that requires confinement WHEN it is preflighted THEN it exits 2 with `confinement_unavailable`
- GIVEN the same step and a declaration that requires none WHEN it is preflighted THEN no refusal has that reason

### EAD-B5 A refusal names a closed reason and what to do

WHEN preflight refuses a unit on `antigravity` for its capabilities, its confinement requirement, its judge, the tool, the account or a model it binds THE engine SHALL exit 2 with no model call, name the unit, the executor and one reason word of the list `not_read_only`, `capability_unmapped`, `confinement_unavailable`, `restricts_judge_tools`, `missing`, `signed_out`, `model_unlisted`, `effort_unlisted` and `model_family`, and give one line that says what to do.

- GIVEN a step that declares `write` WHEN it is preflighted THEN the refusal names the step, `antigravity` and `not_read_only`, holds one line of what to do and no session was started
- GIVEN a machine with no `agy` WHEN a run with a unit on `antigravity` is preflighted THEN the refusal names `missing`
- GIVEN a reader whose gate's judge is on `antigravity` WHEN it is preflighted THEN the refusal names `restricts_judge_tools`

### EAD-B6 What is weaker is one line

WHEN a unit is preflighted on `antigravity` THE engine SHALL form one line that names the executor and holds every entry of the `unenforced` list that [AGC-B1](executor-antigravity-command.spec.md) gives for the unit's session, among them that reads outside the workspace are not prevented ([AGC-B13](executor-antigravity-command.spec.md)) and each tool its settings do not deny ([AGC-B19](executor-antigravity-command.spec.md)).

- GIVEN a step that declares `read` WHEN its line is formed THEN it names `antigravity`, says that reads outside the workspace are not prevented and names `run_workflow`
- GIVEN a unit on `claude` WHEN it is preflighted THEN no such line is formed

### EAD-B7 The line is in the preflight output

WHEN a run that holds a unit on `antigravity` is checked or started THE engine SHALL print that unit's line of EAD-B6 in the preflight output.

- GIVEN a check of a run with one unit on `antigravity` WHEN it prints THEN the unit's line is among its output
- GIVEN a check of a run with no unit on it WHEN it prints THEN no such line is printed

### EAD-B8 The line is in each session record

WHEN a session of a unit on `antigravity` is recorded THE engine SHALL write that unit's line of EAD-B6 in the session's record.

- GIVEN a session on `antigravity` WHEN it is recorded THEN its record holds the line
- GIVEN a session on `claude` WHEN it is recorded THEN its record holds no such line

### EAD-B9 The line is in the status

WHEN the status of a thread is read for a unit that ran or runs on `antigravity` THE engine SHALL show that unit's line of EAD-B6 in the unit's entry.

- GIVEN a thread with a unit on `antigravity` WHEN its status is read for that unit THEN the entry holds the line
- GIVEN a thread whose units are all on `claude` WHEN its status is read THEN no entry holds such a line

### EAD-B10 An admitted session is launched as the command rules give

WHEN an admitted session is launched THE engine SHALL start `agy` through the launcher in the working directory and with the arguments and settings that [AGC-B1](executor-antigravity-command.spec.md) gives for the step's capabilities, and deliver the prompt on standard input only ([EAG-B1](executor-antigravity.spec.md)).

- GIVEN a step that declares `read` and a prompt that holds a planted canary WHEN it is launched THEN the canary is on standard input and in no argument and no environment value
- GIVEN the same step WHEN it is launched THEN the arguments, settings and working directory equal those of the command result for its capabilities

### EAD-B11 The engine's own limits end a session first

WHEN an admitted session runs past its time limit or is silent past its idle limit THE engine SHALL stop it as [EXI-B3](executor-interface.spec.md) and [EXI-B4](executor-interface.spec.md) say, before the tool's own print timeout ([EAG-B12](executor-antigravity.spec.md)).

- GIVEN a time limit of 60 seconds and a tool that runs longer WHEN the session runs THEN the engine stops it at 60 seconds and the outcome's class is `engine_stop` ([AGO-B13](executor-antigravity-outcome.spec.md))
- GIVEN an idle limit of 30 seconds and a tool that writes no line for 31 seconds with no tool call open WHEN the session runs THEN the engine stops it as stalled and the class is `engine_stop`

### EAD-B12 The result is the outcome

WHEN an admitted session ends THE engine SHALL return a session result ([SSN-B5](session-contract.spec.md)) whose `ok`, `infra_cause`, `error_kind`, `partial`, `timed_out` and `usage_limit` are those of the session's outcome ([AGO-B1](executor-antigravity-outcome.spec.md)).

- GIVEN a stream that ends with a SUCCESS result line and exit code 0 WHEN the session ends THEN the result has `ok` true
- GIVEN a stream that breaks off after its `init` line WHEN the session ends THEN the result has `ok` false and `infra_cause` `no_result`

### EAD-B13 Usage counts one session

WHEN a session on `antigravity` ends THE engine SHALL record the usage of its `result` event for that session alone, each session of a unit, a retry included, running on a conversation of its own, so that no figure counts an earlier session again.

- GIVEN a session that reports 100 tokens and its retry that reports 40 WHEN both are recorded THEN the records hold 100 and 40 and the thread's total is 140
- GIVEN a session whose result reports no usage WHEN it is recorded THEN every figure is null and none is 0 ([EAG-B24](executor-antigravity.spec.md))

### EAD-B14 The workspace is compared around a read-only session

WHEN a session of a step that declares none of `edit`, `write` and `shell` runs on an executor that does not declare `enforces_step_tools` THE engine SHALL take the workspace fingerprint of [GRD-B3](independence-guard.spec.md) before the session starts and after it ends, launcher-owned paths excluded ([EXI-B30](executor-interface.spec.md)), and give the outcome that the workspace differed when the two differ, in an engine worktree and in place alike.

- GIVEN a session that creates a file in an engine worktree WHEN it ends THEN the outcome is given that the workspace differed
- GIVEN a session that changes a tracked file in a workspace used in place WHEN it ends THEN the outcome is given that the workspace differed
- GIVEN a session that changes no file WHEN it ends THEN the outcome is given no difference

### EAD-B15 A launch handles no credential

WHEN an `antigravity` session is launched THE launcher SHALL give the process the engine's own environment changed only as [EXI-B22](executor-interface.spec.md) says, and read, copy and set no credential, token, sign-in file, config home or `HOME` of the tool ([AGC-B17](executor-antigravity-command.spec.md)).

- GIVEN a planted sign-in file and a planted `HOME` value WHEN a session is launched THEN the file is not read or copied, the process has the engine's own `HOME` and its environment differs from the engine's only as EXI-B22 says
- GIVEN a source scan of the code that launches the session WHEN it looks for a sign-in file name or a write to `HOME` THEN it finds none

### EAD-B16 Recorded text is scrubbed

WHEN the engine records a line, a log or an error text that the session wrote THE engine SHALL record the text as the scrubber returns it ([EAG-B31](executor-antigravity.spec.md)) and no more.

- GIVEN a stream line, a log line and an error line that each hold a planted API key WHEN the session is recorded THEN no record or log holds the key
- GIVEN a line that holds no secret WHEN it is recorded THEN the record holds it as written

## Acceptance criteria

- EAD-AC1 (EAD-B1, EAD-B2, EAD-B3): A step that declares each of `read`, `search`, `list`, `web_fetch` and `web_search` alone is admitted, a step that declares `edit`, `write` or `shell` exits 2 with `not_read_only`, and a step that declares `subagent`, a skill or an MCP tool exits 2 with `capability_unmapped`, each before any session starts
- EAD-AC2 (EAD-B4): A step on `antigravity` with a declaration that requires confinement exits 2 with `confinement_unavailable`, and the same step with none is not refused for it
- EAD-AC3 (EAD-B5): Each refusal of EAD-B2 to EAD-B4, of a judge, a reader and a re-read on `antigravity` ([EAG-B3](executor-antigravity.spec.md)), of a missing tool, a signed-out account and a slug the tool does not list ([EAG-B15](executor-antigravity.spec.md)), and of a name of another family and an effort the tool does not list ([EAM-B2](executor-antigravity-models.spec.md), [EAM-B4](executor-antigravity-models.spec.md)) exits 2 with no model call, names one word of the list and holds one line of what to do
- EAD-AC4 (EAD-B6, EAD-B7): The line of a unit on `antigravity` names the executor and holds every `unenforced` entry of its command result, and it is in the output of a check of the run and of a start of it, and in no output for a unit on `claude`
- EAD-AC5 (EAD-B8, EAD-B9): The line of a unit on `antigravity` is in each of its session records and in its entry of the thread's status, and in no record and no entry of a unit on `claude`
- EAD-AC6 (EAD-B10): A step session launched against a stand-in `agy` that records its arguments, working directory and standard input gets the arguments, settings and working directory of its command result and its prompt on standard input only, shown by a planted canary
- EAD-AC7 (EAD-B11): A stand-in `agy` that outlasts the time limit and one that goes silent past the idle limit are each stopped by the engine, with the class `engine_stop`, before the print timeout
- EAD-AC8 (EAD-B12): Stand-in streams of a clean session, a soft denial, an error result, a break after `init` and a stop by the engine give session results whose marks are those of their outcomes
- EAD-AC9 (EAD-B13): A session and its retry on stand-in streams each record the usage of their own result, the thread's total is their sum, and a result with no usage records null for every figure
- EAD-AC10 (EAD-B14): A stand-in session that creates a file in an engine worktree and one that changes a tracked file in place are each given that the workspace differed ([AGO-B22](executor-antigravity-outcome.spec.md)), a session that changes no file is not, and a path declared launcher-owned is left out of the comparison
- EAD-AC11 (EAD-B15): A launch against a planted sign-in file, a planted `HOME` and a planted token variable reads and copies none of them, sets none, and gives the process the engine's environment changed only as EXI-B22 says
- EAD-AC12 (EAD-B16): A planted API key in a stream line, a log line and an error line of a stand-in session is in no record, log or error text of the run
