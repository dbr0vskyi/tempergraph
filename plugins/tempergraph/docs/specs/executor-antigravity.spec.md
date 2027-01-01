# Antigravity executor

## Purpose

The `antigravity` executor runs each step attempt as one headless Antigravity CLI session: `agy` in streaming mode, the prompt sent as one `stream-json` user event on standard input and the event stream read from standard output, under the [executor interface](executor-interface.spec.md). Facts about the CLI come from [research `antigravity-cli-headless`](../research/antigravity-cli-headless.rsrch.md). `agy` reports tokens but no cost, takes inline settings for one invocation (only deny rules were observed to take effect, [AGC](executor-antigravity-command.spec.md)), has no per-invocation flag for hooks or MCP servers, keeps its config home under `~/.gemini`, and its plan mode is not an enforcement boundary. A deny list given by those settings serves the operator's own home and replaces no part of the isolated home ([ADR `a-deny-list-given-by-settings-serves-the-operators-own-home`](../adr/a-deny-list-given-by-settings-serves-the-operators-own-home.adr.md)). So the executor restricts a session through that deny list and, for what it cannot do, through an isolated session home with generated configuration and an engine-owned gatekeeper hook ([ADR `isolated-config-home-for-antigravity`](../adr/isolated-config-home-for-antigravity.adr.md)), and declares judge restriction false until probes P-AG-1 to P-AG-3 confirm that design; until then its steps are judged on an executor that can restrict tools ([ADR `cross-executor-judging`](../adr/cross-executor-judging.adr.md)). The probes P-AG-1 to P-AG-10, none confirmed, are listed in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md) under EAG.

## Depends on

- `executor-antigravity-command.spec.md`: the arguments, the arguments never given and the working directory of a session (AGC-B3, AGC-B4, AGC-B5), its deny rules (AGC-B6, AGC-B7) and the tool's credentials never handled (AGC-B17)
- `executor-antigravity-tools.spec.md`: the list names the tool map uses and the tools never granted (AGT-B1, AGT-B4)
- `executor-antigravity-gatekeeper.spec.md`: the line the gatekeeper writes to its decision log (AGK-B7)
- `executor-interface.spec.md`: cross-executor judge (EXI-B10)
- `gate-and-human.spec.md`: the class of a refused name (HUM-B24)
- `lifecycle-and-evals.spec.md`: the tested range (LIF-B10)
- `run-settings-and-overrides.spec.md`: the fix offered for a refused name (RST-B29)
- `session-contract.spec.md`: the normalized events (SSN-B7) and the mark on cumulative usage (SSN-B13)
- `self-improvement.spec.md`: a tool name the view catalog does not map (SIL-B4)

## Does not own

- The events every executor pushes, and the skipping of a line that cannot be read: `session-contract.spec.md`
- Keeping every stream line verbatim in the session's raw record: `local-observability-store.spec.md`
- The outcome of a session from its events, exit code and first error line (the failure classification, the soft denial and the class word): `executor-antigravity-outcome.spec.md`
- The arguments, working directory and per-session settings that a session is given, and what they leave unenforced: `executor-antigravity-command.spec.md`
- What the gatekeeper answers, matches by name and logs, and how it is started: `executor-antigravity-gatekeeper.spec.md`

## Behaviours

### EAG-B8 Declared capabilities

WHEN the `antigravity` executor declares its capabilities THE executor SHALL declare `binds_aliases` (`small`, `medium`, `large`, `inherit` and every `antigravity:<name>` in the binding table), `prompt_off_argv`, `streams_events`, `reports_actions`, `reports_tokens` and `fresh_session` true, `reports_cost` false, and `session_options` `effort` only.

- GIVEN a step with `turn_cap` on `antigravity` WHEN preflighted THEN it exits 2

### EAG-B33 Declarations that rest on an unconfirmed fact

