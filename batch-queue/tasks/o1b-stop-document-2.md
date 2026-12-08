The stop document holds what an operator reads to answer a pause or report an end, so no second read is needed (issue: #319, slice 2, part 1)

Ready (2026-12-02). Slice 2 of #319, the part that lets the operator script `why.sh` be deleted. Engine only (`plugins/tempergraph`); the engine names no workflow. Slice 1 landed on the trunk (merge `5a892519`, fix `e28ce0b7`): the verb `tempergraph why <thread> [--json]`, source `observe/stop_document.py`, spec `docs/specs/stop-document.spec.md` (STD-B1 to STD-B23). The landing review set the verb beside `why.sh` on real threads: the operator still needs the script, or a second read (`status --detail`, `events`), for the facts listed under "Measured". When this lands, `why.sh` is deleted from the tools folder.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

On 2026-12-01, the trunk's unreleased engine (its version is assigned at merge), `why` beside `why.sh` on the threads of the day. Every fact below is in the detail document or the run log today (`observe/detail.py`: `budgets`, `events_tail`, the units' `cost`, an attempt's `gate` and `repeat_cause`, the run's `engine`, `segment` and `last_seq`; the `pause` record: `pause_kind`, `reason`); the stop document does not print it:

| Fact `why.sh` prints and `why` lacks | The operator uses it to |
|---|---|
| Budgets used, with limit and cause | tell a spent budget from a first failure before a retry |
| The last records of the run | see what happened just before the stop |
| Cost by unit and the session count | report an end; see where the money went |
| The gate verdict with its route, and the repeat cause | tell why the unit ran again |
| The attempts before the newest one of the unit | tell a repeated failure from a new one (BUD-B16) |
| The last answered pause: unit, kind and reason | report why a thread that is no longer paused had stopped before |
| Engine version, segment and sequence number | check the engine before a resume; point at the log |
| The `events --since` command | read on from just before the stop |

Left from the landing:

- A criterion the judge marked `N/A` is listed under `unmet`: noise in the list an operator answers from.
- A gate with no step (STD-B23) gives its check and no command for the check's full output (`attempt.check.output` is null).
- Three findings of `docs/tasks/o1.review.md`, none blocking: (1) for a stopped thread the unit is taken from the newest record that names one, not from the stop the checkpoint recorded (STD-B7); the two can differ in a parallel block, no test; (2) for a pause inside a sub-workflow's child the check output is looked up under the parent's folder and the printed `logs` command names no child, no test; (3) `why` on a thread whose checkpoint is unreadable ends in an unhandled exception, where `status` reports `unreadable` (DUR-B10); no behaviour is stated.
- The landing reviews of the day found 5 defects in three runs, all behind tests that ran on synthetic records or bypassed the real path (hand-over, "Saw against missed"). Criterion 5 asks for a test on state a real run wrote.

## Acceptance criteria

1. From the stop document alone an operator can report the end of a thread and check it before a resume: the document states the budgets used with their limits and causes, the cost by unit with the largest first and the session count, the engine version that ran the thread, the segment and the sequence number of its newest record, the last records of the run, and the exact command that prints the records from shortly before the stop. A fact that is not recorded is shown as not recorded.
2. From the stop document alone an operator can tell why the stopping unit ran again and whether its failure repeats: the document states the gate verdict of the newest attempt with where it routed, the repeat cause, and for the attempts before it in the same visit one line each (check result and failed criterion ids, the judge's met count, the gate verdict). For a thread that is not paused it states the unit, kind and reason of the last pause that was answered, or that there was none.
3. The lists an operator answers from hold no noise and no dead end: a criterion the judge marked `N/A` is not listed as unmet and is counted apart; a gate with no step whose check ran a command gives a command that prints that check's full output; for a pause inside a sub-workflow's child the command given prints the child's check output, or the document says none is available, and never names another check's output.
4. The document is right or says it cannot be built: for a stopped thread the unit is the one the stop recorded, also when a later record names another unit (a parallel block); for a thread whose checkpoint cannot be read the verb reports a read error as `status` does and ends with a stated exit code, with no traceback. Each case has a test.
5. With the additions the text form still fits the stated size bound for every stop kind, what is left out is counted, the two forms hold the same facts, the verb still writes nothing and starts no process, and no record of the run changes. For each of criteria 1 to 4 at least one test reads state that a real run of the engine wrote, not hand-built records only. The specs state the behaviour within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_detail.py tests/test_detail_pause_block.py tests/test_operator_surface.py tests/test_source_rules.py` with the stop document's test files of slice 1 and each test file the run creates (the full suite runs at the code gate), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `stop-document.spec.md` (STD-B7, STD-B13 to STD-B16, STD-B21 to STD-B23), `run-detail-document.spec.md` (RDD-B10, RDD-B15, RDD-B23), `engine-cli.spec.md` (CLI-B12), `local-observability-store.spec.md` (LOS-B8, LOS-B14), `durability-and-resume.spec.md` (DUR-B4, DUR-B10, DUR-B11), `budgets-and-failures.spec.md` (BUD-B8, BUD-B16), `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6); decision records `the-engine-names-no-workflow` (accepted), `observers-read-files-not-sockets`. Discovery may choose otherwise and says why.

