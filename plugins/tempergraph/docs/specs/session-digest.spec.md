# Session digest

## Purpose

Split from [session review](session-review.spec.md) by capability, keeping its ids: the model-free pass that gives every session of a run a digest at every exit, in names and numbers only, and turns the digests into cause codes for the friction lens ([ADR `session-logs-are-read-model-free-first-and-by-a-model-only-on-a-plan`](../adr/session-logs-are-read-model-free-first-and-by-a-model-only-on-a-plan.adr.md)). It reads a session from its local logs (`raw.jsonl`, `activity.jsonl`, [LOS-B9](local-observability-store.spec.md)), whichever executor ran it. A session review plans its reading on these digests.

## Depends on

- `improvement-data.spec.md`: parameters with provenance (IMD-B23)
- `tool-surface-audit.spec.md`: refusal classes (TSA)
- `unverified-session-end.spec.md`: an unrepaired failure (SRV-B46)
- `self-improvement.spec.md`: findings filed through the loop (SIL)
- `judge-read-share.spec.md`: the judgement of a judged item (SRV-B44)
- `overview.spec.md`: a failed digest write leaves the exit code unchanged (OVR-B4)
- `session-contract.spec.md`: declared capabilities (SSN-B4) and normalized session events (SSN-B7)

## Does not own

- Which sessions a review plan reads and the reasons it skips one: `session-review.spec.md`
- A judge's changed paths and the finding for a judge that read too little of them: `judge-read-share.spec.md`
- The failure a step session ended on and the cause `unverified_end`: `unverified-session-end.spec.md`

## Behaviours

### SRV-B11 Session digest

WHEN a segment exits THE recorder SHALL write, after `run_exit` and before findings are derived, one `sessions/<session_key>/digest.json` per session of the segment from `activity.jsonl`, `meta.json` and the run log (reading `raw.jsonl` only for usage per turn, turn boundaries and the call ids of refused calls), holding no text, only names from the tool catalog and the workflow, enums, counts, sizes, durations and keyed digests of paths and targets: `schema_version`, `session_key`, `kind`, `unit`, `attempt`, `executor`, `alias`, `model`; `capture` (`full`, `activity_only` when `observe.raw = off`, `not_captured`, `pruned`); `turns`, `peak_context`, `turns_over_200k`, `tokens_before_first_write` (the context size at the first write turn) and `files_reread`; `tools{}` per capability and tool name (calls, failures, refused calls by refusal class, [TSA](tool-surface-audit.spec.md), total duration); `declared_unused[]` and `undeclared_used[]`; `skills[]` and `subagents{}` (calls by type with count and token share); `repeats[]` (runs of K or more identical tool, target digest and error class calls, with first and last turn); `idle_spans[]` (N or more minutes with tokens spent and no workspace write); the counts `shell_for_files`, `cd_before_git` and `outside_workspace`; for a judge `reads[]` (digests of the paths it opened) with `changed_total`, the number of paths in its judge's changed paths, and `changed_read`, how many of them it opened (SRV-B34 to SRV-B43); `end` (`ok`, `timed_out`, `stalled`, `partial`, and for a timeout `timeout_shape` `hung` when one call was open past half the limit, `slow_host` when tool share is at least 60 % with many calls, `model_silent` when no tool is open and the last event is older than the idle limit, or `mixed`); `ended_on_failure` ([SRV-B46](unverified-session-end.spec.md)); and for a retry `prior_overlap`, the share of attempt n−1's commands and changed paths repeated; K (3), N (10 minutes) and the shares being parameters with provenance `default_no_data` ([IMD-B23](improvement-data.spec.md)).

- GIVEN a digest of a canary session WHEN read THEN it holds no canary string and no path in clear

### SRV-B65 Turns and tool calls of a session on any executor that streams events

WHEN a digest is built for a session whose raw stream is kept, whichever executor ran it ([SSN-B4](session-contract.spec.md)), THE recorder SHALL take the session's turns and tool calls from its raw stream and, when that stream gives no turn, from the events the run mapped from it into the activity journal ([SSN-B7](session-contract.spec.md)).

