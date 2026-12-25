"""One line for each thread (STL-B1 to STL-B14): the facts of a line, the lines a selector list selects and the JSON
document of the lines. Read-only.

A finished thread whose short record is current (LOS-B24) is answered from the record; every other thread is read in
full, from its status row and the newest records of its run log. Alias and carry marker are read at read time by the
status row; the line shows neither.
"""

from __future__ import annotations

import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from tempergraph.constants import SCHEMA
from tempergraph.contracts import WorkflowSpec
from tempergraph.durability import status as st
from tempergraph.store import short_record

OPTION = "--finished"


def _age(ts: Any) -> int | None:
    if not ts:
        return None
    try:
        return max(0, int(time.time() - datetime.fromisoformat(str(ts).replace("Z", "+00:00")).timestamp()))
    except ValueError:
        return None


def _dash(value: Any) -> str:
    return "-" if value is None or value == "" else str(value)


def _waits(row: Mapping[str, Any]) -> list[str]:
    """STL-B5, STL-B11: what the thread waits for, one item for each pause or wait."""
    out: list[str] = []
    for gate in row.get("pending_gates") or []:
        if "usage_limit_resets_at" in gate:
            out.append(f"usage_limit:{_dash(gate['usage_limit_resets_at'])}")
        else:
            out.append(f"person:{_dash(gate.get('kind'))}")
    if row.get("finalizer"):  # STL-B15: steps that a person still has to take, never their text
        out.append("person:manual_steps")
    turn = row.get("turn_wait")
    if isinstance(turn, Mapping):
        out.append(f"turn:{_dash(turn.get('place'))}:{_dash(turn.get('holder'))}")
    outside = row.get("outside_wait")
    if isinstance(outside, Mapping):
        out.append(f"outside:{_dash(outside.get('source'))}")
    return out


def _cost(record: Mapping[str, Any]) -> dict[str, Any]:
    held = record.get("cost")
    cost: Mapping[str, Any] = held if isinstance(held, Mapping) else {}
    return {"reported": cost.get("reported"), "estimated": cost.get("estimated")}


def facts(state_root: Path, spec: WorkflowSpec, tid: str, record: Mapping[str, Any] | None) -> dict[str, Any]:
    """The facts of one line (STL-B4, STL-B5, STL-B11, STL-B14): from the current short record when there is one,
    else from the status row and the run log; `unreadable` when the row cannot be read."""
    waits: list[str] = []
    if record is None:
        try:
            row = st.row(state_root, spec, tid)
            record = short_record.build(state_root, spec.name, st.split_thread(tid)[1], row)
            waits = _waits(row)
            exit_word = row.get("exit_reason")
        except Exception:  # noqa: BLE001 - one unreadable thread marks only its line (DUR-B10, DUR-B3, DUR-B11)
            return {"thread_id": tid, "state": "unreadable", "exit": None, "cost": {"reported": None, "estimated": None},
                    "unit": None, "visit": None, "attempt": None, "last": None, "age_s": None, "waits": []}
    else:
        exit_word = record.get("exit_reason")
        waits = ["person:manual_steps"] if record.get("manual") else []
    return {"thread_id": tid, "state": record.get("state"), "exit": exit_word, "cost": _cost(record),
            "unit": record.get("unit"), "visit": record.get("visit"), "attempt": record.get("attempt"),
            "last": record.get("last"), "age_s": _age(record.get("last_ts")), "waits": waits}


def _money(value: float) -> str:
    return f"{value:.2f}"


def text(f: Mapping[str, Any]) -> str:
    """STL-B4, STL-B13: `thread name=value ...`, a missing fact as `-`, an estimate alone marked `~`."""
    cost = f["cost"]
    if cost["reported"] is not None:
        shown = _money(cost["reported"])
    elif cost["estimated"] is not None:
        shown = "~" + _money(cost["estimated"])
    else:
        shown = "-"
    parts = [str(f["thread_id"]), f"state={_dash(f['state'])}", f"exit={_dash(f['exit'])}", f"cost={shown}"]
    parts += [f"{k}={_dash(f[k])}" for k in ("unit", "visit", "attempt", "last", "age_s")]
    if f["waits"]:
        parts.append("waits=" + ",".join(f["waits"]))
    return " ".join(parts)


def left_out_line(n: int) -> str:
    return f"{n} finished threads left out; {OPTION} lists them"


def document(threads: list[dict[str, Any]], left_out: int) -> dict[str, Any]:
    """STL-B6: `schema_version`, `threads` and `left_out`, and no other fact of the status row."""
    return {"schema_version": SCHEMA["status"], "threads": threads,
            "left_out": {"finished": left_out, "option": OPTION}}


@dataclass
class Resolved:
    """The threads the selectors select in order, each once, with its current short record and whether a selector named
    it by thread id or alias (`named`), and the selectors that select none."""

    threads: dict[str, tuple[WorkflowSpec, dict[str, Any] | None, bool]] = field(default_factory=dict)
    unknown: list[str] = field(default_factory=list)


def resolve(state_root: Path, specs: Mapping[str, WorkflowSpec], selectors: list[str]) -> Resolved:
    """STL-B1, STL-B7: the threads of the selectors; a thread two selectors select once, a selector that selects no
    thread named in `unknown`. A thread id selects its thread only when the thread exists."""
    out = Resolved()
    for value in selectors or [None]:  # type: ignore[list-item]
        named = value is not None and value not in specs
        if named and "/" in value and value not in st.thread_names(state_root, st.split_thread(value)[0]):
            out.unknown.append(value)
            continue
        found = list(st.listed(state_root, specs, st.Selector(value=value)))
        if not found and named:
            out.unknown.append(value)
        for spec, tid, record in found:
            before = out.threads.get(tid)
            out.threads[tid] = (spec, record, named or bool(before and before[2]))
    return out


@dataclass
class Lines:
    threads: list[dict[str, Any]]
    left_out: int
    unknown: list[str]


def select_lines(state_root: Path, specs: Mapping[str, WorkflowSpec], selectors: list[str], finished: bool) -> Lines:
    """STL-B8, STL-B9: the facts of each selected thread; a finished thread of a workflow or of every workflow is left
    out and counted unless `finished`, and a thread a selector names by id or alias never is."""
    got = resolve(state_root, specs, selectors)
    threads: list[dict[str, Any]] = []
    left = 0
    for tid, (spec, record, named) in got.threads.items():
        f = facts(state_root, spec, tid, record)
        if f["state"] == "finished" and not named and not finished and "person:manual_steps" not in f["waits"]:
            left += 1
            continue
        threads.append(f)
    return Lines(threads, left, got.unknown)
