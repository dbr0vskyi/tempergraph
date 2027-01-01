# Antigravity session outcome

## Purpose

The outcome of one `agy` session, named from the session's events and its unread lines, the process's exit code, the first line the process wrote to its error output, the structured error line of that output, the instant the process ended and, when the engine stopped the process, why: whether the session succeeded, which counter a failure spends ([BUD-B1](budgets-and-failures.spec.md)) and one class word of a closed list. The outcome depends on those facts alone. A shape of output that a probe of `agy` observed is a rule here; a shape no probe observed is marked assumed. A `result` line is the stream's `result` line or the plain output of one call ([EAG-B23](executor-antigravity.spec.md)), an error result is a `result` line of the status ERROR and the finished reason `error` that comes with exit code 1, and the structured error line is the first line of the error output that begins with `AGY_ERROR:` and holds a JSON object after it, of which only `status` and `error_code` are read. A tool step's DONE state shows only that the tool reported no error, not that the action ran: whether a write happened is read from the workspace, never from a step's state. Split from [executor-antigravity](executor-antigravity.spec.md) by capability, keeping the ids of EAG-B6 and EAG-B14; a session that ends on a spent usage allowance is read in [executor-antigravity-usage-limit](executor-antigravity-usage-limit.spec.md).

## Depends on

- `executor-antigravity.spec.md`: the events and unknown lines the stream gives (EAG-B26, EAG-B27, EAG-B28) and their scrubbing (EAG-B31)
- `executor-antigravity-admission.spec.md`: the comparison of the workspace around a session (EAD-B14)
- `executor-interface.spec.md`: a cause read from structured facts and listed exact text (EXI-B7)
- `executor-antigravity-usage-limit.spec.md`: the outcome of a session that ends on a spent usage allowance (AGO-B18)
- `session-contract.spec.md`: the fields of a session result (SSN-B5)
- `budgets-and-failures.spec.md`: what each cause and kind spends (BUD-B1, BUD-B8), what escalates at once (BUD-B11), what does not (BUD-B18) and a usage limit (BUD-B17)
- `run-settings-and-overrides.spec.md`: the escalation for tool access (RST-B29)
- Outside: the `agy` command-line tool, whose output and exit codes are the facts read

## Does not own

- The lines of the stream, the events they give and the unknown-line counts: `executor-antigravity.spec.md`
- Which counter each cause and kind spends and when the gate pauses: `budgets-and-failures.spec.md`
- The words of `infra_cause` and `error_kind` and the fields of a session result: `session-contract.spec.md`
- A session that ends on a spent usage allowance, and the reset instant it gives: `executor-antigravity-usage-limit.spec.md`

## Behaviours

### AGO-B1 The outcome of a session

WHEN the executor is given the events and unknown-line counts of one `agy` session, the exit code (none when it is not an integer), the first line of the error output, its structured error line, the instant the process ended and the reason the engine stopped the process, each of the last five possibly none, THE executor SHALL give one outcome of `ok`, `infra_cause`, `error_kind`, `partial`, `timed_out`, `usage_limit` with its reset instant, the denied names and one class word.

- GIVEN an `init` line, a SUCCESS `result` line, exit code 0 and no error line WHEN the outcome is given THEN `ok` is true, `infra_cause` and `error_kind` are null and `usage_limit` is false
- GIVEN an `init` line, no `result` line, no exit code and no stop by the engine WHEN the outcome is given THEN `ok` is false and `infra_cause` is `no_result`

### AGO-B2 What an outcome carries of its inputs

WHEN an outcome is given THE executor SHALL carry in it the exit code, the status of the `result` line (null when the stream holds none) and the first error line, scrubbed as [EAG-B31](executor-antigravity.spec.md) says and clipped to 200 characters.

- GIVEN an error line of 5,000 characters that holds an API key WHEN the outcome is given THEN its line holds no key and at most 200 characters
- GIVEN a stream with no `result` line WHEN the outcome is given THEN its status is null

### AGO-B3 The class words

WHEN an outcome is given THE executor SHALL give it the class word that the behaviours of this spec and AGO-B18 give for its shape, one of `success`, `tool_failed`, `rule_denied`, `soft_denial`, `unknown_conversation`, `unknown_model`, `unlisted_error`, `sign_in_expired`, `allowance_spent`, `invalid_invocation`, `not_stream_output`, `no_result`, `no_output`, `engine_stop`, `tool_stop`, `tool_timeout`, `workspace_changed` and `unrecognised`, and no other word.