WHEN the `antigravity` executor declares `isolates_user_config`, `enforces_step_tools`, `judge_mcp`, `restricts_judge_tools` and `step_allow_rules` THE executor SHALL declare each false until the probe that confirms it is recorded: P-AG-1 and P-AG-2 for the first three, P-AG-1, P-AG-2 and P-AG-3 for `restricts_judge_tools` and P-AG-8 for `step_allow_rules`, whatever the deny rules of [AGC-B7](executor-antigravity-command.spec.md) were observed to refuse.

- GIVEN no probe confirmed WHEN `executors` lists `antigravity` THEN `isolates_user_config`, `enforces_step_tools`, `judge_mcp`, `restricts_judge_tools` and `step_allow_rules` are all false
- GIVEN a read-only session whose settings AGC-B7 gives WHEN `executors` lists `antigravity` THEN `restricts_judge_tools` is false

### EAG-B9 Tool map

WHEN a step declares tools on `antigravity` THE executor SHALL map `read` to `view_file`, `search` to `grep_search`, `list` to `list_dir` and `find_by_name`, `edit` to `replace_file_content` and `multi_replace_file_content`, `write` to `write_to_file`, `shell` to `run_command`, `web_fetch` to `read_url_content`, `web_search` to `search_web` and `mcp:<s>/<t>` by the name P-AG-6 sets, `subagent` to no tool (AGT-B8), each other name being a list name (AGT-B1).

- GIVEN a step declaring `read` WHEN its tools are mapped THEN the tool is `view_file`, a list name, and its step name is `read_file` (AGT-B2)
- GIVEN a step declaring `subagent` WHEN its tools are mapped THEN it has no tool

### EAG-B10 Isolated session home

