# Antigravity executor

## Purpose

The `antigravity` executor runs each step attempt as one headless Antigravity CLI session: `agy` in streaming mode, the prompt sent as one `stream-json` user event on standard input and the event stream read from standard output, under the [executor interface](executor-interface.spec.md). Facts about the CLI come from [research `antigravity-cli-headless`](../research/antigravity-cli-headless.rsrch.md). `agy` reports tokens but no cost, has no per-invocation flag for settings, permission rules or MCP servers, keeps its config home under `~/.gemini`, and its plan mode is not an enforcement boundary. So the executor restricts a session only through an isolated session home with generated configuration and an engine-owned gatekeeper hook ([ADR `isolated-config-home-for-antigravity`](../adr/isolated-config-home-for-antigravity.adr.md)), and declares judge restriction false until probes P-AG-1 to P-AG-3 confirm that design; until then its steps are judged on an executor that can restrict tools ([ADR `cross-executor-judging`](../adr/cross-executor-judging.adr.md)). The probes P-AG-1 to P-AG-10, none run yet, are listed in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md) under EAG. Workflow authors and operators who choose this executor depend on what it declares.

## Depends on

- `executor-interface.spec.md`: cross-executor judge (EXI-B10)
- `session-contract.spec.md`: the normalized events (SSN-B7) and the mark on cumulative usage (SSN-B13)
- `self-improvement.spec.md`: a tool name the view catalog does not map (SIL-B4)

## Does not own

- The events every executor pushes, and the skipping of a line that cannot be read: `session-contract.spec.md`
- Keeping every stream line verbatim in the session's raw record: `local-observability-store.spec.md`

## Behaviours

### EAG-B8 Declared capabilities

WHEN the `antigravity` executor declares its capabilities THE executor SHALL declare `binds_aliases` (`small`, `medium`, `large`, `inherit` and every `antigravity:<name>` in the binding table), `prompt_off_argv`, `streams_events`, `reports_actions`, `reports_tokens` and `fresh_session` true, `reports_cost` false, `isolates_user_config`, `enforces_step_tools` and `judge_mcp` false until P-AG-1 and P-AG-2 are confirmed, `restricts_judge_tools` false until P-AG-1, P-AG-2 and P-AG-3 are confirmed, `step_allow_rules` true in isolated mode and best effort in user mode, and `session_options` `effort` only.

- GIVEN no probe confirmed WHEN `executors` lists `antigravity` THEN `restricts_judge_tools` and `enforces_step_tools` are false
- GIVEN a step with `turn_cap` on `antigravity` WHEN preflighted THEN it exits 2

### EAG-B9 Tool map

WHEN a step declares tools on `antigravity` THE executor SHALL map `read` to `view_file`, `search` to `grep_search`, `list` to `list_dir` and `find_by_name` (each allowed by `read_file(<workdir>/)`), `edit` to `replace_file_content` and `multi_replace_file_content` and `write` to `write_to_file` (allowed by `write_file(<workdir>/)`), `shell` to `run_command` (`command(<prefix>)` per declared prefix), `web_fetch` to `read_url_content` (`read_url(<domain>)` per declared domain), `web_search` to `search_web`, `subagent` to `invoke_subagent` (inheriting) and `mcp:<s>/<t>` by the name P-AG-6 sets (`mcp(<s>/<t>)`), refuse at preflight a step that declares `skill:` until P-AG-9 names the skill tool, and never grant `define_subagent`, `manage_subagents`, `send_message`, `schedule`, `ask_permission` or `ask_question` to any session.

- GIVEN a step declaring `skill:docs:review` on `antigravity` WHEN preflighted THEN it exits 2
- GIVEN any session WHEN its tool set is read THEN `ask_question` is absent, because nobody answers during a run

### EAG-B10 Isolated session home

