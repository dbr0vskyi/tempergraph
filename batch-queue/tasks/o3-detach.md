`run --detach` and `resume --detach`: the engine owns the process of a detached run (issue: #321)

Owner request of 2026-12-01 (P2). Engine only (`plugins/tempergraph`); the engine names no workflow. An agent's background command is killed after 2 hours, and a run takes 2 to 8. So every operator builds a launcher: in one week 143 launcher calls (34 `run`, 107 `resume`), then 160 reads of its exit file, 46 of its log, 38 process listings and a path prefix on 222 calls. The engine does not count calls made through a launcher as its own, so the cost of supervising stays unmeasured (SCO-B11).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Measured, engine 0.6.1:

- `run` and `resume` have no detach option (`tempergraph run --help`, `resume --help`). The engine has one launcher for detached children (`engine/src/tempergraph/detach.py`, SEC-B5 to SEC-B7): a fixed table of module and argument words, own session, the three standard streams closed. It starts the stats flusher, the loop child and the hook runner; its docstring says the schedule tick's `run` joins it later.
- What a run prints at its exit (the JSON outcome, the resume command, the `next` reads) goes to standard output only. A detached run's output is lost unless the launcher keeps it; the run folder's `exit.json` holds the exit code and reason (LOS-B7 to LOS-B9).
- A runner that dies leaves the thread `unfinished`; `status`, `stop` and `attention` then record exit 5 `runner_lost` (`improve/lost.py`). `status --detail` has `health.alive` and `health.orphaned`.
- `wait` already reads everything a caller needs from the state root; nothing needs the launcher's exit file.
- The launcher in use sets a temp folder on disk and outside the home folder, and clears test temp folders older than a day (#296).

## Acceptance criteria

1. `run` and `resume` can start the run so that the command returns as soon as the run is started and the run goes on after the calling process, its shell and its session end.
2. The command's own output then names the thread and says how to wait for it and how to read it; a refusal (exit 2) is still reported by the command itself, before anything is detached, with the same message and nothing spent.
3. Everything the run would have printed at its exit is readable afterwards through a verb, for a paused, stopped, failed and finished run.
4. `wait`, `status`, `attention` and `stop` treat a detached run as any other; a detached run whose process is gone is reported as a lost runner as today.
5. The detached process gets the engine it was started with, the settings and the caller facts (who decided, relayed or not) of the command that started it; a decision's `--reason` rule holds unchanged.
6. Starting detached passes no text of a person through a shell: the launcher's rules for a detached child (SEC-B5 to SEC-B7) hold or are extended in the spec with the reason.
7. A second detached start of a thread whose run is alive is refused as a concurrent start is today.
8. The specs stay within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass. Ids and version numbers are assigned at merge.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; no criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: `security.spec.md` (SEC-B5 to SEC-B7), `local-observability-store.spec.md` (LOS-B7 to LOS-B9), `durability-and-resume.spec.md`, `workspace-and-concurrency.spec.md` (WSP-B9), `supervision-cost.spec.md` (SCO-B11). Discovery may choose otherwise and says why.

- `--detach` runs resolve and preflight in the foreground, then re-executes the same verb without the flag through `detach.py`, with the resolved arguments written to a file in the run folder and only its path on the command line (so SEC-B6 holds: no person's text in argv).
- Standard output and error of the child go to the run folder's logs (kinds `run` and `stderr` exist in `logs`), and the exit document is written beside `exit.json`; `status <thread> --detail` or the stop document prints it.
- The foreground prints `{"thread_id", "detached": true, "pid", "wait": "tempergraph wait <thread>"}`.

## Out of scope

- A queue or a limit on parallel runs; machine guards (load, temperature, memory).
- Windows service or systemd units; running on another machine.
- Clearing temp folders (#296).

## Later slices

- The schedule tick starts its runs the same way; `supervision` counts a detached run's calls.

Likely files: `engine/src/tempergraph/detach.py`, `cli/main.py`, `run/runner.py`, `docs/specs/engine-cli.spec.md`, `security.spec.md`, `durability-and-resume.spec.md`, `docs/guides/running-workflows.guide.md`, `skills/operate/SKILL.md`, tests beside them, the version files and one change note.

Order: independent of `o1` and `o2`; not beside a run that edits `detach.py` or the `run` parser in `cli/main.py`.
