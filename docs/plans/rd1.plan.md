---
task: rd1
complexity: simple
status: completed
specs: [plugins/tempergraph/docs/specs/session-digest.spec.md, plugins/tempergraph/docs/specs/session-review.spec.md]
---

# Plan: the session review reads the turns of a session on any registered executor

## 0. Hand-off

- Triage note: `docs/tasks/rd1.triage.md`
- Hand-off: `docs/tasks/rd1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/session-digest.spec.md` (SRV-B11, SRV-B65, SRV-AC67), `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B15, SRV-B66, SRV-B67, SRV-B68, SRV-AC68 to SRV-AC70). Code read: `improve/digest.py`, `improve/review.py`, `cli/improve_review.py`, `executors/antigravity.py` (lines 96-130, 185-229), `run/log.py` (lines 455-491), `tests/test_session_review.py`, `tests/fixtures/agy/observed/s02-read-file.jsonl`, `data/changelog/0.14.0.json`. Extra files opened beyond the hand-off's list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands; the changelog folder is bookkeeping, not a regeneration output, so the changelog note has a row), `run/log.py` (the journal row shape, `ev` plus the event's data, which the new test builds from the fixture), `tests/test_release_content.py` (its check of the change notes).
- Why this design: the digest already keeps the events the run mapped in `activity.jsonl`, so the fix is in `turns()`: a raw stream that gives no turn falls back to the journal, and no executor's line shape is read by generic code (SRV-B65). The two plans share one helper for a session with no turn, so the `full` plan and the `signals` plan cannot drift apart (SRV-B66, SRV-B67), and the verb prints the field the record already carries (SRV-B68). The spec edits were made by discovery; this plan edits no spec.
- The plan adds no spec row: the specs of this run already hold SRV-B65 to SRV-B68 and SRV-AC67 to SRV-AC70 and stay under their budgets (`tests/test_spec_budget.py` and `tests/test_spec_form.py` run in the verification).
- Left to the plan, each settled:
  - U5 (turn count for a stream with tool calls and no turn boundary): `_from_activity` keeps counting a turn for each `text` event and each run of calls, as it does for `activity_only`; SRV-B65 and SRV-AC67 ask for at least one turn and each tool with its call count, so no requirement adds a count rule (R1).
  - A journal-read session has no usage per turn (`turns_over_200k` 0, `tokens_before_first_write` null or 0 as the code gives), no `input_summary` for antigravity calls, and a failed call's `error_class` is `error`: no spec behaviour or criterion asks for more, so no row covers them.
  - `_from_raw` does not check that `message` is a mapping: a raw line of another shape that says `type: assistant` with a non-mapping `message` raises and leaves the session with no digest. Row 1.4 treats such a line as one that gives no turn, which is what SRV-B65 states for lines that give no turn (R1).
  - A null `executor` on a digest: the skipped row holds null (row 2.4 copies the digest's field as it stands) and the text form prints `-` (row 2.5); no spec states a fallback to `meta.json`, so none is added.
  - `budget` and `provider` skips made during a run are not in the recorded plan and the verb does not print them: outside this task, no row.
  - The ids SRV-B65 to SRV-B68 and SRV-AC67 to SRV-AC70 may collide with a parallel branch: the merge renumbers, no row.
  - An executor that declares no `streams_events`: none is registered and SRV-B65 says nothing of it, so no row.
  - Assumption A3 (changelog file): the highest version file present at the plan is `0.14.0.json`; row 3.1 writes the note in the highest unreleased version file the code step finds at its base.
- Tests that name a file a row changes by its path: `tests/test_session_review.py` names `cli/improve_review.py` by path (its docstring test, SRV-AC2) and carries SRV-B9, SRV-B11, SRV-B16 and the `infra_only` case at lines 226-239; it is run in full and is not edited, because SRV-B66 keeps that test true (a digest with no `end` stays `infra_only`). `tests/test_artifact_loop_child.py` names `improve/review.py` by path (line 771); it is run in full. The whole engine suite runs, so no test that carries an id of a spec this run edits (SRV, SIL and the specs touched by the split) is left out.
- Architectural behaviours: EWB-B2 is met: the new code reads the digest's `capture`, `turns`, `end` and `executor` and names no executor, workflow or package.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The digest of a session on any executor that declares `streams_events` holds its turns and tool calls, read from the raw stream and, when that gives no turn, from the events the run mapped into the activity journal, with `capture` `full`, and generic code names no executor | SRV-B65, SRV-B11, SRV-AC67 |
| R2 | AC 2 | A `full` review plan lists a session whose raw stream gives no turn but whose journal holds calls as a target, as it does a session whose raw stream gives turns | SRV-B65, SRV-B15, SRV-AC68 |
| R3 | AC 3 | A plan, `full` or `signals`, skips a session whose digest has `end` `ok` and no turn as `unreadable_stream`, with the session's `executor` on the row beside `session_key` and `reason`; `improve review show` and `improve review --dry-run` print that executor with the reason, and `--json` holds it on the row | SRV-B67, SRV-B68, SRV-B15, SRV-AC69, SRV-AC70 |
| R4 | AC 4 | A session with no turn whose `end` is other than `ok`, or whose digest has no `end`, stays `infra_only`, in the `full` and the `signals` plan | SRV-B66, SRV-AC69 |
| R5 | AC 5 | Model-free tests that fail at the base prove a recorded antigravity stream gives a digest with its turns and calls, a `full` plan names it as a target, an unreadable stream gives `unreadable_stream` with the executor, and a Claude-shaped stream gives the digest it gives today | SRV-AC67, SRV-AC68, SRV-AC69, SRV-AC70, SRV-AC1 |
| R6 | AC 6 | Each changed behaviour has a spec behaviour with an acceptance criterion that a test decides: SRV-B65 with SRV-AC67, SRV-B66 and SRV-B67 with SRV-AC69, SRV-B68 with SRV-AC70, numbered on in their specs, each spec within 30,720 bytes and 400 lines; the spec edits were made by discovery and the tests below carry their ids | SRV-B65, SRV-B66, SRV-B67, SRV-B68, SRV-AC67, SRV-AC68, SRV-AC69, SRV-AC70 |

## 2. Phases

### Phase 1: The digest reads the journal when the raw stream gives no turn

Goal: the digest of a session whose raw stream gives no turn holds the turns and calls of its journal with `capture` `full`, and the digest of a Claude-shaped session is as it is today.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R5, R6 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | SRV-AC67 | New file, model-free. A session directory whose `raw.jsonl` is the lines of `tests/fixtures/agy/observed/s02-read-file.jsonl` (the `EXIT=` line left out) and whose `activity.jsonl` holds the rows `{"t", "n", "ev": kind, **data}` that `antigravity.parse_line` gives for those lines (`text`, `tool_started`, `tool_finished`) digests, through `digest.build` with a `run_rec` whose `executor` is `antigravity`, to `capture` `full`, `turns` at least 1 and `tools{}` holding `read_file` with 1 call and 0 failures. A second session whose raw stream holds a line `{"type": "assistant", "message": "x"}` and lines of another shape, and whose journal holds one `text` event and two calls of one tool, digests to that tool with 2 calls, `turns` at least 1 and `capture` `full`. A third whose raw stream and journal give no turn digests to `turns` 0, empty `tools{}` and `capture` `full`. The test function names carry SRV-AC67 | ✓ 2027-01-01 | |
| 1.2 | test | R1, R5 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | SRV-AC1 | A Claude-shaped session (raw assistant lines with tool_use and tool_result blocks, the shape `tests/test_session_review.py` builds) whose raw stream gives three turns and whose journal holds two `text` events digests to `turns` 3, `capture` `full`, and the same `tools{}` and `calls` as a digest of the same session with the journal's text events removed; the test carries SRV-AC67 and SRV-AC1 in its name. It changes nothing of what the existing digest tests assert (`tests/test_session_review.py` is not edited; a search of the tests for code that pins `digest.turns` finds only `test_capture_levels`, which stays true) | ✓ 2027-01-01 | The digest of a session whose raw stream gives turns is as it is today: raw first, `capture` `full`, the journal's text events not counted |
| 1.3 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/improve/digest.py` | | `turns()` returns the turns of `raw.jsonl` with `capture` `full` when they are at least one. When `raw.jsonl` holds lines that give no turn it takes the turns of `_from_activity` over the journal and returns them with `capture` `full`, and with no journal turn it returns an empty list and `full`. The branches for an empty `raw.jsonl` (`activity_only`, `pruned`, `not_captured`) stay as they are. No executor is named and no line shape of any executor is read; the signature of `turns()` is unchanged, so no test that constructs or compares it needs a row | ✓ 2027-01-01 | |
| 1.4 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/improve/digest.py` | | `_from_raw` treats a `type: assistant` or `type: user` line whose `message` is not a mapping as a line that gives no turn, instead of raising, so the session keeps its digest (`write_segment` no longer leaves it without one) | ✓ 2027-01-01 | |

### Phase 2: The plans skip an unreadable stream with a reason of its own

Goal: both plans list a journal-read session as a target, skip a session that ended `ok` with no turn as `unreadable_stream` with its executor and keep `infra_only` for the rest, and the review verbs print that executor.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R2, R5, R6 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | SRV-AC68 | Two fixture session directories under one run, one whose raw stream gives turns and one built from the antigravity fixture as in row 1.1, are digested with `digest.build`; `review.plan({"review": "full"}, digests)` over the two digests lists both as targets with no session skipped and no model call. The test name carries SRV-AC68 | ✓ 2027-01-01 | |
| 2.2 | test | R3, R4, R5, R6 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | SRV-AC69 | Digests of a session that ended `ok` with no turn and `executor` `b`, of a session that stalled with no turn, and of a session with no `end` and no turn: a `full` plan skips the first as `{"session_key", "reason": "unreadable_stream", "executor": "b"}` and the other two as `infra_only` with no `executor` key; a `signals` plan whose signals name all three skips them the same way; a digest with one turn and `end` `timed_out` is a target. The same `ok` session built as a directory whose raw stream and journal give no turn gives, through `digest.build` and `review.plan`, the same row. The test name carries SRV-AC69 | ✓ 2027-01-01 | |
| 2.3 | test | R3, R5, R6 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | SRV-AC70 | After a run with `session_review` off (as `test_improve_review_cli` does), a `review_planned` record whose `skipped[]` holds one `unreadable_stream` row with `executor` `b` is appended to the run's loop log; `improve review show` prints a line that names that session, `unreadable_stream` and `b`, and `improve review show --json` holds `executor` `b` on the row of `skipped[]`. The test name carries SRV-AC70 | ✓ 2027-01-01 | |
| 2.4 | code | R2, R3, R4 | `plugins/tempergraph/engine/src/tempergraph/improve/review.py` | | One helper gives the `skipped[]` row of a session whose digest holds no turn: `{"session_key", "reason": "unreadable_stream", "executor": <the digest's executor>}` when the digest's `end` state is `ok`, and `{"session_key", "reason": "infra_only"}` for any other `end` and for a digest with none. `_signals_plan` (the `elif not d.get("turns")` branch) and the `full` branch of `plan` both call it, replacing their `infra_only` rows; the `slow_host` skips of `_signals_plan`, the `not_captured` and `pruned` rows and the targets are unchanged. `plan`'s signature is unchanged, so the tests that call it (`tests/test_session_review.py`, `tests/test_review_priority.py`, `tests/test_review_budget.py`, `tests/test_loop_limits_work.py`) stay true; the digest `{"capture": "full", "turns": 0}` without `end` still gives `infra_only` | ✓ 2027-01-01 | |
| 2.5 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/cli/improve_review.py` | | In `_text`, the line of a skipped row whose reason is `unreadable_stream` reads `  skipped <session_key>: unreadable_stream (executor <executor>)`, with `-` for a null executor; the line of any other reason is as it is. `--json` prints the recorded plan as it stands, so its row already carries `executor`. `improve review --dry-run` prints through the same `_text`. No test pins the text of a skipped line (a search of `tests/` for `skipped ` finds none that compares it) | ✓ 2027-01-01 | |

### Phase 3: The change note

Goal: the unreleased version's change notes say that the review reads sessions on any executor that streams events and names the new skip reason.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | docs | R1, R3 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` | | Append one entry to `entries` in the file of the highest unreleased version (`0.14.0.json` at the plan; the code step reads the base for the unreleased one), with the next id (`E0.14.0-18`), audience `operator`, kind `behaviour`, surface `capability`, group `Improvement loop`, a `subject`, `line` and `note` that say the digest and the full review now read a session on any executor that streams events from its raw stream or the events the run mapped from it, that a session that ended `ok` with no turn is skipped as `unreadable_stream` with its executor shown by `improve review show`, and that `infra_only` is kept for a session that did not end `ok`; `migrate` action `none` with a reason (records written before keep their meaning), `proof` SRV-AC67, SRV-AC68, SRV-AC69, SRV-AC70, `breaking` false, `detect` empty | ✓ 2027-01-01 | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `ruff check plugins/tempergraph/engine/src plugins/tempergraph/engine/tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 6 | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- None: the specs that state the changed behaviour (`session-digest.spec.md`, `session-review.spec.md`, the spec index and the four specs whose links followed the split) were written by discovery in this run, and no guide or other document names the skip reasons. The change note of row 3.1 is a record the release needs and makes no document false.