WHEN a session runs in isolated mode THE executor SHALL create a private folder with owner-only permissions under the state root's scratch area, point the child's `HOME` (and `USERPROFILE` on Windows) at it, write there only `.gemini/antigravity-cli/settings.json` (`agentMode` `""`, `toolPermission` `request-review`, `allowNonWorkspaceAccess` false, `permissions.allow` from EAG-B9, `permissions.deny` the engine's constant deny list with `write_file(.git/)` and secrets paths, and for a judge a deny of every write and command action), `.gemini/config/hooks.json` (one PreToolUse entry, matcher `*`, running the gatekeeper with a 10 s timeout), `.gemini/config/mcp_config.json` (only the servers the session may use, for a judge each behind the filtering proxy with `enabledTools` set to the view tools) and the credentials of P-AG-1 (API-key mode or a copy of the cached sign-in, never a value on argv), and remove the folder on every exit path.

- GIVEN an isolated session WHEN it ends by a timeout THEN its session home is gone
- GIVEN a session home that cannot be made owner-only WHEN the session starts THEN it fails with `spawn_failed` and nothing is launched

### EAG-B11 User mode

WHEN isolation is not confirmed THE executor SHALL keep the operator's own home, add no configuration, enforce nothing, and record `isolation = user`.

- GIVEN P-AG-1 not confirmed WHEN a step session is recorded THEN its record says `isolation = user`

### EAG-B5 Gatekeeper denies

WHEN a model in an isolated session calls a tool outside the session's allow-list THE gatekeeper SHALL answer `deny` with a fixed reason, answer nothing for an allowed call (so `agy`'s own rules decide it), and append one line per decision with the tool name and decision word and no arguments to a decision log the executor reads after the session, each `deny` becoming a `denied` event.

- GIVEN an allow-list of `view_file` and `run_command` WHEN the model calls `write_to_file` THEN the gatekeeper answers `deny`, the log records `write_to_file deny` and a `denied` event is emitted
- GIVEN that allow-list WHEN the model calls `run_command pytest -q` THEN the gatekeeper answers nothing and `agy`'s `command(pytest)` rule decides
- GIVEN any allow-list WHEN the model calls `define_subagent` THEN the gatekeeper answers `deny`

### EAG-B6 Soft denial is not success

WHEN a session exits 0 with status SUCCESS but its decision log holds denials THE executor SHALL record the denials as refused calls that reach the friction signals, never marking the step clean by the exit code alone.

- GIVEN a SUCCESS result and two denials in the log WHEN the step is recorded THEN two refused calls are recorded

### EAG-B12 Launch

WHEN a session is launched THE executor SHALL run `agy --input-format stream-json --output-format stream-json --add-dir <workdir> --print-timeout <timeout_s + 30>s`, adding `--model <bound slug>` unless the alias is `inherit`, `--effort <level>` when set, `--mode accept-edits` for a step in an engine worktree that declares `edit` or `write`, and `--disable-slash-commands` for a judge, in the workspace as working directory, and never pass `--dangerously-skip-permissions`, `--mode auto`, `--continue`, `--conversation` or `-p`.

- GIVEN a judge session WHEN its argv is read THEN it holds `--disable-slash-commands` and no `--mode accept-edits`
- GIVEN `timeout_s = 600` WHEN launched THEN `--print-timeout 630s` is passed and the engine's own timeout fires first

### EAG-B1 Prompt framing

WHEN a prompt is sent THE executor SHALL write it JSON-encoded inside one line `{"event":"user","message":{"content":"<prompt>"}}` on standard input and then close it, which ends the session after its turn.

- GIVEN a prompt containing quotes and newlines WHEN it is sent THEN standard input receives one line that decodes to the prompt, and no `-p` is passed

### EAG-B13 Stream mapping

WHEN the executor reads one line of the stream THE executor SHALL map it to zero or more events of [SSN-B7](session-contract.spec.md) and to no other event, and raise nothing for any bytes the line holds.

- GIVEN a line that holds an `init` event WHEN it is read THEN one `session_started` event is pushed and no other
- GIVEN a line of bytes that are not valid UTF-8 WHEN it is read THEN no event is pushed and nothing is raised
- GIVEN a stream of one `init` line WHEN every line is read THEN no `result` event is pushed

### EAG-B17 Session start

WHEN the stream's `init` line is read THE executor SHALL push `session_started` with `session_id` the conversation id the line carries, `model` the model it names (null when it names none), `cwd`, `permission_mode` and `tools` as the CLI reports them, each tool under its name of EAG-B19.

- GIVEN an `init` line that names a model, a working folder and two tools WHEN it is read THEN the event holds that model, folder and tools and the conversation id as `session_id`
- GIVEN an `init` line that names no model WHEN it is read THEN `model` is null

### EAG-B18 Working folder check

WHEN an `init` line's working folder differs from the session's workspace THE executor SHALL kill the session with `infra_cause = spawn_failed` and record the mismatch.

- GIVEN an `init` whose `cwd` differs from the workspace WHEN read THEN the session is killed with `infra_cause = spawn_failed` and the mismatch is recorded

### EAG-B19 Tool names

WHEN a tool name is read from the tool list of `init` or from a tool step THE executor SHALL give it as the one name EAG-B9 uses for that tool, whether the CLI spelled it as in its tool list or as in its tool steps, and give a name of neither spelling as the CLI wrote it, so that it counts as an unmapped tool name ([SIL-B4](self-improvement.spec.md)).

