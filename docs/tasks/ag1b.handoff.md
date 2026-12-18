# Hand-off: ag1b

## Problem

The engine cannot read `agy` 1.6.0 output lines. No spec says how the stream's tool steps are matched without a call id, how a soft denial, an error result or a resumed conversation's usage is read, what an unknown line leaves behind, or which shapes were observed. Discovery states those rules as behaviours, extracts the one rule `claude`'s path already has (a line that cannot be read is skipped), and records the owner's answer on cumulative usage. The table of observed and assumed shapes is the code step's, beside the fixtures.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B12, SSN-AC9) states the rule the code already has, that a line the executor cannot read is skipped and the session goes on. The record by reason is new and is `agy`'s alone, in `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B27 to EAG-B30, EAG-AC11), because `claude`'s path records no reason and stays unchanged.
- G2: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B13, EAG-B17, EAG-B20, EAG-B21, EAG-B23, EAG-AC12, EAG-AC13, EAG-AC15): tool calls by step index, the tool's error type as a typed field, the result and its error.
- G3: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B13 to EAG-B31, EAG-AC3, EAG-AC11 to EAG-AC16): each shape the table must name is the rule of one behaviour. The table itself is a `README.md` beside the fixtures, written by the code step (see Decisions), because the spec rule allows no table or status in a spec and each row names fixture lines.
- G4: `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B13, SSN-AC10) and `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B25, EAG-AC15): usage of a conversation is carried unchanged and marked cumulative (owner's answer a).
- G5: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B19, EAG-AC12): one name per tool across the two spellings; EAG-B9 is untouched and stays the owner of the names.
- G6: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B20, EAG-B26, EAG-AC13, EAG-AC16): a soft denial gives `denied` events from the result's `denied_actions`; a deny-rule error is only a failed tool end.

## Uncertainties closed

- U1: Answered: SSN-B7 lists eight events and `Event.kind` is a closed list (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, lines 824-830); `summarize` ignores any other kind (`plugins/tempergraph/engine/src/tempergraph/executors/session.py`, lines 44-68); the launcher keeps one integer for lines that raise and nothing reads it (`plugins/tempergraph/engine/src/tempergraph/executors/launcher.py`, lines 72 and 227-231; no other file reads `unparsable`). So the record cannot be an event (the operator's start note also rules that out) and EAG-B27 to EAG-B30 state the record (reason, length, no text) and the counts by reason without naming the carrier. The carrier, counts beside the events or a field of the summary, is the plan's choice within A2.
- U2: Owner: a, the usage is carried as the CLI reports it and marked cumulative over the conversation, nothing subtracted (SSN-B13, EAG-B25).
- U3: Assumed: a line with a `status` and no event name, the CLI's plain output of one call, is read as a `result` (EAG-B23), because the observed pair of scenario 9, the fixture of criterion 4c, is in that form and a parser that refused it could not be shown the cumulative mark on observed lines. If wrong: the plain lines become unknown lines with the reason `no_type`, EAG-B23 loses its plain-form clause and the cumulative fixture is a stream-form result built from the same figures.
- U7: Answered: events pair by `call_id` alone (`plugins/tempergraph/engine/src/tempergraph/executors/session.py`, lines 50-61) and `Event.data` is open (`contracts.py`, lines 824-830), so the identity is a `call_id` made from the step index (EAG-B21) and the tool's error type is `tool_finished.error_kind`, the field SSN-B7 already lists and `claude` never fills (`claude.py`, lines 355-356; `session.py` line 59 drops it) (EAG-B20).
- U8: Answered: usage comes from the `result` line only (`session.py`, lines 3-4, 66-68 and 90); per-step usage on `agent_response` steps feeds nothing, and in scenario 2 the result's usage (13030 input tokens) is the tool's own tally over steps of 10670 and 2350 (`batch-queue/tasks/ag1b-the-engine-turns-agy-output-lines-into-session-events-on-observed-streams.md`, lines 144-153) (EAG-B24).

## Changed documents

- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: edited. EAG-B13 is now the one-line mapping rule, and its working-folder rule moved unchanged to EAG-B18. New: EAG-B17, EAG-B19 to EAG-B31, EAG-AC11 to EAG-AC16, rows under `Depends on`, a `Does not own` section. EAG-AC3 reworded.
- `plugins/tempergraph/docs/specs/session-contract.spec.md`: edited. New: SSN-B12, SSN-B13, SSN-AC9, SSN-AC10.

## Decisions

- G4: answered a. The parser reports what the CLI reported and marks it cumulative; it subtracts nothing, because one stream does not hold the earlier call's figures. How a session's tokens and cost are summed across a resume is decided where the executor meets the session records, not here. `session-contract.spec.md` as the run's working tree holds it has no behaviour on the usage of a resumed conversation (SSN-B6 lists fields and the null rule only), so SSN-B13 is new and SSN-B6 is unchanged.
- U2: answered a, the same question as G4.
- The table of shapes is a `README.md` beside the fixtures, not a section of a spec. The spec rule allows no contract table and no status, the table's rows name fixture lines that exist only with the fixtures, and a later probe then corrects one row and its fixture lines in one place without a spec edit. The spec carries the rule of each row.
- The plain JSON form is read as a result (U3); an unseen status gives a not-ok result with the status word and the reason `unknown_status`, a name chosen for the closed list of EAG-B30 (U4 settled there).
- Every text an event takes from the stream is scrubbed (EAG-B31), the response and the error string too; criterion 6 says every text, and `claude`'s result text is not scrubbed today.
- No decision record is written or edited: both answers are the owner's, and no accepted record changes. The `ts-dis-adrpair` leads of the check preview name pairs of existing records that the Purpose of the edited spec already cites; this run leaves them as they are.

## Architectural behaviours

- EWB-B2: met. The new behaviours name no workflow and no identifier a package declares.
- EWB-B6: met. The need is the engine's own capability of reading one executor's stream, stated in the engine's specs without a workflow.

## Inferred behaviours

- SSN-B12: tested in `plugins/tempergraph/engine/tests/test_launcher.py` (lines 122-127: a line `not json` between `init` and `result`, all three lines read) and read in `launcher.py` (lines 227-232 and 242) and `claude.py` (lines 319-321 and 371); the task asks for the record by reason, not for this base rule.
- EAG-B18: the old EAG-B13 clause and scenario for a working folder that differs from the workspace, moved unchanged so that EAG-B13 holds one result.
- EAG-B26: `name` of the `denied` event is the display name, read from SSN-B7 (`denied` has `name`) and `session.py` lines 62-63 (`summarize` reads `name`); the task names only `action` and `display_name`.
- EAG-B28: the step types read without an unknown record are `user_input`, `agent_response`, `tool` and `finish`, the ones scenarios 1, 2 and 10 show; every other step type is `unknown_step`.

## Open questions

- None

## Left to the plan

- U4: the reason for an unseen status word is `unknown_status` (EAG-B29); the plan only names it in the closed list constant.
- U5: the clip is 200 characters (SSN-B7, EAG-B22). No largest line is stated: criterion 3 asks that a line over 1 MB raises nothing, so the parser can read any size. A size limit would need a reason in the closed list of EAG-B30, which is a spec edit.
- U6: the table's home is decided above; the folder names for observed and hand-written fixtures are the plan's (the task proposes `tests/fixtures/observed/` and `tests/fixtures/assumed/`).
- U9: the changelog entry id and kind are read from `0.12.1.json` at the base.
- The carrier of the unknown-line records and counts (U1), and any change to `launcher.py`, `session.py` or `contracts.py` for it, which criterion 5 allows only when the plan names it with its reason.
- Rows of the table, from the task's Measured section. Observed, with scenario numbers: event names and keys (1 to 11); conversation id in `init`, every `step_update` and `result`, empty in one error (1, 7, 8); tool states ACTIVE, DONE, ERROR (2 to 6); `text_delta` on `agent_response` steps (1, 2); usage keys and cumulative usage over a resume (2, 9); soft denial and deny rule (5, 6); `error` as a string with `finished_reason` (7, 8); the two tool-name sets (1 to 6); step types `user_input`, `agent_response`, `tool`, `finish` (1, 2, 10); the plain JSON form (9); `init` with no model and a stream with no `result` (11); `json_schema` and `structured_output` (10). Assumed, not observed, exactly as criterion 2 lists: a timeout result, auth and quota errors, hook events, sub-agent and system-message step types (with `subagent_info` on a tool step, research A5, which EAG-B20 reads), a cancelled or interrupted status, an `error` that is an object, a retry event. Under EAG-B27 to EAG-B29 these read as unknown lines or as a not-ok result with an unknown status; no behaviour maps a retry event to `retrying` until its shape is observed. `checkpoint` (research A5, difference 12) is also unseen in 1.6.0 and is `unknown_step` like any unseen type; the plan settles whether a fixture uses it, given the word "exactly" in criterion 2.
- The soft denial that one probe showed on a DONE tool step (Measured) has no appendix scenario, so it has no observed fixture; the plan says how its row is marked.
- Cases no criterion asks for: a DONE tool step that carries an error; an ERROR step with no error type (`error_kind` null); a repeated ACTIVE line for one step index; a DONE or ERROR line with no earlier ACTIVE (`summarize` ignores an end it has no start for); a second `result` line or lines after the `result`; `text_delta` that is not a string; a tool step whose `tool_name` and `tool_info.name` differ.
- Where `total_tokens` is kept: `Usage` has no total field (`contracts.py`, lines 653-663), so EAG-B24 puts it beside `usage` on the `result` event.
- `input_summary` on `tool_started` (SSN-B7, EVT-B21): not asked; `claude` carries it (`claude.py`, lines 342-345). The plan decides whether `agy`'s `Path` and `CommandLine` parameters get one.
- `cli_version` of `session_started`: the stream carries none; the probe supplies it in a later slice.
- EAG-B6 names the decision log as the source of refused calls. A soft denial in `denied_actions` now also gives `denied` events (EAG-B26); whether B6's recording covers them belongs to the slice that connects the executor to the session records.
- `build_result` copies `usage` only (`session.py`, lines 90-99), so `usage_cumulative` stays on the event. The slice that registers the executor must keep a resumed conversation's figures from being added twice (`improve/child.py` lines 655-658 and `observe/detail.py` lines 246-254 take `res.usage` per session).
- Anomaly, no behaviour written: ECC-B11, the old EAG-B13 and the ADR `normalized-session-event-stream` say an unknown event type is counted, but `claude.py` line 371 returns `[]` and `launcher.py` counts only lines that raise. Criterion 5 keeps `claude` unchanged. A candidate issue for the owner.
- `tests/test_source_rules.py` lists the concrete executor modules by name (lines 20-21); the new module is not in the list, and criterion 5's new scan covers it.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` (lines 150, 223-241): calls the parser per line, turns an exception into the `unparsable` count, stamps `ts` on each event and reads `kind` and `call_id` to track open tools.
- `plugins/tempergraph/engine/src/tempergraph/executors/session.py` (lines 34-71, 87-103): `summarize` pairs tool events by `call_id`, takes usage from the `result` event only and ignores other kinds and extra keys; `build_result` copies `usage`.
- `plugins/tempergraph/engine/src/tempergraph/executors/summary.py` (lines 30-41, 77-79): `capability_of` gives None for an unmapped tool name, the SIL-B4 path; `input_summary`.
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 65-81): `ANTIGRAVITY.tool_map` holds the `view_file` style names the single tool-name table maps to.
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 835-840) and `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` (lines 21-33): read `res.denied` names and map them through the catalog.
- `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (lines 29-47): `scrub` and `clip`, the two functions `claude`'s `text` event already uses.

## Reading list

- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B13, EAG-B17 to EAG-B31, EAG-AC3, EAG-AC11 to EAG-AC16): the behaviours the plan implements and proves
- `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B7, SSN-B12, SSN-B13, SSN-AC5, SSN-AC9, SSN-AC10): the events, the skipped line and the cumulative mark
- `batch-queue/tasks/ag1b-the-engine-turns-agy-output-lines-into-session-events-on-observed-streams.md` (lines 18-81 Measured, lines 131-216 the eleven observed scenarios): the lines to copy as observed fixtures and the facts for the table's rows
- `plugins/tempergraph/engine/src/tempergraph/executors/claude.py` (lines 296-371): `_usage` and `parse_line`, the model the new parser follows
- `plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` (lines 72, 223-241): how a parser is called and what a raising line costs
- `plugins/tempergraph/engine/src/tempergraph/executors/session.py` (lines 34-71, 87-103): what `summarize` reads from events
- `plugins/tempergraph/engine/src/tempergraph/executors/summary.py` (lines 30-41): `capability_of` for the unmapped-name path
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 65-81): the tool names the one-name table must agree with
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 653-663, 744-748, 824-830): `Usage`, `ToolCall` and `Event`, which criterion 5 keeps unchanged unless the plan names a reason
- `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (lines 29-47): the scrubber and the clip
- `plugins/tempergraph/engine/tests/test_recorded_streams.py` (lines 19-47): how recorded lines go through a parser and `summarize`
- `plugins/tempergraph/engine/tests/test_source_rules.py` (lines 20-21, 104-112): the source scan the new module must pass and the new scan extends
- `plugins/tempergraph/engine/tests/test_launcher.py` (lines 122-127): the test of a line that does not parse
- `plugins/tempergraph/docs/research/antigravity-cli-headless.rsrch.md` (A4, A5, A18, A22): the documented shapes, the source of the assumed rows
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B2): the raw record keeps every stream line, so an unknown line's text is not lost
