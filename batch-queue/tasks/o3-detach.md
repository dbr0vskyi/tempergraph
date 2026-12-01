`run` and `resume` can start a run detached: the engine owns the process of a detached run (issue: #321)

Ready (2026-12-01). Second of the four operator requests (owner decision of 2026-12-01, third round). Engine only (`plugins/tempergraph`); the engine names no workflow. An agent's background command is killed after 2 hours, and a run takes 2 to 8. So every operator builds a launcher: in one week 143 launcher calls (34 `run`, 107 `resume`), then 160 reads of its exit file, 46 of its log, 38 process listings and a path prefix on 222 calls. The engine does not count calls made through a launcher as its own, so the cost of supervising stays unmeasured (SCO-B11). When this lands, the operator script `launch.sh` is deleted from the tools folder; the temp folder it sets is passed in the caller's environment, and its clearing of old test temp folders stays a hand step until #296 (`i296`).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

Engine 0.6.1:

- `run` and `resume` have no detach option (`tempergraph run --help`, `resume --help`). The engine has one launcher for detached children (`engine/src/tempergraph/detach.py`, SEC-B5 to SEC-B7): a fixed table of module and argument words, own session, the three standard streams closed. It starts the stats flusher, the loop child and the hook runner; its docstring says the schedule tick's `run` joins it later.
- What a run prints at its exit (the JSON outcome, the resume command, the `next` reads) goes to standard output only. A detached run's output is lost unless the launcher keeps it; the run folder's `exit.json` holds the exit code and reason (LOS-B7 to LOS-B9).
- A runner that dies leaves the thread `unfinished`; `status`, `stop` and `attention` then record exit 5 `runner_lost` (`improve/lost.py`). `status --detail` has `health.alive` and `health.orphaned`.
- `wait` already reads everything a caller needs from the state root; nothing needs the launcher's exit file.
- The launcher in use sets a temp folder on disk and outside the home folder, and clears test temp folders older than a day (#296).

Already built, not asked again: the launcher for detached children (`detach.py`); `exit.json` in the run folder; the lost-runner report; `wait` over the state root.

## Acceptance criteria

1. `run` and `resume` can start the run so that the command returns as soon as the run is started, and the run goes on after the calling process, its shell and its session end. A test starts one, ends the caller's session and finds the run finished.
2. The command's own output then names the thread and says how to wait for it and how to read it. A refusal (exit 2) is still reported by the command itself, before anything is detached, with the same message as without the option and nothing spent.
3. Nothing the run would have printed is lost: what it prints at its exit and what it writes to standard error are readable afterwards through a verb, for a paused, a stopped, a failed and a finished run.
4. `wait`, `status`, `attention` and `stop` treat a detached run as any other. A detached run whose process is gone is reported as a lost runner as today, and a second start of a thread whose run is alive is refused as a concurrent start is today.
5. The detached process gets the engine it was started with, and the settings, the environment and the caller facts (who decided, relayed or not) of the command that started it; a decision's `--reason` rule holds unchanged. Starting detached passes no text of a person through a shell or on a command line: the launch rules (SEC-B5 to SEC-B7) hold, or are extended in the spec with the reason.
6. The specs state the behaviour within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_launcher.py tests/test_cli.py tests/test_loop_child.py tests/test_hooks.py tests/test_source_rules.py` (add each test file the run creates), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

Size: 6 criteria, one over the aim; criteria 1 to 5 are one behaviour and do not split into a slice that removes the launcher alone. Expected lane: standard.

## Proposed design (not binding)

Checked: `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6: the engine holds no identifier a package declares; a need becomes a mechanism any workflow can use) and decision record `the-engine-names-no-workflow` (accepted); `security.spec.md` (SEC-B5: no person-typed value on argv or in the environment; SEC-B6: a detached child gets only a random ticket that names a hand-off file and checks every value of it; SEC-B7: the sanctioned launch sites, with a source-scan test), `local-observability-store.spec.md` (LOS-B7 to LOS-B9, LOS-B14), `durability-and-resume.spec.md`, `workspace-and-concurrency.spec.md` (WSP-B9), `supervision-cost.spec.md` (SCO-B11), `engine-cli.spec.md` (CLI-B27); decision records `a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop`, `threads-snapshot-settings-and-reapply-them-on-resume`, `observers-read-files-not-sockets`. Discovery may choose otherwise and says why.

- `--detach` runs resolve and preflight in the foreground, then starts the same verb through `detach.py` with a ticket that names a hand-off file holding the resolved arguments (SEC-B6): the request text and feedback are never on a command line.
- Standard output and error of the child go to the run folder's logs (kinds `run` and `stderr` exist in `logs`); the exit document is written beside `exit.json`. After `o1-stop-document.md` the stop document is the read for a paused, stopped or failed run.
- The foreground prints `{"thread_id", "detached": true, "pid", "wait": "tempergraph wait <thread>"}`.
- The option is the engine's own and names no workflow; a package declares nothing for it.
- No accepted decision record is moved by this. An accepted record is never rewritten: if discovery finds one in the way, it adds a pointer or a superseding record, or asks the owner.

## Out of scope

- A queue or a limit on parallel runs; machine guards (load, temperature, memory).
- Windows service or systemd units; running on another machine.
- Clearing temp folders (#296).
- The guide and skill text for a detached start (`o4-operate-skill.md`).

## Later slices

- The schedule tick starts its runs the same way; `supervision` counts a detached run's calls.

Likely files: `engine/src/tempergraph/detach.py`, `cli/main.py` (the `run` and `resume` parsers, `cmd_run`, `cmd_resume`), `run/runner.py`, `docs/specs/engine-cli.spec.md`, `security.spec.md`, `durability-and-resume.spec.md`, tests beside them, the version files and one change note.

Must not run beside: `o1-stop-document.md`, `o2-wait-for-agents.md` (`cli/main.py`, `engine-cli.spec.md`; `o2` also `durability-and-resume.spec.md`); `i295b` (`cli/main.py`, `durability-and-resume.spec.md`), `i296`, `i256`, `i211a`, `i255b` and the live `i189b` (`run/runner.py`; `i296` and `i256` also `cli/main.py`), `i277c-cost-signal.md` (`cli/main.py`), `i301a` (`security.spec.md`), `i282` (`engine-cli.spec.md`). May run beside `i134` (package only), `i300`, `i303`, `i189c-previews.md`, `r3-suite-reuse.md` (no shared file) and `o4-operate-skill.md` by files, but `o4` is ordered after it.

Order: after `o1-stop-document.md` (same parser file; independent of its content), before `o2-wait-for-agents.md`.