- GIVEN a SUCCESS `result` line, exit code 0 and a `denied` event WHEN the outcome is given THEN its class word is `soft_denial` and not `success`
- GIVEN an exit code and a status that no behaviour of this spec names together WHEN the outcome is given THEN its class word is `unrecognised`

### AGO-B4 Every input gets an outcome

WHEN any input is given, among them an exit code that is not an integer, an error line of more than 1 MB or of bytes that are not valid UTF-8, and a stream of no event, THE executor SHALL give an outcome and raise nothing.

- GIVEN the exit code `"0"` as text and a SUCCESS `result` line WHEN the outcome is given THEN an outcome with no exit code and the class `unrecognised` is given
- GIVEN an error line of 2 MB WHEN the outcome is given THEN an outcome is given and its line holds at most 200 characters

### AGO-B5 The first error line decides no mark

WHEN two sessions differ only in the first line of their error output, a line that is not the structured error line, THE executor SHALL give outcomes whose `ok`, `infra_cause`, `error_kind`, `partial`, `timed_out` and `usage_limit` are the same.

- GIVEN exit code 0, a SUCCESS `result` line and no `denied` event, once with a notice that a permission was refused as the error line and once with no error line WHEN the outcomes are given THEN both are `ok` true
- GIVEN exit code 0, a SUCCESS `result` line and a `denied` event, once with that notice and once with no error line WHEN the outcomes are given THEN both are `ok` false with `error_kind` `denied`
- GIVEN a result that ends on a spent usage allowance as AGO-B18 reads it, once with `error: Individual quota reached.` as the first error line and once with none WHEN the outcomes are given THEN both have `usage_limit` true

### AGO-B6 A clean success

WHEN the exit code is 0, the `result` line has the status SUCCESS and the events include no `denied` event and no failed tool call THE executor SHALL give `ok` true, no infra cause, no error kind, no usage limit and the class `success`.

- GIVEN exit code 0, a SUCCESS `result` line and tool calls that all ended DONE WHEN the outcome is given THEN `ok` is true and the class is `success`
- GIVEN the same stream and one line of a step type the executor does not know ([EAG-B28](executor-antigravity.spec.md)) WHEN the outcome is given THEN `ok` is true and the class is `success`

### EAG-B6 Soft denial is not success

WHEN a session exits 0 with the status SUCCESS and its events include `denied` events ([EAG-B26](executor-antigravity.spec.md), [EAG-B5](executor-antigravity.spec.md)), as `agy` 1.6.0 reports a call it refused for want of a permission in the denied actions of its result, THE executor SHALL give `ok` false, `error_kind` `denied`, the denied names and the class `soft_denial`, never marking the step clean by the exit code alone.

- GIVEN exit code 0, a SUCCESS `result` line that lists one denied action and a tool step that ended in ERROR WHEN the outcome is given THEN `ok` is false, `error_kind` is `denied`, one denied name is given and the class is `soft_denial`
- GIVEN the same result and a tool step that ended DONE WHEN the outcome is given THEN the outcome is the same
- GIVEN exit code 0 and a SUCCESS `result` line that lists no denied action WHEN the outcome is given THEN `ok` is true

### AGO-B7 A failed tool call does not fail a session that succeeded

WHEN the exit code is 0, the `result` line has the status SUCCESS, the events include no `denied` event and a tool call ended in ERROR THE executor SHALL give `ok` true and the class `tool_failed`, with the tool name and the error type of each failed call as the tool reported them and no text of any message read ([EAG-B20](executor-antigravity.spec.md)), except as AGO-B20 says.

- GIVEN exit code 0, a SUCCESS `result` line and a write call that ended in ERROR with the error type `TOOL_ERROR` WHEN the outcome is given THEN `ok` is true, the class is `tool_failed` and the outcome holds the call's tool name and the type `TOOL_ERROR`
- GIVEN the same stream with another message in the call's error WHEN the outcome is given THEN the outcome is the same
- GIVEN the same stream with a message that names a deny rule and declared capabilities that hold `write` WHEN the outcome is given THEN the class is `tool_failed`

### EAG-B14 Failure classification

