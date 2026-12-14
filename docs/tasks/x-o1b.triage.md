# Triage: x-o1b

## Task

`batch-queue/tasks/o1b-stop-document-2.md`: slice 2, part 1 of issue #319. The stop document that `tempergraph why` prints gains the facts the operator script `why.sh` still prints (budgets, cost by unit, engine/segment/sequence, last records, gate verdict and repeat cause, earlier attempts, last answered pause, `events --since` command), three noise/dead-end fixes, two correctness fixes, and tests on state a real run wrote. Engine only; the engine names no workflow.

## Acceptance criteria

1. From the stop document alone an operator can report the end of a thread and check it before a resume: the document states the budgets used with their limits and causes, the cost by unit with the largest first and the session count, the engine version that ran the thread, the segment and the sequence number of its newest record, the last records of the run, and the exact command that prints the records from shortly before the stop. A fact that is not recorded is shown as not recorded.
2. From the stop document alone an operator can tell why the stopping unit ran again and whether its failure repeats: the document states the gate verdict of the newest attempt with where it routed, the repeat cause, and for the attempts before it in the same visit one line each (check result and failed criterion ids, the judge's met count, the gate verdict). For a thread that is not paused it states the unit, kind and reason of the last pause that was answered, or that there was none.
3. The lists an operator answers from hold no noise and no dead end: a criterion the judge marked `N/A` is not listed as unmet and is counted apart; a gate with no step whose check ran a command gives a command that prints that check's full output; for a pause inside a sub-workflow's child the command given prints the child's check output, or the document says none is available, and never names another check's output.
4. The document is right or says it cannot be built: for a stopped thread the unit is the one the stop recorded, also when a later record names another unit (a parallel block); for a thread whose checkpoint cannot be read the verb reports a read error as `status` does and ends with a stated exit code, with no traceback. Each case has a test.
5. With the additions the text form still fits the stated size bound for every stop kind, what is left out is counted, the two forms hold the same facts, the verb still writes nothing and starts no process, and no record of the run changes. For each of criteria 1 to 4 at least one test reads state that a real run of the engine wrote, not hand-built records only. The specs state the behaviour within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

## Intent

- Goal: an operator answers a pause or reports an end from `why` alone, so the script `why.sh` can be deleted, and the document is never wrong or a dead end.
- In scope: new facts in the stop document (both forms, within the 4,000-character bound, left-out counts); `N/A` criteria out of `unmet` and counted apart; a full-output command for a gate with no step; the child's check output for a sub-workflow pause; the stop's recorded unit for a stopped thread; a read error from `why` on an unreadable checkpoint; spec changes in `stop-document.spec.md`; tests with real-run state; deleting `why.sh` from the tools folder (the task says this follows when it lands).
- Out of scope: anything needing a new record or changed verb contract (`o1c`): exit output of `run`/`resume`, `attention` printing the document, blockers/questions/refused access of an answered pause, the decision's reason word, failed ids of a preview, check duration, the lost-runner read behaviour (CLI-B12); `wait` printing the document; the skill text; any workflow package; the monitor; a document for a running thread; the health of a running thread (STD-B2).
- Assumptions:
  - A1: every new fact is readable from existing records, files and the detail fold, so no change to `run/nodes.py` or `run/runner.py`. If wrong: the criterion needing a new record stops and goes to `o1c`.
  - A2: the stated bounds (4 costliest units, 6 last records, 2 earlier attempts) are the proposed design, not binding; discovery may choose others. If wrong: the spec numbers change.
  - A3: deleting `why.sh` is a consequence of landing, and a file removal is made only if the file exists in this repository. If wrong: nothing to delete, or a deletion belongs to the operator at merge.
  - A4: the new keys are added without breaking readers of `schema_version` 1. If wrong: the version rises and STD-B1 is rewritten.

## Existing documents

- `plugins/tempergraph/docs/specs/stop-document.spec.md`: owns the verb, STD-B1 to STD-B25, STD-AC1 to STD-AC17. Names 14 JSON keys (STD-B1); STD-B7 (unit the stop recorded), STD-B13 to STD-B16, STD-B21, STD-B22 (bound and left-out order), STD-B23 (gate with no step: `attempt.check.output` null). It states none of the new facts.
- Specs the task's notes cite (`run-detail-document`, `engine-cli`, `local-observability-store`, `durability-and-resume`, `budgets-and-failures`, `engine-workflow-boundary`) are depended on, not changed, apart from what discovery finds.
- Code read: `observe/stop_document.py`, the `why` command in `cli/main.py` (around line 1110, `build` then `fit` then `to_json`/`to_text`).
- No spec of the repository is marked `Kind: architecture` (capability list holds no such line), so there is no Architectural behaviours section. No accepted decision record is contradicted by a criterion as the task states them.

## Uncertainties

- U1 data: how is the "unit the stop recorded" read, and is it in the checkpoint or the run log for a parallel block? Shapes how STD-B7 is rewritten and whether criterion 4 needs a record. Route: code
- U2 existing behaviour: can `logs --kind check` address a child workflow's check output, or only `--session <unit>` under the parent folder? Shapes the new command and whether "none available" is stated. Route: code
- U3 names: do the new keys (`budgets`, `units`, `run`, `events`, `last_pause`, `attempt.gate`, `attempt.earlier`) raise `schema_version`, as the engine's rule for other documents says? Shapes STD-B1. Route: docs
- U4 failures: which exit code does `why` end with on an unreadable checkpoint, and which words, to match `status` (DUR-B10)? Criterion says "a stated exit code" without a number. Shapes the new behaviour. Route: code
- U5 limits: criterion 1 asks for "the last records" and criterion 2 for "attempts before it"; the numbers (6, 2, 4 units) and the order in which STD-B22 leaves the new lists out are not given. Shapes STD-B21 and STD-B22. Route: docs
- U6 terms: "counted apart" for `N/A` criteria and "where it routed" for a gate verdict are not defined by any spec; the detail document may define them. Shapes STD-B15 and the new gate behaviour. Route: docs
- U7 existing behaviour: for a thread not paused, where is the "last answered pause" read from (run log `pause` and resume records)? Shapes a new behaviour; a spent log read may make it not recorded. Route: code
- U8 side effects: whether a gate with no step, whose check ran a command, has its output stored under a session key the `logs` verb accepts without an attempt number (the task says `--session <unit>` is accepted today). Detail of the command's form. Route: plan

## Gaps

- G1 spec gap: run facts of a stop (budgets used with limit and cause, cost by unit and session count, engine version, segment, newest sequence number, last records, the `events --since` command). Owning capability: `plugins/tempergraph/docs/specs/stop-document.spec.md`. Searched it and `run-detail-document.spec.md` by grep for "budget", "session count", "engine", "segment", "last_seq", "events": the stop spec states only the cost totals (STD-B17). Findable
- G2 spec gap: the gate verdict with its route, the repeat cause, and one line per earlier attempt of the visit. Owner `stop-document.spec.md`. Searched for "repeat", "route", "earlier", "gate verdict": STD-B13 to STD-B16 give only the newest attempt's check and judgement. Findable
- G3 spec gap: the last answered pause of a thread that is not paused. Owner `stop-document.spec.md`. Searched for "answered": only STD-B8 (pause null after an answer). Findable
- G4 spec update: a criterion graded `N/A` is not listed as unmet and is counted apart. Owner `stop-document.spec.md` (STD-B15, STD-B21 list names). STD-B15 states "each criterion that is not met" and says nothing about `N/A`. Findable
- G5 spec update: a gate with no step whose check ran a command gives the command for the full output. Owner `stop-document.spec.md` (STD-B23 says `attempt.check.output` is null; the owning mechanism of the logs command is LOS-B14 in `local-observability-store.spec.md`). Findable
- G6 spec update: the check output command of a pause inside a sub-workflow's child names the child's output or says none is available. Owner `stop-document.spec.md` (STD-B14, STD-B13 with SWF-B8 of `subworkflow-unit.spec.md`). Findable
- G7 existing behaviour: the unit a stopped thread names is the one the stop recorded. `stop-document.spec.md` STD-B7 states this and the parallel-block case is the code's departure from it, so no spec change. Searched `observe/stop_document.py` for the unit choice. Covered by STD-B7 and STD-AC4
- G8 spec gap: `why` on a thread whose checkpoint cannot be read reports a read error and ends with a stated exit code, as `status` does (DUR-B10). Owner `stop-document.spec.md` for the verb; the status behaviour lives in `durability-and-resume.spec.md`. Searched `stop-document.spec.md` for "unreadable", "read error": nothing (only STD-B19 for a log). Findable
- G9 spec update: the size bound, the left-out counts and the order of leaving out cover the new lists. Owner `stop-document.spec.md` (STD-B21 names six lists, STD-B22 the order). Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
