---
task: j2b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/judge-unopened-places.spec.md, plugins/tempergraph/docs/specs/judge-and-verdict.spec.md, plugins/tempergraph/docs/specs/judge-block-place.spec.md, plugins/tempergraph/docs/specs/gate-and-human.spec.md, plugins/tempergraph/docs/specs/judge-read-share.spec.md, plugins/tempergraph/docs/specs/loop-report-fields.spec.md, plugins/tempergraph/docs/specs/stop-document.spec.md, plugins/tempergraph/docs/specs/run-detail-document.spec.md]
---

# Plan: the engine's count of a judge's reads starts the one re-read, and a grade that still rests on an unopened place pauses with no step retry

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/j2b.triage.md`; hand-off: `plugins/tempergraph/docs/tasks/j2b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/judge-unopened-places.spec.md` (JUO-B1 to JUO-B11, JUO-AC1 to JUO-AC11), and from the reading list the lines of `judge-and-verdict.spec.md`, `judge-block-place.spec.md`, `gate-and-human.spec.md` (HUM-B7 at line 53) and `judge-read-share.spec.md` that JUO-B1 to JUO-B5 link. They state criteria 1 to 4 and carry no open question and no contradiction.
- Why this design: the draft of j2's phase 1 holds the pure part: `run/unopened.py` (files cited, files opened, the no-count rule, the per-blocker numbers) and `run/judging.py` (`Marking.by_count` and `counted`, `reread_trigger`, `opened`, `changed` and `workspace` arguments of `marked_reading`, `reread_needed` and `derive`, and the verdict `unread_place`). It matches JUO-B1 to JUO-B5 and JUO-B9 on reading, and its tests in `test_judge_unopened_places.py` and `test_judging.py` and the rewritten `test_jbp_ac4_an_unread_blocker_keeps_its_verdict_of_jdg_b13` pass or fail on the verification run. **Kept**: `unopened.py`, `judging.py`, those tests and the two assertions already rewritten (`test_jdg_ac17_a_partial_unread_blocker_alone_is_retried`, `test_jbp_ac4_an_unread_blocker_keeps_its_verdict_of_jdg_b13`); no row changes them, and a defect the verification run shows in them is fixed by the code step and named in the code report as redone. **Redone or new**: everything the draft lacks, which is every caller and reader of the pure part: `run/nodes.py` calls `reread_needed`, `marked_reading` and `derive` with no count; `run/gate.py` builds no `question` and no `not_opened`; `improve/report_sets.py`, `observe/stop_document.py` and `observe/detail.py` know neither the reason nor the keys; and no real-run test, document or change note exists.
- Extra files opened beyond the reading list, and why: `run/nodes.py` (2105-2342: `_judge_count` and `_judge_session`, where the session's key and its changed paths are known), `run/gate.py` (262-364: `pause_payload` and `decide`), `observe/stop_document.py` (100-135, 455-555) and `observe/detail.py` (605-683: the pause blocks), `run/unopened.py`, `run/judging.py` (255-437), `run/session_record.py` (the shape of a recorded call), `improve/report_sets.py` (the closed lists), `improve/proposals.py` (847-870, the other caller of `derive`), the tests `test_judge_reread.py`, `test_judge_block_place.py`, `test_judging.py`, `test_proposal_judge.py`, `test_judge_unopened_places.py`, `data/changelog/0.12.0.json` (368-402), `skills/run/references/pauses.md`, `skills/troubleshoot/references/judge-and-gate.md`, the guide's pause table (line 86), `tempergraph.commands.json`, `tempergraph.regenerations.json` and the earlier `plans/j2.plan.md` named by the triage note. The reading list names no code file, so these answer what it does not.
- Left to the plan, each settled:
  - U1: a failing blocker that cites no file and carries no mark is neither opened nor unopened; JUO-B5 (third scenario) retries it, and the fixture of JUO-AC5 (an UNMET blocker that cites no file beside a marked one) pins that reading in R3. It is a reading of criterion 3 that the owner may confirm; the plan follows the spec.
  - U2: the five named tests are the only existing assertions that change, and all pin the step retry that JUO-B5 replaces. Two are already rewritten in the draft; the code step rewrites the other three (`test_judge_block_place.py::test_jbp_ac5_an_unread_blocker_alone_is_reread_once_and_retried`, `test_judge_reread.py::test_jdg_ac13_a_reread_that_marks_a_partial_blocker_again_retries`, `test_judge_reread.py::test_jdg_ac11_a_marked_blocker_with_an_unmarked_gap_starts_no_reread`). `test_proposal_judge.py` calls `derive` with no count, so its `unread` case now records the verdict ESCALATE instead of RETRY, but it asserts only the state and the refusal, which do not change. `test_loop_report_closed_sets.py` reads hand-written loop records. The whole-suite run decides whether any other assertion changes; each one that does is listed in the code report with its reason, and it is a finding unless it pins the replaced retry.
  - U3: the unfinished callers are the rows of phases 1 to 3; the `improve/proposals.py`, `improve/calibration.py` and `run/audit.py` callers pass no count and keep the base result, so no row edits them.
  - U4: a judge with no recorded calls or hidden `tool_inputs` has no count (JUO-B3); `opened_files` returns `None` for it, the existing fixtures of R6 give their judges no recorded calls with a capability, and the whole-suite run proves they keep their verdicts.
  - STD-B13 and RDD-B22 do not name `not_opened`; JUO-B10 and JUO-B11 own it, so no spec row edits them. HUM-B7 (line 53) lists the case as an escalation through its link to JUO-B5 and not by the word `unread_place`; JUO-B5 and JUO-B6 carry the word, so HUM-B7 needs no edit and no spec is edited in this run.
  - `judge-and-verdict.spec.md` and `session-review.spec.md` are at their size limits; no row edits either.
- No file under `.claude/` changes. The generated outputs of `tempergraph.regenerations.json` are written after the code step and have no row.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The judge node reads the tool-call record of the session that graded (the first session or the re-read, never a re-ask), counts the files a blocker's `place` and `fix` cite that it opened, and starts the one re-read of a blocking grade that cites files none of which the session opened (while it opened no changed path) whether or not the judge set `unread`; a session that opened a cited file, a blocker marked `owner_unknown`, a blocker citing no file and a session with no count start none, and an attempt never gets a second re-read | JUO-B1, JUO-B2, JUO-B3, JUO-B4, JDG-B17, JDG-B20, JUO-AC1, JUO-AC2, JUO-AC3, JUO-AC4 |
| R2 | AC 2 | The `judgement` record holds `cited` (per failing blocker, `files` and `opened`, from the session that gave the judgement) when the session has a count, and `reread_trigger` (`mark`, `count`, `both`) when a re-read ran; neither key is written otherwise; a record with neither key still loads and reads as not recorded; the loop's closed lists hold the reason `unread_place` and the three words of `reread_trigger`, so a report shows them as written | JUO-B8, JUO-B9, LRF-B4, JUO-AC7, JUO-AC8, JUO-AC9 |
| R3 | AC 3, AC 5 | When every failing blocker of the judgement the verdict comes from is marked as resting on an unopened place (by the judge or the count), the verdict is ESCALATE with the reason `unread_place`, the run pauses once for the attempt, no step retry starts and the retry budget is unchanged; a judgement with a failing blocker that rests on an opened place, or that cites no file and has no mark, keeps today's verdict | JUO-B5, JDG-B13, JDG-B20, JBP-B4, JBP-B5, HUM-B7, JUO-AC5 |
| R4 | AC 3 | The pause with the reason `unread_place` carries the `question` and `not_opened` (one entry for each listed blocker with its criterion and the first 20 cited files the session did not open, each scrubbed and cut to 200 characters), the file names reach no `pause`, `judgement` or loop-report field, and a pause with any other reason carries neither key | JUO-B6, JUO-B7, HUM-B22, JUO-AC6 |
| R5 | AC 4 | `why` (text and JSON, equal in facts) and `status --detail` of a thread paused with `unread_place` show the question and each blocker's files not opened, and show neither for a `no_place` pause or an approval | JUO-B10, JUO-B11, STD-B18, STD-B20, RDD-B13, RDD-B22, JUO-AC10, JUO-AC11 |
| R6 | AC 5 | Every other verdict, route and budget use is as on the base: unverifiable, unreadable, discarded and `gap` judgements, `owner_unknown` (JBP-B5 first and second scenario), a passing judge and `no_change` give the same result; the only existing assertions that change are the five that pin a step retry for a blocker resting on an unopened place, and each existing test file touched is listed in the code report with the reason | JUO-B3, JUO-B4, JUO-B5, JDG-B13, JBP-B5, JDG-AC13 |
| R7 | AC 3, AC 4 | The documents that state the old verdict say the new one: the guide's pause table, the run skill's pause reference and the troubleshoot skill's judge-and-gate reference name `unread_place`, and one change note in `0.12.0.json` records the change and corrects the sentence that a blocker marked `unread` still retries | JUO-B5, JUO-B6, JUO-B10, JUO-B11 |

## 2. Phases

### Phase 1: The judge node counts reads, starts the re-read and writes the record

Goal: a real run with the stand-in executor reads the journal of the session that graded, starts the one re-read on the engine's count, writes `cited` and `reread_trigger` into the `judgement` record, derives ESCALATE with the reason `unread_place` with no step retry and hands the gate the files not opened; the three existing tests that pin the replaced retry change and every other existing fixture keeps its verdict.
Weight: heavy (large-context)

### Phase 2: The pause payload and the loop's closed lists

Goal: the pause with the reason `unread_place` carries the `question` and `not_opened` (bounded, scrubbed, kept out of every other record) and no other pause carries them, and the loop's report shows the reason and the words of `reread_trigger` as written.
Weight: light

### Phase 3: The stop document and the detail document

Goal: `why` in both forms and `status --detail` give the question and the files not opened for a thread a real run paused with `unread_place`, with equal facts in the two forms, and give neither for a `no_place` pause or an approval.
Weight: medium

### Phase 4: Documents and the change note

Goal: the guide, the two skill references and the 0.12.0 change note say that the engine's count starts the re-read and that a block resting only on unopened places pauses with `unread_place` and spends no retry.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_judging.py tests/test_judge_reread.py tests/test_judge_block_place.py tests/test_judge_unopened_places.py tests/test_proposal_judge.py tests/test_loop_report_closed_sets.py tests/test_stop_document.py tests/test_why_verb.py tests/test_detail_pause_block.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: its pause table (line 86) lists `no_place` and no row for the reason `unread_place`, which now ends a judgement whose failing blockers all rest on a place the judge did not open
- `plugins/tempergraph/skills/run/references/pauses.md`: its list of escalation pauses (line 34) names a no-place pause and no pause of reason `unread_place`, so a person relaying pauses has no word for it
- `plugins/tempergraph/skills/troubleshoot/references/judge-and-gate.md`: the last sentence of line 16, "A `PARTIAL` blocker marked `unread` keeps the one re-read and is retried as before", is false after the change, and the engine's count as a second trigger of the re-read is not stated
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`: the note of entry `E0.12.0-18` says "A blocker marked `unread` still retries after its one re-read", which is false after the change, and no entry records the count of reads and the `unread_place` pause
