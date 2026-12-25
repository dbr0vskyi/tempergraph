"""A lost runner is a final exit (SIL-B29 to SIL-B32).

A thread whose lock is free and whose newest segment started and wrote no `run_exit` lost its runner (killed,
crashed or cut off by its caller's timeout: the engine cannot tell them apart, RDD-B14). The verb `handover` calls
`settle` to write that segment as an exit with code 5 and reason `runner_lost`, with the records of SIL-B8, and to
hand it to the loop once per thread; no read verb calls it. The readers themselves (`durability.status`,
`observe.attention`, `observe.detail`) stay pure and ask `awaits_hand_over`. The thread's run lock, taken without
waiting, is the claim (DUR-B10): a verb that finds it held skips the thread. Nothing here prints, starts a session
or writes a `run_exit`.
"""

from __future__ import annotations

import contextlib
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.contracts import RunOptions, WorkflowSpec
from tempergraph.durability.lock import LockHeld, RunLock, is_held
from tempergraph.durability.status import Selector, _read, select, split_thread
from tempergraph.executors.registry import Registry, default_registry
from tempergraph.improve import child, params
from tempergraph.run.log import CostTotals, Ledger, RunLog
from tempergraph.store.layout import lock_path, run_dir

REASON = "runner_lost"
EXIT_CODE = 5


def _when(ts: Any) -> datetime | None:
    try:
        got = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return None
    return got if got.tzinfo else got.replace(tzinfo=UTC)


def _lost(records: list[dict[str, Any]], now: datetime) -> dict[str, Any] | None:
    """The `run_started` record of the newest segment when it has no `run_exit` and the log is inside the window."""
    start = max((i for i, r in enumerate(records) if r.get("kind") == "run_started"), default=None)
    if start is None or any(r.get("kind") == "run_exit" for r in records[start:]):
        return None
    newest = _when(records[-1].get("ts"))
    days = float(params.value("lost_runner.window_days"))
    if newest is None or now - newest > timedelta(days=days):
        return None
    return records[start]


def _recorded(rows: list[dict[str, Any]], tid: str, started: Mapping[str, Any]) -> bool:
    """SIL-B30: the segment already has its `runner_lost` row: one at or after the segment's `run_started`."""
    at = _when(started.get("ts"))
    return any(r.get("kind") == "run_segment" and r.get("thread_id") == tid and r.get("reason") == REASON
               and (at is None or (_when(r.get("ts")) or at) >= at) for r in rows)


def awaits_hand_over(root: Path, spec: WorkflowSpec, tid: str) -> bool:
    """LRH-B5: the thread's newest segment is a lost runner inside the window that `handover` has not recorded; the
    lock is free. Read-only: creates and writes nothing."""
    from tempergraph.run import runner

    task = split_thread(tid)[1]
    log_path = run_dir(root, spec.name, task) / "run.jsonl"
    try:
        if is_held(lock_path(root, spec.name, task)) or not log_path.exists():
            return False
        started = _lost(runner._log_records(log_path), datetime.now(UTC))
        return started is not None and not _recorded(runner.ledger_rows(root), tid, started)
    except Exception:  # noqa: BLE001
        return False


def _settle_thread(root: Path, spec: WorkflowSpec, tid: str, registry: Registry,
                   caller: Mapping[str, Any] | None = None) -> str | None:
    """The result of one thread: `handed_over`, `already_handed_over`, `failed`, or None for a thread this call
    does not meet (a live runner, a held lock, no lost segment)."""
    from tempergraph.improve.record import record_exit
    from tempergraph.run import runner

    task = split_thread(tid)[1]
    path = lock_path(root, spec.name, task)
    log_path = run_dir(root, spec.name, task) / "run.jsonl"
    now = datetime.now(UTC)
    if is_held(path) or not log_path.exists():
        return None  # a probe creates nothing: a thread with a live runner or no lost segment is left as it is
    probe = _lost(runner._log_records(log_path), now)
    if probe is None:
        return None
    try:
        if _recorded(runner.ledger_rows(root), tid, probe):
            return "already_handed_over"  # read-only: no lock, nothing written
    except Exception:  # noqa: BLE001
        return "failed"
    lock = RunLock(path)
    try:
        lock.acquire()  # DUR-B10: without waiting; a verb that finds it held skips the thread
    except LockHeld:
        return None
    row_written = False
    try:
        records = runner._log_records(log_path)  # read again under the lock
        started = _lost(records, now)
        rows = runner.ledger_rows(root)
        if started is None:
            return None
        if _recorded(rows, tid, started):
            return "already_handed_over"
        snap, _ = _read(root, spec, tid)  # the thread's last checkpoint: its request, outputs and spend
        values = snap.values or {}
        cost = CostTotals.from_json((values.get("run") or {}).get("cost"))
        settings = runner.RunSettings()
        ledger = Ledger(path=root / "ledger.jsonl")
        row = {"kind": "run_segment", "thread_id": tid, "workflow": spec.name, "workflow_version": spec.version,
               **runner.join_keys(root, settings), "exit_code": EXIT_CODE, "reason": REASON, "cost": cost.to_json(),
               "origin": started.get("origin") or settings.origin, "stage": runner._stage(spec, settings)[0],
               "settings_digest": started.get("settings_digest"), "overridden_keys": started.get("overridden_keys"),
               "grants": [], **({"suite_trial": True} if started.get("suite_trial") else {})}
        if caller:
            row["caller"] = dict(caller)  # CLI-B16, PRV-B16: who ran the verb, no text of the run
        ledger.append(row)
        if ledger.failures:
            return "failed"  # nothing is recorded without its ledger row, so a later look tries again
        row_written = True
        written = next((r for r in reversed(runner.ledger_rows(root)) if r.get("kind") == "run_segment"
                        and r.get("thread_id") == tid), row)
        log = RunLog(log_path)
        summary = record_exit(root, spec, task, log_path, values, written)
        from tempergraph.improve.reliability import after_exit

        summary["labels"] = after_exit(root, spec.name, task, written)
        log.write("finding_recorded", **summary)
        if child.started_for(root, spec.name, task, tid, REASON):  # SIL-B31: once per thread
            return "handed_over"
        judges = (started.get("executors") or {}).get("judges") or {}
        snap_options = (values.get("run") or {}).get("options") or {}  # as `settle_resume` reads them (PRP-B31)
        options = RunOptions(settings={k: dict(v) for k, v in (snap_options.get("settings") or {}).items()},
                             profiles=tuple(snap_options.get("profiles") or ()))
        runner.hand_to_loop(root, spec, task, tid, summary, None, registry, judges,
                            run_cost_usd=cost.reported + cost.estimated_only, trigger=REASON, options=options)
        return "handed_over"
    except Exception:  # noqa: BLE001
        return "handed_over" if row_written else "failed"  # a loop that did not start leaves the recorded exit
    finally:
        lock.release()


def settle(root: Path, specs: Mapping[str, WorkflowSpec], selector: str | None = None,
           registry: Registry | None = None, caller: Mapping[str, Any] | None = None) -> list[dict[str, str]]:
    """Hands every lost runner of the selected threads to the loop and returns one `{thread_id, result}` for each
    lost runner it met; every failure is caught, per thread (SIL-B32)."""
    out: list[dict[str, str]] = []
    with contextlib.suppress(Exception):
        found = select(root, specs, Selector(value=selector))
        for spec, tid in found:
            try:
                got = _settle_thread(root, spec, tid, registry or default_registry(), caller)
            except Exception:  # noqa: BLE001
                got = "failed"
            if got is not None:
                out.append({"thread_id": tid, "result": got})
    return out