- Every fact is read from records and files that exist: the fold `observe/detail.py` already builds (`_Fold`, `_budgets`, `tail`), the status row, the `pause` and `gate` records, the checkpoint's recorded stop. Nothing in `run/nodes.py` or `run/runner.py` changes. If discovery finds a criterion that cannot be met without a new record, it stops and asks: that part belongs to `o1c`.
- New keys beside the 14 of STD-B1 (for example `budgets`, `units`, `run`, `events`, `last_pause`, `attempt.gate`, `attempt.earlier`); whether `schema_version` rises for added keys follows the engine's rule for its other documents.
- Bounds to stay inside 4,000 characters: the 4 costliest units, the 6 last records, the 2 attempts before the newest, each counted in `left_out` under its list's name; STD-B22's order of leaving out is extended to the new lists.
- `logs --kind check --session <unit>` (no attempt number) is accepted today (`cli/observe_cli.py`); it may be the command of a gate with no step, if it prints that check.
- The health of a running thread (silence, stall, burn) stays out: STD-B2 holds, and `status` gives it.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

- Everything that needs a new record or a changed verb contract: `o1c-stop-document-3.md` (DRAFT). That is: the exit output of `run` and `resume` and `attention` printing the document; the blockers, question texts and refused tool access of an answered pause, and the reason word of the decision; the failed ids of a step's preview; how long a check ran; what the read verbs write for a lost runner (CLI-B12, open owner decision). `why` keeps naming `status <thread>` as the verb that hands a lost runner over (STD-B5) and writes nothing.
- `wait` printing the document (`o2-wait-for-agents.md`); the skill text (`o4-operate-skill.md`); any workflow package; the monitor mod.
- A document for a running thread.

Likely files: `engine/src/tempergraph/observe/stop_document.py`, `observe/detail.py` (read helpers only, no change to the detail document), `cli/main.py` (the `why` command's error path), `cli/observe_cli.py` only if the gate-only check needs it, `docs/specs/stop-document.spec.md`, tests beside them, the version files and one change note. Not `run/nodes.py`, not `run/runner.py`.

Must not run beside: `o2-wait-for-agents.md` (`observe/stop_document.py`, `cli/main.py`; it prints this document, so it runs after this merges), `o3-detach.md` (`cli/main.py`); `i295b`, `i296`, `i277c-cost-signal.md`, `i256` (`cli/main.py`); `i228a`, `i211a`, `i296` (`observe/detail.py`); `i282` only if this run edits `engine-cli.spec.md`. May run beside `i134` (package only), `i300`, `i303`, `i189c-previews.md`, `r3-suite-reuse.md`, `i255b` (no shared file: this slice changes no record) and `o4-operate-skill.md` by files. Expected lane: standard.

Order: after `o3-detach`, before `o2-wait-for-agents` (`o2` prints the document as this slice leaves it). A free second slot may take it earlier beside any run in the "may run beside" list.