- GIVEN a tool list entry `view_file` and a tool step named `read_file` WHEN both are read THEN both are given as `view_file`
- GIVEN a tool step named by a word that neither spelling holds WHEN it is read THEN the event carries that word unchanged and nothing is raised

### EAG-B20 Tool step events

WHEN the stream reports a tool step THE executor SHALL push `tool_started` with the tool's `name` and `subagent` (true when the step carries `subagent_info`) for state ACTIVE, `tool_finished` with `ok` true for DONE, and `tool_finished` with `ok` false and `error_kind` the error type the tool reports for ERROR, never read from the message text.

- GIVEN a tool step reported ACTIVE and then DONE WHEN read THEN a `tool_started` and a `tool_finished` with `ok` true are pushed
- GIVEN a tool step reported ERROR with the error type `TOOL_ERROR` and a message that says the call was denied WHEN read THEN `tool_finished` has `ok` false and `error_kind` `TOOL_ERROR`, and no `denied` event is pushed

### EAG-B21 Call identity

WHEN the stream reports the start and the end of a tool call THE executor SHALL give both events the same `call_id`, made from the step's index, and give two calls of one stream different `call_id`s.

- GIVEN tool steps with indexes 2 and 4, each reported ACTIVE and then DONE WHEN read THEN the two starts have different `call_id`s and each end has the `call_id` of its own start
- GIVEN a tool step reported ACTIVE and then ERROR WHEN read THEN both events have the same `call_id`

### EAG-B22 Model text

WHEN an `agent_response` step carries `text_delta` THE executor SHALL push `model_delta` with the text's length in characters and `text` with its last line, scrubbed and clipped to 200 characters, and carry no other part of the text.

- GIVEN a `text_delta` of 5000 characters WHEN it is read THEN `model_delta` holds the count 5000 and no text, and `text` holds at most 200 characters
- GIVEN a `text_delta` whose last line holds an API key WHEN it is read THEN the `text` event holds the scrubbed line

### EAG-B23 Result

WHEN the stream's `result` line, or the CLI's plain output of one call (a JSON object with a `status` and no event name), is read THE executor SHALL push one `result` event with `ok` true only for status SUCCESS, the `status` word, the response as `text`, `session_id` the conversation id (null when it is empty) and, for status ERROR, the `error` string and `finished_reason`.

- GIVEN a result with status SUCCESS WHEN it is read THEN `ok` is true and `text` is the response
- GIVEN a result with status ERROR, an error string and a finished reason, which is the only line of the stream WHEN it is read THEN a `result` event with `ok` false, the status, the error string and the finished reason is pushed and no unknown line is recorded
- GIVEN the plain output of a call whose conversation id is empty WHEN it is read THEN a `result` event is pushed and `session_id` is null

### EAG-B24 Usage

