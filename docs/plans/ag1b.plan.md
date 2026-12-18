---
task: ag1b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/executor-antigravity.spec.md, plugins/tempergraph/docs/specs/session-contract.spec.md]
---

# Plan: the engine reads `agy` output lines into session events, on observed streams

## 0. Hand-off

- Triage note: `docs/tasks/ag1b.triage.md`; hand-off: `docs/tasks/ag1b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B13, EAG-B17 to EAG-B31, EAG-AC3, EAG-AC11 to EAG-AC16), `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B7, SSN-B12, SSN-B13, SSN-AC5, SSN-AC9, SSN-AC10). Also read: the task file (Measured and the eleven observed scenarios), `executors/claude.py` (`parse_line`, `_usage`), `executors/session.py` (`summarize`), `executors/capabilities.py` and `executors/summary.py` (`capability_of`), `contracts.py` (`Usage`, `Event`), `security/scrub.py`, `tests/test_source_rules.py`, `tests/test_recorded_streams.py`, `tests/test_preflight.py`, and `data/changelog/0.12.1.json`.
- Extra files opened beyond the reading list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (declared commands; the changelog folder is bookkeeping), `package/changelog.py` (allowed `kind`, `audience`, `surface` values), `tests/test_blueprint.py` (it names `0.12.1.json` by its path and reads entry `E0.12.1-11`; the new entry leaves it passing, so it runs in the verification list).
- Why this design: one new module `executors/antigravity.py` holds `parse_line` and its mapping constants (event names, state names, step types, usage keys, the one tool-name table, the closed list of unknown-line reasons) at the top, so a probe corrects one row and its fixture lines without a change of structure. The unknown-line record is kept beside the events, not in them: a reading function returns the events, the unknown records (reason and byte length, never text) and the counts by reason, so SSN-B7's closed event set, `contracts.py`, `launcher.py` and `session.py` stay unchanged (assumption A2 holds). The table of shapes is a `README.md` beside the fixtures (the spec rule allows no table in a spec; the rows name fixture lines).
- Plan is `complex`: the eleven observed scenarios are eleven files, so the rows name more than 10 files. The expand step writes the rows and the proof table.

### Settled from the triage and the hand-off

