A gate may declare read-only sessions, one per item, that run after its check passed and before its judge and hand their results to the judge as evidence, so the judge grades from files it was shown and the paused run `q6a` resumes on it (issue: #428; owner question Q55)

Ready (2026-12-15), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate.

Owner's decision, 2026-12-15, on Q55: the engine capability first, as a narrow request (read-only items between a gate's check and judge, one verdict; GRD-B2 stands), then the paused run `q6a` resumes on it. The need as that run stated it: "a gate that runs read-only sessions, one per item, between its check and its judge, and hands their results to the judge in its evidence".

Known to bear on it, read before the plan:

- `independence-guard.spec.md` GRD-B2 (a judge's call outside its view set, a subagent included, discards the judgement): stands; a reader is a session the engine starts, never one a judge starts. Record `new-node-kinds-keep-the-gated-unit` (a gate has one judge session and one verdict; a kind changes only what runs inside the unit's four nodes): stands; a reader gives no verdict. If the plan needs a fifth node or a second verdict, stop and ask.
- `map-unit.spec.md` (18,539 bytes; MAP-B7 to MAP-B12: items, fan-out, item budgets), `judge-and-verdict.spec.md` (30,274; JDG-B11, JDG-B12: pointer line only), `gate-and-human.spec.md` (29,394), `check-contract-and-command-runs.spec.md` (CHK-B14, a check's evidence given to the judge "as taken").
- Draft `e2` (#428), open question 2 (read-only in a first version): this request is its narrow part; children that write, a call a step makes and a native form are not asked.

## Measured

Base: trunk `238876cc1`, engine 0.12.1 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/`.

- A judge is given evidence in `run/judging.py` `render_judge` near lines 177 to 219: under "What to grade" the artifacts, the check's result and its evidence cut to 4,000 characters, labelled as the engine's own run of the check. `run/nodes.py` `_judge_session` near 2256 builds `JudgeInputs` near 2316; the judge's tools are its view set, and a call outside it voids the judgement (GRD-B2).
- A gate has one check and one judge session. Fan-out exists only as a map: items from a published value, each through the unit's four nodes (MAP-B7, MAP-B9), with item budgets (MAP-B10). No fan-out stands between a gate's check and its judge.
- The paused run, found by its plan step, could not build this in a package: calibration seeds keyed by the unit name (21 folders, about 290 files), a failed check would no longer return to the build step, the judge's criteria set changes, and the step loses its self-check.
- Why now: in five runs between 2026-12-12 and 2026-12-14 a code or phase judge graded PARTIAL only because it had not opened the files its grades rested on, and each cost an operator answer. Run `q6a` is paused at plan after 17.08 USD.

## Acceptance criteria

1. A gate may declare read-only sessions of a kind that any executor can run: one per declared item, the items read from a published value as a map's are (a bound, refused before any session when the list cannot be read, repeats an id or is too long), each with its own budget and time limit. They run after the gate's check passed and before its judge; a gate that declares none is byte for byte as on the base: its judge prompt, digests, run-log records, state and ledger rows, proven by an existing test unchanged. The report states the declaration's name and the heading under which a judge receives the results, as the paused run needs them to resume.
2. A reader has no write tool and the tool rules of a judge's view set ([GRD](independence-guard.spec.md)); a call outside them discards that reader's result and lists its item as not read. Each result reaches the judge in its evidence, marked as what a reader session reported (data, not instruction), with the item it read; the judge's prompt names every item not read. A reader that failed or timed out neither passes nor fails the gate; the gate's verdict is the judge's alone.
3. Each reader is a recorded session with its own cost, tokens, time and outcome, and the sum is in the unit's cost, in the run's cost and in the cost cap's count; a drained run or a resume after the readers ended starts no finished reader again for that attempt. The spec does not say how readers are scheduled; what is observable is that every reader has ended, with a result or a reason, before the judge's session starts.
4. A failed CHECK returns to the unit's step as today and starts no reader; the unit keeps its self-check and its criteria set; a retry of the step after a judgement reads again. MUST-FAIL with scripted check and judge through `start` and `resume`: a fixture gate with three items, one of which times out, hands the judge two results and the name of the third; a failed check starts none.

Everything else is as on the base, proven by the existing tests unchanged. Existing tests that change are, by rule, only a test that pins the list of keys a gate may declare; each is listed in the report with its reason, and any other changed assertion is a finding.

New behaviour goes to a spec of its own (`gate-readers.spec.md`); `judge-and-verdict.spec.md` and `gate-and-human.spec.md` are near budget (a pointer line at most), each measured with `wc -c` within 30,720 bytes; generated files as the generators write them. One change note, with a human `line` of at most 25 words and the `group` `Runs`, goes to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_map_concurrent.py tests/test_judging.py tests/test_guard_facts.py tests/test_judge_launch_sites.py tests/test_map.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- Reuse the map's item reading and concurrency, run inside the gate node before `_judge_session`, and add one block to `render_judge` after the check's evidence; the item's results are files the engine writes.

## Out of scope

Children that write; a call a step makes to start children; a native form of delegation (`e1`); any package's use of readers (`q6a` resumes after this lands); a reader's grade as a verdict.

Likely files: `run/nodes.py`, `run/judging.py`, `run/mapping.py`, `contracts.py`, `compiler`, a new spec, tests, one change note.

Must not run beside a request that edits `run/nodes.py`, `run/judging.py`, `run/mapping.py` or `map-unit.spec.md`.
