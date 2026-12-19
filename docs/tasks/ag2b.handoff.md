# Hand-off: ag2b

## Problem

No spec says what the exit code or the first line of error output of an `agy` session means, so a session that exits 2, prints plain text, ends with an error result or ends with a soft denial has no named outcome. EAG-B14 and EAG-B6 also describe what `agy` 1.6.0 does not do: an error result arrives with no `init` before it (not `no_output`), it carries no `error.type`, and denials arrive in the result and not in a decision log. Discovery states the outcome of a session as behaviours with a closed list of class words, rewords EAG-B14 and EAG-B6 for those three observations as the ruling of a person says, and moves both, with their ids, into a new spec because the old spec has no room for the whole outcome.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B1, AGO-B2, AGO-B4, AGO-B5, AGO-B6, AGO-B11, AGO-B12, AGO-B13, AGO-B14, AGO-AC1 to AGO-AC3, AGO-AC8, AGO-AC9, AGO-AC11): what the exit code, the first error line and the stop reason mean, and that the error line decides no mark.
- G2: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (EAG-B6, EAG-B14, EAG-AC9): the two behaviours are reworded and moved with their ids (difference A: an error result with no `init` is classed from the result; B: no `error.type`, the class comes from the listed wording and `error_kind` from typed fields; E: denials come from the result's denied actions). EAG-B14's `CANCELED`/`INTERRUPTED` clause is AGO-B16.
- G3: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B7, AGO-AC6 for the deny rule; AGO-B14, AGO-AC11 for the unrecognised combination, class word `unrecognised`).
- G4: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B3 for the closed list, each word's reason being the behaviour that gives it; AGO-AC15 for the rule that every fixture exit code and error line has a row of the table).
- G5: closed on the owner's answer, with no document of its own: no word is added to `ErrorKind`, `unknown` is the carrier of AGO-B11, AGO-B12, AGO-B14 and AGO-B16 (the word EAG-B14 already gave a tool-reported stop), and `session-contract.spec.md` is not edited because SSN-B5 already lists `unknown`. The proviso of the ruling is Open question 1.
- G6: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B15 to AGO-B19, AGO-AC13, AGO-AC14): the shapes no probe observed are rules that mark their outcome assumed.

## Uncertainties closed

- U1: Owner: a. The start note decides, so EAG-B14 and EAG-B6 are reworded in this run, each with the 1.6.0 observation named in its sentence. No decision record owns these points (see Decisions).
- U2: Owner: a. `unknown` carries the invalid invocation and the unclassified outcome and the class word tells them apart. What the gate does with `unknown` is in U3 and Open question 1.
- U3: Answered: `error_kind` drives a pause only for `auth` and `refused` (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 841-851); the denied names drive `tool_access`. With `ok` false, `error_kind` `denied` and non-empty denied names, `escalate` is `tool_access` (`nodes.py` lines 839-847, `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` lines 78-101), `plugins/tempergraph/engine/src/tempergraph/run/gate.py` lines 513-515 pause `escalation` with that cause and `nodes.py` line 858 spends no infra try. With `unknown` and no infra cause nothing escalates: `nodes.py` lines 1777-1782 give RETRY `step_failed`, `gate.py` lines 528-536 spend a retry up to `retry_budget` (default 2, `plugins/tempergraph/engine/src/tempergraph/api.py` line 161), line 556 then calls `spent`, which with `on_budget_spent` `ask` (default, `api.py` line 160) pauses for a person (`gate.py` lines 482-492); `on_fail: stop` stops at the first failure (`gate.py` lines 525-527). The ladder holds only `turn_cap`, `cap_reached` and `model` (`plugins/tempergraph/engine/src/tempergraph/run/ladder.py` lines 25 and 49-50). Read, no test read.
- U4: Answered: `build_result` makes `ok` false whenever an error kind is passed (`plugins/tempergraph/engine/src/tempergraph/executors/session.py` line 95), so kind `denied` is never ok whatever the denied names hold, and no executor sets `denied` today (`plugins/tempergraph/engine/src/tempergraph/executors/claude.py` lines 378-407). The deny rule therefore gets no error kind and `ok` true (AGO-B7): a failed tool call in a session that ended SUCCESS is not the session's failure, and a refusal in an ok session pauses nothing (`nodes.py` line 846 needs `not res.ok`).
- U5: Answered: the stop reason is a fourth input (AGO-B1, AGO-B13). The launcher's hard kill and an OS kill can leave the same exit code (`plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` lines 259-272; `KILLED_BY_OS` is `-9` and `137`, `plugins/tempergraph/engine/src/tempergraph/executors/session.py` line 19), so the exit code, the events and the error line cannot tell a timeout from an out-of-memory kill; `process_cause` and `killed_by_os` already read the stop reason to tell them apart (`session.py` lines 82-83, 106-107; `claude.py` line 382). The report names it, as criterion 8 asks.
- U8: Assumed: text on the error line decides no mark (AGO-B5). Exit 0 with SUCCESS, no denied event and a notice on the error line is `success` and the line is carried. If wrong: that combination is `unrecognised`, AGO-B5 and AGO-B6 change, and any warning that `agy` writes on a good run (an update notice, a deprecation) fails the session.

