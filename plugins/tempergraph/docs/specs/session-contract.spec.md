# Session contract

## Purpose

What the engine and every executor exchange for one session: the executor's surface, the session request and its options, the capabilities an executor declares, the session result and its usage, the normalized event stream ([ADR `normalized-session-event-stream`](../adr/normalized-session-event-stream.adr.md)), and the judgement and check result a gate reads. Executor implementations ([EXI](executor-interface.spec.md)), the gate funnel ([JDG](judge-and-verdict.spec.md), [CHK](check-contract-and-command-runs.spec.md)), the run log and observers depend on these exact names. Split from the shared contracts ([CON](contracts.spec.md)) when the specs moved to temperspec's format; the behaviour CON-B2 kept its id.

## Depends on

- `check-contract-and-command-runs.spec.md`: what a check returns (CHK-B14)
- `contracts.spec.md`: shared contracts
- `council-unit.spec.md`: council unit
- `executor-interface.spec.md`: a capability resting on an unrun probe is declared false (EXI-B25)
- `independence-guard.spec.md`: the paths a judge session is held out of (GRD-B16)
- `judge-and-verdict.spec.md`: judge and verdict
- `judge-block-place.spec.md`: the mark that the judge could not tell (JBP-B3)
- `judge-remarks.spec.md`: the remarks of an answer (RMK-B1)
- `not-decided-check-results.spec.md`: the reason of a result that is not decided (NDC-B1)
- `run-events.spec.md`: tool input summaries (EVT-B21)

## Behaviours

### SSN-B1 The executor surface

WHEN the engine uses an executor THE executor SHALL offer a constant `name` (`claude`, `agent-sdk`, `messages-api` or `antigravity`), `capabilities()`, a read-only, model-free `probe()` that reports its version and facts, `run_step(request, sink)` and `run_judge(request, views, sink)`, and neither run method SHALL raise for a session failure: failure is a field of the result.

- GIVEN a session whose CLI exits with an error WHEN `run_step` returns THEN it returns a result with `ok` false and does not raise
- GIVEN `probe()` WHEN it runs THEN no model is called and nothing is written

### SSN-B2 Session request

WHEN the engine starts a session THE engine SHALL send a request with `kind` (`step`, `retry`, `judge`, `judge_reask`, `judge_reread` ([JDG-B22](judge-and-verdict.spec.md)), `grouping`, `member`, `member_reask` or `chair`, the last three run by executors as step sessions with read-only tools, [CNL](council-unit.spec.md)), `prompt` (rendered text, delivered off argv), `workdir` (the absolute workspace path from state), `alias` (resolved, [CON-B3](contracts.spec.md)), the step's declared `tools` and `commands`, `timeout_s` and `idle_s` with their sources, `options`, and for a judge an optional `credentials_profile`.

- GIVEN a step session WHEN its process is started THEN the prompt is not on the argv
- GIVEN a council member session WHEN the executor starts it THEN it runs with read-only tools

### SSN-B3 Session options

WHEN a request carries options THE engine SHALL send only `effort` (`low`, `medium`, `high`, `xhigh` or `max`), `cost_cap_usd`, `fallback_alias` (never for a judge) and `turn_cap` (a declared `effort` is sent or named as not applied, SSN-B14, SSN-B15), and refuse at preflight with exit 2 an option outside the executor's `session_options`, except `effort`, which only warns.

- GIVEN `turn_cap` on an executor that does not declare it WHEN the run is preflighted THEN it exits 2 before spend
- GIVEN `effort: high` on an executor that does not declare `effort` WHEN the run is preflighted THEN a warning is recorded and the run starts
- GIVEN a judge with `fallback_alias` WHEN it is validated THEN it fails

### SSN-B4 Declared capabilities

