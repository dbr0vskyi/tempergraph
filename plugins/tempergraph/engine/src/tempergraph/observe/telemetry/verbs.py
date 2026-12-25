"""`stats export` and `stats --drops` (TEL-B46 to TEL-B48, TSX-B1, TSX-B2, TSX-B4, TSX-B5).

Both only read a state root. `export` sends the spans the live export builds, with no queue, and writes to the home
folder alone: the sink's key, its outbox and its state. `drops` reads the `export` records and writes nothing.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any

from tempergraph.durability.lock import is_held
from tempergraph.observe import sinks
from tempergraph.observe.rows import read_index
from tempergraph.observe.telemetry import config, delivery, export, spans
from tempergraph.run.events import parse_records
from tempergraph.store.layout import lock_path, run_dir


class Refused(Exception):
    """A request these verbs do not take; exit 2, with nothing sent."""


def _date(since: str) -> str:
    try:
        return date.fromisoformat(since).isoformat()
    except ValueError as exc:
        raise Refused("--since takes YYYY-MM-DD") from exc


def _records(folder: Path) -> list[dict[str, Any]] | None:
    """The run log of a run folder; None for a folder with none. A log that cannot be read raises `OSError`."""
    try:
        data = (folder / "run.jsonl").read_bytes()
    except FileNotFoundError:
        return None
    return parse_records(data)


def _folders(root: Path) -> Iterator[Path]:
    return iter(sorted(p for p in (root / "runs").glob("*/*") if p.is_dir()))


def _thread_id(folder: Path) -> str:
    return f"{folder.parent.name}/{folder.name}"


def _sink(home: Path, root: Path, name: str | None) -> tuple[config.OtlpSink, bytes]:
    """The one `otlp` sink to send to, with its key (TSX-B2)."""
    try:
        entries = sinks.otlp_entries(home, root)
    except sinks.SinkConfigError as exc:
        raise Refused(str(exc)) from exc
    names = [str(e.get("name")) for e in entries]
    if not entries:
        raise Refused("no `otlp` sink is configured")
    if name is None and len(entries) > 1:
        raise Refused(f"{len(entries)} `otlp` sinks are configured ({', '.join(names)}): name one with --sink")
    if name is not None and name not in names:
        raise Refused(f"no `otlp` sink named {name!r} is configured")
    sink = config.read(entries[0 if name is None else names.index(name)], home)
    if sink.reason is not None:
        raise Refused(export._warning(sink.name, sink.reason, sink.cause))
    try:
        return sink, delivery.sink_key(home, sink.name)
    except delivery.KeyUnavailable as exc:
        raise Refused(export._warning(sink.name, exc.reason, str(exc))) from exc


def _ended_since(recs: list[dict[str, Any]], since: str) -> bool:
    """Whether the latest segment ended on or after `since`, other than by a pause (TEL-B48)."""
    latest = max((r["segment"] for r in recs if r.get("kind") == "run_started"), default=None)
    return any(r.get("kind") == "run_exit" and r.get("segment") == latest and r.get("exit_code") != 3
               and str(r.get("ts"))[:10] >= since for r in recs)


def stats_export(home: Path, root: Path, *, thread: str | None, since: str | None,
                 sink_name: str | None) -> dict[str, Any]:
    """Sends one thread, or the threads that ended since a date, and says what went where."""
    if (thread is None) == (since is None):
        raise Refused("stats export takes a thread or --since, one of the two")
    since = None if since is None else _date(since)
    if thread is None:
        folders = _folders(root)
    else:
        workflow, _, task = thread.partition("/")
        folder = run_dir(root, workflow, task)
        if not (folder / "run.jsonl").exists():
            raise Refused(f"{thread} has no stored records")
        folders = iter([folder])
    sink, key = _sink(home, root, sink_name)
    found: list[spans.Span] = []
    resource: dict[str, Any] = {}
    threads, unread = 0, []
    for folder in folders:
        held = is_held(lock_path(root, folder.parent.name, folder.name))
        try:
            recs = _records(folder)
            if recs is None or since is not None and not _ended_since(recs, since):
                continue
            # a segment that ended and has no record of this sink dropped nothing for it (TSX-B1)
            dropped = {r["segment"]: 0 for r in recs if r.get("kind") == "run_exit"}
            dropped |= {r["segment"]: sum((r.get("dropped") or {}).values()) for r in recs
                        if r.get("kind") == "export" and r.get("sink") == sink.name}
            trace = spans.build(folder, key=key, sink=sink, home=home, dropped=dropped)
        except Exception:  # one thread that cannot be read does not stop the rest
            unread.append(_thread_id(folder))
            continue
        threads += 1
        resource = trace.resource
        found += [s for s in trace.spans if s.closed or not held]  # the live export sends the open ones later
    tally = delivery.deliver(home, sink, resource, found, root) if found else delivery.Tally()
    return {"schema_version": 1, "sink": sink.name, "threads": threads, "spans_sent": tally.sent,
            "spans_queued": tally.queued, "spans_failed": tally.failed, "spans_rejected": tally.rejected,
            "missing": sorted({m for s in found for m in s.missing}),
            "unread": unread}


def stats_drops(home: Path, root: Path | None, *, since: str | None) -> dict[str, Any]:
    """What every `export` record of this machine's state roots counted, by sink, root and thread (TEL-B46)."""
    since = None if since is None else _date(since)
    roots = [root] if root is not None else []
    roots += [Path(str(e["path"])) for e in read_index(home)]
    rows: dict[tuple[str, str, str], dict[str, Any]] = {}
    unexported: list[dict[str, str]] = []
    configured = False
    for at in dict.fromkeys(r.resolve() for r in roots):
        with contextlib.suppress(sinks.SinkConfigError):
            configured = bool(sinks.otlp_entries(home, at)) or configured
        for folder in _folders(at):
            try:
                recs = _records(folder) or []
            except OSError:
                continue
            ended = {r.get("segment") for r in recs if r.get("kind") in ("run_exit", "export")}
            if any(r.get("kind") == "run_started" and r.get("segment") not in ended for r in recs) \
                    and not is_held(lock_path(at, folder.parent.name, folder.name)):
                unexported.append({"state_root": str(at), "thread_id": _thread_id(folder)})
            for r in recs:
                if r.get("kind") != "export" or since is not None and str(r.get("ts"))[:10] < since:
                    continue
                key = (str(r.get("sink")), str(at), _thread_id(folder))
                row = rows.setdefault(key, {"sink": key[0], "state_root": key[1], "thread_id": key[2], "sent": 0,
                                            "dropped": {}, "outbox": 0, "reasons": []})
                row["sent"] += r.get("sent") or 0
                row["outbox"] += r.get("outbox") or 0
                for word, count in (r.get("dropped") or {}).items():
                    row["dropped"][word] = row["dropped"].get(word, 0) + count
                if r.get("reason") and r["reason"] not in row["reasons"]:
                    row["reasons"].append(r["reason"])
    doc: dict[str, Any] = {"schema_version": 1, "since": since, "rows": [rows[k] for k in sorted(rows)]}
    doc["waiting"] = delivery.waiting(home)  # spans in an outbox, and whether their sink is still configured
    doc["unexported"] = unexported if configured else []  # a killed segment: `stats export` fills it in
    if not rows and not configured:
        with contextlib.suppress(sinks.SinkConfigError):
            configured = bool(sinks.otlp_entries(home))
        if not configured:
            doc["message"] = "no sink exports"
    return doc
