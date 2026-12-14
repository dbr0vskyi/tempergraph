"""The per-workflow SQLite checkpoint and thread classification (DUR-B9, DUR-B11, DUR-B3, DUR-B4).

Writers open the store with a 60 s busy wait and retry creating an empty store for 30 s. Observers open
it read-only and create nothing: with no write-ahead log present (no writer has it open) the file is
opened ``immutable``, else ``mode=ro``, which touches only the live writer's shared-memory index.
"""

from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from langgraph.checkpoint.sqlite import SqliteSaver

from tempergraph.compiler.graph import CompiledWorkflow, compile_workflow
from tempergraph.compiler.state import RunState
from tempergraph.contracts import ThreadState, WorkflowSpec
from tempergraph.model import flow

BUSY_TIMEOUT_S = 60.0
CREATE_RETRY_S = 30.0


def open_saver(path: Path) -> SqliteSaver:
    """A writer's saver; the folder is owner-only and the file 0600."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    deadline = time.monotonic() + CREATE_RETRY_S
    while True:
        try:
            conn = sqlite3.connect(str(path), timeout=BUSY_TIMEOUT_S, check_same_thread=False)
            saver = SqliteSaver(conn)
            saver.setup()
            path.chmod(0o600)
            return saver
        except sqlite3.OperationalError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.2)


@contextmanager
def open_readonly(path: Path) -> Iterator[SqliteSaver | None]:
    """An observer's saver, or None when no store exists. Creates no file (DUR-B4)."""
    if not path.exists():
        yield None
        return
    wal = path.with_name(path.name + "-wal")
    mode = "mode=ro" if wal.exists() else "mode=ro&immutable=1"
    conn = sqlite3.connect(f"file:{path}?{mode}", uri=True, timeout=BUSY_TIMEOUT_S, check_same_thread=False)
    try:
        saver = SqliteSaver(conn)
        saver.is_setup = True  # never run the writer's setup script on a read-only store
        yield saver
    finally:
        conn.close()


def thread_ids(saver: SqliteSaver) -> list[str]:
    try:
        rows = saver.conn.execute("SELECT DISTINCT thread_id FROM checkpoints ORDER BY thread_id").fetchall()
    except sqlite3.OperationalError:
        return []
    return [r[0] for r in rows]


class _NoNodes:
    """Node bodies for an observer's graph: reading state never runs a node."""

    def _never(self, *_: Any) -> dict[str, Any]:
        raise RuntimeError("an observer's graph runs no node")

    step = judge = gate = human = _never

    def finalizer(self, state: RunState) -> dict[str, Any]:
        return self._never(state)


def observer_graph(spec: WorkflowSpec, saver: SqliteSaver) -> CompiledWorkflow:
    return compile_workflow(spec, _NoNodes(), saver)


@dataclass(frozen=True, kw_only=True)
class Snapshot:
    """What classification needs from one thread's latest checkpoint."""

    exists: bool
    next: tuple[str, ...] = ()
    interrupts: tuple[tuple[str, Any], ...] = ()  # (node, payload)
    values: dict[str, Any] = field(default_factory=dict)
    interrupt_ids: dict[str, str] = field(default_factory=dict)  # interrupt id -> unit, for a resume by unit


def _gate_node(task: str, payload: Any) -> str:
    """The node a pause belongs to. A pause raised inside a sub-workflow's child (SWF-B2) is raised from the sub-workflow
    unit's step node, a subgraph of it; its payload names the child's unit as `<unit>/<child unit>`, and the pause is that
    unit's gate, so it reads as `<unit>/<child unit>.human` like a pause of the parent's own. A pause of one item of a
    concurrent map is raised from the map's item node; its payload names the item's slot, and the pause is that slot's
    gate, `<unit>.<item id>.human` (MAP-B6)."""
    unit = str(payload.get("unit") or "") if isinstance(payload, dict) else ""
    if isinstance(payload, dict) and payload.get("slot") and task.endswith(".item_human"):
        return f"{payload['slot']}.human"
    return f"{unit}.human" if task.endswith(".step") and "/" in unit else task


def snapshot(cw: CompiledWorkflow, thread_id: str) -> Snapshot:
    try:
        st = cw.graph.get_state(cw.config(thread_id))
    except sqlite3.OperationalError:
        return Snapshot(exists=False)
    if not st.values:
        return Snapshot(exists=False)
    ints = tuple((_gate_node(t.name, i.value), i.value) for t in st.tasks for i in t.interrupts)
    ids = {str(getattr(i, "id", "")): _gate_node(t.name, i.value).rsplit(".", 1)[0] for t in st.tasks
           for i in t.interrupts}
    return Snapshot(exists=True, next=tuple(st.next), interrupts=ints, values=dict(st.values), interrupt_ids=ids)


