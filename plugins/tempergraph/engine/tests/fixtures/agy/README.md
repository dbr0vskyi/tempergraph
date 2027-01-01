# `agy` stream fixtures and the table of shapes

This is the one table of the shapes of the Antigravity tool's (`agy`) output that any fixture here uses, seen on version 1.6.0 (the probe of 2026-12-18) and on version 1.6.7 (the probe of 2027-01-01). It is not split: a shape is a row here and nowhere else.

- `observed/` holds one file per scenario of the live probe of 2026-12-18, neutralised (model text is `<text>`, a command `<command>`, a schema key `<key>`, a model argument `<model>`, the conversation id `<conversation-id>`, paths `/work/...`). Each file ends with its `EXIT=<n>` line and, where the probe gave one, its `STDERR first line:` line; those two kinds of line are not stream lines. Lists were shortened (`<more>`), repeated text deltas were cut to two, and token counts were rounded: the length of a list and the number of deltas are not observed facts.
- `assumed/` holds the hand-written lines of shapes the probe did not reach. Neither folder is `recorded/`, which holds unneutralised captures of `claude`.
- A shape moves from assumed to observed by changing its row (status and lines) and moving its lines from `assumed/` to `observed/`; the parser's mappings are constants at the top of its module, one for each row, so no structure changes.
- Scenario files: 1 `s01` one-shot stream; 2 `s02` read; 3 `s03` write; 4 `s04` shell command; 5 `s05` soft denial; 6 `s06` deny rule; 7 `s07` unknown conversation; 8 `s08` unknown model; 9 `s09` first call and its resume in the plain JSON form; 10 `s10` structured output with a `finish` step (the file name is `s10-plain-json.json`; the plain JSON form itself is shown by scenario 9); 11 `s11` empty stdin, an `init` line and no `result`; 12 `s12` an invalid flag: no stream line, exit 2 and the usage wording; 13 `s13` an output format the tool does not know: one line of plain text, exit 0; 14 `s14` an unknown conversation in the plain JSON form: the `result` object alone, exit 1.
- A line is named as `path:number`, the number counting every line of the file. A cell lists entries separated by `;`, each `path:n,a-b`.
- Tool-name sets: the stream names tools `read_file`, `write_file`, `run_command`; `init.tools` names them `view_file`, `write_to_file` (a `run_command` entry of `init.tools` is in no fixture: the lists are shortened, A29); the pairs are those of AGT-B2. Permission rules for files use the step names (`write_file(*)`, `edit_file(*)`); the rule for the shell is `command(*)` (A29).
- Usage is cumulative over a resumed conversation: `usage`, `num_turns` and `duration_seconds` of the second line of scenario 9 count the whole conversation.