WHEN an `agy` session fails THE executor SHALL classify a raised spawn as `spawn_failed`, a broken pipe on the user event as `broken_pipe`, a stream of no line as `no_output`, an `init` line with no `result` line as `no_result`, and an error result, whose `error` `agy` gives as a plain string with no typed error field on 1.5.15 and 1.6.0, and with no `init` line before it on 1.6.0, as `ok` false with `error_kind = model`, except as AGO-B11, AGO-B13 and AGO-B17 say.

- GIVEN an `init` line and no `result` line before exit and no stop by the engine WHEN classified THEN `infra_cause` is `no_result`
- GIVEN no line on the stream and exit code 1 WHEN classified THEN `infra_cause` is `no_output`
- GIVEN an error result with no `init` line before it WHEN classified THEN `error_kind` is `model` and `infra_cause` is null

### AGO-B8 An error result about an unknown conversation

WHEN the first line of the text of an error result equals as a whole `conversation "<id>" not found`, any text without a line break standing for `<id>`, THE executor SHALL give the class `unknown_conversation`, a label read from listed exact text as [EXI-B7](executor-interface.spec.md) allows, and leave the marks of EAG-B14 as they are.

- GIVEN an error result whose text is `conversation "c1" not found` WHEN the outcome is given THEN the class is `unknown_conversation`, `ok` is false and `error_kind` is `model`
- GIVEN an error result whose text is `conversation "c1" not found here` WHEN the outcome is given THEN the class is `unlisted_error`

### AGO-B9 An error result about an unknown model

WHEN the first line of the text of an error result equals as a whole `invalid model selection (--model "<name>" --effort "<level>"): model <name> is not recognized as a known model or custom model in settings`, any text without a line break standing for `<name>` and for `<level>`, THE executor SHALL give the class `unknown_model` and leave the marks of EAG-B14 as they are.

- GIVEN an error result whose text has several lines and whose first line is that wording WHEN the outcome is given THEN the class is `unknown_model`, `ok` is false and `error_kind` is `model`
- GIVEN an error result whose first line is that wording with its last word changed WHEN the outcome is given THEN the class is `unlisted_error`

### AGO-B10 An error result of another text

WHEN the first line of the text of an error result, or an error result with no text, is none of the wordings of AGO-B8, AGO-B9 and AGO-B17 and is no spent usage allowance ([AGO-B18](executor-antigravity-usage-limit.spec.md)) THE executor SHALL give the class `unlisted_error` and leave the marks of EAG-B14 as they are.

- GIVEN an error result whose text is none of the listed wordings WHEN the outcome is given THEN the class is `unlisted_error`, `ok` is false and `error_kind` is `model`
- GIVEN the same result with its error given as an object that holds the text as its message WHEN the outcome is given THEN the outcome is the same

### AGO-B11 A refused invocation

WHEN the exit code is 2, the stream holds no line and the first error line equals as a whole (AGO-B23) `flags provided but not defined: -<flag>`, any text without a line break standing for `<flag>`, THE executor SHALL give `ok` false, no infra cause, `error_kind` `unknown` and the class `invalid_invocation`, and not the `no_output` of the empty stream.

- GIVEN exit code 2, no line on the stream and the error line `flags provided but not defined: -x` WHEN the outcome is given THEN the class is `invalid_invocation`, `ok` is false, `error_kind` is `unknown` and `infra_cause` is null
- GIVEN exit code 2, no line on the stream and no error line WHEN the outcome is given THEN the class is `unrecognised`
- GIVEN exit code 1, no line on the stream and that error line WHEN the outcome is given THEN `infra_cause` is `no_output`

### AGO-B12 Output in an unknown format

WHEN the exit code is 0 and the stream holds at least one line, each of them not valid JSON ([EAG-B27](executor-antigravity.spec.md)), THE executor SHALL give `ok` false, no infra cause, `error_kind` `unknown` and the class `not_stream_output`, and not the `no_result` of a stream with no `result` line.

- GIVEN exit code 0 and one line of text that is not JSON WHEN the outcome is given THEN the class is `not_stream_output`, `ok` is false and `infra_cause` is null
- GIVEN exit code 0, an `init` line, one line of text that is not JSON and no `result` line WHEN the outcome is given THEN `infra_cause` is `no_result`

### AGO-B13 A process the engine stopped