def classify_snapshot(snap: Snapshot, lock_held: bool) -> ThreadState:
    """DUR-B9: a held lock reads `running` over any checkpoint state (ADR `sqlite-checkpointer`)."""
    if lock_held:
        return ThreadState.RUNNING
    if not snap.exists:
        return ThreadState.NONE
    if snap.interrupts:
        return ThreadState.PAUSED
    if snap.next:
        return ThreadState.UNFINISHED
    if snap.values.get("finalized"):
        return ThreadState.FINISHED
    return ThreadState.STOPPED


def _reached_by_goto(cw: CompiledWorkflow, node: str) -> bool:
    """`node` is a node of a concurrent map that an item reaches or returns to: an item node, which an item is sent to,
    or the map's own step node, which an item goes back to when it has passed, waits for a person or has stopped the
    map (MAP-B9). Nothing in the checkpoint but the pending task itself says that such a node runs next."""
    unit = node.rpartition(".")[0]
    if not flow.concurrent_map(cw.spec, unit):
        return False
    return node == flow.step_node(unit) or node in {flow.item_node(unit, k) for k in flow.ITEM_KINDS}


def update_values(cw: CompiledWorkflow, config: Any, update: Any) -> bool:
    """A state write outside any node. False when the write cannot be made without losing what is pending; the caller
    then hands it to the first node that runs. That is so when several tasks are pending (of several nodes, or of one
    node sent several times, as the items of a concurrent map are) and the write cannot be attributed, and when one
    is pending at a node of a concurrent map that an item reaches or returns to (one item's pause, even alone, or the
    map's step after a stop inside the map): the checkpoint the write makes keeps only what the graph's edges give,
    and no edge leads there, so the thread would be left with nothing pending (MAP-B6, RCT-B11)."""
    from langgraph.errors import InvalidUpdateError

    try:
        tasks = cw.graph.get_state(config).tasks
        if len(tasks) > 1 or any(_reached_by_goto(cw, t.name) for t in tasks):
            return False
        cw.graph.update_state(config, update)
    except InvalidUpdateError:
        return False
    return True


def resume_input(value: Any) -> Any:
    """The graph input that answers a pending interrupt; keeps LangGraph inside durability (ADR `the-engine-is-a-src-layout-python-package-inside-its-plugin`)."""
    from langgraph.types import Command

    return Command(resume=value)


def pause_history(checkpoint: Path, spec: WorkflowSpec, thread_id: str) -> list[dict[str, Any]] | None:
    """The payload of each pause of a thread as it stood while the pause waited, oldest first, read-only (RDD-B27, RDD-B29).

    One entry `{"unit": <key of the pause channel>, "payload": <the payload>}` each time a key of the `pause` channel
    holds a payload it did not hold in the snapshot before it (an answer empties the key, so two pauses of one unit are two
    entries). The checkpoint namespaces of a sub-workflow's children are read with the thread's own (SWF-B8). None when the
    store is absent or cannot be opened or walked: the caller reads that as "cannot be read", never as "no pause"."""
    try:
        with open_readonly(checkpoint) as saver:
            if saver is None:
                return None
            cw = observer_graph(spec, saver)
            tuples = list(saver.list(cw.config(thread_id)))  # type: ignore[arg-type]  # newest first
    except Exception:  # noqa: BLE001 - a store that cannot be read gives none (RDD-B29)
        return None
    out: list[dict[str, Any]] = []
    last: dict[tuple[str, str], str | None] = {}
    for tup in reversed(tuples):
        ns = str(tup.config["configurable"].get("checkpoint_ns") or "")
        held = (tup.checkpoint.get("channel_values") or {}).get("pause") or {}
        if not isinstance(held, dict):
            continue
        for key in {k for (n, k) in last if n == ns} | set(held):
            payload = held.get(key)
            now = json.dumps(payload, sort_keys=True, default=str) if payload else None
            if now is not None and now != last.get((ns, str(key))):
                out.append({"unit": str(key), "payload": payload})
            last[(ns, str(key))] = now
    return out


def thread_values(checkpoint: Path, spec: WorkflowSpec, thread_id: str) -> dict[str, Any]:
    """One thread's state values, read-only; empty when there is no store or no such thread."""
    with open_readonly(checkpoint) as saver:
        if saver is None:
            return {}
        return dict(snapshot(observer_graph(spec, saver), thread_id).values or {})