- U1, A2: carrier is a return value of the module's reading functions (events, `UnknownLine(reason, length)` records, counts for all eight reasons, zero when none). `parse_line(line, workdir=None) -> list[Event]` is the thin form with the launcher's signature and drops the records; no launcher change. No change to `claude.py`, `launcher.py`, `session.py` or `contracts.py` (R8).
- U3: the plain JSON form (an object with `status` and no `event` key) is read as a `result` (EAG-B23).
- U4: an unseen status word gives a not-ok `result` with the word and the reason `unknown_status` (EAG-B29, EAG-B30); the closed list is one constant.
- U5: the clip is 200 characters (EAG-B22); no largest line is stated, the parser reads any size.
- U6: fixtures sit under one folder `tests/fixtures/agy/`, a name no other executor's fixtures take: `observed/` holds one file per appendix scenario, each a copy of the scenario with its `EXIT=<n>` line and its `STDERR first line:` line where the appendix gives them, and `assumed/` holds the hand-written ones; neither is `recorded/`, which holds unneutralised captures. `tests/fixtures/agy/README.md` is the one table, beside both folders, so a shape moves from assumed to observed by changing one row and moving its lines. A test loader splits the stream lines from the `EXIT=` and `STDERR` lines.
- U9: the highest entry at the base is `E0.12.1-14`; the new one is `E0.12.1-15`, kind `behaviour`, audience `integration`, surface `capability`, group `Runs`, line at most 25 words, saying the engine reads Antigravity output lines in a test and no user-visible behaviour changes.
- U7, U8: tool events pair by `call_id` made from the step index (EAG-B21); the tool's error type goes in `tool_finished.error_kind`; usage comes from the `result` line only, and `total_tokens` sits beside `usage` on the event (EAG-B24). Per-step usage feeds nothing.
- `capability` on `tool_started` comes from the existing `capability_of` on the mapped name, so a name of neither set gives None (SIL-B4). `ANTIGRAVITY.tool_map` is read and not changed. `input_summary` is not carried (EAG-B20 lists none).
- Cases no criterion asks for: a DONE tool step with an error key is read by its state (ok true); an ERROR step with no error type gives `error_kind` null; a repeated ACTIVE line gives another `tool_started` with the same `call_id`; an end with no start is pushed and `summarize` ignores it; a second `result` or lines after it are pushed as read; a `text_delta` that is not a string gives no text events and the record `field_wrong_type` (criterion 3); `tool_name` wins over `tool_info.name` when they differ. Each is covered by R2 or R4 and needs no row of its own beyond a test line.
- `checkpoint` (research A5) is not in criterion 2's list of assumed shapes and is not seen in 1.6.0: no fixture uses it, so the table has no row for it; an unseen step type is `unknown_step` by EAG-B28 and is tested with the assumed `subagent` and `system_message` types. The soft denial on a DONE step (one probe, no appendix scenario) has no fixture and no row; the denial is read from `denied_actions` only (R6).
- EAG-B18 (working folder check) and EAG-B14 (classification) are not built here: they need the session and are out of scope (#338, second slice). EAG-AC3 is met for the parse half by R3.
- The review note on EAG-B31: it scrubs result and error text that `claude`'s path does not scrub today. That is intended: criterion 6 says every text a parsed event carries, and `claude` stays unchanged.
- Not built: the table of shapes README does not exist yet; building it is a row of phase 1.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A stream of `agy` lines is turned line by line into the events of SSN-B7: session start (model null when absent, tools, conversation id as `session_id`), text as a count and a scrubbed clipped last line, tool start and end, usage figures null when absent, the final result with `ok` and text, with `reported_cost_usd` null; the observed read stream (scenario 2) through `summarize` gives the call, the tools at start, the session id and the tokens | EAG-B13, EAG-B17, EAG-B22, EAG-B23, EAG-B24, EAG-AC12, EAG-AC14, EAG-AC15, SSN-B7, SSN-AC5 |
| R2 | AC 1a, AC 1b | Tool steps pair by a `call_id` made from the step index, two calls never share one, DONE gives an ok end, ERROR gives a not-ok end with the error type as `error_kind`; both tool-name spellings give one name per tool from one table, and a name of neither set is carried unchanged and counts as unmapped | EAG-B19, EAG-B20, EAG-B21, EAG-AC12, EAG-AC13 |
| R3 | AC 2 | Observed fixtures are copies of the appendix scenarios, assumed ones are hand-written and apart; one table names every shape any fixture uses with its fixture lines and a status; a test with a closed list of row keys refuses a fixture line no row names and an assumed row for an observed shape; the parser's mappings are constants in one place | EAG-B13, EAG-AC3 |
| R4 | AC 3 | A line that is empty, not JSON, not an object, with no event name, of an unseen event name, of an unseen step type or tool state, or with a field of the wrong type leaves a record of reason and byte length and no text, raises nothing for any bytes (over 1 MB, invalid UTF-8, deeply nested), is not guessed into an event, and counts by the closed list of eight reasons are available beside the events | EAG-B13, EAG-B27, EAG-B28, EAG-B29, EAG-B30, EAG-AC11, SSN-B12, SSN-AC9 |
| R5 | AC 4, AC 4b | A result with SUCCESS is ok; ERROR is not ok with the status, `error` and `finished_reason`, and with no `init` before it and an empty conversation id gives `session_id` null and no unknown record; an unseen status word is not ok with that word and the record `unknown_status`; a stream with no `result` line gives no result event | EAG-B23, EAG-B29, EAG-AC15 |
| R6 | AC 4a | One `denied` event per `denied_actions` entry with `action`, `display_name` and `name`, the result still ok by status; none for a clean success; a deny-rule tool error gives a not-ok tool end and no `denied` event | EAG-B20, EAG-B26, EAG-AC13, EAG-AC16 |
| R7 | AC 4c | A `result` event carries the CLI's usage figures unchanged with `usage_cumulative` true, shown on the observed pair of scenario 9; the owner's answer (a) is the one the spec states, and no behaviour of SSN-B6 changes | EAG-B25, SSN-B13, SSN-AC10, EAG-AC15 |
| R8 | AC 5 | Nothing reaches a user: the module starts no process and reads no `PATH`, home or environment variable; no module outside `executors/`, nor `registry.py` nor `executors/__init__.py`, imports it; `default_registry()` registers no `antigravity` name; `SHIPPED_EXECUTORS`, `EXECUTOR_NAMES`, the `ANTIGRAVITY` flags and `tool_map`, `executor_compat.json`, `claude.py`, `launcher.py`, `session.py` and `contracts.py` are unchanged; one change note `E0.12.1-15` says no user-visible behaviour changes | EAG-B13, SSN-AC5 |
| R9 | AC 6 | No fixture or table row holds a real id, email, token, home path or user name; observed fixtures hold only the neutral placeholders, enum words, tool names, keys, `/work` paths and the tool's fixed error wording; a scan fails on a match; every text a parsed event carries is scrubbed | EAG-B22, EAG-B31, EAG-AC14 |

## 2. Phases

### Phase 1: Fixtures and the table of shapes

Goal: the eleven observed scenarios and the hand-written assumed fixtures exist as files, with the one table of shapes beside them and a test of the table and a privacy scan of the fixtures, all reading no parser.
Weight: medium

### Phase 2: The parser

Goal: `executors/antigravity.py` reads every fixture line into the events, unknown-line records and counts of EAG-B13 to EAG-B31, and the observed streams pass through `summarize`.
Weight: heavy (many-tests)

### Phase 3: Containment and the change note

Goal: a source scan proves the module is reachable from nothing outside `executors/` and registers nothing, and the change note `E0.12.1-15` is written.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_claude_executor.py tests/test_conformance.py tests/test_launcher.py tests/test_preflight.py tests/test_source_rules.py tests/test_recorded_streams.py tests/test_contract_tables.py tests/test_scrub.py tests/test_docs.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_specs_name_no_workflow.py tests/test_blueprint.py tests/test_release_content.py tests/test_judge_reread.py tests/test_judging.py tests/test_ladder.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

Tests left out of the command, with why: the rest of the engine suite carries no id of `executor-antigravity` or `session-contract` and names no file this change edits. The ones that name `0.12.1.json` by path (`tests/test_blueprint.py`) and that read the changelog folder (`tests/test_release_content.py`) are in the command. The expand step writes the proof table, one row for each of AC 1, 1a, 1b, 2, 3, 4, 4a, 4b, 4c, 5 and 6, and the test rows; it keeps the test file names above or updates this command to match.

## 4. Docs to update

- None. The two specs were edited by discovery, and the table of shapes is a new file, not a document made false.
