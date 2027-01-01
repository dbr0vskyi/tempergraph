# Antigravity step admission and launch

## Purpose

The `antigravity` executor is not a shipped executor ([EXI-B32](executor-interface.spec.md)), and an operator who chooses it for a unit gets one kind of session on it: a step whose declared capabilities all read. This spec says which steps preflight admits and which it refuses before any spend, the one line that says what is weaker on this executor, that a version of the tool outside its tested range refuses no unit, what the usage of an admitted session counts and how the workspace is compared around it. The comparison sees the workspace fingerprint and the content of each modified or untracked file, so a change to a file the version control ignores is not found.

## Depends on

- `executor-interface.spec.md`: the opt-in of an executor outside the shipped set (EXI-B32) and launcher-owned paths (EXI-B30)
- `executor-antigravity.spec.md`: usage without a cost (EAG-B24), the judge refusal (EAG-B3), the preflight refusals (EAG-B15) and the version warning (EAG-B7)
- `executor-antigravity-command.spec.md`: what a session is given, with its `unenforced` entries (AGC-B1, AGC-B13, AGC-B19), the confinement refusal (AGC-B16) and the arguments never given (AGC-B4)
- `executor-antigravity-outcome.spec.md`: a changed workspace (AGO-B22)
- `executor-antigravity-models.spec.md`: the refusals of a name of another family and of an effort the tool does not list (EAM-B2, EAM-B4)
- `independence-guard.spec.md`: the workspace fingerprint (GRD-B3)
- Outside: the `agy` command-line tool, whose probe and model listing are the facts given

## Does not own

- When an executor outside the shipped set starts, is probed and is marked: `executor-interface.spec.md`
- The time limit and the idle limit that end a session, and the environment it starts with: `executor-interface.spec.md`
- Starting the process with its arguments and its prompt on standard input: `executor-antigravity.spec.md`
- The warning for a version of the tool outside its tested range: `executor-antigravity.spec.md`
- The arguments, deny rules and `unenforced` entries of a session, and the credentials of the tool that are never handled: `executor-antigravity-command.spec.md`
- The outcome of a session, its marks and its class word: `executor-antigravity-outcome.spec.md`
- The models it binds and the effort in a model's name: `executor-antigravity-models.spec.md`
- What pauses the run when the allowance is spent or the sign-in expired, and what each spends: `budgets-and-failures.spec.md`
- What the gatekeeper hook of an isolated session denies and logs: `executor-antigravity-gatekeeper.spec.md`
- The scrubbing of text the engine records: `security.spec.md`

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

WHEN preflight refuses a unit on `antigravity` for its capabilities, its confinement requirement, its judge, the tool, the account or a model it binds THE engine SHALL exit 2 with no model call, name the unit, the executor and one reason word of the list `not_read_only`, `capability_unmapped`, `confinement_unavailable`, `restricts_judge_tools`, `missing`, `signed_out`, `model_unlisted`, `effort_unlisted` and `model_family`, and give one line that says what to do. A probe that cannot read the tool's version or whose model listing times out is refused with the general reason `executor-probe-failed`, which is not on the list.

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

### EAD-B13 Usage counts one session

WHEN a session on `antigravity` ends THE engine SHALL record the usage of its `result` event as the usage of that session alone, every session of a unit, a retry included, being a conversation of its own ([AGC-B4](executor-antigravity-command.spec.md)), so that the usage of an earlier session is in no figure of a later one; the `usage_cumulative` mark of [EAG-B25](executor-antigravity.spec.md) then counts a conversation that holds that session alone.

- GIVEN a session that reports 100 tokens and its retry that reports 40 WHEN both are recorded THEN the records hold 100 and 40 and the thread's total is 140
- GIVEN a session whose result reports no usage WHEN it is recorded THEN every figure is null and none is 0 ([EAG-B24](executor-antigravity.spec.md))

### EAD-B14 The workspace is compared around a read-only session

WHEN a session of a step that declares none of `edit`, `write` and `shell` runs on an executor that does not declare `enforces_step_tools` THE engine SHALL take the workspace fingerprint of [GRD-B3](independence-guard.spec.md) before the session starts and after it ends, launcher-owned paths excluded ([EXI-B30](executor-interface.spec.md)), and give the outcome that the workspace differed when the two differ, in an engine worktree and in place alike.

