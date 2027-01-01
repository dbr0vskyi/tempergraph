# Hand-off: rd1

## Problem

The session digest takes a session's turns from `raw.jsonl` whenever that file holds any JSON line, and reads only one executor's line shape, so a session on an executor with another raw shape gets no turn and both plans skip it as `infra_only` (`improve/digest.py:101-111`, `improve/review.py:349-350`, `:392-393`). The specs now say that the digest takes turns and tool calls from the raw stream and, when it gives none, from the events the run mapped into the journal (SRV-B65); that a session with no turn is `infra_only` when it did not end `ok` (SRV-B66) and `unreadable_stream`, with its `executor`, when it ended `ok` (SRV-B67); and that the review verbs print that executor (SRV-B68). `session-review.spec.md` stood 23 bytes under its 30,720-byte cap, so the digest's behaviours moved unchanged into a new spec.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/session-digest.spec.md` (SRV-B65, SRV-AC67; SRV-B11 moved there unchanged)
- G2: `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B15 lists `unreadable_stream`; SRV-B66 and SRV-B67 give the meaning of `infra_only` and of the new reason and the row's `executor`; SRV-AC69)
- G3: `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B66 and SRV-B67 state the zero-turn skip for the `full` and the `signals` plan; SRV-B68 the printing of the skipped row; SRV-AC68, SRV-AC69, SRV-AC70)
- G4: closed on the owner's answers, no record written: the reason is `unreadable_stream` (SRV-B15, SRV-B67) and the row carries `executor` beside `session_key` and `reason` (SRV-B67, SRV-B68)

## Uncertainties closed

- U1: Owner: a for the field (`executor`, beside `session_key` and `reason`) and a for the reason's name (`unreadable_stream`), the two answers of the pause
- U2: Answered: `turns()` (`improve/digest.py`, lines 101-111) returns `_from_raw(...)` with `capture` `full` whenever `raw.jsonl` holds any JSON object and reads the journal only when it is empty, and `_from_raw` (lines 114-157) builds a turn only from `type: assistant` lines, so a raw stream of another shape gives zero turns and not wrong ones; the antigravity executor writes `event`-keyed lines (`tests/fixtures/agy/observed/s02-read-file.jsonl`, lines 1-10) to `raw.jsonl` verbatim (`executors/launcher.py`, lines 227-243) and maps them to `text`, `tool_started` and `tool_finished` events that the journal keeps (`executors/antigravity.py`, lines 185-229; `run/log.py`, lines 455-491), so assumption A1 holds; all four declared executors set `streams_events` (`executors/capabilities.py`, lines 23-87)
- U3: Answered: yes, `agent_run` carries `executor=ex.name` (`run/nodes.py`, lines 530 and 548) and `digest.build` copies it (`improve/digest.py`, lines 388-391); it does not fall back to `meta.json`, so a record without the field gives a digest with null
- U4: Assumed: a session with no turn whose stream was kept is told apart by how it ended and not by the shape of its lines: `end` `ok` gives `unreadable_stream` and any other `end` gives `infra_only` (SRV-B66, SRV-B67). It changes the least: today every such session is `infra_only` (`improve/review.py`, lines 349-350 and 392-393), the digest already holds `end` (`improve/digest.py`, lines 453-470), and generic code reads no executor's line shape (criterion 1). If wrong: a failed session whose stream is also unreadable reads as `infra_only`, and a finished session whose stream held only infrastructure lines reads as `unreadable_stream`; telling them apart by line content needs the digest to record whether its stream held lines it could not read, and SRV-B66 and SRV-B67 change

## Changed documents