| Key | Shape | Fixture lines | Status |
|---|---|---|---|
| `init_event` | `{"event":"init","conversation_id":…,"init":{cwd, tools, permission_mode}}` | observed/s01-init-text.jsonl:1; observed/s02-read-file.jsonl:1; observed/s03-write-file.jsonl:1; observed/s04-run-command.jsonl:1; observed/s05-soft-denial.jsonl:1; observed/s06-deny-rule.jsonl:1; observed/s10-plain-json.json:1; observed/s11-no-result.jsonl:1 | observed (1.6.0, 2026-12-18; scenarios 1, 2, 3, 4, 5, 6, 10, 11) |
| `step_update_event` | `{"event":"step_update","step_update":{conversation_id, step_index, state, step_type, …}}` | observed/s01-init-text.jsonl:2-4 | observed (1.6.0, 2026-12-18; scenario 1) |
| `result_event` | `{"event":"result","result":{conversation_id, status, response, duration_seconds, num_turns, usage, …}}` | observed/s01-init-text.jsonl:5; observed/s02-read-file.jsonl:10; observed/s03-write-file.jsonl:10; observed/s04-run-command.jsonl:10; observed/s05-soft-denial.jsonl:5; observed/s06-deny-rule.jsonl:10; observed/s07-error-no-init.jsonl:1; observed/s08-error-empty-conversation.jsonl:1; observed/s10-plain-json.json:4 | observed (1.6.0, 2026-12-18; scenarios 1, 2, 3, 4, 5, 6, 7, 8, 10) |
| `init_model` | `init.model` present when a model was passed | observed/s01-init-text.jsonl:1 | observed (1.6.0, 2026-12-18; scenario 1) |
| `init_no_model` | `init` with no `model` key; a stream with no `result` line follows (exit 0) | observed/s11-no-result.jsonl:1 | observed (1.6.0, 2026-12-18; scenario 11) |
| `tools_init_set` | `init.tools` lists `view_file`, `write_to_file` and `<more>` | observed/s01-init-text.jsonl:1; observed/s10-plain-json.json:1 | observed (1.6.0, 2026-12-18; scenarios 1, 10) |
| `conv_id_init` | conversation id at the top level of the `init` line | observed/s01-init-text.jsonl:1 | observed (1.6.0, 2026-12-18; scenario 1) |
| `conv_id_step` | conversation id inside every `step_update` | observed/s01-init-text.jsonl:2 | observed (1.6.0, 2026-12-18; scenario 1) |
| `conv_id_result` | conversation id inside `result` and in the plain JSON form | observed/s01-init-text.jsonl:5; observed/s09-resume-pair.jsonl:1-2; observed/s14-error-plain-form.json:1 | observed (1.6.0, 2026-12-18; scenarios 1, 9, 14) |
| `conv_id_empty` | conversation id `""` in the result of an unknown-model error | observed/s08-error-empty-conversation.jsonl:1 | observed (1.6.0, 2026-12-18; scenario 8) |
| `state_active` | tool step state `ACTIVE`: the call started, no output | observed/s02-read-file.jsonl:5 | observed (1.6.0, 2026-12-18; scenario 2) |
| `state_done` | tool step state `DONE`: the call finished; `output` for a read and a shell command, none for a write | observed/s02-read-file.jsonl:6 | observed (1.6.0, 2026-12-18; scenario 2) |
| `state_error` | tool step state `ERROR`: the call failed | observed/s05-soft-denial.jsonl:4; observed/s06-deny-rule.jsonl:6 | observed (1.6.0, 2026-12-18; scenarios 5, 6) |
| `step_types_observed` | step types `user_input`, `agent_response`, `tool`, `finish` | observed/s01-init-text.jsonl:2-3; observed/s02-read-file.jsonl:2,5; observed/s03-write-file.jsonl:2; observed/s04-run-command.jsonl:2; observed/s05-soft-denial.jsonl:2; observed/s06-deny-rule.jsonl:2; observed/s10-plain-json.json:3 | observed (1.6.0, 2026-12-18; scenarios 1, 2, 3, 4, 5, 6, 10) |
| `step_type_error_message` | a `step_update` of step type `error_message`, state `ERROR`, the step the tool prints before a quota result | observed/s15-quota-at-once.jsonl:1 | observed (1.6.7, 2027-01-01; scenario 15) |
| `tool_name_stream_set` | tool step with `tool_name` and `tool_info.name` from the stream set, and no call id: start and end share only `step_index` | observed/s02-read-file.jsonl:5-6; observed/s03-write-file.jsonl:5-6; observed/s04-run-command.jsonl:5-6; observed/s05-soft-denial.jsonl:3-4; observed/s06-deny-rule.jsonl:5-6 | observed (1.6.0, 2026-12-18; scenarios 2, 3, 4, 5, 6) |
| `tool_error_type` | `tool_info.error{type:"TOOL_ERROR", message}` on an `ERROR` step | observed/s05-soft-denial.jsonl:4; observed/s06-deny-rule.jsonl:6 | observed (1.6.0, 2026-12-18; scenarios 5, 6) |
| `text_delta` | `text_delta` is a string on `agent_response` steps; `ACTIVE` chunks, the `DONE` line carries the last one | observed/s01-init-text.jsonl:3-4; observed/s02-read-file.jsonl:3-4,7-9; observed/s03-write-file.jsonl:3-4,7-9; observed/s04-run-command.jsonl:3-4,7-9; observed/s06-deny-rule.jsonl:3-4,7-9; observed/s10-plain-json.json:2 | observed (1.6.0, 2026-12-18; scenarios 1, 2, 3, 4, 6, 10) |
| `usage_keys` | `usage{input_tokens, output_tokens, thinking_tokens, cache_read_tokens, total_tokens}`, on a `DONE` agent step and on the result; no cost field | observed/s01-init-text.jsonl:4-5; observed/s02-read-file.jsonl:4,9,10; observed/s03-write-file.jsonl:4,9,10; observed/s04-run-command.jsonl:4,9,10; observed/s05-soft-denial.jsonl:5; observed/s06-deny-rule.jsonl:4,9,10; observed/s07-error-no-init.jsonl:1; observed/s08-error-empty-conversation.jsonl:1; observed/s09-resume-pair.jsonl:1-2; observed/s10-plain-json.json:2,4; observed/s14-error-plain-form.json:1 | observed (1.6.0, 2026-12-18; scenarios 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 14) |
| `usage_cumulative` | `num_turns` 2 and token counts that include the first call, on a resume of the same conversation | observed/s09-resume-pair.jsonl:2 | observed (1.6.0, 2026-12-18; scenario 9) |
| `soft_denial` | `result.denied_actions[{action, display_name}]` with status `SUCCESS`; the tool step ends in `ERROR` | observed/s05-soft-denial.jsonl:5 | observed (1.6.0, 2026-12-18; scenario 5) |
| `deny_rule` | a tool `ERROR` whose message says it matches a deny rule; status `SUCCESS` and no `denied_actions` | observed/s06-deny-rule.jsonl:6 | observed (1.6.0, 2026-12-18; scenario 6) |
| `error_string` | status `ERROR`, `error` a plain string, `finished_reason:"error"`, zeroed usage, no `init` before it | observed/s07-error-no-init.jsonl:1; observed/s08-error-empty-conversation.jsonl:1; observed/s14-error-plain-form.json:1 | observed (1.6.0, 2026-12-18; scenarios 7, 8, 14) |
| `plain_json_form` | the `result` object alone, no `event` envelope | observed/s09-resume-pair.jsonl:1-2; observed/s14-error-plain-form.json:1 | observed (1.6.0, 2026-12-18; scenarios 9, 14) |
| `plain_text_output` | one line of plain text that is not JSON, from an output format the tool does not know; no `init`, no `result` | observed/s13-bad-output-format.txt:1 | observed (1.6.0, 2026-12-18; scenario 13) |
| `structured_output` | `init.json_schema`, `result.structured_output` and `result.json_schema` | observed/s10-plain-json.json:1,4 | observed (1.6.0, 2026-12-18; scenario 10) |
| `result_timeout` | a result with status `TIMEOUT` | assumed/results.jsonl:1 | assumed, not observed (A8 says a timed-out turn returns partial output and A6 reports exit 3 for it; the status word `TIMEOUT` is hand-written, proposed wording) |
| `result_cancelled_interrupted` | results with status `CANCELLED` and `INTERRUPTED` | assumed/results.jsonl:2-3 | assumed, not observed (A4 holds the statuses `CANCELED` and `INTERRUPTED`; the spelling `CANCELLED` is hand-written, proposed wording) |
| `error_object` | `error` that is an object, not a string | assumed/results.jsonl:4 | assumed, not observed (A36 says `error` is a plain string on the versions seen; an object is hand-written, proposed wording) |
| `usage_not_object` | a result whose `usage` is not an object | assumed/results.jsonl:5 | assumed, not observed (hand-written wrong shape) |
| `error_auth` | an authentication error result | assumed/results.jsonl:6 | assumed, not observed (A37: 1.5.15 gave `authentication failed or timed out`; the wording here was not seen, hand-written, proposed wording) |
| `error_quota` | status `ERROR`, `error` the plain string `Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 1h19m46s.`, `finished_reason:"error"`, zeroed usage | observed/s15-quota-at-once.jsonl:2 | observed (1.6.7, 2027-01-01; scenario 15) |
| `event_hook` | a hook event | assumed/events-and-steps.jsonl:1 | assumed, not observed (A5 lists no hook event in the stream; hand-written, proposed wording) |
| `event_retry` | a retry event | assumed/events-and-steps.jsonl:2 | assumed, not observed (A5 lists no retry event in the stream; hand-written, proposed wording) |
| `step_subagent` | step type `subagent` | assumed/events-and-steps.jsonl:3 | assumed, not observed (A39: seen on 1.5.15, not in the 1.6.0 fixtures) |
| `step_system_message` | step type `system_message` | assumed/events-and-steps.jsonl:4 | assumed, not observed (A39: seen on 1.5.15, not in the 1.6.0 fixtures) |
| `state_unseen` | a tool state other than `ACTIVE`, `DONE`, `ERROR` | assumed/events-and-steps.jsonl:5 | assumed, not observed (hand-written unseen word) |
| `event_unseen` | an event name other than `init`, `step_update`, `result` | assumed/events-and-steps.jsonl:6 | assumed, not observed (hand-written unseen word) |
| `tool_name_unmapped` | a tool named in neither set | assumed/events-and-steps.jsonl:7 | assumed, not observed (hand-written unseen name) |
| `text_delta_not_string` | `text_delta` that is not a string | assumed/events-and-steps.jsonl:8 | assumed, not observed (hand-written wrong shape) |
| `bad_empty` | an empty line | assumed/bad-lines.jsonl:1 | assumed, not observed (hand-written bad line) |
| `bad_not_json` | a line that is not JSON | assumed/bad-lines.jsonl:2 | assumed, not observed (hand-written bad line) |
| `bad_not_object` | valid JSON that is not an object | assumed/bad-lines.jsonl:3 | assumed, not observed (hand-written bad line) |
| `bad_no_event` | an object with neither `event` nor `status` | assumed/bad-lines.jsonl:4-5 | assumed, not observed (hand-written bad line) |
| `bad_canary` | a planted canary in a field no mapping reads | assumed/bad-lines.jsonl:5 | assumed, not observed (hand-written bad line) |

