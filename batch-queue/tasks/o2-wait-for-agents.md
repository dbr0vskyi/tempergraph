`wait` for agents: a wait that ends prints why each named thread stopped and which still run, and its help states the time limit and the exit codes (issue: #320, slice 1)

Ready (2026-12-01), to start once `o1b-stop-document-2.md` is merged (`o1-stop-document.md` is merged). Slice 1 of #320, third of the four operator requests (owner decision of 2026-12-01, third round). Engine only (`plugins/tempergraph`); the engine names no workflow. In one week an orchestrating agent made 62 `wait` calls: 52 with `--timeout 7000`, 23 inside a shell loop, 8 returned on a timeout, 7 background commands were killed at the caller's 2-hour limit, and every return was followed by a read of why (170 wait-stage calls, 53 M tokens). When this lands, the operator script `waitany.sh` is deleted from the tools folder: one `tempergraph wait <thread>… --any --timeout <under the caller's limit>` does its work.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Note of 2026-12-09 (start of the run): `o1b-stop-document-2.md` and `o3-detach.md` are merged (trunk `358345e3a`, engine 0.12.0 unreleased), so the order condition holds. The section "Measured" was taken on engine 0.6.1: its line numbers have moved (the `wait` parser is now near `cli/main.py:222-228`) and some of its facts may no longer hold (the stop document, `--detach`, the command turn and the 0.12.0 changes landed since). Discovery measures each fact again on the base and says which no longer hold; a criterion already met on the base is shown met by a test, not built again. The engine on trunk is 0.12.0 and unreleased, so the change adds one note, with a short human `line` and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`; its id is assigned at merge.

## Measured

Engine 0.6.1 (`engine/src/tempergraph/cli/main.py:199-203`, `:970-994`; `durability/status.py:314-395`; DUR-B5, DUR-B16, DUR-B18):

- `--timeout` is a float, default 3600.0; the help line shows `--timeout TIMEOUT` with no text and no default. A value of 0 or less is refused as a usage error (exit 2).
- At the timeout `wait` exits 5 with `{"state": "running", "reason": "timeout"}` and, for a single thread, no row. 5 is also the exit code of a spent budget and of an infrastructure failure of the run itself; a caller tells them apart only by parsing `reason`.
- `wait <thread>` (no `--any`) returns exit 0 with `reason: verdict` on each new gate verdict of a running thread; `wait --any` does not. Several threads without `--any` exit 2.
- A thread that is already not running ends either form at the first poll with its own exit code (0, 3, 4 or 5): a `wait --any` that names one finished thread never waits for the others.
- Output: one JSON document, 1,564 characters for one thread, 1,767 for `--any` of two (`state`, `exit_code`, `reason`, `thread_id`, `row`, `threads[{thread_id, state}]`); nothing of the pause, the blockers or the resume choices beyond the row's plain resume line.
- A wait started within seconds of a resume returns at once with the old pause row (`reason: state`, `state: paused`): the pause that was just answered ends the wait. Seen 3 times on 2026-12-01 through `waitany.sh`, which then exits 75 after 3 s; the operator starts the wait again.
- Polling: every 0.5 s over four files and the lock per thread; a row is rebuilt only on a change (DUR-B18 closed the missed pause of #285).

Already built, not asked again: `wait --any` over several threads, which does not end on a gate verdict (DUR-B16); a wait ends when its thread's run lock is released (DUR-B18, #285); `wait` writes nothing (DUR-AC3).

## Acceptance criteria

1. When a wait ends because a named thread paused or ended, its output holds the stop document (request `o1-stop-document.md`) of every named thread that is not running and names the threads that still run. An agent needs no second call to know what to answer.
2. When a wait ends at its time limit, the output says so in its first line of text and in the JSON form, names the threads that still run and prints no stop document for a running thread. The exit code and the `reason` word of a timeout are as on the trunk in this slice.
3. `wait --help` states the default time limit and what each exit code of `wait` means, including that at the time limit the run is still alive.
4. The output says, for each stopped thread, whether it had already stopped when the wait began. A wait started after a resume does not return on the pause that was just answered. What a wait does for a thread that does not exist, and for threads that have all ended already, is stated in the spec and tested.
5. `wait` still writes nothing to the state root (DUR-AC3 holds for the new output, by the test with file hashes). The specs state the behaviour within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_durability.py tests/test_wait_lock_release.py tests/test_wait_runner_frees_lock.py tests/test_operator_surface.py tests/test_contract_tables.py tests/test_cli.py` (add each test file the run creates), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6: the engine holds no identifier a package declares; a need becomes a mechanism any workflow can use) and decision record `the-engine-names-no-workflow` (accepted); `durability-and-resume.spec.md` (DUR-B5, DUR-B16, DUR-B18, DUR-AC3), `engine-cli.spec.md` (CLI-B12, CLI-B27), `contracts.spec.md` (CON-B12, CON-B13: the exit-code table, generated from the constants with a drift test), `orchestration.spec.md` and `orchestrator-skill.spec.md` (specified, not built, #38: this request builds none of it); decision records `exit-codes-as-caller-contract` and `attention-batched-waking-of-the-orchestrating-session` (both proposed). Discovery may choose otherwise and says why.

- The stop documents under a `stops` key of the JSON, one per thread that is not running; the text form with `--text`, or as the default when `o1` made text its default. `threads[{thread_id, state}]` exists and gains `stopped_before_wait`.
- The help text is written from the constants (`constants.py`, `ExitCode`), so the drift test covers it.
- No exit code is added or changed, so the caller contract (CON-B12, CON-B13) is untouched.
- No accepted decision record is moved by this. An accepted record is never rewritten: if discovery finds one in the way, it adds a pointer or a superseding record, or asks the owner.

## Out of scope

- A queue that starts the next run when one ends, and waking an orchestrating session once per batch (#38).
- Ending `wait <thread>` on a gate verdict (kept as it is).
- A lifecycle hook for the same events (exists: `hooks add paused`).

## Later slices

Slice 2 is request `o2b-wait-timeout.md` (ready; owner decision of 2026-12-02: yes to the question below, code 124). As first listed here:

- A `wait` that ends because its time limit passed exits with a code that no run outcome uses, and the code is in the exit-code tables of the spec, the guide and the skills. A run that failed with exit 5 and a wait that timed out can be told apart by the exit code alone.
- `wait` can be told to wait without a time limit, and the way to say so is in its help.
- A caller can ask `wait --any` to ignore threads that were already not running when the wait began.
- Owner question: a new exit code changes the caller contract (CON-B12, CON-B13; decision record `exit-codes-as-caller-contract`) and breaks a caller that tests for 5. Recommended default: yes, one new code for a wait's timeout (124, the convention of `timeout(1)`), `reason: timeout` kept, the change note says it breaks and the minor version rises; `--timeout 0` means no limit.

Later: `wait --until <state>` and a wait over every running thread of the state root without naming them.

Likely files: `engine/src/tempergraph/cli/main.py` (`cmd_wait`, the parser), `durability/status.py` (`wait`, `wait_any`), `docs/specs/durability-and-resume.spec.md`, `engine-cli.spec.md`, tests beside them, the version files and one change note. The guide and the skills are left to `o4-operate-skill.md`.

Must not run beside: `o1b-stop-document-2.md` (it needs its merge), `o3-detach.md` (`cli/main.py`, `engine-cli.spec.md`, `durability-and-resume.spec.md`); `i295b`, `i296` (`cli/main.py`, `durability/status.py`), `i277c-cost-signal.md`, `i256` (`cli/main.py`), `i282` (`engine-cli.spec.md`). May run beside `i134` (package only), `i300`, `i303`, `r3-suite-reuse.md` (no shared file) and `o4-operate-skill.md` by files, but `o4` is ordered after it. Expected lane: standard, or quick if triage finds it within the limits.

Order: after `o1b-stop-document-2.md` is merged (criterion 1 prints the stop document, which `o1b` completes) and after `o3-detach.md` (same parser file; `o3` removes more script use).
