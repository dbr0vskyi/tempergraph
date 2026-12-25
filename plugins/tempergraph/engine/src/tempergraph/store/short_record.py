"""The short record of a thread (LOS-B23 to LOS-B26): `runs/<workflow>/<task_id>/short-record.json`.

A thread's last process writes it as the last file of its end, so a read of every thread answers a finished thread from
it and opens neither its run log nor its checkpoint. It is replaced whole (temporary file, then replace), carries a
`schema_version`, and is current only when it says `finished` and is no older than the run log.
"""

from __future__ import annotations

import contextlib
import json
from pathlib import Path
from typing import Any

from tempergraph.docs import write_json
from tempergraph.store.layout import run_dir

SCHEMA_VERSION = 1
NAME = "short-record.json"


def _records(log: Path) -> tuple[list[dict[str, Any]], int]:
    """The records of a run log and the number of bytes they were read from."""
    out: list[dict[str, Any]] = []
    try:
        data = log.read_bytes()
    except OSError:
        return out, 0
    for line in data.decode("utf-8", errors="replace").splitlines():
        with contextlib.suppress(ValueError):
            r = json.loads(line)
            if isinstance(r, dict) and isinstance(r.get("seq"), int):
                out.append(r)
    return out, len(data)


def build(root: Path, workflow: str, task_id: str, row: dict[str, Any]) -> dict[str, Any]:
    """The record of a thread from its status row, its exit file (the row's exit fields) and its run log."""
    recs, size = _records(run_dir(root, workflow, task_id) / "run.jsonl")
    newest = next((r for r in reversed(recs) if r.get("unit")), None)
    visit = None
    if newest is not None:
        entered = [r for r in recs if r.get("kind") == "unit_entered" and r.get("unit") == newest["unit"]]
        visit = entered[-1].get("visit") if entered else None
    held = row.get("cost")
    cost: dict[str, Any] = held if isinstance(held, dict) else {}
    return {"schema_version": SCHEMA_VERSION, "thread_id": row.get("thread_id"), "state": row.get("state"),
            "exit_code": row.get("exit_code"), "exit_reason": row.get("exit_reason"),
            "cost": {"reported": cost.get("reported"), "estimated": cost.get("estimated")},
            "unit": newest.get("unit") if newest else None, "item": newest.get("item") if newest else None,
            "visit": visit, "attempt": newest.get("attempt") if newest else None,
            "last": recs[-1].get("kind") if recs else None, "last_ts": recs[-1].get("ts") if recs else None,
            "log_bytes": size}


def write(root: Path, workflow: str, task_id: str, row: dict[str, Any], log_bytes: int | None = None) -> bool:
    """Write the record atomically; never raises. True when it was written or left to another process: when the run
    log is not `log_bytes` long, a process has written to the thread since the row was read, and its own end writes
    the record (LOS-B27)."""
    try:
        doc = build(root, workflow, task_id, row)
        if log_bytes is not None and doc["log_bytes"] != log_bytes:
            return True
        write_json(run_dir(root, workflow, task_id) / NAME, doc)
    except Exception:  # noqa: BLE001 - a record that cannot be written leaves the exit as it is (LOS-B6)
        return False
    return True


def read_current(root: Path, workflow: str, task_id: str) -> dict[str, Any] | None:
    """The record when it parses, is not of a later schema, says `finished`, is no older than the run log and was built
    from a run log of the length it has now (LOS-B27); a clock that jumped or a copied folder cannot make a changed
    log look unchanged."""
    folder = run_dir(root, workflow, task_id)
    try:
        doc = json.loads((folder / NAME).read_text(encoding="utf-8"))
        wrote = (folder / NAME).stat().st_mtime_ns
        stat = (folder / "run.jsonl").stat()
        logged = stat.st_mtime_ns
    except (OSError, ValueError):
        return None
    if not isinstance(doc, dict) or doc.get("state") != "finished":
        return None
    version = doc.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool) or version > SCHEMA_VERSION:
        return None
    if doc.get("log_bytes") != stat.st_size:
        return None
    return doc if wrote >= logged else None
