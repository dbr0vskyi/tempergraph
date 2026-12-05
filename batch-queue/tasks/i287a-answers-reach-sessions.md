The answers a person gave at an ask unit reach every later step and judge that takes them, in a form the session can read in every workspace mode, and a step whose answers cannot be delivered starts no session (issue: #287, engine part; related #412, #455, #359, #360)

Ready (2026-12-05). Slot 2, after `g4a` and ahead of `g2` (operator's decision, 2026-12-05): 3 of the last 5 runs asked their owner a question, and each of the 3 cost an operator answer or a retry session at the step after the pause. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow (an ask unit, a step that takes its answers, that step's judge) and proven with an engine fixture that names no workflow; the engine names no workflow, unit or criterion of a package. This file is the engine part of `i287.md`, split by that file's own split rule (rule 16) so that it can run beside the package-only runs of slot 1; the package part is `i287b-handoff-against-answers`. It edits no package file: where one must change, the need goes to `i287b`.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `ask-unit.spec.md`: ASK-B6 (the answers are written to the thread's folder under the state root and are the unit's one artifact, kind `file`), ASK-B3 (a later step "reads the answers file and its judge grades against it"), ASK-B12 (the names a deadline answered with the default). These behaviours are the spec's to change in this run.
- `independence-guard.spec.md`, GRD-B13: a judge's request names no plugin folder and no read root that is the state root, a run's folder or a folder above the judge's working folder. Its reason (a judge must not read the engine's records of the run it grades) applies here: a read grant for the answers file is not a way for a judge. GRD-B13 stays.
- `executor-claude-code.spec.md`, ECC-B7: a step session reads its workspace, the workflow plugin's folders and the read roots of its request.
- Decision records `ask-unit-takes-a-persons-input-as-an-artifact` and `the-engine-names-no-workflow` (accepted): not edited.

## Measured

Read on `dbr0vskyi/trunk` at `f6677dae` (check the lines again at the start):

- The answers are stored at `<state root>/runs/<workflow>/<thread>/answers/<unit>.json` (`run/asking.py:204-205`); the unit's artifact `answers` is that absolute path (`run/gate.py:716-717`), and the same answers are kept in the thread's state as values (`run/gate.py:718-719`).
- A later step's prompt gets the path, and a judge that references `answers` gets the path as the reference's pointer (`run/judging.py:153`).
- In a worktree run the path is outside the session's workspace. A step's read rules are its workspace, the plugin folders and its read roots (`executors/claude.py:95`, `:148-155`); a judge's the same (`:245`), less every folder of the state root (`:259-272`, GRD-B13). No launch of a run's step or judge sets a read root.
- Seven threads so far (comments on #287). The last three, 2026-12-04 and 2026-12-05, counted from the activity journals: 12 refused reads in 11 of 12 sessions of the step after the pause and of its judge; no session read the file. `temperspec/h2a`: the step wrote a decision record without the answers, the judge of attempt 2 set its gap flag, one operator `retry` (seq 239 to 248). `temperspec/m5`: 20 MET, 10 N/A, no blocker, gap flag, one operator `proceed` (seq 179 to 188). `temperspec/m6`: gap flag at attempt 2, one operator `proceed` (seq 182 to 191). Earlier: `temperspec/d1`, where a default reached an accepted-to-be record in place of the owner's answer and every gate passed it.

## Acceptance criteria

1. A step that takes the answers of an ask unit receives each answer the person gave (the question's name, its answer, and which names a deadline answered with the default) in a form its session can read with the tools it has, in every workspace mode: a fixture run in worktree mode and one in place, each an ask unit followed by a step, show the given answer in what the step's session receives, through the stand-in executor.
2. A judge whose references name the answers of an ask unit receives the same answers in a form it can read, and its request still names no folder of the state root or of a run: a fixture in worktree mode shows the given answer in what the judge's session receives and no such folder among the request's read roots.
3. When the answers of an answered ask unit cannot be delivered to a step that takes them, the step starts no session on a default: the run stops or pauses with a reason that names the unit and the answers, the stop report and `status` show it, and a finding is recorded for the loop. A workflow whose step or judge takes the answers in a way a session cannot read fails `validate` naming the step.
4. A test replays the recorded case in worktree mode: a person answers a question with a value that is not its default, and the artifact the next step writes holds that value; with the delivery broken on purpose the run stops as criterion 3 says and no artifact holds the default.
5. ASK-B3 and ASK-B6 state the behaviour within the spec's byte budget, each new test carries the id it proves, nothing in the engine names a workflow, and the engine test files named below, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json` and the diagram are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_ask_wait.py tests/test_worktree_executors.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Example (one workflow)

In the `temperspec` package the ask unit is `ask_owner`, the step is `discovery` (its brief takes `{answers}`) and its judge references `answers` as optional (`workflow/temperspec/__init__.py`). Nothing of this is named in the engine or its tests.

## Proposed design (not binding)

Checked: the specs and records named above, `prompt-rendering.spec.md`, `workspace-and-concurrency.spec.md`; `run/asking.py`, `run/gate.py`, `run/judging.py`, `executors/claude.py`, `model/validate.py`. Discovery may choose otherwise and says why.

- The engine renders the answers as text, from the values it already holds in the thread's state, where a prompt names the artifact and where a judge references it; the path stays the artifact for checks, which can read it.
- Or a copy of the answers written into the workspace under a folder git ignores, for the step; this alone does not serve a judge whose working folder differs.
- The refusal of criterion 3 is decided before the session starts, as a pause of an existing kind with a reason word of its own; the finding uses an existing cause where one fits (`tool_access` for a refused read of a declared input).
- An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The package's check of a hand-off against the answers and the wording of its briefs (`i287b-handoff-against-answers`); the gap flag that pauses a judgement with nothing unmet (`m7`, #412); a judge's answer that leaves out criteria (#455); an answer that defers criteria and does not reach a later review (#359); an operator's feedback that does not reach the gate (#360); a new answer form.

Likely files: `run/asking.py`, `run/gate.py`, `run/nodes.py` or `render/`, `run/judging.py`, `model/validate.py`, the pause block of the stop document and `status`; `ask-unit.spec.md`; engine tests; the version file and one change note.

Must not run beside: a request that edits `run/gate.py` (`h2a`, `m7`, `q2`, `q3`, `r3-suite-reuse`, `a2`), `run/nodes.py` (`g4a`, `g4b`, `g2`, `q3`, `e2`, `i303`, `i295a`, `i295b`, #442), `run/judging.py` (`h2a`, `m7`, `q2`, `q4`, `i303`, `i204b`, #443), `render/` or the stop document and `status` (`h2a`, `g4a`, `m7`, `o1b`, `o1c`, `o2`, `i295b`). So it starts when `g4a` has landed. (`h2a` was stopped and parked on 2026-12-05; where this line names `h2a`, read its follow-up `h2a2`, which does not run beside this request.) May run beside a package-only run (`d3`, `h1`, `q5`, `q6`, `q7`, `q8`, `e3`, `r1-discovery`), `j1b` and `m6`. Expected lane: standard.

After it lands: `i287b` is released; the pauses at the step after an ask pause are counted over the next 10 runs that ask their owner a question and stated on #287.

Order: slot 2, after `g4a`, ahead of `g2`. Until it lands: at a pause of the step after an ask pause whose only finding is that the answers file could not be read, the operator answers `proceed` with a feedback note that restates the recorded answers; and the hand-off is compared with the answers at every landing of a run that had an ask pause.