- `plugins/tempergraph/docs/specs/session-digest.spec.md`: new, split from session-review by capability; SRV-B11, SRV-B56, SRV-B1, SRV-B12, SRV-B2, SRV-AC1 and SRV-AC65 are moved word for word (SRV-B11 and SRV-B12 keep their length of over 500 characters, and SRV-B12 its broken bracket before the link to judge-read-share), SRV-B65 and SRV-AC67 are new
- `plugins/tempergraph/docs/specs/session-review.spec.md`: the moved behaviours and criteria removed; the Purpose link, `Depends on` and `Does not own` rows follow (the row for the unverified-session-end spec stays because SRV-B23 cites SRV-B50, an id of that spec; the check reads it as unlinked since the id has this spec's own prefix); SRV-B15 lists `unreadable_stream`; SRV-B66, SRV-B67, SRV-B68 and SRV-AC68, SRV-AC69, SRV-AC70 are new
- `plugins/tempergraph/docs/specs/README.md`: one line for the new spec and the new description of session-review
- `plugins/tempergraph/docs/specs/friction-causes.spec.md`: collateral of the split, reported: the link and row that named SRV-B12 in session-review name session-digest
- `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md`: collateral of the split, reported: the row and two links that named SRV-B11 and SRV-B12 in session-review name session-digest
- `plugins/tempergraph/docs/specs/review-observations.spec.md`: collateral of the split, reported: the row no longer lists SRV-B11 under session-review
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: collateral of the split, reported: the link of SIL-B8 to SRV-B11 names session-digest (the sentence was 691 characters before and only the path of that link changed), and `Depends on` gains that row and the row for the store spec that SIL-B8 already linked

## Decisions

- G4: answered a (`unreadable_stream`)
- U1: answered a (`executor`, beside `session_key` and `reason`)

## Architectural behaviours

- EWB-B2: met. SRV-B65 to SRV-B68 name no workflow, package or executor; the digest rule is stated for any executor that declares `streams_events`, and the skip rules read only the digest's `capture`, `turns`, `end` and `executor`

## Inferred behaviours

- SRV-B66: the skip of a session with no turn as `infra_only` is read in `improve/review.py` (lines 349-350 and 392-393) and tested in `tests/test_session_review.py` (lines 226-239, a digest with `capture` `full` and no turn skipped as `infra_only`); the condition `end` other than `ok` is the assumption of U4, and a digest with no `end` stays `infra_only`
- SRV-B65: the order (raw stream first, the journal when it gives no turn) and `capture` `full` for a session read from its journal follow `improve/digest.py` (lines 101-111) and SRV-B11's own meaning of `activity_only`; the task asks for turns from "the recorded stream or the events already mapped", and this order keeps the digest of a raw-shaped session as it is (criterion 5)

## Open questions

- None

## Left to the plan

- U5 (`Detail`): how turns are counted for a stream with tool calls and no turn boundary. The journal of an antigravity session holds one `text` event for each `text_delta` line (`executors/antigravity.py`, lines 192-202) and `_from_activity` starts a turn at each (`improve/digest.py`, lines 165-168), so the recorded fixture would give five turns for two assistant steps; SRV-B65 and SRV-AC67 ask only for at least one turn and each tool with its call count
- A session read from its journal has no usage per turn: `turns_over_200k` is 0, `tokens_before_first_write` is 0 and not null (`improve/digest.py`, lines 382 and 392-393), `peak_context` comes from the run's usage (line 387), and a failed call's `error_class` is `error`
- The antigravity executor pushes `tool_started` with no `input_summary` (`executors/antigravity.py`, lines 219-222), so `repeats[]` targets, `reads[]` and `shell_for_files` have no source for such a session; no criterion asks for it
- `_from_raw` does not check that `message` is a mapping (`improve/digest.py`, line 120): a `type: assistant` line of another shape raises, and `write_segment` then leaves that session without a digest (lines 509-510)
- The skipped row of a digest with a null `executor` (U3) holds null
- `budget` and `provider` skips made during a run are not in the recorded `review_planned` (`improve/review.py`, lines 815-838) and `improve review show` does not print them
- SRV-B66 keeps the test `tests/test_session_review.py` (lines 226-239) true as it stands; the plan adds the tests of criterion 5, and the changelog note (A3)
- The ids SRV-B65 to SRV-B68, SRV-AC67 to SRV-AC70 number on from SRV-B64 and SRV-AC66; a parallel branch (nl1, un1 are queued) may take the same numbers, so the merge renumbers
- An executor that does not declare `streams_events`: SRV-B65 says nothing of it, and none is registered

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 178, 571, 722): calls `review.plan_for` and `review.run`, so the skipped rows reach the loop child
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (line 385): calls `digest.write_segment` at every exit
- `plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` (lines 227-243): writes each stream line to `raw.jsonl` and pushes the mapped events to the sink
- `plugins/tempergraph/engine/src/tempergraph/run/log.py` (lines 455-491): writes the pushed events to `activity.jsonl`, the journal SRV-B65 falls back to
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 530, 548): records `executor` on `attempt_start` and `agent_run`, the digest's source for it
- `plugins/tempergraph/engine/tests/test_spec_form.py` (lines 15-21, 69-75, 90-95): the form rule, the one criteria prefix of a spec and the README index that the new spec must pass

## Reading list

- `plugins/tempergraph/docs/specs/session-digest.spec.md` (SRV-B65, SRV-B11, SRV-AC67): the digest rule the plan implements
- `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B15, SRV-B66, SRV-B67, SRV-B68, SRV-B13, SRV-B16, SRV-B9, SRV-AC68 to SRV-AC70): the skip rules and the verbs
- `plugins/tempergraph/engine/src/tempergraph/improve/digest.py` (101-111, 114-157, 160-179, 346-426, 453-470): `turns()`, the two readers, `build` and `end`
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (302-359, 362-398, 815-838, 1009-1035): the two plans, `run` and `show`
- `plugins/tempergraph/engine/src/tempergraph/cli/improve_review.py` (43-51, 127-147): the text of the skipped rows and the verb
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (185-229): how a stream line becomes `text`, `tool_started` and `tool_finished`
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (23-87): the four declared executors and `streams_events`
- `plugins/tempergraph/engine/tests/fixtures/agy/observed/s02-read-file.jsonl` (1-10): the recorded antigravity stream for the fixture test
- `plugins/tempergraph/engine/tests/test_session_review.py` (29-66, 226-239, 271-276, 347-353): the session helper, the test that pins `infra_only` and the plan helpers