WHEN the engine stopped the process and the stream holds no `result` line THE executor SHALL give `ok` false, no infra cause, no error kind and the class `engine_stop`, whatever the exit code and the lines, the stop itself being carried by `timed_out`, `stalled` and `partial` of the session's result ([SSN-B5](session-contract.spec.md)).

- GIVEN an `init` line, no `result` line, exit code 137 and a stop for a timeout WHEN the outcome is given THEN the class is `engine_stop` and `infra_cause` is null
- GIVEN the same lines and exit code and no stop by the engine WHEN the outcome is given THEN `infra_cause` is `no_result`

### AGO-B14 A combination no behaviour names

WHEN the stream, the exit code and the status of the `result` line fit no other behaviour of this spec or of AGO-B18 THE executor SHALL give `ok` false, no infra cause, `error_kind` `unknown` and the class `unrecognised`.

- GIVEN exit code 0 and a result of status ERROR WHEN the outcome is given THEN the class is `unrecognised`, `ok` is false and `error_kind` is `unknown`
- GIVEN exit code 1 and a result of status SUCCESS WHEN the outcome is given THEN the class is `unrecognised`
- GIVEN exit code 0 and a result of a status `agy` has not been seen to report WHEN the outcome is given THEN the class is `unrecognised` and the outcome carries the exit code, the status and the error line

### AGO-B15 A timeout the tool reports

WHEN the `result` line has the status `TIMEOUT`, an assumed shape (AGO-B19), THE executor SHALL give `ok` false, `timed_out` true, no error kind and the class `tool_timeout`, whatever the exit code.

- GIVEN a result of status `TIMEOUT` and exit code 1 WHEN the outcome is given THEN `ok` is false, `timed_out` is true and the class is `tool_timeout`
- GIVEN the same result and exit code 0 WHEN the outcome is given THEN the outcome is the same

### AGO-B16 A stop the tool reports

WHEN the `result` line has the status `CANCELED`, `CANCELLED` or `INTERRUPTED`, an assumed shape (AGO-B19), THE executor SHALL give `ok` false, `partial` true, `error_kind` `unknown` and the class `tool_stop`, whatever the exit code.

- GIVEN a result of status `INTERRUPTED` and exit code 1 WHEN the outcome is given THEN `ok` is false, `partial` is true, `error_kind` is `unknown` and the class is `tool_stop`
- GIVEN a result of status `CANCELLED` and exit code 0 WHEN the outcome is given THEN the outcome is the same

### AGO-B17 An expired sign-in

WHEN the first line of the text of an error result equals as a whole `authentication required: not signed in`, an assumed wording (AGO-B19) that no probe saw, THE executor SHALL give `ok` false, `error_kind` `auth` in place of `model`, no infra cause and the class `sign_in_expired`.

- GIVEN an error result with that text WHEN the outcome is given THEN `error_kind` is `auth` and the class is `sign_in_expired`
- GIVEN that text and exit code 0 WHEN the outcome is given THEN the class is `unrecognised`

### AGO-B19 Assumed outcomes are marked

WHEN the class of an outcome is `tool_timeout`, `tool_stop` or `sign_in_expired`, the classes whose status or wording no probe of `agy` has observed, THE executor SHALL mark the outcome as assumed and mark no other outcome.

- GIVEN a result of status `TIMEOUT` WHEN the outcome is given THEN the outcome is marked assumed
- GIVEN a SUCCESS `result` line and exit code 0 WHEN the outcome is given THEN the outcome is not marked assumed
- GIVEN a result that ends on a spent usage allowance as AGO-B18 reads it WHEN the outcome is given THEN the outcome is not marked assumed

### AGO-B20 A failed call of an undeclared tool

WHEN the capabilities a session declared are given, the exit code is 0, the `result` line has the status SUCCESS, the events include no `denied` event and a tool call of a capability outside the declared ones ended in ERROR THE executor SHALL give `ok` true and the class `rule_denied`, with the tool name of EAG-B19 of each such call as a denied name, the tool name and error type of each failed call as the tool reported them and no text of any message read.

