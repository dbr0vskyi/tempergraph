A ruling an operator gives at a pause, and an answer that narrows a run's scope, reach every later step, judge, review and the final gate of the run, marked as the operator's, so that none of them raises again what the ruling covered (issues: #536, #360; related #402, #255, #272)

Ready (2026-12-13), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no unit and no criterion of a package. A workflow package gets the behaviour with no change of its own; where a package's review or final gate builds its own input and does not receive it, the run states that need in workflow-neutral terms and stops for a package request (EWB-B6, EWB-B7; record `the-engine-names-no-workflow`).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `ask-unit.spec.md` (owner answers and how they reach later sessions as text), `gate-and-human.spec.md` (a pause, the decisions, the feedback of an answer; HUM-B7), `reruns-and-feedback.spec.md` (feedback goes into the step's next prompt and is cleared at the gate; DUR-B12), `judge-and-verdict.spec.md` (what a judge is given; JDG-B11 on evidence "to be taken as given"), `independence-guard.spec.md` (GRD: what a judge and an independent reader may not be given of the step's reasoning), `run-outcome.spec.md` (the final gate), `caller-provenance.spec.md` (who decided: a person, or an agent).
- Decision D42 of the owner (2026-12-05): a run only flags a criterion it cannot reach; the task is adjusted outside the run. This request does not let a run change a criterion: it carries a decision that a person or an operating agent made at a pause to the gates that follow.
- The independence of a judge and of an independent reader is the point of GRD: they are given the operator's ruling as a ruling (who gave it, at which pause, its words), never the step's account of it.

## Measured

Base: trunk (the run measures again on its base), engine 0.12.0 (unreleased).

- Feedback of an answer goes into the next prompt of the unit it was given at and is cleared at that unit's gate (`run/nodes.py` near lines 703 to 738 and 889; DUR-B12). No later unit, no judge and no final gate receives it. Owner answers at an ask unit reach later sessions as text (`run/asking.py`, `answers_text`); a ruling given as feedback at any other pause does not.
- Seven stops in four threads of one workflow, 2026-12-08 to 2026-12-12, where a gate or a review raised what an earlier answer had ruled on; each cost an operator's answer, and one cost a restart:
  - a run limited to one slice of its request at its ask unit: its code gate blocked on the other slice (answered `proceed` with the scope restated), four minutes later its independent review raised the same as blocking (answered again), and its final gate then sent the run back to its first unit for the same reason; the run went through two units again, asked the same question a second time (6 USD) and was stopped;
  - a run whose criterion was narrowed at its ask unit: its independent review raised the narrowed part twice;
  - a run told at its ask unit that part of one criterion is not built because an accepted record stands: its independent review raised that part as blocking, its code step stopped for the owner, the answer restated the ruling, and three minutes later the review raised it again.
- Earlier, issue #360: a `retry` whose feedback allowed files outside the plan's rows was followed by a judge blocking on exactly those files; a ruling that three failing tests were expected was followed by the check failing on them and two paid retries.
- The request file a run was started from keeps its first text for the whole run, and the final gate and a review read it.

## Acceptance criteria

1. A ruling given at a pause (the feedback of an answer, with its decision word and reason word) is kept for the rest of the run and is given to every later judge, to every later independent reader and to the final gate, as a ruling: marked as the operator's, with who decided (a person or an agent), the unit it was given at and its words. It is given as it was typed, bounded in length, and scrubbed as other operator text is; it is never the step's account of it.
2. An owner's answer at an ask unit that limits what the run builds (a slice, a narrowed criterion, a part left out) reaches the same readers the same way; what the gates then read is the request together with the answers, so none reads the first text alone.
3. A finding of a judge or an independent reader that a ruling covers does not block the gate, spends no retry and starts no trip back; it is recorded as covered, with the ruling it was covered by, and is listed in the pause, the stop document and `status --detail` when a later stop shows findings. Which findings a ruling covers is decided by the judge or reader that was given the ruling, in its answer, by a mark of the answer format; a ruling never covers a finding it does not name the subject of, and a judgement that marks a finding covered without a ruling in its input is refused.
4. The final gate does not send a run back, and does not fail, for a part of the request that a kept ruling left out; its record names that part as left out by a ruling and the run's outcome says so: the outcome is not reported as the whole request met.
5. A ruling is a decision of a person or an operating agent at a pause and of nothing else: no step, judge, artifact or setting can add one, and a fixture proves that text in a step's output that looks like a ruling is not treated as one. The record of each attempt says which findings were covered, so the loop can count them; the loop's closed sets and report fields know the new values, and no ruling text is published.
6. With no ruling and no limiting answer in a run, every prompt, verdict and record is as on the base, proven by the existing tests unchanged.

The specs state the behaviour within their byte budgets, each new test carries the id of the spec criterion it proves and drives a real run through `start` and `resume` with the stand-in executor, and the engine test files the run names, `ruff check src tests` and `mypy` pass.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note, with a human `line` of at most 25 words, a `group` and a `kind` the version check accepts, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. A change to an existing assertion is listed in the report with its reason; existing assertions change only where they pin that feedback is cleared and reaches nothing after its unit's gate.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_judging.py tests/test_judge_reread.py tests/test_contract_tables.py` with the test files of the ask unit, of feedback and of the final gate that exist on the base and each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- A channel of the run's state that holds the rulings of the run (unit, decision word, reason word, who decided, text, time), written by `resume` and by an ask unit's answers, never cleared, bounded in count and length.
- The judge's and the reader's prompt get one section "Rulings of the operator" before the answer format; the answer format gains a mark on a finding (`covered_by`: the ruling's number).
- The verdict derivation leaves a covered finding out of the failing blockers, as it leaves out a remark.

## Out of scope

- Editing the request file or a criterion from inside a run (D42 stands).
- A ruling kept across runs or turned into a lesson (#234).
- What a workflow package's own review reads beyond what the engine hands it (a package request, if the run finds one is needed).
- The lost-runner hand-over, the map unit and stored command results.

Likely files: `engine/src/tempergraph/run/nodes.py` (feedback, the judge node), `run/judging.py`, `run/asking.py`, `run/runner.py` (resume), `run/outcome.py` and `run/outcome_record.py`, `contracts.py`, `observe/stop_document.py` and `observe/detail.py`, `improve/report_sets.py` and `improve/report_fields.py`, the specs named above, `skills/run/references/pauses.md`, tests, one change note.

Must not run beside a run that edits `run/judging.py`, the judge node in `run/nodes.py`, `run/outcome.py` or `contracts.py` (`h2a2`, `l5` where it edits the judgement record). May run beside a package-only run.

After it lands (outside the run): the stops where a gate raised what an answer had ruled on are counted over the next 10 runs against the seven above and stated on #536 and #277.
