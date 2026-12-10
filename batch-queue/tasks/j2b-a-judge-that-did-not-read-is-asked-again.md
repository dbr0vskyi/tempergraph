A judge that graded without opening the files its grade rests on is asked again on the engine's own count of its reads, and a block that still rests on an unread place after the one re-read does not start a paid step retry (issues: #393; the part of `q2` criterion 4 left open at its landing; related #204, #201, #384, #382, #505)

Ready (2026-12-09), standard. Continuation of `j2` (thread `temperspec/j2`, stopped three times by an engine defect, issue #547; 15.91 USD). It starts from the branch `tg/temperspec/j2` (head `c6a3419d9`), which holds that run's triage, discovery and plan documents (`plugins/tempergraph/docs/plans/j2.plan.md`) and the commit of its phase 1. No gate checked or judged phase 1: read it as a draft, verify it against the criteria, keep what holds and say in the report what was kept and what was redone. The answers given at the first run's triage stand: the pause that replaces the step retry is an escalation with a reason of its own beside `no_place`, naming each blocker and the files not opened; one such pause for each such attempt, no retry budget used. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

This request changes behaviour that specs on the base state on purpose. Those are named under "Behaviour that changes" below: changing them, and the tests that pin them, is the work and is not a conflict to ask about.

Known to bear on it, read before the plan:

- `judge-and-verdict.spec.md`: JDG-B13 (the verdict from a judgement), JDG-B15 to JDG-B24 (the judge's `unread` and `gap_unread` marks, one re-read before a verdict, the re-read's record). `judge-block-place.spec.md`: JBP-B3 to JBP-B5 (the `owner_unknown` mark; a block that names no place does not retry the step). `session-review.spec.md`: SRV-B11, SRV-B34, SRV-B37 to SRV-B43 (the judge's own count of the changed paths it opened). `gate-and-human.spec.md`: HUM-B7 (what pauses as an escalation). `budgets-and-failures.spec.md`: BUD-B11 (the causes of a retry).
- Decision record `independent-judge-engine-verdict`: the judge grades, the engine derives the verdict. Nothing here lets a judge choose a route.
- `session-review.spec.md` is 30,711 bytes of its 30,720 budget on the base: a change that adds to it splits or grooms it by the split rule first.

## Measured

Base: trunk `99ee4e69d`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/`.

- `src/tempergraph/run/judging.py` `marked_reading` (near line 309) counts a failing blocker as the judge's own reading only when the judge set `unread` on a PARTIAL or UNVERIFIABLE grade. `reread_needed` (near line 317) starts the one re-read of JDG-B17 only when no failing blocker is unmarked and the `gap`, if set, is marked. Nothing the engine recorded about the judge's reads enters either function.
- The engine already counts, for each judge session, how many of the changed paths the session opened (`run/nodes.py` `_judge_count` near line 2105, the digest's `changed_read` and `changed_total`, `improve/digest.py` lines 313 and 460 to 469). The count is used only after the fact, for a judge that passed (`judge_unread_pass`, `judge_partial_read`). A session's tool calls are in `SessionResult.tool_calls` (`contracts.py` line 720).
- Records of one machine, counted 2026-12-03 on engine 0.11.0 (issue #393): of 38 blocking gate records of one criterion at one gate, a reading found about 10 where the judge graded a row from search output without opening the row's file, and the judge had marked `unread` in 3 of them. Over all raw answers that graded that criterion PARTIAL, `unread` was set in 12 of 50; for a second criterion at another gate, in 11 of 43. Where the mark is missing the verdict is RETRY: a step session is started and paid to fix work that was not shown to be wrong.
- Experiment of 2026-12-08 and 2026-12-09 (three tasks): a final-gate judge graded UNVERIFIABLE on specs that were in the workspace and that its session did not open; an operator had to answer. Of 8 operator answers in those three runs, 5 came from the process and not from the task.
- After the landing of `q2` (trunk `99ee4e69d`): a blocker marked `owner_unknown` escalates with the reason `no_place` (`judging.py` near line 387, JBP-B5). A PARTIAL blocker marked `unread` and not `owner_unknown` still gives RETRY after its one re-read (`judging.py` near line 390; JBP-B4 third scenario, JBP-B5 third scenario, JDG-B20 second scenario). The tests `tests/test_judge_block_place.py::test_jbp_ac5_an_unread_blocker_alone_is_reread_once_and_retried` and `tests/test_judging.py::test_jdg_ac17_a_partial_unread_blocker_alone_is_retried` pin that. The request of `q2` measured this case in 68 of 269 blocks.
- Step retries per run have stayed at 4 to 9 over the package's recorded life (132 runs, 2026-11-22 to 2026-12-09), and the cost of a finished run has not fallen.

## Behaviour that changes

- JDG-B17 (what starts the one re-read): today only the judge's own marks. After this change also the engine's count, as criterion 1 says.
- JDG-B20 second scenario, JBP-B4 third scenario and JBP-B5 third scenario (a blocker still marked `unread` after the re-read gives RETRY): after this change it does not start a step retry, as criterion 3 says. The tests that pin them change with them (criterion 5 lists the five found so far). No other existing verdict changes.

## Acceptance criteria

1. A blocking grade (PARTIAL, UNVERIFIABLE or UNMET on a blocker) from a judge session that, by the engine's own record of that session's tool calls, opened none of the files the grade's evidence cites and none of the changed paths, starts the one re-read of JDG-B17 whether or not the judge set `unread`. A judge session that opened a cited file is not asked again on this ground. The re-read stays bounded to one for an attempt (JDG-B20). A fixture drives a real run with the stand-in executor: a judge that returns PARTIAL with no read call and no mark is asked again once; one that opened the cited file is not.
2. The judgement record says what started a re-read (the judge's mark, the engine's count, or both) and, for each failing blocker, how many of the files it cites the session opened. A record written before this change still loads. The loop's report fields and closed sets know the new values, so a report does not drop or redact them.
3. When the judgement the verdict is derived from (the re-read's, or the first where no re-read may run) still has a failing blocker whose grade rests on a place the judge did not open — by the judge's mark or by the engine's count — and no failing blocker that rests on a place it did open, no step retry is started and the retry budget is unchanged. What the run does instead (the request leaves the choice to the run; see the proposed design) is stated in the spec with what it costs in pauses, shown in the pause or record with each such blocker and the files not opened, and proven through a real run. A judgement with at least one failing blocker that rests on a place the judge opened keeps today's verdict.
4. The stop document and `status --detail` show, for a stop of criterion 3, why no retry was started and which files the judge did not open, so an operator needs no second read to answer.
5. Every other verdict is as on the base: the fixtures for unverifiable, unreadable, discarded and `gap` judgements, for `owner_unknown` (JBP-B5 first and second scenario), for a judge that passed, and for `no_change` give the same verdict, route and budget use. The only existing assertions that change are those that pin a step retry for a failing blocker that rests on a place the judge did not open (the behaviour named under "Behaviour that changes"). The first run found five: `test_judge_block_place.py::test_jbp_ac5_an_unread_blocker_alone_is_reread_once_and_retried`, `test_judging.py::test_jdg_ac17_a_partial_unread_blocker_alone_is_retried`, `test_judge_block_place.py::test_jbp_ac4_an_unread_blocker_keeps_its_verdict_of_jdg_b13`, `test_judge_reread.py::test_jdg_ac13_a_reread_that_marks_a_partial_blocker_again_retries` and `test_judge_reread.py::test_jdg_ac11_a_marked_blocker_with_an_unmarked_gap_starts_no_reread`. A further test that pins the same replaced behaviour changes too and is listed with its reason; a change to any other existing assertion is a finding. The report lists each existing test file it touched and why.

The specs state the behaviour within their byte budgets, each new test carries the id of the spec criterion it proves, and the engine test files named below, `ruff check src tests` and `mypy` pass.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note, with a short human `line` and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_judging.py tests/test_judge_reread.py tests/test_judge_block_place.py tests/test_contract_tables.py` (add each test file the run creates), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- "Opened" is the count the engine already keeps for a judge that passed (#201: generated and deleted paths left out); the files a grade cites are in the finding's `place` and `fix`.
- For criterion 3, the candidates are an escalation with a reason of its own beside `no_place`, or folding the case into `no_place`. A second re-read is not a candidate (JDG-B20). The spec states which was taken and why.
- Nothing names a workflow; a workflow package needs no change to get the behaviour.

## Out of scope

- "The criterion itself" as a third owner of a defect (#402, request `h2a2`).
- A check result of "not decided" and its routes (landed with `q2`; its follow-ups: the route for a command that proved nothing, issue #416, and a whole-result "not decided" that a judge could read).
- Changing what a judge is told to read, or any judge brief of a workflow package.
- The recurrence count of #393's last line (the share of blocking judgements with no read over the next 10 runs): it is read from the loop's records after this lands, outside the run.

Likely files: `engine/src/tempergraph/run/judging.py`, `run/nodes.py` (the judge node, `_judge_count`), `contracts.py`, `observe/stop_document.py`, `improve/report_sets.py` and `improve/report_fields.py`, `docs/specs/judge-and-verdict.spec.md`, `judge-block-place.spec.md`, `gate-and-human.spec.md`, `session-review.spec.md` (at its budget), `skills/run/references/pauses.md`, the guide's pause table, tests beside them, one change note.

Must not run beside a run that edits `run/judging.py`, `run/nodes.py` or `judge-and-verdict.spec.md`. May run beside `o2` (`cli/main.py`, `durability/status.py`: no shared file except, possibly, `observe/stop_document.py`, which `o2` reads and does not edit) and beside a package-only run.
