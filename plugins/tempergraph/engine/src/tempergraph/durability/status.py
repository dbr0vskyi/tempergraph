"""Classification, the status document and wait (DUR-B9, DUR-B11, DUR-B4, DUR-B5).

All three are read-only and model-free: the checkpoint opens read-only, the lock is probed without
being created, and nothing is written. A wait rebuilds a row only when a file or the lock changed.

Fields the run has not recorded yet are left out, never zeroed (CON-B14, CON-B1, CON-B15).
"""

from __future__ import annotations

import contextlib
import json
import time
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tempergraph.constants import SCHEMA, ExitCode
from tempergraph.contracts import ThreadState, WorkflowSpec, thread_id
from tempergraph.durability import alias as aliases
from tempergraph.durability import engine_file
from tempergraph.durability.lock import is_held
from tempergraph.durability.thread_list import thread_ids_of
from tempergraph.model import flow
from tempergraph.store.layout import checkpoint_path, lock_path, now_iso, run_dir

if TYPE_CHECKING:  # the graph library is imported only where a checkpoint is read (RVL-B3)
    from tempergraph.durability.checkpoint import Snapshot

RUN_FIELDS = ("attempt_in_flight", "last_verdict", "cost", "executors", "label", "origin", "rerun_of", "reruns",
              "settings_digest", "overridden_keys", "parent", "schedule", "resume_count", "engine", "engine_pin", "exit_code")


def split_thread(tid: str) -> tuple[str, str]:
    workflow, _, task = tid.partition("/")
    return workflow, task


def _read(state_root: Path, spec: WorkflowSpec, tid: str) -> tuple[Snapshot, bool]:
    from tempergraph.durability.checkpoint import Snapshot, observer_graph, open_readonly, snapshot

    _, task = split_thread(tid)
    held = is_held(lock_path(state_root, spec.name, task))
    with open_readonly(engine_file.checkpoint_of(state_root, spec.name, task)) as saver:
        if saver is None:
            return Snapshot(exists=False), held
        return snapshot(observer_graph(spec, saver), tid), held