## Changed documents

- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`: new
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: edited. EAG-B6, EAG-B14 and EAG-AC9 left it for the new spec, which defines them with the same ids and new text; EAG-AC3 no longer names EAG-B14; one `Does not own` row names the new spec. EAG-B5 (the gatekeeper's decision log) is untouched.
- `plugins/tempergraph/docs/specs/README.md`: one line for the new spec, as the file asks of each new spec

## Decisions

- G2: answered a. The ruling of the person reads the answers to G2 and U1 together as "the start note decides, EAG-B14 and EAG-B6 are reworded in this run"; this run follows those words. The triage note's text of G2's option a says the reverse ("keep as they are, add beside"); the ruling names the result, so the result is what was written.
- G5: answered a. No word is added to the closed list; `unknown` carries both outcomes, subject to Open question 1.
- U1: answered a.
- U2: answered a.
- No decision record is written or edited. A search of `plugins/tempergraph/docs/adr/` for "decision log", "no_output", "error.type", "denied_actions" and "soft denial" found no record that owns difference A, B or E; the one `antigravity` record about the config home (`isolated-config-home-for-antigravity.adr.md`) is about EAG-B5 and stays as it is.
- The `ts-dis-adrpair` leads of the check preview name pairs among existing records (`cross-executor-judging`, `judge-isolation-per-executor`, `two-first-class-executors`, `isolated-config-home-for-antigravity`) that the Purpose of the edited old spec already cites. No record is added or changed by this run, so the leads are left as they are.
- EAG-B6 and EAG-B14 moved with their ids. They are rows of the same outcome as the new behaviours, and the old spec (about 25 KB, measured by line lengths, no `wc` in this step) has no room for all of them; leaving some rows in each of two specs would put one rule in two places. The old spec keeps EAG-B5, which stays the gatekeeper's rule for isolated mode.
- The class word for a combination no behaviour names is `unrecognised`, not `unclassified`: `unclassified` is a class of one refused tool in a `tool_access` pause (`plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` lines 57-70, `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` lines 558-560), a different record, and the two never share a field.
- `error_kind` of an error result is `model` for every wording (typed: status, finished reason, exit code); the BUD-B1 consequence is that it spends the retry budget, which the report names. The class word is a label only and changes no mark (AGO-B8 to AGO-B10).
- Two assumed wordings are the only places where text decides a mark: `authentication required: not signed in` gives `auth` and `quota exceeded` gives `usage_limit`. They are read as the exact-equality text that EXI-B7 lets an executor spec list, and criterion 9's "never decided from message text" is read as "never from prose"; the assumed shape in `assumed/results.jsonl` line 7 holds no other field to decide on. Both carry the assumed mark (AGO-B19).
- A quota result keeps `error_kind` `model` and sets `usage_limit` true with a null reset instant, as ECC-B17 leaves the kind for `claude`; BUD-B17 then spends neither counter.

## Architectural behaviours

- EWB-B1: met. The new spec and the function it describes take nothing from a package's declarations.
- EWB-B2: met. No identifier a package declares is copied; the behaviours and scenarios name no workflow.
- EWB-B6: met. The need is written as the engine's own capability of naming an executor session's outcome, without naming a workflow.

## Inferred behaviours

- AGO-B1, AGO-B4: a non-integer exit code is read as none. Criterion 1 asks only that it raise nothing; the reading and the resulting `unrecognised` (with a SUCCESS result) are mine.
- AGO-B5: the error line decides no mark. Criterion 3 says it for the soft-denial notice; the general rule is read from EXI-B7 (cause from structured facts) and answers U8.
- AGO-B6, second scenario: a SUCCESS stream with a line of an unknown step type is `success` (Open question 2). Criterion 2's "no unknown record" is read as a property of the observed fixtures.
- AGO-B13: an engine-stopped process with no result gives no infra cause and no error kind. Read in `session.py` lines 82-84 (`no_output` needs no stop reason), 92-95 (`timed_out`, `stalled` and `partial` come from the stop reason) and `claude.py` lines 382-383 (a stop gives neither cause nor kind); criterion 8 asks only that the existing handling stay.
- AGO-B15: a TIMEOUT status gives `timed_out` true and no error kind. From the task's proposed design (line 70 of the task file), assumed.
- AGO-B16: both spellings `CANCELED` (EAG-B29) and `CANCELLED` (the assumed row `result_cancelled_interrupted`, `assumed/results.jsonl` line 2) are listed.
- AGO-B17, AGO-B18: the two wordings are those of `assumed/results.jsonl` lines 6 and 7.
- EAG-B6: the events that count are those of the session, so the gatekeeper's `denied` events (EAG-B5) count with the result's denied actions.
- EAG-B14: an error result is a row of its own (status ERROR, finished reason `error`, exit code 1); the old clause "exit 1 before `init` on a slug the probe listed" is that row, and exit 1 with no line at all is `no_output`.

## Open questions

- 1. Is `unknown` enough for the invalid invocation, the output in an unknown format and the unrecognised combination (the proviso of the ruling for G5 and U2)? Read in the gate (U3): a failed session with `unknown` and no infra cause is retried up to the retry budget (default 2 retries) without a person being asked, then the default `ask` pauses with kind `budget`; with `on_fail: stop` it stops at the first failure. It is never accepted and never rerun without end, but criterion 6's "never a retry by the engine's counters" is not met for the invalid invocation. Options: a) keep `unknown` and read "asked, not retried without end" as met; b) add a word to `ErrorKind` that BUD-B11 escalates at once beside `auth` and `refused` (the missing word, an engine-side-defect word such as `engine_defect`; it changes `contracts.py`, SSN-B5, BUD-B11 and `nodes.py` line 844, which this task may not change, and I add none). Until answered: a. It does not block planning: AGO-AC12 is the fixture the ruling asks for, and the plan puts it first, so that a code step that reads the retries as a silent retry stops there and names the word.
- 2. Is a SUCCESS stream with an unknown line (a step type the parser does not know, as the assumed `subagent` and `system_message` steps are, `executor-antigravity.spec.md` EAG-B28) a `success`? Options: a) yes, the unknown lines are counted (EAG-B30) and decide nothing; b) no, it is `unrecognised`, as criterion 2's "no unknown record" read strictly would give. Until answered: a. If b, a session that uses a sub-agent step would fail.
- 3. Which names does the outcome give as denied names? Options: a) the names of the `denied` events, the display name `Bash` for the observed denial (EAG-B26); b) the tool name of the denied permission (`run_command` for `command`). Until answered: a. With a, the gate pauses with cause `tool_access` but its entry is class `unclassified` with a feedback fix and offers no grant, because `capability_of(ANTIGRAVITY, "Bash")` is None (`plugins/tempergraph/engine/src/tempergraph/executors/summary.py` lines 30-41, `tool_access.py` lines 84-90 and 56-60), so criterion 3's "offering the grants" does not hold and its stop clause applies at the code step.

## Left to the plan

- U6: the clip of the error line is 200 characters, the engine's existing clip (EAG-B22, `CLIP` in `antigravity.py`), written in AGO-B2.
- U7: the class words are in AGO-B3. Still the plan's: the form of the constants table (one entry for each row of the fixtures table: shape, status, exit code, wording, class), the outcome type and the function's name and module, how the stop reason is typed (the launcher's `KillReason | None`, `launcher.py` line 38), and the change-note id, kind and group read from `0.12.1.json` at the base.
- The first row of the plan should be the gate stand-ins (AGO-AC5, AGO-AC12, AGO-AC14), so that Open questions 1 and 3 show before the rest is built. Build each stand-in with the `antigravity` capabilities (`capabilities.py` lines 65-81), not `claude`'s: for `claude` the name `Bash` maps to `shell` by coincidence and the pause would offer a grant a real session would not. The soft denial whose tool step ended DONE finds no failed call by that name, so `_classed` returns `unclassified` for it too (`tool_access.py` lines 56-60).
- The reports criteria 3, 4, 5 and 8 ask for: the carrier of the soft denial is `error_kind` `denied`; a workflow cannot tell a deny rule from another failed tool call without reading text, so AGO-B7 names the typed fact only (`tool_failed`); the error result's `model` spends the retry budget (BUD-B1); the stop reason is a fourth input.
- Table rows (criterion 11), from the spec: exit 0 of success and soft denial; exit 1 with the `error: ` line of an error result (`s07`, `s08`); the soft-denial notice (`s05`); exit 2 with the usage wording and exit 0 with plain text (probe captures, new observed fixtures); assumed: the exit codes of a timeout, a killed and an interrupted process, and the sign-in and quota wordings. The classes do not depend on those assumed exit codes (AGO-B13, AGO-B15, AGO-B16), so the table's rows hold them for the fixtures and for a later probe only.
- Tests that fail once an observed file is added and that criterion 14 asks to list with a reason, all in `plugins/tempergraph/engine/tests/test_antigravity_shapes.py`: lines 237-250 (exactly `s01` to `s11` and three assumed files), 253-261 (the closed `OBSERVED_KEYS` and `ASSUMED_KEYS`), 357-362 and 406-410 (the stderr wording of an observed file must start with one of two prefixes, and `EXIT=` takes one digit).
- `test_antigravity_stream.py` lines 18-27 drop the `EXIT=` and `STDERR first line:` lines, so a classifier test needs its own reader; line 280 asserts `summarize(...).denied == ("Bash",)`, which Open question 3 option b would change.
- Cases no criterion asks for: lines that give no event (`user_input`, `finish` steps) and no unknown line read as "no line", so a stream of only those is `no_output` (the launcher's `RawOutcome.lines` could tell them apart); events with neither `init` nor `result` are `unrecognised`; a second `result` line or lines after it; an exit code that is a boolean; a stop reason of a value `KillReason` does not hold; an ERROR result with no finished reason is `unrecognised`; an `error` object whose `type` the parser drops (`antigravity.py` lines 250-252), typed handling waiting for P-AG-7; `build_result` derives `timed_out` from the stop reason only (`session.py` lines 92-95), so a tool-reported TIMEOUT needs the later slice to set it; no `usage_limit_resets_at` is known for any shape.
- Fixtures: the three probe captures (`err_invalid_flag`, `err_bad_enum`, the plain-form unknown conversation), neutralised as the table's README asks, and the hand-written ones each behaviour's scenarios name; fixture privacy as criterion 13.
- The soft denial whose tool step ended DONE is hand-written, and criterion 3 asks its row to say it is derived from the probe findings; the table has the two statuses `observed` and `assumed, not observed` only (`fixtures/agy/README.md` lines 13-14, 39-44), so the plan names the status of that row and of the exit-code and error-line rows it adds.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/executors/session.py` (lines 34-71, 74-84, 87-107): `summarize` gives the denied names and tool calls the function reads; `process_cause` gives `no_output` to any process with no line and no stop reason (difference D); `build_result` makes `ok` false when a kind is set; `killed_by_os` needs no stop reason.
- `plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` (lines 38, 59-75, 206-211, 259-272): `KillReason`, `RawOutcome` (the exit code, `stop_reason`, `lines`) and the kill that sets the exit code.
- `plugins/tempergraph/engine/src/tempergraph/executors/claude.py` (lines 378-407, 504, 545): `classify` is the sibling the new function follows; `unknown` is already the word for an engine-side failure before launch (a binding that cannot be resolved), which the gate treats as in U3.
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 633-647, 751-775): `InfraCause`, `ErrorKind` and the `SessionResult` fields the outcome maps onto; no change is asked.
- `plugins/tempergraph/engine/src/tempergraph/improve/report_sets.py` (lines 17-26): the improve report sets are built from `get_args(ErrorKind)`, so a new word would flow there (none is added).
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 833-851, 1777-1782), `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 482-492, 513-536, 556), `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` (lines 50-101), `plugins/tempergraph/engine/src/tempergraph/run/ladder.py` (lines 25, 41-53): the gate decision the stand-ins call.
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 65-81) and `plugins/tempergraph/engine/src/tempergraph/executors/summary.py` (lines 30-41): the `antigravity` tool map and `capability_of`, which decide whether a denied name maps to a grant.
- `plugins/tempergraph/engine/tests/test_source_rules.py` (lines 20-21): the list of concrete executor modules; the plan checks that a new module in `executors/` passes the scans.

## Reading list

- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B1 to AGO-B19, EAG-B6, EAG-B14, AGO-AC1 to AGO-AC15, EAG-AC9): the behaviours the plan implements and proves
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B5, EAG-B13, EAG-B20, EAG-B23, EAG-B26 to EAG-B31, EAG-AC3): the events and unknown-line counts the function reads, and what stayed in the old spec
- `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B5, SSN-B11, SSN-AC8): the result fields and `usage_limit`
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md` (BUD-B1, BUD-B2, BUD-B8, BUD-B11, BUD-B17): what each cause and kind spends, for the gate stand-ins
- `plugins/tempergraph/docs/specs/executor-interface.spec.md` (EXI-B7): the allowance of listed exact text
- `batch-queue/tasks/ag2b-the-engine-names-the-outcome-class-of-an-agy-session-from-its-events-exit-code-and-first-stderr-line.md` (lines 13-37, 39-53, 67-71): the measured facts, the criteria and the proposed design
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 20-39, 51-60, 84-139, 209-214, 238-273): the constants block, `Reading`, the line reader and the result mapping the function sits beside
- `plugins/tempergraph/engine/src/tempergraph/executors/session.py` (lines 34-107): `summarize`, `process_cause`, `build_result`, `killed_by_os`
- `plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` (lines 38, 59-75, 206-211, 259-272): the stop reason and the exit code
- `plugins/tempergraph/engine/src/tempergraph/executors/claude.py` (lines 378-407, 504, 545): the sibling classification and the use of `unknown`
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 633-647, 751-775): the words and the result fields
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 833-851, 1777-1782): what a result becomes at the gate
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 482-492, 513-536, 556): retry, spent budget and escalation
- `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` (lines 50-101): how a denied name becomes a refusal entry
- `plugins/tempergraph/engine/src/tempergraph/run/ladder.py` (lines 25, 41-53): the held error kinds
- `plugins/tempergraph/engine/src/tempergraph/executors/summary.py` (lines 30-41): `capability_of`
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 65-81): the `antigravity` tool map
- `plugins/tempergraph/engine/src/tempergraph/api.py` (lines 158-163): the gate's defaults for `on_fail`, `on_budget_spent` and `retry_budget`
- `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (lines 29-47): `scrub` and `clip`
- `plugins/tempergraph/engine/tests/fixtures/agy/README.md` (lines 1-57): the table of shapes the run extends
- `plugins/tempergraph/engine/tests/fixtures/agy/assumed/results.jsonl` (lines 1-7): the assumed statuses, the error object and the two wordings
- `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` (lines 74-90, 212-274, 357-362, 392-410): the table test to extend and the checks that an added observed file trips
- `plugins/tempergraph/engine/tests/test_antigravity_stream.py` (lines 18-27, 280): the fixture loader that drops `EXIT=` and `STDERR` lines and the denied-name assertion
