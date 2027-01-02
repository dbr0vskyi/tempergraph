# An antigravity session that ends on the tool's quota error is a usage-limit pause, with the reset the tool gives

Ready (2027-01-01), stream B (`agy`), ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names none. Small size, one run, target 15 USD.

Start note (operator, written by an agent; no decision of the owner is quoted except: on 2026-12-31 the owner asked that the engine issues observed and confirmed be fixed; on 2026-12-24 that one stream of work run on `agy` with Gemini models). Issue #765. Evidence, observed on 2027-01-01 with `agy` 1.6.7, model `gemini-4-neon-medium`, thread `temperspec/rd1`, items G4 and U4 of `read_gap`: the engine recorded each session as `ok` false, `usage_limit` false, `error_kind` `unknown`, and the gate retried at once, so both items spent their retry budget (the retries ended in about 3 seconds each) and the thread paused with `retry_budget`. On `claude` the same event is a usage-limit pause that takes no decision. `executors/antigravity.py` holds `WORDING_QUOTA = "quota exceeded"` (AGO-B18, marked assumed), a wording the tool does not print.

What the tool printed (ids replaced by `<id>`; the reset differs per session):

- the last stream event: `{"event":"result","result":{"conversation_id":"<id>","status":"ERROR","response":"","error":"Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 1h19m46s.","duration_seconds":3.209971744,"num_turns":1,"usage":{"input_tokens":0,"output_tokens":0,"thinking_tokens":0,"cache_read_tokens":0,"total_tokens":0},"finished_reason":"error"}}`, after a `step_update` of `step_type` `error_message`;
- on stderr, a first line `error: Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 1h19m46s.` (one session printed it with `Error:`, capital E), then a line `AGY_ERROR: {"short_error":"RESOURCE_EXHAUSTED (code 429): Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 1h19m46s.","status":"RESOURCE_EXHAUSTED","error_code":429,"code_kind":"http","retryable":true,"error_id":"<id>"}`.
- The first session of G4 had worked for 532 seconds before the same error ended it (a non-empty `response`, non-zero usage): the quota can end a session part-way through.

Known to bear on it, read before the plan: #765, #338, #87, #762; `executor-antigravity-outcome.spec.md` (AGO-B3, AGO-B18, AGO-B19 and the rows it keeps), the session contract's usage-limit fields (SSN-B11) and how the Claude executor fills them, the usage-limit pause (how a run pauses on a usage limit and what it records and prints); `executors/antigravity.py`; `tests/fixtures/agy/README.md` (the observed and assumed rows).

## Acceptance criteria

1. An antigravity session that ends with the tool's quota error, read from the structured error line (`status` `RESOURCE_EXHAUSTED` or `error_code` 429) with the wording of the result's `error` as a second sign, is given `usage_limit` true and the class `allowance_spent`, whether it ended at once or part-way through.
2. The reset the tool gives (`Resets in <h>h<m>m<s>s`) is carried as the usage limit's reset instant, counted from the session's end; a quota error without a readable reset keeps a null reset instant.
3. The run then pauses as on a usage limit on `claude`: no retry of the item is spent, no decision is needed to continue, and the pause names the reset.
4. An `AGY_ERROR` line of another status or code keeps the class it has today; a stderr first line read for other wordings is matched whatever the case of its `error:` prefix.
5. AGO-B18 and the fixtures' table state the observed wording and fields with the tool version they were seen on (1.6.7), in place of the assumed wording.
6. Tests, model-free, on recorded fixtures built from the lines above (ids replaced), each failing at the base: an at-once quota end; a part-way quota end; a quota end without a readable reset; an unrelated `AGY_ERROR`; the pause of criterion 3 with no retry spent.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user: a run on Antigravity that reaches its quota now waits for the reset instead of spending its retries; line within 25 words.

Verify: the repository's declared commands for the engine, each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check src tests`; `mypy` on the changed source files.

## Out of scope

Live probes of `agy` (#87), other wordings marked assumed (sign-in, timeout, stop), what the operator does after the reset, quota use across runs.

Must not run beside: nothing known. `ob1` (queued, stream A) changes `run/outside.py`; `op2` (live) changes resume, stop and run settings; if this run must change the pause code they touch, it says so in the plan.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/executors/antigravity.py`, its tests and `tests/fixtures/agy/`, `../docs/specs/executor-antigravity-outcome.spec.md`, the changelog file.