def breakpoint_at(state_root: Path, workflow: str, task_id: str) -> dict[str, Any] | None:
    """The operator breakpoint a thread is paused at, if any (FLX-B10): a marker beside the run log."""
    try:
        doc = json.loads((run_dir(state_root, workflow, task_id) / "breakpoint.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _state(state_root: Path, spec: WorkflowSpec, tid: str, snap: Snapshot, held: bool) -> ThreadState:
    from tempergraph.durability.checkpoint import classify_snapshot

    state = classify_snapshot(snap, held)
    if state is ThreadState.UNFINISHED and breakpoint_at(state_root, spec.name, split_thread(tid)[1]):
        return ThreadState.PAUSED  # nothing of the next unit ran; a person's `proceed` runs it
    return state


def classify(state_root: Path, spec: WorkflowSpec, task_id: str) -> ThreadState:
    """DUR-B9, DUR-B11 `classify`: read-only; creates nothing."""
    tid = thread_id(spec.name, task_id)
    snap, held = _read(state_root, spec, tid)
    return _state(state_root, spec, tid, snap, held)


def resume_command(workflow: str, tid: str, decisions: list[str] | None = None) -> str:
    from tempergraph.improve.pause_facts import OPERATOR_REASONS

    cmd = f"tempergraph resume {workflow} {split_thread(tid)[1]}"
    return cmd + (f" --decision <{'|'.join(decisions)}> --reason <{'|'.join(OPERATOR_REASONS)}>"
                  if decisions else "")


def _pending(workflow: str, tid: str, snap: Snapshot) -> list[dict[str, Any]]:
    out = []
    for node, payload in snap.interrupts:
        p = payload if isinstance(payload, dict) else {}
        unit = node.rsplit(".", 1)[0] if node.endswith(".human") else node
        g = {"unit": unit, "item": p.get("item"), "kind": p.get("kind", "escalation"),
             "resume": p.get("resume") or resume_command(workflow, tid, p.get("decisions"))}
        if p.get("reason") == "usage_limit":  # DUR-B13: the instant the account's limit lifts, value or None
            g["usage_limit_resets_at"] = p.get("usage_limit_resets_at")
        if p.get("deadline_at"):  # FLX-B8: overdue until someone applies the deadline
            g["deadline_at"] = p["deadline_at"]
            g["on_deadline"] = p.get("on_deadline")
            with contextlib.suppress(ValueError, TypeError):
                due = datetime.fromisoformat(str(p["deadline_at"]))
                g["overdue"] = datetime.now(due.tzinfo) >= due
        out.append(g)
    return out


def _input_counts(state_root: Path, workflow: str, tid: str, gates: list[dict[str, Any]], snap: Snapshot) -> None:
    """ASK-B4: an `input` gate's count of required questions still unanswered, from the answers file."""
    for g in gates:
        if g["kind"] != "input":
            continue
        qs = ((snap.values.get("attempts") or {}).get(g["unit"]) or {}).get("questions") or []
        try:
            doc = json.loads((run_dir(state_root, workflow, split_thread(tid)[1]) / "answers"
                              / f"{g['unit']}.json").read_text(encoding="utf-8"))
            have = set(doc.get("answers") or {})
        except (OSError, ValueError, AttributeError):
            have = set()
        g["questions"] = len(qs)
        g["unanswered"] = sum(1 for q in qs if q.get("required", True) and q.get("name") not in have)


def _settings(state_root: Path, spec: WorkflowSpec, options: Any) -> dict[str, Any]:
    """RST-B27: the thread's digest and overridden keys from its snapshot, and `settings_stale` when the
    settings files now resolve differently. Read-only; a snapshot it cannot read adds nothing."""
    if not isinstance(options, dict) or not options.get("settings"):
        return {}
    from tempergraph import settings as rst
    from tempergraph.contracts import RunOptions
    from tempergraph.store.layout import home_path

    try:
        opts = RunOptions(settings={k: dict(v) for k, v in options["settings"].items()},
                          profiles=tuple(options.get("profiles") or ()))
        then = rst.resolve(spec, opts)
        out: dict[str, Any] = {"settings_digest": then.digest, "overridden_keys": rst.overridden_keys(then)}
        files = rst.load_files(state_root, home_path())
        out["settings_stale"] = None if files.errors else rst.resolve(spec, opts, files).digest != then.digest
        return out
    except Exception:  # noqa: BLE001 - a status row never fails on its settings (DUR-B10, DUR-B3, DUR-B11)
        return {}


def _lineage(state_root: Path, workflow: str, tid: str, run: Mapping[str, Any]) -> dict[str, Any]:
    """RRN-B17, RRN-B18: the source of a rerun (from the thread's state) and the reruns made from it (`lineage.json`)."""
    out: dict[str, Any] = {}
    src = run.get("rerun_of") or (run.get("meta") or {}).get("rerun_of")
    if isinstance(src, dict):
        out["rerun_of"] = {k: src.get(k) for k in ("thread", "unit", "checkpoint_id", "workflow_version")}
    try:
        doc = json.loads((run_dir(state_root, workflow, split_thread(tid)[1]) / "lineage.json").read_text("utf-8"))
        made = [{"thread": x.get("thread"), "from": x.get("from"), "at": x.get("at"),
                 **({"same_branch": True} if x.get("same_branch") else {})}
                for x in doc.get("reruns") or [] if isinstance(x, dict)]
        superseded = doc.get("superseded_by") if isinstance(doc, dict) else None
    except (OSError, ValueError, AttributeError):
        made, superseded = [], None
    if made:
        out["reruns"] = made
    if isinstance(superseded, str):
        out["superseded_by"] = superseded  # RRN-B17, RRN-B18: a `--same-branch` rerun took this finished thread's branch
    return out


def row(state_root: Path, spec: WorkflowSpec, tid: str) -> dict[str, Any]:
    snap, held = _read(state_root, spec, tid)
    state = _state(state_root, spec, tid, snap, held)
    gates = _pending(spec.name, tid, snap)
    _input_counts(state_root, spec.name, tid, gates, snap)
    bp = breakpoint_at(state_root, spec.name, split_thread(tid)[1]) if state is ThreadState.PAUSED and not gates \
        else None
    if bp:
        gates.append({"unit": bp.get("unit"), "item": None, "kind": "breakpoint", "resume": bp.get("resume")})
    r: dict[str, Any] = {"thread_id": tid, "workflow": spec.name, "state": str(state), "alive": held,
                         "pending_gates": gates,
                         "log_path": str(run_dir(state_root, spec.name, split_thread(tid)[1]) / "run.jsonl")}
    if state is ThreadState.RUNNING and held:  # DUR-B21: a wait for the machine's turn that has begun and not ended
        from tempergraph.run.command_turn import no_live_command, open_wait
        from tempergraph.store.layout import home_path

        pending = open_wait(run_dir(state_root, spec.name, split_thread(tid)[1]) / "run.jsonl")
        if pending is not None:
            with contextlib.suppress(Exception):  # DUR-B22: a status row never fails on the turn file
                if no_live_command(home_path()):
                    pending["holder_no_live_command"] = True
            r["turn_wait"] = pending
        from tempergraph.run import outside_read

        calling = outside_read.open_asked(run_dir(state_root, spec.name, split_thread(tid)[1]) / "run.jsonl")
        if calling is not None:  # ORD-B3: a call to an outside source that has not ended
            r["outside_wait"] = calling
    if state is ThreadState.UNFINISHED:  # DUR-B15: an unfinished thread continues with the plain command
        r["resume"] = resume_command(spec.name, tid)
        if not held:  # LRH-B5: a lost runner that awaits hand-over names the verb; read-only
            from tempergraph.improve import lost

            if lost.awaits_hand_over(state_root, spec, tid):
                r["hand_over"] = f"tempergraph handover {tid}"
    limited = [g["usage_limit_resets_at"] for g in gates if "usage_limit_resets_at" in g]
    if limited:  # DUR-B13: the latest reset of the pending usage-limit pauses
        known = [x for x in limited if x is not None]
        r["usage_limit_resets_at"] = max(known) if known else None
    run = snap.values.get("run") or {}
    for key in RUN_FIELDS:
        if key in run:
            r[key] = run[key]
    continued = (run.get("meta") or {}).get("continues")  # CTN-B7: the thread this one continues and the adjustment
    if continued:
        r["continues"] = dict(continued)
    if (run.get("meta") or {}).get("suite_trial"):  # EVS-B41: the thread is a trial of an eval suite
        r["suite_trial"] = True
    sched = (run.get("meta") or {}).get("schedule")  # TCK-B24: a scheduled run's fire, beside `parent`
    if sched and "schedule" not in r:
        r["origin"], r["schedule"] = "schedule", dict(sched)
    if run.get("degraded"):  # FLX-AC4: a run that took a fallback is never shown without it
        r["degraded"] = True
        r["degraded_unit"] = (run["degraded"] or {}).get("unit")
    fin = snap.values.get("finalized") or {}
    if fin.get("manual_steps") or fin.get("outcome") == "error":  # FIN-B8: the steps a person still has to take
        r["finalizer"] = {"outcome": fin.get("outcome"), "reason": fin.get("reason") or "",
                          "manual_steps": list(fin.get("manual_steps") or [])}
    r.update(_settings(state_root, spec, run.get("options")))
    r.update(_lineage(state_root, spec.name, tid, run))
    try:  # DUR-B17: the two filing words of the newest loop summary; none before a child has ended
        from tempergraph.improve import loop_summary

        newest = loop_summary.thread_newest(state_root, spec.name, split_thread(tid)[1]) or {}
        r.update({k: newest[k] for k in ("filing", "filing_source") if newest.get(k)})
        r.update({k: newest[k] for k in ("capped", "issue_cap") if newest.get(k) is not None})  # a 0 is shown
        if isinstance(newest.get("sent"), list):  # SIL-B65: the reports of the thread's newest exit, with their links
            r["reports"] = {"sent": [dict(x) for x in newest["sent"] if isinstance(x, dict)],
                            "waiting": int(newest.get("waiting") or 0), "withheld": int(newest.get("withheld") or 0)}
    except Exception:  # noqa: BLE001 - a status row never fails on the loop's files (DUR-B10)
        pass
    ws = (snap.values.get("workspace") or {})
    if ws:
        r["workspace"] = {k: ws.get(k) for k in ("mode", "path", "branch", "state") if k in ws}
    exit_path = run_dir(state_root, spec.name, split_thread(tid)[1]) / "exit.json"
    if exit_path.exists() and state is not ThreadState.RUNNING:
        try:
            ex = json.loads(exit_path.read_text(encoding="utf-8"))
            r.setdefault("exit_code", ex.get("exit_code"))
            r["exit_reason"] = ex.get("reason")
        except (OSError, ValueError):
            pass
    name = aliases.alias_of(state_root, tid)
    if name:
        r["alias"] = name
    from tempergraph.durability import carry

    carried = carry.marker(state_root, spec.name, split_thread(tid)[1])
    if carried.get("on") or carried.get("state") in ("unpushed", "delete_failed"):  # CAR-B5, CAR-B8, CAR-B11, CAR-B6
        r["carry"] = carried.get("state") or "on"
    eng = engine_file.read(state_root, spec.name, split_thread(tid)[1])  # MIG-B8
    if (eng.get("last_on") or {}).get("engine_version"):
        r["engine"] = eng["last_on"]["engine_version"]
        r["engine_digest"] = eng["last_on"].get("engine_digest")  # the build and program of the last process
        r["program"] = eng["last_on"].get("program")
    if eng.get("pinned"):
        r["engine_pin"] = dict(eng["pinned"])
    from tempergraph.package.loader import full_version

    # TPC-B3: the version the thread's latest process ran on, and the registered one (null where there is none)
    r["workflow_version"] = engine_file.last(eng).get("workflow_version") or None
    r["registered_version"] = full_version(spec) if spec.package_root is not None else None
    if snap.next and state is ThreadState.UNFINISHED:
        r["next"] = [n for n in snap.next if n != flow.FINALIZER] or list(snap.next)
    return r


@dataclass(frozen=True, kw_only=True)
class Selector:
    """A thread id, an alias, a workflow name, or everything (None)."""

    value: str | None = None


def thread_names(state_root: Path, workflow: str) -> list[str]:
    """Every thread of a workflow in the databases of the checkpoint formats this engine resumes (MIG-B12, MIG-B13,
    MIG-B14), listed without the graph library and without the workflow's package."""
    out: list[str] = []
    for fmt in sorted({*engine_file.resumes(), engine_file.checkpoint_format()}):
        out += [t for t in thread_ids_of(checkpoint_path(state_root, workflow, fmt)) if t not in out]
    return out


def _threads(state_root: Path, spec: WorkflowSpec) -> list[str]:
    return thread_names(state_root, spec.name)


def select(state_root: Path, specs: Mapping[str, WorkflowSpec], sel: Selector) -> list[tuple[WorkflowSpec, str]]:
    """The threads a selector names. `specs` may load a package on the first access of its name (RVL-B1): a thread
    id or an alias loads the package of that thread's workflow only."""
    v = sel.value
    if v is None or v in specs:
        names = [v] if v else sorted(specs)
        return [(specs[n], t) for n in names for t in _threads(state_root, specs[n])]
    if "/" in v and split_thread(v)[0] in specs:
        return [(specs[split_thread(v)[0]], v)]

    def live(t: str) -> bool:
        from tempergraph.durability.checkpoint import classify_snapshot

        w = split_thread(t)[0]
        return w in specs and classify_snapshot(*_read(state_root, specs[w], t)) not in (
            ThreadState.FINISHED, ThreadState.NONE)

    tid = aliases.resolve(state_root, v, live)
    if tid and split_thread(tid)[0] in specs:
        return [(specs[split_thread(tid)[0]], tid)]
    return []


def listed(state_root: Path, specs: Mapping[str, WorkflowSpec], sel: Selector | None = None,
           ) -> Iterator[tuple[WorkflowSpec, str, dict[str, Any] | None]]:
    """LOS-B24, LOS-B26: each selected thread with its current short record, or None when it has none (missing,
    unreadable, of a later schema, not finished or older than its run log). A thread with a record is read from no
    checkpoint here; the caller reads the others in full."""
    from tempergraph.store import short_record

    for spec, tid in select(state_root, specs, sel or Selector()):
        yield spec, tid, short_record.read_current(state_root, spec.name, split_thread(tid)[1])


def status(state_root: Path, specs: Mapping[str, WorkflowSpec], sel: Selector | None = None) -> dict[str, Any]:
    rows = []
    for spec, tid in select(state_root, specs, sel or Selector()):
        try:
            rows.append(row(state_root, spec, tid))
        except Exception as exc:  # noqa: BLE001 - one unreadable thread marks only its row (DUR-B10, DUR-B3, DUR-B11)
            rows.append({"thread_id": tid, "workflow": spec.name, "state": "unreadable", "error": type(exc).__name__})
    return {"schema_version": SCHEMA["status"], "generated_at": now_iso(), "threads": rows}


# ---------------------------------------------------------------------------------------------
# wait (DUR-B5)


@dataclass(kw_only=True)
class WaitOutcome:
    state: str
    exit_code: ExitCode
    row: dict[str, Any] = field(default_factory=dict)
    reason: str = ""
    threads: list[dict[str, Any]] = field(default_factory=list)


EXIT_FOR = {"finished": ExitCode.FINISHED, "paused": ExitCode.PAUSED, "stopped": ExitCode.STOPPED,
            "unfinished": ExitCode.STOPPED, "none": ExitCode.USAGE}


def _recorded_or_state(r: dict[str, Any]) -> ExitCode:
    """A thread's recorded exit code, or the one its state gives; 124 belongs to a wait alone, so a record of it is not read."""
    code = r.get("exit_code")
    if isinstance(code, int) and code in set(ExitCode) and code != ExitCode.WAIT_TIMEOUT:
        return ExitCode(code)
    return EXIT_FOR.get(r["state"], ExitCode.INTERNAL)


def _signature(paths: list[Path]) -> tuple[tuple[int, int], ...]:
    sig = []
    for p in paths:
        try:
            st = p.stat()
            sig.append((st.st_size, st.st_mtime_ns))
        except OSError:
            sig.append((-1, -1))
    return tuple(sig)


def _observed(paths: list[Path], lock: Path) -> tuple[Any, ...]:
    """What a waiter compares between polls: the files' sizes and times and whether the run lock is held.

    The release of the lock moves no watched file, so the held flag is part of the value (DUR-B18)."""
    return (_signature(paths), is_held(lock))


def wait(state_root: Path, spec: WorkflowSpec, tid: str, timeout_s: float, *, poll_s: float = 0.5,
         clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep) -> WaitOutcome:
    """Block until the thread pauses, ends or records a new verdict, or the timeout passes.

    Polls file sizes and times and the run lock, and rebuilds the row only when a file or the lock changed."""
    _, task = split_thread(tid)
    db = engine_file.checkpoint_of(state_root, spec.name, task)
    lock = lock_path(state_root, spec.name, task)
    watched = [db, db.with_name(db.name + "-wal"), lock, run_dir(state_root, spec.name, task) / "run.jsonl"]
    start = clock()
    sig: tuple[Any, ...] | None = None
    first_verdict: Any = None
    last: dict[str, Any] = {}
    first_state: str | None = None

    def entry(state: str) -> list[dict[str, Any]]:
        e: dict[str, Any] = {"thread_id": tid, "state": state}
        if state != "running":
            e["stopped_before_wait"] = first_state != "running"
        return [e]

    while True:
        now_sig = _observed(watched, lock)
        if now_sig != sig:
            sig = now_sig
            r = last = row(state_root, spec, tid)
            if first_state is None:
                first_state = r["state"]
            verdict = r.get("last_verdict")
            if first_verdict is None:
                first_verdict = verdict if verdict is not None else ""
            elif verdict is not None and verdict != first_verdict:
                return WaitOutcome(state=r["state"], exit_code=ExitCode.FINISHED, row=r, reason="verdict",
                                   threads=entry(r["state"]))
            if r["state"] != "running":
                exit_code = _recorded_or_state(r)
                return WaitOutcome(state=r["state"], exit_code=exit_code, row=r, reason="state",
                                   threads=entry(r["state"]))
        if timeout_s and clock() - start >= timeout_s:  # 0 is no time limit
            return WaitOutcome(state="running", exit_code=ExitCode.WAIT_TIMEOUT, row=last, reason="timeout",
                               threads=entry(last.get("state", "running")) if last else [])
        sleep(poll_s)


@dataclass(kw_only=True)
class WaitAnyOutcome:
    state: str
    exit_code: ExitCode
    row: dict[str, Any] = field(default_factory=dict)
    reason: str = ""
    threads: list[dict[str, Any]] = field(default_factory=list)


def wait_any(state_root: Path, threads: list[tuple[WorkflowSpec, str]], timeout_s: float, *, poll_s: float = 0.5,
             clock: Callable[[], float] = time.monotonic,
             sleep: Callable[[float], None] = time.sleep, skip_stopped: bool = False) -> WaitAnyOutcome:
    """DUR-B16: block until the first of several threads is not running (a pause or any end), or the timeout passes.

    A new gate verdict on a running thread does not end the wait. Each thread's row is rebuilt only when one of its
    files or its run lock changed."""
    watched: list[list[Path]] = []
    locks: list[Path] = []
    for spec, tid in threads:
        _, task = split_thread(tid)
        db = engine_file.checkpoint_of(state_root, spec.name, task)
        locks.append(lock_path(state_root, spec.name, task))
        watched.append([db, db.with_name(db.name + "-wal"), locks[-1],
                        run_dir(state_root, spec.name, task) / "run.jsonl"])
    sigs: list[tuple[Any, ...] | None] = [None] * len(threads)
    states: dict[str, str] = {}
    rows: dict[str, dict[str, Any]] = {}
    first_states: dict[str, str] = {}
    start = clock()

    def entries() -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for _, t in threads:
            e: dict[str, Any] = {"thread_id": t, "state": states.get(t)}
            if t in states and states[t] != "running":
                e["stopped_before_wait"] = first_states[t] != "running"
            out.append(e)
        return out

    while True:
        for i, (spec, tid) in enumerate(threads):
            now_sig = _observed(watched[i], locks[i])
            if now_sig == sigs[i]:
                continue
            sigs[i] = now_sig
            r = rows[tid] = row(state_root, spec, tid)
            states[tid] = r["state"]
            first_states.setdefault(tid, r["state"])
        # WTV-B13: with skip_stopped only threads running at the first poll can end the wait (all, when none ran)
        watch_all = not skip_stopped or not any(s == "running" for s in first_states.values())
        for _, tid in threads:
            if not watch_all and first_states.get(tid) != "running":
                continue
            if tid in states and states[tid] != "running":
                r = rows[tid]
                exit_code = _recorded_or_state(r)
                return WaitAnyOutcome(state=r["state"], exit_code=exit_code, row=r, reason="state",
                                      threads=entries())
        if timeout_s and clock() - start >= timeout_s:  # 0 is no time limit
            return WaitAnyOutcome(state="running", exit_code=ExitCode.WAIT_TIMEOUT, reason="timeout",
                                  threads=entries())
        sleep(poll_s)
