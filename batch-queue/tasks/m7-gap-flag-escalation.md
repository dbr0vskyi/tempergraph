A gate asks a person on the judge's gap flag only when something a blocker depends on could not be judged; a judgement with nothing unmet goes on, and one whose only open point has a stated fix is retried (issue: #412)

Ready (2026-12-04). Standalone decision of 2026-12-04, the owner may overrule: first in slot 2. Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

- One machine, 2026-11-30 to 2026-12-04, 31 threads with records, 579 `judgement` records (engine 0.10.0 and 0.11.0): the judge set `gap` true in 8 judgements, and all 8 ended in a pause with reason `unresolved_gap`, in 7 threads (the table is in #412).
- 3 of the 8 had every criterion MET or not applicable and no blocker (`triage` once, `discovery` twice). Each cost one operator answer, and each answer was `proceed`.
- In the 5 others the one failing blocker was PARTIAL with a fix written by the judge. Without the flag the gate retries the step; with it the run paused before a retry was spent (one thread: 0 of 2 retries used, and the operator's `retry` cleared the criterion in one attempt, #410). 4 of the 5 answers were `proceed` or `retry`; one thread ended.
- None of the 8 had an UNVERIFIABLE blocker.
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py`: the answer format asks for `gap` "when something you needed was out of reach" and ties it to no criterion; `derive` (JDG-B13) reads the flag before it looks at the failing blockers, so the flag alone pauses and it comes before the retry of a PARTIAL blocker. The one re-read of JDG-B17 runs only when the judge also marks `gap_unread`; 1 of the 8 had it, and its re-read set the flag again.
- The pause's stop report gives the reason word `unresolved_gap` and the blockers; when no blocker is named it says nothing of what the judge could not settle. The judge's one-line `summary` is read for the re-read prompt alone (`run/judging.py`, `reread_prompt`); the verdict the gate keeps holds `gap` as a boolean.
- This is the largest single source of operator answers on runs that then go on unchanged (#277).

## Acceptance criteria

1. A judgement with no unmet criterion and no blocker does not pause a run, whether or not the judge set its gap flag; what the judge said it could not reach is kept with the judgement and can be read after the run.
2. A judgement whose only open point is a blocker graded PARTIAL with a stated fix is retried, or goes on, as the gate's rules say for that blocker without the flag; the flag alone does not send it to a person.
3. A judgement with a real unresolved gap asks a person as today. A real gap is what the judge contract already names: a blocker graded UNVERIFIABLE, a judgement the engine could not read or had to discard (unparsed, timed out, discarded by the independence guard), and a blocker whose grade the judge says rests on something out of reach of its tools. Existing fixtures of these cases keep their verdicts.
4. When the flag does lead to a pause, the stop report says what the judge could not settle: the criterion it concerns where there is one, and the judge's own one-line statement, scrubbed as every text of a judge that is kept.
5. The number of pauses that the gap flag led to is visible for a thread and over a period of runs, beside the number of judgements that set the flag and did not pause, so that the count of the Measured section can be repeated by a verb and not by reading logs.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives an engine fixture with a scripted judge (all met with the flag set; one PARTIAL blocker with the flag set; one UNVERIFIABLE blocker), nothing names a workflow, a unit or a criterion of a package, and the engine suite, `ruff check src tests` and `mypy` pass.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_judging.py tests/test_judge_reread.py tests/test_gate_back.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `judge-and-verdict.spec.md` (JDG-B2, JDG-B8, JDG-B13, JDG-B15 to JDG-B20; 23,866 bytes), `gate-and-human.spec.md` (26,437 bytes), `run-events.spec.md` (the `judgement` and `pause` records), `friction-causes.spec.md` (the `gap_escalation` cause), `repeat-classes.spec.md`; `run/judging.py` (`ANSWER_FORMAT`, `derive`, `reread_needed`), `run/gate.py`; decision record `independent-judge-engine-verdict` (accepted: the engine derives the verdict by fixed rules; "a blocker UNVERIFIABLE escalates; any judging failure is an unresolved gap"). That record does not say that the flag alone escalates; JDG-B13 does ("`gap` true as an unresolved gap, ESCALATE", and its scenario "ESCALATE when the judgement also sets `gap`"). Discovery says whether the change is an edit of JDG-B13 alone or also needs a record, and may choose otherwise and says why.

- What the flag means for the verdict is the open point. One reading: the flag is a statement about the judgement, kept on the record and shown, and the verdict comes from the grades (nothing failing goes on; PARTIAL retries; UNVERIFIABLE asks). Another: the judge ties the flag to a criterion, and a gap on a blocker reads as UNVERIFIABLE for that blocker. Either serves criteria 1 to 3; discovery chooses and says what a judge's answer written for today's format gets.
- The answer format says what the flag is for in words that match what the engine does with it (the fourth point of #412).
- The count of criterion 5 belongs with the numbers a report already gives of pauses and their reasons; discovery says where.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The judge's re-read of a place it did not open (#204, built: JDG-B15 to JDG-B20); how a pause's answer is recorded (#272); a criterion a judge grades PARTIAL as an optional remark (thread `temperspec/m4b`, phase `p6`: a separate need, the judge's use of PARTIAL); the budget of retries.

Likely files: `run/judging.py`, `run/gate.py`, the stop document and `status` (the pause block), `judge-and-verdict.spec.md`, `gate-and-human.spec.md`, the report that counts pauses, tests (`tests/test_judging.py`, `tests/test_judge_reread.py`); the version files and one change note.

Must not run beside: a request that edits `run/judging.py` or `judge-and-verdict.spec.md` (`i303`, `i204b`), `run/gate.py` (`g1-gates-share-the-machine`, `r3-suite-reuse`, `a2`, `i287`), the stop document or `status` (`o1b`, `o1c`, `o2`, `i295b`). May run beside a package-only run and a loop reporting request that edits none of these. Expected lane: standard.

Order: slot 2, first: before `f9-no-issue-cap`. It shares `run/gate.py` with `g1-gates-share-the-machine` (slot 1, first), so the two do not run beside each other: while `g1` runs, slot 2 takes its first request that shares no file with it (`f10-first-line-wording`; `f9` shares `settings.py` with `g1`), and `m7` starts when `g1` has landed.
