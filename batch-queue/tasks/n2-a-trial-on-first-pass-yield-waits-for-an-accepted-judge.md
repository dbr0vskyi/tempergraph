A trial that a judge-graded target refuses before spend says which targets stay open, and a trial on first-pass yield of a unit whose gate has no judge keeps the target; whether first-pass yield of a unit that has a judge waits for an accepted judge is the owner's to decide first (issue: #589; hand-over #617)

Ready (2026-12-13), light. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `improvement-proposals.spec.md`: PRP-B20 ("WHEN a trial's target is a judge grade (`gate_pass`, `criterion_met`, `outcome_met`) and that judge is not graded `reliable` ... THE engine SHALL refuse the trial before spend with exit 2"), PRP-B18 (the target metrics, `first_pass_yield(unit)` among them), PRP-B19, PRP-B6 (a trial on `first_pass_yield(plan)` decides by PRP-B19), PRP-B9 (the watch after a release, which reads gate first-try rates and is not a trial). `feedback-and-judge-reliability.spec.md` (a judge `reliable`), `judge-calibration.spec.md` (`accepted`).
- Decision record `paired-trial-on-a-fixed-case-set` (status proposed): "independent of judge reliability: yes, for deterministic targets".

## Open owner question (this request does not settle it)

#589 asks that PRP-B20 also list `first_pass_yield(unit)` for a unit whose gate has a judge. On trunk the code does what PRP-B20 says: it names three targets and leaves that one out, so the hand-over's reading that "a spec already states the behaviour" does not hold here. The change would alter a stated rule, not make the code follow it, with a visible effect: `first_pass_yield(<unit>)` is the default target of a step-side trial (`improve/trials.py` near line 336), so every default trial of a judged unit would be refused until its judge is `reliable` and `accepted`, and two existing tests (`test_a_trial_decides_on_paired_cases`, `test_in_sample_case_is_reported_apart` in `tests/test_proposals.py`) run exactly that trial and would need a target or an accepted judge. The decision record's reason (a judge-graded target is only as good as its judge) does apply to a first verdict that is the judge's whenever the check passes. The owner decides whether PRP-B20 widens, and whether the default target then moves. Until then, criterion 1 below is the part nobody disputes.

## Measured

Base: trunk `4b8ab2c96`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/improve/`.

- `trials.py` near line 32: `JUDGE_GRADED = {gate_pass, criterion_met, outcome_met}`. Near line 172 `first_pass_yield` is 1.0 when the unit's first gate record is PROCEED, which after a passing check is the judge's verdict. Near lines 335-343 the default target is `first_pass_yield(<unit>)`, and `_judge_ready` (near line 306) is called only for `JUDGE_GRADED`. So issue #589's reading is right about the code: a default trial on a judged unit starts and spends with no accepted judge.
- The refusal that does exist (near line 343) says "judge-graded target refused before spend" and why the judge is not ready. It names no target that would be accepted, so a person who meets it must read the spec to learn that `run_cost` is open.
- Existing tests: `tests/test_proposals.py` `test_judge_graded_target_with_an_unmeasured_judge_spends_nothing` (PRP-AC4) matches only the words "before spend" on `gate_pass(draft)`; no test reads what the refusal tells, and none runs `first_pass_yield` against a unit with no judge to pin that the target stays open.

## Acceptance criteria

1. A trial refused before spend because its target is judge-graded and the judge is not ready ends with exit 2, writes no trial record and starts no case, and its message names `run_cost` as a target that stays open. A fixture drives it through `improve propose` (a person's patch) and `improve trial` or the functions behind those verbs, as the existing trial tests do, with a scripted arm runner that records its calls, for `gate_pass`, `criterion_met` and `outcome_met`; the test carries PRP-B20 and fails on the base.
2. A trial whose target is `first_pass_yield(unit)` for a unit whose gate has a check and no judge is not refused for a judge, and decides by PRP-B19 as on the base. The fixture carries PRP-B20.
3. Everything else is as on the base: a trial on `run_cost`, a grader trial on `label_agreement`, a weakening proposal, a stale base, the case set, the caps and every decision of the table of PRP-B6, proven by the existing tests unchanged. Existing tests that change: a test changes only where it pinned the exact refusal text; it is named in the report with that reason, and a change to any other existing assertion is a finding. The two tests named above stay unchanged here, because this request does not widen the rule.

Standard paragraphs. `improvement-proposals.spec.md` is 30,521 bytes against 30,720 (199 free, measured with `wc -c`), so PRP-B20 takes at most a short clause for what the refusal names; any longer wording, and every behaviour of #598, #599 and #600, goes to a spec of its own, which the run adds to the `Depends on` lists it needs and to the specs' index as the generators write it. The generated files stay as the generators write them. The change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`, with a human `line` of at most 25 words and a `group` already in use (`Improvement loop`). No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite. Each new test carries the id of the spec criterion it proves.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_proposals.py tests/test_reliability.py tests/test_calibration.py` with each test file the run creates, then `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- Build the refusal's last sentence from the one table of targets, so a target added later is named without a second edit.
- When the owner widens the rule, the change is one more test in `_judge_ready`'s caller: refuse `first_pass_yield` when the named unit's gate declares a judge; that is a separate request.

## Out of scope

- The widening of PRP-B20 to `first_pass_yield` (owner question above).
- #598, #599 and #600 (trial cases, arms and decisions; the same file and spec), and the grader part of #590 (what a proposal may read or change).
- How a judge becomes `reliable` or `accepted`.

Likely files: `engine/src/tempergraph/improve/trials.py`, `docs/specs/improvement-proposals.spec.md` (a clause at most), `tests/test_proposals.py` or a new test file, one change note.

Must not run beside a request that edits `improve/trials.py` or `improvement-proposals.spec.md` (#598, #599, #600, #590).