- GIVEN a session whose raw stream gives three turns and whose journal holds two text events WHEN digested THEN `turns` is 3
- GIVEN a session whose raw stream holds lines that give no turn and whose journal holds a text event and two calls of one tool WHEN digested THEN `tools{}` holds that tool with 2 calls, `turns` is at least 1 and `capture` is `full`
- GIVEN a session whose raw stream holds lines that give no turn and whose journal holds no text event and no call WHEN digested THEN `turns` is 0, `tools{}` is empty and `capture` is `full`

### SRV-B56 One refused call is one refusal

WHEN a digest, or a view that shows one, gives the refused calls of a session THE engine SHALL count each call once, two `denied` events of the activity journal being one call when the session's raw stream gives their reports the same call id.

- GIVEN two `denied` events for one refused call whose raw stream gives both reports one call id WHEN its refusals are counted THEN they count 1
- GIVEN two refused calls of one tool, each reported twice WHEN counted THEN they count 2
- GIVEN such a session with no raw stream kept WHEN counted THEN its events count as they stand

### SRV-B1 Digest on every exit, no model

WHEN recording runs at any run exit in either mode THE recorder SHALL give every session of the segment a `digest.json` with no model call, and when a digest write fails derive findings without its causes and leave the exit code unchanged (OVR-B4).

- GIVEN a failing digest write WHEN findings are derived THEN they lack its causes and the exit code is unchanged

### SRV-B12 Digest causes

WHEN findings are derived THE engine SHALL add from digest fields only: `tool_repeat` (a `repeats[]` entry of failed calls in a step session; fault, workflow); `idle_burn` (an `idle_spans[]` entry; fault, workflow); `shell_for_files` (at least 3 on a step that declares file tools; fault, workflow); `context_bloat` (`turns_over_200k` at least 1, or `peak_context` above the version's p90 for the unit; fault, workflow); `declared_unused:<name>` (a declared skill or subagent type never called on any attempt of the unit in 5 runs of one version; designed, workflow, filed only by the proposer's pattern); `subagent_heavy` (subagents carry over half the session's tokens; designed, recorded); `timeout:<shape>` (fault, workflow, or infra on the host side for `slow_host`); `judge_unread_pass` (the last judgement of the judged unit, of the judged item for a map (SRV-B44](judge-read-share.spec.md)), in the segment passed every blocker with `changed_read = 0` while `changed_total > 0`; fault, workflow); `retry_same_path` (a retry with `prior_overlap` at least 0.8 after a judge send-back; fault, workflow) and `unverified_end` (SRV-B47), each filing through [SIL](self-improvement.spec.md) like any cause and carrying no text.

- GIVEN a judge that passed every blocker having opened none of the changed paths WHEN findings are derived THEN they carry `judge_unread_pass`

### SRV-B2 Repeats become a cause

WHEN the digest runs on a step session that called one tool on one target K or more times in a row (SRV-B11) THE recorder SHALL write one `repeats[]` entry, and the unit's findings SHALL carry `tool_repeat` only when those calls failed.

- GIVEN four identical failing calls WHEN digested THEN `repeats[]` has one entry and the cause is `tool_repeat`
- GIVEN four edits of one file, none failing WHEN digested THEN `repeats[]` has one entry and no finding carries `tool_repeat`

## Acceptance criteria

- SRV-AC1 (SRV-B11, SRV-B12, SRV-B1, SRV-B2): Fixture sessions reproduce every digest cause and give no `tool_repeat` for repeated calls that did not fail, and the digest of a canary session holds no canary string and no path in clear
- SRV-AC65 (SRV-B56): A digest of a fixture session whose journal holds two `denied` events for one refused call, and whose raw stream gives both the same call id, counts one refusal, and the same session with no raw stream counts two
- SRV-AC67 (SRV-B65): The digest of a fixture session whose raw stream holds lines that give no turn and whose journal holds a text event and calls of two tools has each tool with its call count, at least one turn and `capture` `full`, and the digest of a fixture session whose raw stream gives three turns and whose journal holds two text events has `turns` 3