- GIVEN exit code 0, a SUCCESS `result` line with no `denied` event, a write call that ended in ERROR with the error type `TOOL_ERROR` and the declared capabilities `read` and `shell` WHEN the outcome is given THEN `ok` is true, the class is `rule_denied` and the denied names hold the tool name of the write call
- GIVEN the same stream and declared capabilities that hold `write` WHEN the outcome is given THEN the class is `tool_failed` and no denied name is given
- GIVEN the same stream and no declared capabilities given WHEN the outcome is given THEN the class is `tool_failed`

### AGO-B21 The class does not say whether an action ran

WHEN an outcome is `rule_denied`, `tool_failed` or `soft_denial` THE executor SHALL give the class from the declared capabilities, the events and the error type alone, so that a call a deny rule refused and a call that failed for another cause look alike when no message text is read, and the state of a tool step stands for no claim that an action ran or did not; only the files of the workspace tell whether a write happened.

- GIVEN two write calls that ended in ERROR with the same error type, one refused by a deny rule and one failed for another cause, and declared capabilities without `write` WHEN the outcomes are given THEN both are `rule_denied` and equal
- GIVEN a soft denial whose tool step ended DONE and the same one that ended ERROR WHEN the outcomes are given THEN both are `soft_denial` with the same `ok`, error kind and denied names

### AGO-B22 A read-only session that changed the workspace

WHEN the executor is given, besides the facts of AGO-B1, that the workspace of a read-only step's session differed between its start and its end ([EAD-B14](executor-antigravity-admission.spec.md)) THE executor SHALL give `ok` false, no infra cause, `error_kind` `unknown` and the class `workspace_changed`, whatever the stream and the exit code say, and leave `partial`, `timed_out`, `usage_limit` and the denied names as the other behaviours give them.

- GIVEN exit code 0, a SUCCESS `result` line and a difference of the workspace WHEN the outcome is given THEN `ok` is false, `error_kind` is `unknown` and the class is `workspace_changed`, not `success`
- GIVEN a stop by the engine for a timeout and a difference of the workspace WHEN the outcome is given THEN the class is `workspace_changed` and `timed_out` is true
- GIVEN exit code 0, a SUCCESS `result` line and no difference of the workspace WHEN the outcome is given THEN `ok` is true and the class is `success`

### AGO-B23 A first error line is matched whatever the case of its prefix

WHEN the first line of the error output is compared with a wording of this spec THE executor SHALL leave an opening `error: ` of any letter case out of both before it compares them.

- GIVEN exit code 2, no line on the stream and the error line `Error: flags provided but not defined: -x` WHEN the outcome is given THEN the class is `invalid_invocation`
- GIVEN the same session and the error line `error: flags provided but not defined: -x` WHEN the outcome is given THEN the class is `invalid_invocation`
- GIVEN the same session and the error line `notice: flags provided but not defined: -x` WHEN the outcome is given THEN the class is `unrecognised`

## Acceptance criteria