WHEN an executor declares its capabilities THE executor SHALL state `binds_aliases`, `families` (alias to model family label, read by council diversity checks), the booleans `prompt_off_argv`, `streams_events`, `reports_actions`, `reports_tokens`, `reports_cost`, `enforces_step_tools`, `restricts_judge_tools`, `step_allow_rules`, `judge_mcp`, `isolates_user_config`, `fresh_session` and `hosts_authoring_surface` ([ADR `portable-authoring-surface`](../adr/portable-authoring-surface.adr.md)), `session_options`, `tool_map` (capability to its tool names) and `version` (the CLI's, or a library's plus any bundled CLI's).

- GIVEN the `antigravity` executor WHEN its capabilities are read THEN `restricts_judge_tools` is false
- GIVEN `executors` WHEN it prints an executor THEN every field of SSN-B4 is shown

### SSN-B5 Session result

WHEN a session ends THE executor SHALL return `ok`, `text` (the final answer), `session_id`, `usage`, `tool_calls` (each `{name, ok, subagent}` in call order), `timed_out`, `stalled`, `partial`, `infra_cause` (`spawn_failed`, `prompt_not_delivered`, `no_output`, `no_result`, `broken_pipe`, `connection`, `out_of_memory`, `request_timed_out`, `slow_host`, `throttled` or null), `error_kind` (`model`, `refused`, `cap_reached`, `turn_cap`, `denied`, `auth`, `unknown` or null; `refused` is a typed model refusal from a stop reason, never from text), `applied_options` and `cli_version`.

- GIVEN a session whose stream ends with no result WHEN it is returned THEN `infra_cause` is `no_result`
- GIVEN a Messages API response with `stop_reason` `refusal` WHEN it is returned THEN `error_kind` is `refused`

### SSN-B6 Usage

WHEN usage is recorded THE engine SHALL record `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `thinking_tokens`, `turns` and `peak_context_tokens` as integers or null, `by_model` (model name to partial usage), `reported_cost_usd` (never 0 when unknown) and `estimated_cost_usd` (from the engine price table), the two costs kept apart and never summed into one figure ([ADR `cost-when-executor-reports-tokens-only`](../adr/cost-when-executor-reports-tokens-only.adr.md)).

- GIVEN a session with tokens unknown WHEN it is recorded THEN the token fields are null, not 0

### CON-B2 Unknown cost

WHEN an executor reports tokens but no cost THE engine SHALL record `reported_cost_usd` as null and compute `estimated_cost_usd` from the price table.

- GIVEN `claude` reporting tokens and a cost of 0.42 WHEN recorded THEN `reported_cost_usd` is 0.42 and `estimated_cost_usd` comes from the table
- GIVEN `agent-sdk` reporting tokens and 0.40 WHEN recorded THEN `reported_cost_usd` is 0.40
- GIVEN `messages-api` or `antigravity` reporting tokens and no cost WHEN recorded THEN `reported_cost_usd` is null and `estimated_cost_usd` comes from the table
- GIVEN any executor reporting neither WHEN recorded THEN both are null

### SSN-B7 Normalized session events

WHEN an executor reads its session's stream THE executor SHALL push only these events to the sink: `session_started` (`session_id`, `model`, `cli_version`, `tools` as listed by the CLI), `model_delta` (`chars`, a count only), `tool_started` (`name`, `subagent`, `call_id`, and `input_summary`, a scrubbed one-line summary kept in local records only, [EVT-B21](run-events.spec.md)), `tool_finished` (`call_id`, `ok`, `error_kind`), `text` (`last_line`, scrubbed and clipped to 200 characters), `retrying` (`category` from the CLI's retry event), `denied` (`name` of a refused or soft-denied tool, and `call_id` when the CLI names the call, SSN-B17) and `result` (`ok`, `usage`).

- GIVEN a model reply of 5000 characters WHEN the stream is read THEN `model_delta` events carry counts and no text
- GIVEN a text line of 300 characters WHEN a `text` event is pushed THEN `last_line` holds 200 characters

### SSN-B17 One `denied` event for each refused call

WHEN a session's stream reports refused calls THE executor SHALL push one `denied` event for each refused call, two reports being of the same call when they carry the same call id.

- GIVEN a `claude` stream that reports one refused call in a `permission_denied` line and in the result's `permission_denials` WHEN it is read THEN one `denied` event is pushed
- GIVEN two refused calls of one tool, each reported both ways WHEN it is read THEN two `denied` events are pushed
- GIVEN a refused call reported only in the result's `permission_denials` WHEN it is read THEN one `denied` event is pushed

### SSN-B8 Judgement block

WHEN the engine reads a judge's answer THE engine SHALL take the last fenced JSON block as the judgement, with `criteria[]` (each `{n, id, status, evidence, place, fix, defect_in, no_change}` and an optional `unread` and `owner_unknown`, `status` one of `MET`, `PARTIAL`, `UNMET`, `N/A` or `UNVERIFIABLE`, `defect_in` an earlier artifact key, `no_change` true when the step's own output cannot fix it, `unread` true when the grade rests on a place the judge itself did not open, [JDG-B15](judge-and-verdict.spec.md), `owner_unknown` true when the judge could not tell whose artifact holds the defect, JBP-B3), `coverage` (`requirements`, `traced`, `orphans`), `gap` (something the judge needed was out of reach) with an optional `gap_unread`, `confidence` (0 to 1, anchors 0.95 verified, 0.85 checked, 0.7 partly inferred, 0.5 contested, with `source` `judge` or `engine_placeholder`), a one-line `summary` and an optional `remarks` (a list of one-line texts that are not grades, RMK-B1).

- GIVEN an answer with two fenced JSON blocks WHEN it is read THEN the second is the judgement
- GIVEN a criterion with `no_change` true WHEN the gate reads it THEN the blocker is one the step's own output cannot fix

### SSN-B9 Verdicts

WHEN a gate decides THE engine SHALL derive one verdict of `PROCEED`, `RETRY`, `BACK`, `ESCALATE` or `STOP`, and only the engine derives it ([JDG](judge-and-verdict.spec.md)).

- GIVEN a judgement that writes `"verdict": "PROCEED"` WHEN the gate reads it THEN the field is ignored and the engine derives the verdict from the criteria

### SSN-B10 Check result

WHEN a check returns THE engine SHALL read `result` (`PASS`, `MAYBE` or `FAIL`), `evidence` (bounded text), `reason` (one line, why a result `MAYBE` did not decide, NDC-B1), `environmental`, `untracked_only`, `findings` (each `{criterion, status, place, fix, message, kind}`, `status` one of `pass`, `maybe`, `fail` or `n_a`, `kind` one of `substance`, `output_contract` or `other`, the default), `facts` (at most 20 slugs to strings of at most 200 characters), and add `runs` (the check's command runs); the rules are [CHK-B14](check-contract-and-command-runs.spec.md).

- GIVEN a finding with no `kind` WHEN it is read THEN its kind is `other`

### SSN-B11 A spent usage allowance

WHEN a session ends THE executor SHALL return `usage_limit`, true only when the session ended not ok and the executor's structured facts say the account's usage allowance is spent, and `usage_limit_resets_at`, the instant that allowance resets when those facts give one and null otherwise.

- GIVEN a session that ends not ok after its executor reported a spent allowance resetting at 2026-11-22T03:10:00Z WHEN it returns THEN `usage_limit` is true and `usage_limit_resets_at` is that instant
- GIVEN a spent allowance reported with no reset instant WHEN the session returns THEN `usage_limit` is true and `usage_limit_resets_at` is null
- GIVEN a session that ends ok, or fails with no report of a spent allowance WHEN it returns THEN `usage_limit` is false and `usage_limit_resets_at` is null

### SSN-B12 An unreadable line is skipped

WHEN a line of an executor's stream cannot be read as an event THE executor SHALL push no event for it and go on reading the lines after it, never ending or failing the session for that line alone.

- GIVEN a stream whose second line is not valid JSON and whose third line is a result WHEN it is read THEN the result event is pushed and the session ends by it
- GIVEN a line whose event type the executor does not map WHEN it is read THEN no event is pushed for it and the next line is read

### SSN-B13 Cumulative usage is marked

WHEN an executor's `result` reports usage that counts a whole conversation and not the one invocation THE executor SHALL carry the figures as the CLI reports them, subtract none, and mark them with `usage_cumulative` true on the `result` event.

- GIVEN a CLI whose result for a resumed conversation counts the first call and the resumed call together WHEN the result is read THEN the figures are the CLI's own and `usage_cumulative` is true
- GIVEN a CLI whose result counts only its own invocation WHEN the result is read THEN `usage_cumulative` is not true

### SSN-B14 A judge-path session is sent its declared effort

WHEN the `claude` executor launches a session that reads as a judge (a gate's judge, its re-ask, its re-read or a reader, a judge of `evals score` or `evals replay`, the grading of an authoring seed, or a proposal judge) and the request declares an `effort` the CLI lists THE executor SHALL send that effort on the launch, the same effort the engine records for the session.

- GIVEN a gate judge that resolves to `xhigh` WHEN it and its re-ask and re-read launch THEN each launch holds `--effort xhigh`
- GIVEN a judge that declares no effort WHEN it launches THEN the launch holds no `--effort`

### SSN-B15 A declared effort that is not sent is named

WHEN a judge-path session whose request declares an effort ends THE engine SHALL write in its record (a proposal's holds them in `judge_effort`) `effort` (the declared one), `applied_options` (the options the executor sent) and, when `effort` is not among them, `effort_not_applied`, one of `unsupported_level` (the executor does not list the level), `held_for_owner` (SSN-B16) or `not_reported` (the executor reported no applied option), and never leave a declared effort out of the record without that word.

- GIVEN a judge declaring `ultra` on the `claude` executor WHEN it ends THEN its record holds `effort_not_applied` `unsupported_level` and `applied_options` empty
- GIVEN a judge that declares no effort WHEN it ends THEN its record holds none of the three fields

### SSN-B16 The loop's tool-less sessions are sent no effort

WHEN the loop starts a session with no tools (a session review, the friction judge or an artifact review) THE executor SHALL leave its declared effort out of the launch, whatever the declaration (`max` by default), so that the loop's spend rises only when the owner decides it, and the session's record SHALL name `effort_not_applied` `held_for_owner`.

- GIVEN a session review declaring `max` WHEN it launches THEN the launch holds no `--effort` and its `review_session` record holds `effort` `max` and `effort_not_applied` `held_for_owner`

### SSN-B18 An executor declares whether it holds a judge out of paths

WHEN an executor declares its capabilities THE executor SHALL state `denies_judge_paths`, true only when the launch it sends a judge session refuses every read, search and list of a path inside the state root, one made after the session starts included ([GRD-B16](independence-guard.spec.md)), and a live check of that refusal is recorded as passed for it ([EXI-B25](executor-interface.spec.md)).

- GIVEN an executor whose launch sends no such rule WHEN its capabilities are read THEN `denies_judge_paths` is false
- GIVEN `claude`, whose launch sends the rule and whose live check of GRD-B16 is recorded as passed on one version, WHEN its capabilities are read THEN `denies_judge_paths` is true, whichever version it runs on (a version not recorded is warned by GRD-B18)
- GIVEN `executors` WHEN it prints an executor THEN `denies_judge_paths` is shown

## Acceptance criteria

- SSN-AC1 (SSN-B1): A conformance fixture of every executor returns a failed result, never an exception, for each failure shape
- SSN-AC2 (SSN-B2, SSN-B3): Every session request of a fixture run holds the fields of SSN-B2, with the prompt off argv, and an undeclared option other than `effort` is refused at preflight
- SSN-AC3 (SSN-B4): Every executor's declared capabilities hold every field of SSN-B4
- SSN-AC4 (SSN-B5, SSN-B6, CON-B2): No recorded usage or cost is 0 when the executor did not report it, and the reported and estimated costs are never summed
- SSN-AC5 (SSN-B7): Every executor's recorded fixture stream normalizes to the events of SSN-B7 only, with no model text in `model_delta`
- SSN-AC6 (SSN-B8, SSN-B9): A judgement is read from the last fenced block, and the verdict comes from the engine whatever the block holds
- SSN-AC7 (SSN-B10): A check result is read with the fields of SSN-B10, and `runs` is added by the engine
- SSN-AC8 (SSN-B11): Every executor's conformance fixture returns `usage_limit` false and a null `usage_limit_resets_at` unless its stream reports a spent allowance, and a stand-in executor that reports one returns it true with the reported instant
- SSN-AC9 (SSN-B12): For each executor that reads a stream of lines, a fixture stream with a line that is not JSON and a line of an unmapped event type between its first and last lines still pushes its `result` event, and no event is pushed for either line
- SSN-AC10 (SSN-B13): A fixture result that counts a whole conversation carries `usage_cumulative` true with the CLI's figures unchanged, and a fixture result that counts one invocation carries no `usage_cumulative` true
- SSN-AC11 (SSN-B14): The launches of a fixture judge, its re-ask, its re-read and a reader on the stand-in CLI each hold the declared `--effort`, and a launch of a judge with no declared effort holds none
- SSN-AC12 (SSN-B15): A fixture gate run whose judge declares an effort writes an `agent_run` record for each judge-path session with `effort`, `applied_options` and, for an executor that reports none, `not_reported`, and a fixture judge declaring `ultra` is recorded `unsupported_level`
- SSN-AC13 (SSN-B16): The launch of a fixture session review declaring `max` holds no `--effort`, and its `review_session` record and the friction judge's `loop_judged` record name `held_for_owner`
- SSN-AC14 (SSN-B17): Fixture streams that report a refused call in both places or in the result only are read to one `denied` event for each refused call, two refused calls of one tool giving two
- SSN-AC15 (SSN-B18): Every executor's declared capabilities hold `denies_judge_paths`, false for `agent-sdk`, `messages-api` and `antigravity`, which send no such rule, true for `claude`, and `executors` prints it for each executor it lists
