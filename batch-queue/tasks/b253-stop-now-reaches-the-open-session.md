`stop --now` ends the session that is open, the run records the stop when it takes the request, and the session's cost stays in the thread (issue: #253; related #165, #308 not taken)

Ready (2026-12-09), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan: `run-control.spec.md` (RCT-B1 `drain` is only remembered, RCT-B11 a session the stop ended is no failed attempt, RCT-AC1 and RCT-AC2); `executor-claude-code` and the launcher specs for how a session is ended (`send_stop`).

## Measured (checked again on `dbr0vskyi/trunk` on 2026-12-09: still true)

- `durability/control.py` `StopWatcher.check` (lines 91 to 97) takes `control/stop.json` and, in mode `now`, calls `self.session_stop.request("stop")`.
- That `StopRequest` is made at `run/runner.py` line 411 (`stop = StopRequest()`), given to the watcher and to the run context (`run/nodes.py` line 133, `stop: StopRequest = field(default_factory=StopRequest)`). Nothing reads `ctx.stop` to pass it on: a search of `executors`, `run` and `durability` finds no place that sets a launcher's `stop`.
- The code that ends a session is `executors/launcher.py` lines 249 and 250 (`if stop is not None and stop.is_set(): send_stop(stop.reason)`). `ClaudeExecutor` takes `stop` in its constructor and passes `self.stop` to `launch` (`executors/claude.py` lines 436, 442 and 593), but the registry builds `reg.register(ClaudeExecutor())` with no argument (`executors/registry.py` line 70), so `stop` is always `None`. `run/check_worker.py` passes none either.
- Thread `temperspec/i170c`, 2026-11-26 (times UTC): `session_opened` 21:30:58, `stop --now` at 21:46:47 and again at 21:52:42, the session ended by itself at 21:57:47 (`duration_s` 1,611.6), and the only `stop_requested` record (mode `now`) was written at 21:57:48, at the boundary. Eleven minutes of a session the operator asked to end.
- Why the tests miss it: `tests/test_control.py` and `tests/test_launcher.py` hand one `StopRequest` object to the watcher and to `launch` directly; `tests/test_stop_resume.py` uses a scripted executor that fakes the partial result, so RCT-AC1 and RCT-AC2 are not proven end to end.
- The other two P1 bugs, for the record: #165 holds five separate points (a live probe, a runbook row, a compatibility record, a flag probe, a declared server with no definition) and is not one change; #308 (the loop's outcome word in `improve/causes.py` line 545, `outcome in ("skipped", "error", "invalid")`) is still true on trunk but needs a design decision (a declaration in the package) and is not the smallest.

## Acceptance criteria

1. The run's stop request reaches every session the run launches (step, retry, judge) and the check worker: a `stop --now` on a fixture run whose session is open ends that session's process group within a stated time, on any executor that launches through the launcher.
2. `stop_requested` is written when the watcher takes the file (mode `now`), not at the next boundary; a drain request still waits for the boundary (RCT-B1).
3. A test drives a real run with the Claude executor over the stand-in CLI and a `now` request, and shows the session ended, the run exiting `stopped_by_request`, and no retry charged for the ended attempt (RCT-B11); it uses no scripted executor that fakes the partial result.
4. The cost of the session the stop ended is in the thread's cost and the run's totals.
5. A run that is not stopped, and a `drain` request, behave exactly as today: the existing control, launcher and stop-and-resume tests pass unchanged.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives a fixture run through `start`, the tests use no real model, and the engine test files named below, `ruff check src tests` and `mypy` pass.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note, with a short human `line` and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_control.py tests/test_launcher.py tests/test_launcher_owned.py tests/test_stop_resume.py tests/test_spec_budget.py tests/test_spec_form.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked on trunk: `durability/control.py`, `run/runner.py`, `run/nodes.py`, `executors/registry.py`, `executors/claude.py`, `executors/launcher.py`, `run/check_worker.py`; discovery may choose otherwise and says why.

- Carry the run's `StopRequest` on the session request (or hand it to the executor at the start of the run) so every launch reads the run's object, not a constructor default.
- The watcher writes `stop_requested` when it takes the file; the boundary no longer writes it a second time.
- The worker of a check gets the same object through its context, or ends with the process group of the gate that owns it.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

A drain request; how a stopped run is resumed (RCT-B11 keeps that); the machine's turn and the command limits; the MCP isolation points of #165 and the loop's outcome word of #308.

Likely files: `executors/registry.py`, `executors/claude.py`, `executors/launcher.py` (only if the object is not enough), `executors/base.py` or the session request, `run/nodes.py`, `run/runner.py`, `run/check_worker.py`, `durability/control.py`, `run-control.spec.md`, engine tests; the version files and one change note.

Must not run beside: a request that edits `run/nodes.py` (`q3`, `i287`, `i303`, `i295a`, `i295b`, `e2`), `run/check_worker.py` or `run/checks.py` (`g5`, `q2`, `r3-suite-reuse`, `a2`, `i303`, `i255b`), `run/runner.py`, `run-control.spec.md`. May run beside a package-only run, `q1`, `q4`, `q5`, `q6`, `o1b` and `o2` (no shared file). Cost class: standard.

After it lands: #253 is closed; the next `stop --now` on a live run is timed from the request to the end of the session and stated on the issue.