WHEN a result carries usage THE executor SHALL give `input_tokens`, `output_tokens`, `thinking_tokens`, `cache_read_tokens` and `turns` (the CLI's turn count) in the event's `usage` and `total_tokens` beside it, each as the CLI reports it, and null in place of a figure the CLI does not report, never 0.

- GIVEN a result whose usage holds input, output, thinking, cache read and total tokens WHEN it is read THEN `usage` and `total_tokens` hold those figures and `reported_cost_usd` is null
- GIVEN a result with no usage WHEN it is read THEN every figure is null

### EAG-B25 Usage counts the conversation

WHEN a result is read THE executor SHALL mark its usage as cumulative over the conversation with `usage_cumulative` true on the `result` event and leave the CLI's figures unchanged ([SSN-B13](session-contract.spec.md)).

- GIVEN a first call and a resume of the same conversation, the resume reporting more turns and more tokens than the first WHEN both results are read THEN each `result` event has `usage_cumulative` true and the figures the CLI gave, and nothing is subtracted

### EAG-B26 Soft denial

WHEN a `result` line lists denied actions THE executor SHALL push one `denied` event for each entry, with the entry's `action` and `display_name` as fields and `name` the display name, and leave the result's `ok` as its status gives it.

- GIVEN a result with status SUCCESS and one denied action WHEN it is read THEN one `denied` event is pushed and the `result` event has `ok` true
- GIVEN a result with status SUCCESS and no denied actions WHEN it is read THEN no `denied` event is pushed

### EAG-B27 Lines that cannot be read

WHEN a line is not valid JSON, is not a JSON object, is an object with no event name and no `status`, or is an object whose event name the executor does not know THE executor SHALL push no event for it and record an unknown line with the reason `not_json`, `not_an_object`, `no_type` or `unknown_type` respectively, its length in bytes and none of its text.

- GIVEN a line of bytes that are not valid UTF-8 WHEN it is read THEN no event is pushed and the record's reason is `not_json`
- GIVEN an object whose event name the executor has not seen and whose field holds a planted canary string WHEN it is read THEN the record holds the reason `unknown_type` and the line's length, and the canary is in no record or event
- GIVEN a JSON array WHEN it is read THEN the record's reason is `not_an_object`

### EAG-B28 Steps of an unknown shape

WHEN a line of a known event has a step type or a tool-step state the executor does not know, or has a part its event cannot be told without (the payload of a step or a result, a tool step's name or index, the status of a result) missing or of the wrong type, THE executor SHALL push no event and record an unknown line with the reason `unknown_step`, `unknown_state` or `field_wrong_type`.

- GIVEN a `step_update` of step type `user_input` or `finish` WHEN it is read THEN no event is pushed and no unknown line is recorded
- GIVEN a `step_update` whose step type the CLI has not been seen to report WHEN it is read THEN no event is pushed and the record's reason is `unknown_step`
- GIVEN a tool step whose state is none of ACTIVE, DONE and ERROR WHEN it is read THEN no `tool_started` and no `tool_finished` is pushed and the record's reason is `unknown_state`

### EAG-B29 Lines read in part

WHEN an `init` or `result` line holds a field it reads of the wrong type, or a result carries a status other than SUCCESS and ERROR, THE executor SHALL push the event with null for each field it cannot read, with `ok` false and the status word as given for an unknown status, and record an unknown line with the reason `field_wrong_type` or `unknown_status`.

- GIVEN a result whose `usage` is a string WHEN it is read THEN the `result` event holds null usage figures and one record has the reason `field_wrong_type`
- GIVEN a result with the status `CANCELED` WHEN it is read THEN the `result` event has `ok` false and the status `CANCELED`, and the record's reason is `unknown_status`

### EAG-B30 Unknown-line counts

WHEN a stream has been read THE executor SHALL give, with the session's events, the number of unknown lines for each reason of the closed list `not_json`, `not_an_object`, `no_type`, `unknown_type`, `unknown_step`, `unknown_state`, `unknown_status` and `field_wrong_type`, zero for a reason that no line had.

- GIVEN a stream with two lines that are not JSON and one object of an unknown event name WHEN it is read THEN `not_json` counts 2, `unknown_type` counts 1 and every other reason counts 0
- GIVEN a stream whose lines are all known WHEN it is read THEN every count is 0

### EAG-B31 Stream text is scrubbed

WHEN an event carries a string taken from the stream (the response, an error string, a denied action's `action` or `display_name`) THE executor SHALL carry the string as the engine's scrubber returns it.

- GIVEN a response that holds an API key WHEN it is read THEN the `result` event's `text` holds the scrubbed response
- GIVEN an error string that holds a bearer token WHEN it is read THEN the `result` event's `error` holds the scrubbed string

### EAG-B14 Failure classification

WHEN an `agy` session fails THE executor SHALL classify a raised spawn as `spawn_failed`, a broken pipe on the user event as `broken_pipe`, no `init` before exit as `no_output`, `init` without `result` as `no_result`, status CANCELED or INTERRUPTED as `partial = true` with `error_kind = unknown`, status ERROR by its structured `error.type` per P-AG-7 and otherwise `error_kind = model`, and exit 1 before `init` on a slug the probe listed as `error_kind = model` (binding drift).

- GIVEN `init` seen and no `result` before exit WHEN classified THEN `infra_cause` is `no_result`
- GIVEN status ERROR with no known `error.type` WHEN classified THEN `error_kind` is `model`

### EAG-B2 Cost is never zero

WHEN a result reports tokens and no cost THE executor SHALL record `reported_cost_usd` null and `estimated_cost_usd` from the binding table's prices, and with no price for the slug record both as null and mark the run's usage line incomplete.

- GIVEN `usage.input_tokens = 12000` and a price for the slug WHEN recorded THEN `estimated_cost_usd` is computed and `reported_cost_usd` is null
- GIVEN no price for the slug WHEN recorded THEN both are null and the usage line is incomplete

### EAG-B3 Judge refused in user mode

WHEN a gate's judge names executor `antigravity` while P-AG-1 is not confirmed THE engine SHALL exit 2 at preflight naming the capability `restricts_judge_tools`.

- GIVEN a gate judge on `antigravity` WHEN preflighted THEN it exits 2 naming `restricts_judge_tools`

### EAG-B4 Judge moved

WHEN a step on `antigravity` names no judge executor and `claude` is registered THE engine SHALL run the judge on `claude` ([EXI-B10](executor-interface.spec.md)).

- GIVEN a step on `antigravity` WHEN its judge executor is selected THEN it is `claude`

### EAG-B7 Version drift

WHEN the probe reports a version outside the range the probe results were recorded for THE executor SHALL warn naming both versions and report every capability that rests on a probe as projected for the run.

- GIVEN results recorded for 1.4 and a probe reporting 1.6 WHEN the run starts THEN a warning names both and probe-based capabilities show as projected

### EAG-B15 Preflight refusals

WHEN `agy` is missing, its model listing fails because the account is signed out, or a slug in the binding table is missing from `agy models` THE engine SHALL exit 2 at preflight, naming the alias for a missing slug.

- GIVEN a binding of `large` to a slug `agy models` does not list WHEN preflighted THEN it exits 2 naming `large`

### EAG-B16 Sandbox is opt-in

WHEN an operator opts in to `--sandbox` for step sessions THE executor SHALL pass it and record whether `init` reported it active, and pass it in no other case, because it confines only shell commands and does nothing where the host blocks it ([A20](../research/antigravity-cli-headless.rsrch.md)).

- GIVEN no opt-in WHEN a step launches THEN `--sandbox` is not on its argv

## Acceptance criteria

- EAG-AC1 (EAG-B1, EAG-B12): The prompt is never on argv or in the environment, by a planted-canary test
- EAG-AC2 (EAG-B10): A session home is owner-only, holds only the files of EAG-B10, and is removed after the session on every exit path
- EAG-AC3 (EAG-B13, EAG-B14, EAG-B18): Each line shape that EAG-B13 maps, each classification of EAG-B14 and the folder check of EAG-B18 is covered by a fixture, with lines recorded from the CLI for a shape that was observed and lines written by hand for one that was not
- EAG-AC4 (EAG-B2): No record shows a cost of 0 for an `agy` session
- EAG-AC5 (EAG-B3, EAG-B8): While any of P-AG-1 to P-AG-3 is unconfirmed, a judge on `antigravity` is refused at preflight
- EAG-AC6 (EAG-B5): The gatekeeper denies every tool outside its allow-list in a stand-in test and writes no argument text to its log
- EAG-AC7 (EAG-B11, EAG-B7): Every session record carries the `agy` version and the isolation mode
- EAG-AC8 (EAG-B9): Each declared capability maps to the tool names and rule of EAG-B9, and the never-granted tools are in no session's tool set
- EAG-AC9 (EAG-B6): A SUCCESS result with denials in the log records refused calls
- EAG-AC10 (EAG-B4, EAG-B15, EAG-B16): A step on `antigravity` gets its judge on `claude`, each preflight refusal exits 2, and `--sandbox` appears only with the operator's opt-in
- EAG-AC11 (EAG-B13, EAG-B27, EAG-B28, EAG-B29, EAG-B30): Fixture lines that are empty, not valid UTF-8, over 1 MB long, nested too deep to read, a JSON array, an object with no event name or an unseen one, a step of an unseen type or state, a result of an unseen status or a field of the wrong type raise nothing, give the events the rest of each line allows, give counts per reason equal to the lines of each kind, and put no part of a line's text in a record
- EAG-AC12 (EAG-B17, EAG-B19): The observed `init` line gives a `session_started` event with the model, the conversation id as `session_id` and the tools, an `init` line with no model gives a null model, and the tool list entry `view_file` and the stream name `read_file` give one name
- EAG-AC13 (EAG-B20, EAG-B21): The observed tool lines of a read, a write and a shell command each give a `tool_started` and a `tool_finished` with `ok` true and one `call_id`, steps of different indexes give different `call_id`s, and a step in ERROR gives `ok` false with the tool's error type and no `denied` event
- EAG-AC14 (EAG-B22, EAG-B31): The observed reply lines give `model_delta` counts and a `text` of at most 200 characters, and a planted API key in a reply line, a response or an error string is scrubbed in every event
- EAG-AC15 (EAG-B23, EAG-B24, EAG-B25): The observed result lines give `ok`, the status, the response as `text`, the session id and the usage figures, with null for an absent figure and `usage_cumulative` true, an error result with no `init` before it gives `ok` false with the error string and the finished reason, and the plain output of a call reads as a result
- EAG-AC16 (EAG-B26): The observed result with a denied action gives one `denied` event for it and a `result` event with `ok` true, and the observed result with none gives no `denied` event

## Open questions

- Is account-based use as a child process permitted for the operator's account type, or must API-key mode be the only supported auth? Owner: owner.
- Should the executor use the Agent Client Protocol server (`agy acp`) instead of stream-json once its contract is read? Owner: executor implementer.