WHEN a session runs in isolated mode THE executor SHALL create a private folder with owner-only permissions under the state root's scratch area, point the child's `HOME` (and `USERPROFILE` on Windows) at it, write there only `.gemini/antigravity-cli/settings.json` (`agentMode` `""`, `toolPermission` `request-review`, `allowNonWorkspaceAccess` false, `permissions.deny` the engine's constant deny list with `write_file(.git/)` and secrets paths, and for a judge a deny of every write and command action), `.gemini/config/hooks.json` (one PreToolUse entry, matcher `*`, running the gatekeeper with a 10 s timeout) and `.gemini/config/mcp_config.json` (only the servers the session may use, for a judge each behind the filtering proxy with `enabledTools` set to the view tools), leave its credentials to the owner as EAG-B34 says, and remove the folder on every exit path.

- GIVEN an isolated session WHEN it ends by a timeout THEN its session home is gone
- GIVEN a session home that cannot be made owner-only WHEN the session starts THEN it fails with `spawn_failed` and nothing is launched
- GIVEN an isolated session WHEN its home is made THEN its `settings.json` holds no allow rule ([AGC-B6](executor-antigravity-command.spec.md)) and the home holds no copy of the operator's cached sign-in ([AGC-B17](executor-antigravity-command.spec.md))

### EAG-B11 User mode

WHEN isolation is not confirmed THE executor SHALL keep the operator's own home, write nothing into it, give the deny rules by `--settings` as [AGC-B3](executor-antigravity-command.spec.md) and [AGC-B6](executor-antigravity-command.spec.md) say, and record `isolation = user`.

- GIVEN P-AG-1 not confirmed WHEN a step session is recorded THEN its record says `isolation = user`
- GIVEN P-AG-1 not confirmed WHEN a step session is launched THEN its home is the operator's own and nothing is written into that home

### EAG-B5 Gatekeeper denials become events

WHEN an isolated session has ended THE executor SHALL push one `denied` event for each `deny` line of the gatekeeper's decision log ([AGK-B7](executor-antigravity-gatekeeper.spec.md)), naming the line's tool as EAG-B19 names a tool, and none for an `allow` line.

- GIVEN a decision log of the lines `write_file deny` and `read_file allow` WHEN the session has ended THEN one `denied` event is pushed and its `name` is `write_to_file`
- GIVEN a decision log of `allow` lines only WHEN the session has ended THEN no `denied` event is pushed

### EAG-B12 Launch

WHEN a session is launched THE executor SHALL run `agy` in the working directory and with the arguments that [AGC-B5](executor-antigravity-command.spec.md) and [AGC-B3](executor-antigravity-command.spec.md) give, the session's timeout plus 30 seconds being the print timeout, and pass no argument that [AGC-B4](executor-antigravity-command.spec.md) excludes, `--sandbox` only as EAG-B16 says.

- GIVEN a judge session WHEN its argv is read THEN it holds no `--mode` and no `--disable-slash-commands`
- GIVEN a step that declares `write` in an engine worktree WHEN its argv is read THEN it holds no `--add-dir` and no `--mode`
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

WHEN a `result` line lists denied actions THE executor SHALL push one `denied` event for each entry, with the entry's `action` and `display_name` as fields and `name` as EAG-B32 gives it, and leave the result's `ok` as its status gives it.

- GIVEN a result with status SUCCESS and one denied action WHEN it is read THEN one `denied` event is pushed and the `result` event has `ok` true
- GIVEN a result with status SUCCESS and no denied actions WHEN it is read THEN no `denied` event is pushed

### EAG-B32 A denied action names its tool

WHEN a `denied` event is pushed THE executor SHALL give its `name` as the tool name of EAG-B19 that the pair of `display_name` and `action` stands for, which for `Bash` with `command` is `run_command`, and as the display name unchanged for any other pair.

- GIVEN a denied action of display name `Bash` and action `command` WHEN it is read THEN the `denied` event's `name` is `run_command` and its `display_name` is `Bash`
- GIVEN a denied action whose display name and action no known pair holds WHEN it is read THEN `name` is the display name unchanged and nothing is raised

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

### EAG-B2 Cost is never zero

WHEN a result reports tokens and no cost THE executor SHALL record `reported_cost_usd` null and `estimated_cost_usd` from the binding table's prices, and with no price for the slug record both as null and mark the run's usage line incomplete.

- GIVEN `usage.input_tokens = 12000` and a price for the slug WHEN recorded THEN `estimated_cost_usd` is computed and `reported_cost_usd` is null
- GIVEN no price for the slug WHEN recorded THEN both are null and the usage line is incomplete

### EAG-B3 Judge refused in user mode

WHEN a gate's judge, a reader or a re-read names executor `antigravity` while P-AG-1 is not confirmed THE engine SHALL exit 2 at preflight naming the capability `restricts_judge_tools`.

- GIVEN a gate judge on `antigravity` WHEN preflighted THEN it exits 2 naming `restricts_judge_tools`
- GIVEN a reader whose gate's judge is on `antigravity` WHEN preflighted THEN it exits 2 the same way

### EAG-B4 Judge moved

WHEN a step on `antigravity` names no judge executor and `claude` is registered THE engine SHALL run the judge on `claude` ([EXI-B10](executor-interface.spec.md)).

- GIVEN a step on `antigravity` WHEN its judge executor is selected THEN it is `claude`

### EAG-B7 Version drift

WHEN the probe reports a version outside the tested range of the executor ([LIF-B10](lifecycle-and-evals.spec.md)) THE executor SHALL warn `executor-version-untested` naming that version and the range, and report every capability that rests on a probe as projected for the run.

- GIVEN a probe reporting a version above the tested range WHEN the run starts THEN a warning names it and the range, and probe-based capabilities show as projected

### EAG-B15 Preflight refusals

WHEN `agy` is missing, its model listing fails because the account is signed out, or a slug in the binding table is missing from `agy models` THE engine SHALL exit 2 at preflight with the reason `missing`, `signed_out` or `model_unlisted`, naming the alias for a missing slug.

- GIVEN a binding of `large` to a slug `agy models` does not list WHEN preflighted THEN it exits 2 with `model_unlisted` naming `large`

### EAG-B16 Sandbox is opt-in

WHEN an operator opts in to `--sandbox` for step sessions THE executor SHALL pass it and record whether `init` reported it active, and pass it in no other case, because it confines only shell commands and does nothing where the host blocks it ([A20](../research/antigravity-cli-headless.rsrch.md)).

- GIVEN no opt-in WHEN a step launches THEN `--sandbox` is not on its argv

### EAG-B34 Credentials are the owner's to place

WHEN a session home is made THE executor SHALL place no credential in it, neither a copy of a sign-in file nor a link to a folder that holds one nor a key, so that whatever the tool signs in with was placed there by the account's owner, never by the engine or an agent ([AGC-B17](executor-antigravity-command.spec.md)).

- GIVEN a cached sign-in of the operator WHEN a session home is made THEN the home holds no copy of it and no link to the folder that holds it
- GIVEN a session of any kind WHEN its arguments and environment are read THEN neither holds a key or a token

What was seen on macOS, and that Linux and Windows were not seen, is in [research `antigravity-cli-headless`](../research/antigravity-cli-headless.rsrch.md), A27.

### EAG-B35 The table of shapes says what was seen

WHEN a shape of `agy` output is a row of the table of shapes kept with the fixtures THE table SHALL mark the row observed, with the tool's version, the date of the probe and the recorded lines that show it, or mark it assumed, with the source of its wording and the fixture file that holds its hand-written lines, or the word `hand-written` where a test builds them.

- GIVEN a row marked observed WHEN it is read THEN it gives a version and a date and names recorded lines
- GIVEN a row marked assumed WHEN it is read THEN it gives its source and names its fixture file or says `hand-written`
- GIVEN a shape that a report saw and no recorded line shows WHEN its row is read THEN it is marked assumed and the report is its source

### EAG-B36 Fixtures hold no path of a machine

WHEN a fixture or the table of shapes holds text recorded from `agy` THE fixtures and the table SHALL hold a placeholder in place of each absolute path of a machine, home folder, e-mail address and key in that text.

- GIVEN a recorded line that names the probe's workspace by an absolute path WHEN its fixture is read THEN the path is a placeholder of a workspace
- GIVEN every fixture and the table of shapes WHEN they are scanned THEN no home folder, e-mail address, key or absolute path of a machine is found

## Acceptance criteria

- EAG-AC1 (EAG-B1, EAG-B12): The prompt is never on argv or in the environment, by a planted-canary test
- EAG-AC2 (EAG-B10): A session home is owner-only, holds only the files of EAG-B10 with no allow rule and no copy of the operator's cached sign-in, and is removed after the session on every exit path
- EAG-AC3 (EAG-B13, EAG-B18): Each line shape that EAG-B13 maps and the folder check of EAG-B18 are covered by a fixture, with lines recorded from the CLI for a shape that was observed and lines written by hand for one that was not
- EAG-AC4 (EAG-B2): No record shows a cost of 0 for an `agy` session, and a session whose slug has no price leaves the run's usage line incomplete
- EAG-AC5 (EAG-B3, EAG-B8): While any of P-AG-1 to P-AG-3 is unconfirmed, a judge on `antigravity` is refused at preflight
- EAG-AC6 (EAG-B5): In a stand-in test a decision log of one `deny` line and one `allow` line gives one `denied` event, named as EAG-B19 names the tool, for the first and none for the second
- EAG-AC7 (EAG-B11, EAG-B7): Every session record carries the `agy` version and the isolation mode
- EAG-AC8 (EAG-B9): Each declared capability maps to the list names of EAG-B9, `subagent` maps to none, and the tools declared never granted ([AGT-B4](executor-antigravity-tools.spec.md)) are in no entry of the tool map
- EAG-AC10 (EAG-B4, EAG-B15, EAG-B16): A step on `antigravity` gets its judge on `claude`, each preflight refusal exits 2, and `--sandbox` appears only with the operator's opt-in
- EAG-AC11 (EAG-B13, EAG-B27, EAG-B28, EAG-B29, EAG-B30): Fixture lines that are empty, not valid UTF-8, over 1 MB long, nested too deep to read, a JSON array, an object with no event name or an unseen one, a step of an unseen type or state, a result of an unseen status or a field of the wrong type raise nothing, give the events the rest of each line allows, give counts per reason equal to the lines of each kind, and put no part of a line's text in a record
- EAG-AC12 (EAG-B17, EAG-B19): The observed `init` line gives a `session_started` event with the model, the conversation id as `session_id` and the tools, an `init` line with no model gives a null model, and the tool list entry `view_file` and the stream name `read_file` give one name
- EAG-AC13 (EAG-B20, EAG-B21): The observed tool lines of a read, a write and a shell command each give a `tool_started` and a `tool_finished` with `ok` true and one `call_id`, steps of different indexes give different `call_id`s, and a step in ERROR gives `ok` false with the tool's error type and no `denied` event
- EAG-AC14 (EAG-B22, EAG-B31): The observed reply lines give `model_delta` counts and a `text` of at most 200 characters, and a planted API key in a reply line, a response or an error string is scrubbed in every event
- EAG-AC15 (EAG-B23, EAG-B24, EAG-B25): The observed result lines give `ok`, the status, the response as `text`, the session id and the usage figures, with null for an absent figure and `usage_cumulative` true, an error result with no `init` before it gives `ok` false with the error string and the finished reason, and the plain output of a call reads as a result
- EAG-AC16 (EAG-B26): The observed result with a denied action gives one `denied` event for it and a `result` event with `ok` true, and the observed result with none gives no `denied` event
- EAG-AC17 (EAG-B8, EAG-B33): The declared capabilities of `antigravity` hold `step_allow_rules`, `restricts_judge_tools`, `enforces_step_tools`, `isolates_user_config` and `judge_mcp` false, and a test pins all five
- EAG-AC18 (EAG-B32): The observed soft denial gives a `denied` event named `run_command`, a denial of a pair no row holds gives the display name unchanged, and, with no failed call of either name in the session's call record, a session result built from each and given to the gate lists `run_command` with the capability `shell` and the display name with no capability, each with the class `unclassified` ([HUM-B24](gate-and-human.spec.md)) and a fix that names feedback and offers no grant ([RST-B29](run-settings-and-overrides.spec.md))
- EAG-AC19 (EAG-B34): The command built for a session and a session launched from it against a stand-in `agy`, beside a planted sign-in file and a planted keychain folder in the operator's home, make, copy and link no file and carry no credential in their arguments or environment
- EAG-AC20 (EAG-B34): EAG-B34 names research row A27, and A27 says that on macOS the tool signed in from the keychain and copying its sign-in files did not work, and that Linux and Windows were not seen
- EAG-AC21 (EAG-B35): Every row of the table of shapes is marked observed with a version, a date and recorded lines, or assumed with a source and a fixture file or the word `hand-written`, and a test refuses a row of neither kind
- EAG-AC22 (EAG-B36): A scan of every fixture and of the table of shapes finds no home folder, e-mail address, key or absolute path of a machine, shown by one of each planted in a copy
- EAG-AC23 (EAG-B11): A step session in user mode keeps the operator's own home and leaves every file in it as it was, and is given its deny rules by `--settings` ([AGC-AC2](executor-antigravity-command.spec.md)), shown with a planted home folder
- EAG-AC24 (EAG-B12): A session launched against a stand-in `agy` that records its arguments, working directory and standard input is given the working directory and the arguments that [AGC-B1](executor-antigravity-command.spec.md) gives for its facts, with a print timeout 30 seconds above the session's time limit, and a stand-in that outlasts the time limit is stopped by the engine before the print timeout
- EAG-AC25 (EAG-B7): A probed version outside the tested range gives a warning naming it and the range

## Open questions

- Is account-based use as a child process permitted for the operator's account type, or must API-key mode be the only supported auth? Owner: owner.
- Should the executor use the Agent Client Protocol server (`agy acp`) instead of stream-json once its contract is read? Owner: executor implementer.
- Where the executor makes a session home, does a test beside a planted sign-in file and a planted keychain folder in the operator's home show that the home holds no copy of the file, no link to the folder and no key (EAG-B34)? Owner: the change that makes the home.
