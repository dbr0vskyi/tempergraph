Every attempt of a visit after the first is given what the attempt before was blocked on: its step keeps the reason the unit was sent back, and its judge re-checks the blockers that the judge's own earlier reading raised, also when a failed check came in between (issue: #587, #588; hand-over #617)

Ready (2026-12-13), light. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `judge-and-verdict.spec.md`: JDG-B12 ("previous blockers to re-check first while the full rubric is still graded"). `prompt-rendering.spec.md`: PRM-B6 (the reason for a visit and who sent it is a section of a step prompt, with no condition on the attempt). `reruns-and-feedback.spec.md`: RRN-B14 (feedback on `back:<unit>`). `repeated-block-pause.spec.md` (a repeated block; the `blocks` memory is kept per criterion on a trip back and is not this).
- Gate design guidance, rule `jdg-same-target-on-a-retry` (status proposed, accepted by the owner 2026-12-04): the judge is given its own earlier block. Its second half (a new block on the same criterion needs a defect it could not have seen) is #595 and is not asked here.
- No accepted decision record owns either behaviour; both are built as the specs state them, so no owner question arises.

## Measured

Base: trunk `4b8ab2c96`, engine 0.12.0 (unreleased), read after the repeated-block change. Paths under `plugins/tempergraph/engine/src/tempergraph/`.

- #587. `run/judging.py` near line 111 holds the field `previous_blockers` and near lines 209-211 writes "Re-check these blockers first, then grade the full rubric" from it. The only caller that matters, the judge node in `run/nodes.py` near lines 2311-2318, builds `JudgeInputs` without it, and the name occurs nowhere else in the engine source (the two other callers, `improve/calibration.py` near line 520 and `improve/proposals.py` near line 846, grade cases and patches, not a retried attempt). The defect is there today. A failed check does not leave a trace either: `run/nodes.py` near lines 1849-1851 replaces the unit's judgement with a `check_fail` one that holds the check's findings, so the judge's own blockers of the attempt before are gone from the state by the next judge.
- #588. `run/nodes.py` near lines 731-732 gives the step's prompt `visit_reason` and `visit_from` only `if first`, while the judge node near line 2318 gives its judge the reason on every attempt. `render/prompt.py` near line 115 would write "Why this unit runs again" on any attempt that carries the reason. The defect is there today.
- Existing tests that look as if they prove it, and why they do not. `tests/test_run.py` (back to an earlier unit) and `tests/test_gate_back.py` (a failing check goes back with numbered findings) assert the section on the first attempt of the revisit only; no assertion reads the second attempt. `tests/test_judging.py` (`test_check_evidence_is_given_not_a_claim`, which names JDG-B12) calls `render_judge` on a hand-built `JudgeInputs` and never sets `previous_blockers`; `tests/test_prompt.py` renders a hand-built context. No test drives a run to an attempt after the first and reads the judge's prompt.

## Acceptance criteria

1. A unit sent back with a reason, whose first attempt of the new visit fails (its judge blocks, or its check fails), gives its second and third attempts a step prompt with the section of the reason and of the sender, as the first attempt had it. A fixture drives it through `run` and, for a pause in between, `resume`, with a scripted judge, and reads the prompt of attempt 2 and of attempt 3. Test carries PRM-B6.
2. A unit whose judge blocked on a criterion at attempt 1 gives the judge of attempt 2 a prompt with the section "re-check these blockers first" naming that blocker's criterion and problem, while the full rubric is still graded. When a check failure came in between (attempt 2 failed its check, no judge ran), the judge of attempt 3 gets the blockers of attempt 1's judge, not the check's findings. The first attempt of a visit, and the first attempt of each item of a map, has no such section. A fixture with a scripted judge proves each case and carries JDG-B12; it fails on the base.
3. Everything else is as on the base: a prompt or a judge prompt of a first attempt, a retry whose attempt before was judged by the engine only (a failed step, an output contract failure), the repeated-block pause, the `blocks` memory and every verdict, record and cost, proven by the existing tests unchanged. Existing tests that change: a test changes only where it pinned that a later attempt lacks the reason or the section; it is named in the report with that reason, and a change to any other existing assertion is a finding.

Standard paragraphs. Specs stay within their 30,720-byte budgets: `judge-and-verdict.spec.md` is 30,134 bytes (586 free, measured with `wc -c`), so a clarification of JDG-B12 (the judge's own blockers of the latest judged attempt of the same visit and item) is one clause; anything longer goes to a spec of its own. `prompt-rendering.spec.md` is 15,902 bytes. The generated files stay as the generators write them. The change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`, with a human `line` of at most 25 words and a `group` already in use (`Checks`). No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite. Each new test carries the id of the spec criterion it proves.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_judging.py tests/test_prompt.py tests/test_run.py tests/test_gate_back.py tests/test_repeated_block_pause.py` with each test file the run creates, then `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- The step side: take `visit_reason` and `visit_from` from the visit record on every attempt of the visit, not only `first`. The inputs recorded for a refused attempt (DUR-B12) keep what the attempt had.
- The judge side: keep the judge's own failing blockers of the latest judged attempt of the visit and item as a field of the unit's judgement that a `check_fail` or engine judgement does not replace, clear it at a new visit and a new item, and pass it as `previous_blockers`. A record of which blockers were re-checked (the second "Done when" of #587) is evidence, not a need; leave it out unless the spec asks for it.

## Out of scope

- #595 (a pass after a block on an unchanged subject; the same files), #608 and #610 (the judge path and its table of verdicts). The judge is not told how to weigh the earlier blockers beyond JDG-B12's words.
- Which blockers a person's ruling or the visit reason add to the judge's rubric (unchanged).
- Calibration and proposal judges.

Likely files: `engine/src/tempergraph/run/nodes.py` (attempt inputs, judge node), `run/judging.py`, `docs/specs/judge-and-verdict.spec.md`, `prompt-rendering.spec.md` only if its wording needs a clause, tests (a new fixture file), one change note.

Must not run beside a request that edits `run/nodes.py`, `run/judging.py` or `run/gate.py` (#595, #608, #610, a map or gate run). A textual conflict at landing in those files is resolved there.
