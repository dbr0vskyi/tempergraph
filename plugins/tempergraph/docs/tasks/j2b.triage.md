# Triage: j2b

## Task

`batch-queue/tasks/j2b-a-judge-that-did-not-read-is-asked-again.md` (issue #393, the part of `q2` criterion 4 left open). It continues `j2` from the branch `tg/temperspec/j2`. That branch holds j2's triage, hand-off and plan (`plugins/tempergraph/docs/tasks/j2.triage.md`, `j2.handoff.md`, `plugins/tempergraph/docs/plans/j2.plan.md`) and the commit of its phase 1: the new spec `judge-unopened-places.spec.md`, edits to four other specs, `run/unopened.py` and part of `run/judging.py`. No gate checked phase 1, so it is a draft to verify against the criteria. The report must say what was kept and what was redone. The owner's answers given at the first run's triage stand: an escalation with a reason of its own beside `no_place`, one pause for each such attempt, no retry budget used.

## Acceptance criteria

1. A blocking grade (PARTIAL, UNVERIFIABLE or UNMET on a blocker) from a judge session that, by the engine's own record of that session's tool calls, opened none of the files the grade's evidence cites and none of the changed paths, starts the one re-read of JDG-B17 whether or not the judge set `unread`. A judge session that opened a cited file is not asked again on this ground. The re-read stays bounded to one for an attempt (JDG-B20). A fixture drives a real run with the stand-in executor: a judge that returns PARTIAL with no read call and no mark is asked again once; one that opened the cited file is not.
2. The judgement record says what started a re-read (the judge's mark, the engine's count, or both) and, for each failing blocker, how many of the files it cites the session opened. A record written before this change still loads. The loop's report fields and closed sets know the new values, so a report does not drop or redact them.
3. When the judgement the verdict is derived from (the re-read's, or the first where no re-read may run) still has a failing blocker whose grade rests on a place the judge did not open — by the judge's mark or by the engine's count — and no failing blocker that rests on a place it did open, no step retry is started and the retry budget is unchanged. What the run does instead (the request leaves the choice to the run; see the proposed design) is stated in the spec with what it costs in pauses, shown in the pause or record with each such blocker and the files not opened, and proven through a real run. A judgement with at least one failing blocker that rests on a place the judge opened keeps today's verdict.
4. The stop document and `status --detail` show, for a stop of criterion 3, why no retry was started and which files the judge did not open, so an operator needs no second read to answer.
5. Every other verdict is as on the base: the fixtures for unverifiable, unreadable, discarded and `gap` judgements, for `owner_unknown` (JBP-B5 first and second scenario), for a judge that passed, and for `no_change` give the same verdict, route and budget use. The only existing assertions that change are those that pin a step retry for a failing blocker that rests on a place the judge did not open (the behaviour named under "Behaviour that changes"). The first run found five: `test_judge_block_place.py::test_jbp_ac5_an_unread_blocker_alone_is_reread_once_and_retried`, `test_judging.py::test_jdg_ac17_a_partial_unread_blocker_alone_is_retried`, `test_judge_block_place.py::test_jbp_ac4_an_unread_blocker_keeps_its_verdict_of_jdg_b13`, `test_judge_reread.py::test_jdg_ac13_a_reread_that_marks_a_partial_blocker_again_retries` and `test_judge_reread.py::test_jdg_ac11_a_marked_blocker_with_an_unmarked_gap_starts_no_reread`. A further test that pins the same replaced behaviour changes too and is listed with its reason; a change to any other existing assertion is a finding. The report lists each existing test file it touched and why.

## Intent

- Goal: a judge grade that was not shown to rest on a place the judge read stops costing a paid step retry and stops reaching an operator without the facts to answer. The engine's own record of the judge's reads, and not only the judge's mark, decides that a grade rests on an unread place.
- In scope:
  - the engine's count of opened cited files as a second trigger of the one re-read;
  - the record of what started the re-read and of the per-blocker opened counts;
  - a verdict with no step retry for a blocker that still rests on an unopened place after the re-read;
  - the pause, the stop document and `status --detail` showing why and which files;
  - the loop's report fields and closed sets;
  - specs, the five named tests and any further test the change makes false, the pause references and guide, one change note in `0.12.0.json`;
  - verifying phase 1 and keeping what holds.
- Out of scope: "the criterion itself" as a third owner (#402); the "not decided" check result and its routes (#416, #416's follow-ups); changing what a judge is told to read or any workflow judge brief; the recurrence count of #393 (read from the loop's records after landing); a second re-read; any way for a judge to choose a route; any workflow-named code or test; editing `session-review.spec.md` (at 30,711 of 30,720 bytes) without a split first.
- Assumptions:
  - A1: phase 1's specs (JUO-B1 to JUO-B11, JUO-AC1 to JUO-AC11 and the edits to JDG-B13, B17, B18, B20, JBP-B4, B5, HUM-B7) state criteria 1 to 4. If wrong: a spec is reworded in this run, which changes the route of that gap to a full discovery.
  - A2: the first run's owner answers stand: the reason is `unread_place`, and one escalation pause for each such attempt with no retry budget used. If wrong: JUO-B5, JUO-B6, HUM-B7 and the pause table are rewritten.
  - A3: the changes of JDG-B20, JBP-B4 and JBP-B5 third scenarios are the work named in the task and do not conflict with `independent-judge-engine-verdict.adr.md`: the engine still derives the verdict and no judge picks a route. If wrong: the run must stop for the owner on that record.
  - A4: "files the grade cites" are the files of the workspace named in the finding's `place` or `fix` (JUO-B1), and "opened" counts only a successful read call in the session's record (JUO-B2). If wrong: JUO-B1 and JUO-B2, the fixtures and the per-blocker counts are redefined.
  - A5: a session with no usable tool-call record has no count and so marks nothing (JUO-B3). If wrong: existing fixture judges with no recorded calls would be re-read and paused, and criterion 5 fails.

## Existing documents

- `plugins/tempergraph/docs/specs/judge-unopened-places.spec.md`: phase 1's new spec. It covers what a finding cites (JUO-B1), what a session opened (JUO-B2), the no-count case (JUO-B3), the count's mark (JUO-B4), the `unread_place` verdict (JUO-B5), the pause's question and files (JUO-B6, JUO-B7), the record's `cited` and `reread_trigger` (JUO-B8, JUO-B9), and `why` and `status --detail` (JUO-B10, JUO-B11).
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md`: JDG-B13 (verdict), JDG-B15 and JDG-B16 (the judge's marks), JDG-B17 to JDG-B24 (the one re-read), JDG-B25 (`marks`). Phase 1 edited JDG-B13, B17, B18, B20 and JDG-AC11 to AC13.
- `plugins/tempergraph/docs/specs/judge-block-place.spec.md`: JBP-B3 to JBP-B5 (`owner_unknown`, `no_place`). Phase 1 edited the third scenarios and JBP-AC4 and JBP-AC5.
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md`: HUM-B7 (what pauses as an escalation) and HUM-B22 (a pause's blockers). Phase 1 edited HUM-B7.
- `plugins/tempergraph/docs/specs/judge-read-share.spec.md` and `session-review.spec.md`: the judge's changed paths and the count (SRV-B34 to SRV-B37, SRV-B40 to SRV-B42). The second stays unedited at its budget.
- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B4): closed lists of report fields.
- `plugins/tempergraph/docs/specs/stop-document.spec.md` and `run-detail-document.spec.md`: the stop document and detail pause block (STD-B18, STD-B20, RDD-B13, RDD-B22). Phase 1 left them unedited and put the behaviour in JUO-B10 and JUO-B11.
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md`: BUD-B11 (causes of a retry).
- `plugins/tempergraph/docs/adr/independent-judge-engine-verdict.adr.md`: the judge grades, the engine derives the verdict. The change keeps this.
- `plugins/tempergraph/docs/plans/j2.plan.md`: the first run's plan, status in-progress, with rows marked for phase 1. The draft code is `run/unopened.py` and `run/judging.py` (`counted`, `reread_trigger`, `unread_place` at line 429).
- No spec in the repository starts with `Kind: architecture`, so no `Architectural behaviours` section is written.

## Uncertainties

- U1 limits: criterion 3 says "no failing blocker that rests on a place it did open", but a failing blocker that cites no file and carries no mark is neither opened nor unopened. Read literally it would not stop the pause. JUO-B5 (third scenario) retries in that case. Detail, because the spec and the j2 hand-off already settled the reading and discovery only confirms it. Route: plan
- U2 existing behaviour: besides the five tests criterion 5 names, which other existing tests pin RETRY for a blocker that rests on an unopened place? The j2 hand-off points to `tests/test_proposal_judge.py` and `tests/test_loop_report_closed_sets.py`. Detail of the test list, and a change to any other assertion is a finding. Route: plan
- U3 life cycle: phase 1 is an unchecked draft, so how much of its code holds against the criteria is unknown, and `run/nodes.py`, `gate.py`, the stop document, `detail.py` and `report_sets.py` may still lack the change. Detail, because the plan marks each row by what the code does. Route: plan
- U4 failures: a judge whose tool calls are not recorded or whose `tool_inputs` are hidden has no count (JUO-B3, A5). Detail, because the fixtures for criterion 5 settle it. Route: plan

## Gaps

- G1 spec update: the engine's count of a judge session's opened cited files as a second trigger of the one re-read. Owner `judge-and-verdict.spec.md` (JDG-B17), with the mechanism in `judge-unopened-places.spec.md`. Searched `docs/specs/` for "opened", "cited" and "count": the draft spec states it. Covered by JUO-B4 and JUO-AC4
- G2 existing behaviour: the per-session count of changed paths opened (`run/nodes.py` `_judge_count`), reused at judgement time. Owner `judge-read-share.spec.md` (SRV-B34 to SRV-B37 state the paths). Covered by JUO-B3 and JUO-AC3
- G3 spec update: the `judgement` record says what started the re-read and, for each failing blocker, how many cited files the session opened. Owner `judge-and-verdict.spec.md` (JDG-B23, JDG-B25), with the new keys in `judge-unopened-places.spec.md`. Covered by JUO-B8 and JUO-AC7
- G4 spec update: a failing blocker that still rests on an unopened place after the re-read starts no step retry and leaves the budget unchanged. Owner `judge-and-verdict.spec.md` (JDG-B13, JDG-B20) and `judge-block-place.spec.md` (JBP-B4, JBP-B5 third scenarios). Covered by JUO-B5 and JUO-AC5
- G5 spec update: the pause the run takes instead of the retry, its reason, its cost in pauses and its payload. Owner `gate-and-human.spec.md` (HUM-B7). The owner answered at the first run's triage: a reason of its own, one pause for each attempt. Covered by JUO-B6 and JUO-AC6
- G6 spec update: the stop document and `status --detail` show why no retry started and the files not opened. Owner `stop-document.spec.md` (STD-B13) and `run-detail-document.spec.md` (RDD-B13). Covered by JUO-B10 and JUO-AC10
- G7 spec update: the loop's report fields and closed sets know the reason `unread_place` and the words of `reread_trigger`. Owner `loop-report-fields.spec.md` (LRF-B4). Covered by JUO-B9 and JUO-AC9

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