- GIVEN a session that creates a file in an engine worktree WHEN it ends THEN the outcome is given that the workspace differed
- GIVEN a session that changes a tracked file in a workspace used in place WHEN it ends THEN the outcome is given that the workspace differed
- GIVEN a session that changes no file WHEN it ends THEN the outcome is given no difference

### EAD-B15 A version of the tool outside its tested range refuses no unit

WHEN the probe of `agy` reports a version that [EAG-B7](executor-antigravity.spec.md) warns of THE engine SHALL refuse no unit on `antigravity` for that version.

- GIVEN a probed version above the tested range and a step that declares `read` WHEN the run is checked THEN the check exits 0 and its output holds the warning of EAG-B7
- GIVEN a probed version below the tested range and a step that declares `write` WHEN the run is checked THEN it exits 2 with the reason `not_read_only` and no other reason

### EAD-B16 A change to a file that was modified before the session is a difference

WHEN a session of a step that declares none of `edit`, `write` and `shell` changes the content of a file that was already modified or untracked before the session started THE engine SHALL give the outcome of EAD-B14 that the workspace differed.

- GIVEN a tracked file modified before the session and appended to by it WHEN the session ends THEN the outcome is given that the workspace differed
- GIVEN an untracked file appended to by the session WHEN it ends THEN the outcome is given that the workspace differed
- GIVEN a file modified before the session that the session leaves as it was WHEN it ends THEN the outcome is given no difference

## Acceptance criteria

- EAD-AC1 (EAD-B1, EAD-B2, EAD-B3): A step that declares each of `read`, `search`, `list`, `web_fetch` and `web_search` alone is admitted, a step that declares `edit`, `write` or `shell` exits 2 with `not_read_only`, and a step that declares `subagent`, a skill or an MCP tool exits 2 with `capability_unmapped`, each before any session starts
- EAD-AC2 (EAD-B4): A step on `antigravity` with a declaration that requires confinement exits 2 with `confinement_unavailable`, and the same step with none is not refused for it
- EAD-AC3 (EAD-B5): Each refusal of EAD-B2 to EAD-B4, of a judge, a reader and a re-read on `antigravity` ([EAG-B3](executor-antigravity.spec.md)), of a missing tool, a signed-out account and a slug the tool does not list ([EAG-B15](executor-antigravity.spec.md)), and of a name of another family and an effort the tool does not list ([EAM-B2](executor-antigravity-models.spec.md), [EAM-B4](executor-antigravity-models.spec.md)) exits 2 with no model call, names one word of the list and holds one line of what to do
- EAD-AC4 (EAD-B6, EAD-B7): The line of a unit on `antigravity` names the executor and holds every `unenforced` entry of its command result, and it is in the output of a check of the run and of a start of it, and in no output for a unit on `claude`
- EAD-AC5 (EAD-B8, EAD-B9): The line of a unit on `antigravity` is in each of its session records and in its entry of the thread's status, and in no record and no entry of a unit on `claude`
- EAD-AC9 (EAD-B13): A session and its retry on stand-in streams each record the usage of their own result, the thread's total is their sum, and a result with no usage records null for every figure
- EAD-AC10 (EAD-B14): A stand-in session that creates a file in an engine worktree and one that changes a tracked file in place are each given that the workspace differed ([AGO-B22](executor-antigravity-outcome.spec.md)), a session that changes no file is not, and a path declared launcher-owned is left out of the comparison
- EAD-AC11 (EAD-B15): A check of a run with a unit on `antigravity` that declares `read`, against a stand-in `agy` whose version is above the tested range and against one whose version is below it, exits 0 for each with no refusal and with the warning of [EAG-B7](executor-antigravity.spec.md) in its output; against either, a unit that declares `write` exits 2 with `not_read_only` and no other reason
- EAD-AC12 (EAD-B16): A stand-in session that appends to a tracked file modified before it started and one that appends to an untracked file are each given that the workspace differed, and one that leaves such a file as it was is not