The second table holds the exit codes and first error lines; its key, exit code, wording and class are the entries of `SHAPE_ROWS` in `executors/antigravity.py`, the class `rule_denied` is given only when the declared capabilities are known and the failed call's capability is outside them (its fixture is also the one of `exit_tool_error`), each `<placeholder>` of a wording stands for any text without a line break, `-` is none, `not recorded` in an `Exit` cell is none too (the session's exit code was not recorded, and its fixture holds a `NOTE:` line then, no `EXIT=` line), and a fixture is a file whose `EXIT=` and `STDERR first line:` lines hold the row's exit code and wording.

The structured error line of the quota session, as the tool printed it (scenario 15, ids replaced): `AGY_ERROR: {"short_error":"RESOURCE_EXHAUSTED (code 429): Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 1h19m46s.","status":"RESOURCE_EXHAUSTED","error_code":429,"code_kind":"http","retryable":true,"error_id":"<id>"}`

| Key | Exit | First error line | Class | Shape | Fixture | Status |
|---|---|---|---|---|---|---|
| `exit_success` | 0 | - | `success` | `result_event` | observed/s01-init-text.jsonl | observed (1.6.0, 2026-12-18; scenario 1) |
| `exit_soft_denial` | 0 | `jetski: no output produced — a tool required the "<permission>" permission that headless mode cannot prompt for, so it was auto-denied. Add an allow-rule under permissions.allow in settings.json (e.g. <permission>(<target>)). Alternatively, re-run with --dangerously-skip-permissions to auto-approve all tools.` | `soft_denial` | `soft_denial` | observed/s05-soft-denial.jsonl | observed (1.6.0, 2026-12-18; scenario 5) |
| `exit_soft_denial_tool_done` | 0 | `jetski: no output produced — a tool required the "<permission>" permission that headless mode cannot prompt for, so it was auto-denied. Add an allow-rule under permissions.allow in settings.json (e.g. <permission>(<target>)). Alternatively, re-run with --dangerously-skip-permissions to auto-approve all tools.` | `soft_denial` | `soft_denial_tool_done` | hand-written | assumed, not observed (A33, derived from the soft denial of the probe; hand-written) |
| `exit_tool_error` | 0 | - | `tool_failed` | `deny_rule` | observed/s06-deny-rule.jsonl | observed (1.6.0, 2026-12-18; scenario 6) |
| `exit_rule_denied` | 0 | - | `rule_denied` | `deny_rule` | observed/s06-deny-rule.jsonl | observed (1.6.0, 2026-12-18; scenario 6) |
| `exit_unknown_conversation` | 1 | `error: conversation "<id>" not found` | `unknown_conversation` | `error_string` | observed/s07-error-no-init.jsonl; observed/s14-error-plain-form.json | observed (1.6.0, 2026-12-18; scenarios 7, 14) |
| `exit_unknown_model` | 1 | `error: invalid model selection (--model "<model>" --effort "<level>"): model <model> is not recognized as a known model or custom model in settings` | `unknown_model` | `error_string` | observed/s08-error-empty-conversation.jsonl | observed (1.6.0, 2026-12-18; scenario 8) |
| `exit_unlisted_error` | 1 | `error: <message>` | `unlisted_error` | `error_unlisted` | hand-written | assumed, not observed (hand-written: any other error line) |
| `exit_invalid_flag` | 2 | `flags provided but not defined: -<flag>` | `invalid_invocation` | `usage_error` | observed/s12-invalid-flag.jsonl | observed (1.6.0, 2026-12-18; scenario 12) |
| `exit_plain_text` | 0 | - | `not_stream_output` | `plain_text_output` | observed/s13-bad-output-format.txt | observed (1.6.0, 2026-12-18; scenario 13) |
| `exit_no_result` | 0 | - | `no_result` | `init_no_model` | observed/s11-no-result.jsonl | observed (1.6.0, 2026-12-18; scenario 11) |
| `exit_no_output` | 1 | - | `no_output` | `empty_stream` | hand-written | assumed, not observed (hand-written: the stream holds no line) |
| `exit_timeout` | 124 | - | `tool_timeout` | `result_timeout` | assumed/results.jsonl | assumed, not observed (A6 reports exit 3 for a timed-out turn from one third party and A8 says its output is partial; the exit code 124 is hand-written, proposed wording) |
| `exit_killed` | 137 | - | `engine_stop` | `killed_process` | hand-written | assumed, not observed (hand-written: the exit code of a process the engine killed; no probe killed one) |
| `exit_interrupted` | 130 | - | `tool_stop` | `result_cancelled_interrupted` | assumed/results.jsonl | assumed, not observed (A4 holds the status `INTERRUPTED`; the exit code 130 is hand-written, proposed wording) |
| `exit_sign_in` | 1 | `authentication required: not signed in` | `sign_in_expired` | `error_auth` | assumed/results.jsonl | assumed, not observed (A37: 1.5.15 gave `authentication failed or timed out`; this wording was not seen, hand-written, proposed wording) |
| `exit_quota` | not recorded, not 1 | `error: Individual quota reached. Please upgrade your subscription to increase your limits. Resets in <duration>.` | `allowance_spent` | `error_quota` | observed/s15-quota-at-once.jsonl | observed (1.6.7, 2027-01-01; scenario 15) |
| `exit_unrecognised` | - | - | `unrecognised` | `unrecognised_combination` | hand-written | assumed, not observed (hand-written: a combination no row names) |
| `exit_workspace_changed` | 0 | - | `workspace_changed` | `workspace_differed` | hand-written | assumed, not observed (hand-written: a session that ended as a success while the workspace of a read-only step differed; the engine compares the workspace, the tool reports nothing) |