- AGO-AC1 (AGO-B1, AGO-B2, AGO-B3): Every observed fixture stream, read by the executor and given with its recorded exit code, first error line and structured error line, gets one outcome that holds the fields of AGO-B1 and AGO-B2 and one class word of AGO-B3
- AGO-AC2 (AGO-B4): An exit code that is not an integer, an error line of 2 MB, an error line of bytes that are not valid UTF-8 and a stream of no event each give an outcome and raise nothing
- AGO-AC3 (AGO-B5): Each observed fixture stream, given once with its recorded first error line and once with none, its recorded structured error line given both times, has the same `ok`, `infra_cause`, `error_kind`, `partial`, `timed_out` and `usage_limit` both times
- AGO-AC4 (AGO-B6): The observed one-shot, read, write, shell and structured-output sessions are each named `success` with `ok` true and no infra cause, error kind or usage limit
- AGO-AC5 (EAG-B6): A session result built from the soft-denial outcome and given to the gate's decision pauses the attempt with cause `tool_access`, spends no retry and no infra try and is not rerun after a backoff (BUD-B11, BUD-B1)
- AGO-AC6 (AGO-B7): The observed session whose write call ended in ERROR and a hand-written one with another message are each named `tool_failed` with `ok` true and the failed call's tool name and error type, and the two outcomes are the same
- AGO-AC7 (EAG-B14, AGO-B8, AGO-B9, AGO-B10): The observed unknown-conversation and unknown-model results are named `unknown_conversation` and `unknown_model`, a plain-form error result and one whose text is none of the listed wordings are named `unlisted_error`, each has `ok` false, `error_kind` `model` and no infra cause, the `error` of each observed error result is a plain string with no typed error field, and a credential planted in each text is scrubbed in every field of its outcome
- AGO-AC8 (AGO-B11): A hand-written session of no line, exit code 2 and the error line `flags provided but not defined: -x` is named `invalid_invocation` with `ok` false, `error_kind` `unknown` and no infra cause, and the same session with exit code 1 is named `no_output`
- AGO-AC9 (AGO-B12): A hand-written session of one line of text that is not JSON and exit code 0 is named `not_stream_output`, is not `ok` and has no infra cause
- AGO-AC10 (EAG-B14, AGO-B13): The observed session of an `init` line and no result is named `no_result`, a hand-written session of no line and exit code 1 is named `no_output`, and the same `init` line with a stop by the engine is named `engine_stop` with no infra cause
- AGO-AC11 (AGO-B14): A hand-written session for each scenario of AGO-B14 is named `unrecognised` with `ok` false and `error_kind` `unknown`, and carries its exit code, status and error line
- AGO-AC12 (AGO-B11, AGO-B12, AGO-B14): With the gate's default settings, a session result built from an outcome of the class `invalid_invocation`, `not_stream_output` or `unrecognised` and given to the gate's decision is not accepted, spends no infra try, is rerun at most as often as the retry budget allows and then asks a person (BUD-B8)
- AGO-AC13 (AGO-B15, AGO-B16, AGO-B17, AGO-B19): Hand-written results of the statuses `TIMEOUT`, `CANCELED`, `CANCELLED` and `INTERRUPTED` and of the wording `authentication required: not signed in` are each named with the class and marks of their behaviour and marked assumed, the table of shapes names the fixture file that holds each of them, and no observed fixture is marked assumed
- AGO-AC14 (AGO-B17, AGO-B18): A session result built from the `sign_in_expired` outcome and given to the gate's decision escalates at once and spends no counter (BUD-B11), and one built from the `allowance_spent` outcome spends no retry and no infra try and is not rerun (BUD-B17)
- AGO-AC15 (AGO-B3, AGO-B19, AGO-B23): The table of `agy` shapes kept with the fixtures names every exit code and first error line that a fixture file holds, comparing a line with a row's wording as AGO-B23 says, names a fixture line for each row marked observed, marks a row assumed only for a shape that no observed fixture shows, names for each row marked assumed its fixture file or the word `hand-written` ([EAG-B35](executor-antigravity.spec.md)), and holds a row for each class word of AGO-B3
- AGO-AC16 (EAG-B6): The observed soft denial and a hand-written one whose tool step ended DONE are each named `soft_denial` with `ok` false, `error_kind` `denied` and one denied name, and the notice on the error line is carried scrubbed and clipped
- AGO-AC17 (AGO-B20, AGO-B7): The observed session whose write call ended in ERROR, given declared capabilities without `write`, and a hand-written one with another message are each named `rule_denied` with `ok` true, the tool name of the write in the denied names and the error type kept, and the two outcomes are the same; the same session given capabilities that hold `write`, given none, or whose failed call stands for no capability is named `tool_failed`
- AGO-AC18 (AGO-B20): A session result built from the `rule_denied` outcome and given to the gate's decision is not paused while it is ok and unblocked, and pauses the attempt with cause `tool_access`, offering the grant of `write`, when it is blocked or not ok, spending no retry and no infra try (RST-B29, BUD-B11, BUD-B18, BUD-B1)
- AGO-AC19 (AGO-B21): A write call refused by the observed deny rule and a hand-written one with the same error type and another message are given the same outcome, and the observed soft denial and one whose tool step ended DONE are each named `soft_denial` with the same `ok`, error kind and denied names
- AGO-AC20 (AGO-B22): A stand-in session that exits 0 with a SUCCESS result after a file of the workspace changed is named `workspace_changed` with `ok` false and `error_kind` `unknown`, one stopped by the engine after such a change keeps `timed_out` true, and the same session with no change is named `success`
- AGO-AC21 (AGO-B23, AGO-B11): A hand-written session of no line and exit code 2 whose error line is `flags provided but not defined: -x`, with the prefix `error: `, `Error: ` or `ERROR: ` before it or with none, is named `invalid_invocation`, and the same session with the prefix `notice: ` is named `unrecognised`
