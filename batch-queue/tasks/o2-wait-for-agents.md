`wait` for agents: a timeout has its own exit code, a no-limit mode exists, help states the default, and the stop is printed (issue: #320)

Owner request of 2026-12-01 (P2, a later slice: after `o1-stop-document`). Engine only (`plugins/tempergraph`); the engine names no workflow. In one week an orchestrating agent made 62 `wait` calls: 52 with `--timeout 7000`, 23 inside a shell loop, 8 returned on a timeout, 7 background commands were killed at the caller's 2-hour limit, and every return was followed by a read of why (170 wait-stage calls, 53 M tokens).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Measured, engine 0.6.1 (`engine/src/tempergraph/cli/main.py:199-203`, `:970-994`; `durability/status.py:314-395`; DUR-B5, DUR-B16, DUR-B18):

- `--timeout` is a float, default 3600.0; the help line shows `--timeout TIMEOUT` with no text and no default. A value of 0 or less is refused as a usage error (exit 2).
- At the timeout `wait` exits 5 with `{"state": "running", "reason": "timeout"}` and, for a single thread, no row. 5 is also the exit code of a spent budget and of an infrastructure failure of the run itself; a caller tells them apart only by parsing `reason`.
- `wait <thread>` (no `--any`) returns exit 0 with `reason: verdict` on each new gate verdict of a running thread; `wait --any` does not. Several threads without `--any` exit 2.
- A thread that is already not running ends either form at the first poll with its own exit code (0, 3, 4 or 5): a `wait --any` that names one finished thread never waits for the others.
- Output: one JSON document, 1,564 characters for one thread, 1,767 for `--any` of two (`state`, `exit_code`, `reason`, `thread_id`, `row`, `threads[{thread_id, state}]`); nothing of the pause, the blockers or the resume choices beyond the row's plain resume line.
- Polling: every 0.5 s over four files and the lock per thread; a row is rebuilt only on a change (DUR-B18 closed the missed pause of #285).

## Acceptance criteria

1. A `wait` that ends because its time limit passed exits with a code that no run outcome uses, and the code is in the exit-code tables of the spec, the guide and the skills. A run that failed with exit 5 and a wait that timed out can be told apart by the exit code alone.
2. `wait` can be told to wait without a time limit, and the way to say so is in its help.
3. `wait --help` states the default time limit and what each exit code means.
4. When a wait ends on a thread that paused or ended, it prints that thread's stop document (request `o1-stop-document`) and names the threads that are still running; an agent needs no second call to know what to answer.
5. A caller can ask `wait --any` to ignore threads that were already not running when the wait began, and without that request the output says that the thread had stopped before the wait began.
6. The behaviour of a wait that names a thread that does not exist, and of one whose every thread is already ended, is stated and tested.
7. `wait` writes nothing to the state root (DUR-AC3 holds for the new forms).
8. The specs stay within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass. Ids and version numbers are assigned at merge.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; no criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: DUR-B5, DUR-B16, DUR-B18, DUR-AC3, CLI-B12, CLI-B27 and the exit-code table of `engine-cli.spec.md`. Discovery may choose otherwise and says why.

- Exit 124 for a wait's timeout (the convention of `timeout(1)`), with `reason: timeout` kept; the change is breaking for a caller that tests for 5, so the change note says so and the minor part rises.
- `--timeout 0` means no limit; a negative value stays a usage error.
- `--new-only` for criterion 5; the default output gains `stopped_before_wait: true`.
- The stop document under a `stop` key of the JSON, and as text with `--text`.

## Out of scope

- A queue that starts the next run when one ends, and waking an orchestrating session once per batch (#38).
- Ending `wait <thread>` on a gate verdict (kept as it is).
- A lifecycle hook for the same events (exists: `hooks add paused`).

## Later slices

- `wait --until <state>` and a wait over every running thread of the state root without naming them.

Likely files: `engine/src/tempergraph/cli/main.py`, `durability/status.py`, `constants.py` (the exit codes), `docs/specs/durability-and-resume.spec.md`, `engine-cli.spec.md`, `docs/guides/running-workflows.guide.md`, `skills/run/SKILL.md`, `skills/operate/SKILL.md`, tests beside them, the version files and one change note.

Order: after `o1-stop-document` is merged (criterion 4 prints its document). Not beside a run that edits `durability/status.py` or the exit-code table.