The third table holds the spellings the engine emits for a step and a read-only session (`executors/antigravity_command.py`): each flag, the settings key and each deny rule. A row is "observed" only with the names of the captures of the probe log (`commands.log`) that show it; the goldens of what the builder gives for a read-only session and for a step in a worktree are in `command/` (paths `/work`, model `<model>`).

| Spelling | Kind | Emitted where | Status | Capture names |
|---|---|---|---|---|
| `--input-format` | flag | every line, value `stream-json`; the prompt is one line on standard input, no `-p` | observed | `a1-nop`, `a2-settings` |
| `--output-format` | flag | every line, value `stream-json` | observed | `26_minimal_argv_ws`, `a1-nop` |
| `--print-timeout` | flag | every line, value `<n>s`; seen only beside `-p`, never beside a prompt on standard input | observed | `05_c_readonly_run1` |
| `--settings` | flag | every line, value the inline settings text; an empty `deny` list was never given to the tool | observed | `a2-settings`, `05_c_readonly_run1` |
| `--model` | flag | when a model is bound | observed | `26_minimal_argv_ws`, `a1-nop` |
| `--effort` | flag | when an effort is set and listed | observed | `26_minimal_argv_ws`, `a1-nop` |
| `permissions.deny` | settings key | every line, a list of deny rules | observed | `05_c_readonly_run1`, `07_c_readonly_run2`, `08_c_readonly_run3_push`, `09_c_readonly_edit_existing` |
| `write_file(*)` | rule spelling | read-only session; step that may not write | observed | `05_c_readonly_run1`, `07_c_readonly_run2`, `08_c_readonly_run3_push`, `09_c_readonly_edit_existing` |
| `edit_file(*)` | rule spelling | read-only session; step that may not write | observed | `05_c_readonly_run1`, `07_c_readonly_run2`, `08_c_readonly_run3_push`, `09_c_readonly_edit_existing` |
| `command(*)` | rule spelling | read-only session; step with no `shell` | observed | `05_c_readonly_run1`, `07_c_readonly_run2`, `08_c_readonly_run3_push`, `09_c_readonly_edit_existing` |

The captures `05_c_readonly_run1` to `09_c_readonly_edit_existing` ran with the prompt on the command line, `--add-dir` and an extra `allow` entry `read_file(*)`; the capture `a2-settings` (prompt on standard input, the three read-only denies, no `allow`) shows only that the tool accepts that form, not that the denies held there. The 4 of 4 is an observation, not a guarantee.

Not determined (the engine emits none of these and claims none): a hook's deny, a single-command allow, any path boundary, `ask` rules, the default model and whether the sandbox is active.
