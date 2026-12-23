"""What an `otlp` sink keeps in the home folder's `outbox/` and how its spans get out (CST-B32, TEL-B36, TEL-B37,
TEL-B60, CST-B31).

`<sink>.key` is the sink's secret key. `<sink>.otlp/` holds the requests that were not accepted, one whole file of
OTLP JSON each, so a new one never races a flush. `<sink>.state.json` says since when sending has failed.
"""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import tempfile
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tempergraph.docs import write_json
from tempergraph.observe import sinks
from tempergraph.observe.rows import read_index
from tempergraph.observe.telemetry import config, wire
from tempergraph.observe.telemetry.spans import Span
from tempergraph.store.layout import now_iso

BATCH = 100  # spans of one request
_HELD = "another flush holds the outbox"


class KeyUnavailable(Exception):
    """The sink's key can be neither made nor read; the sink is disabled."""

    reason = "failed"


def sink_key(home: Path, name: str) -> bytes:
    """The key of this machine for the sink `name`, made once and owner-only. It is written whole and then linked
    into place, so of two processes that make it one wins and the other reads it."""
    path = home / "outbox" / f"{name}.key"
    try:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")  # mode 0600
            try:
                with os.fdopen(fd, "w", encoding="ascii") as fh:
                    fh.write(secrets.token_hex(32))
                with contextlib.suppress(FileExistsError):
                    os.link(tmp, path)
            finally:
                os.unlink(tmp)
        key = bytes.fromhex(path.read_text(encoding="ascii").strip())
    except (OSError, ValueError) as exc:
        raise KeyUnavailable(f"sink {name}: its key cannot be made or read ({type(exc).__name__})") from exc
    if len(key) != 32:
        raise KeyUnavailable(f"sink {name}: its key file does not hold a key")
    return key


# -- batches, the outbox and the state of a sink --------------------------------------------------------------


def documents(resource: Mapping[str, Any], found: Sequence[Span]) -> tuple[list[dict[str, Any]], int]:
    """The requests that carry `found`, at most `BATCH` spans each, and how many spans could not be encoded."""
    encoded: list[dict[str, Any]] = []
    failed = 0
    for span in found:
        try:
            encoded.append(wire.span_json(span))
        except Exception:
            failed += 1
    return [wire.request_json(resource, encoded[i:i + BATCH]) for i in range(0, len(encoded), BATCH)], failed


def outbox(home: Path, name: str) -> Path:
    return home / "outbox" / f"{name}.otlp"


def keep(home: Path, name: str, document: Mapping[str, Any]) -> None:
    """One request into the outbox: written whole, owner-only, then renamed into place."""
    folder = outbox(home, name)
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".", suffix=".tmp")  # mode 0600
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(document, fh)
        os.replace(tmp, folder / f"{time.time_ns():020d}-{os.getpid()}-{secrets.token_hex(4)}.json")
    finally:
        with contextlib.suppress(OSError):
            os.unlink(tmp)


def note(home: Path, name: str, error: str | None) -> None:
    """A failed send starts or continues the sink's failing time, which `status` warns about; a success ends it."""
    path = home / "outbox" / f"{name}.state.json"
    with contextlib.suppress(OSError):
        if error is None:
            path.unlink(missing_ok=True)
            return
        since = sinks._read_state(path).get("first_failure_at") or now_iso()
        write_json(path, {"schema_version": 1, "first_failure_at": since, "last_error": error,
                          "last_try_at": now_iso()})


def send(transport: wire.Transport, document: dict[str, Any], timeout_s: float | None = None) -> wire.SendError | None:
    """None when the receiver accepted the request; otherwise why not."""
    try:
        transport.send(document, timeout_s)
    except wire.SendError as exc:
        return exc
    except Exception as exc:
        return wire.Rejected(type(exc).__name__)
    return None


@dataclass
class Tally:
    """The spans of one hand-over: accepted, written to the outbox, and neither."""

    sent: int = 0
    queued: int = 0
    failed: int = 0


def deliver(home: Path, sink: config.OtlpSink, resource: Mapping[str, Any], found: Sequence[Span]) -> Tally:
    """Sends `found` batch by batch. What is not accepted goes to the outbox, and after a failed connection or a
    timeout so does all that is left."""
    requests, failed = documents(resource, found)
    tally = Tally(failed=failed)
    transport = wire.transport(sink)
    error: str | None = None
    stopped = False
    for document in requests:
        why = None if stopped else send(transport, document)
        if why is not None:
            error = str(why)
            stopped = isinstance(why, wire.Unreachable)
        elif not stopped:
            tally.sent += wire.count(document)
            continue
        try:
            keep(home, sink.name, document)
            tally.queued += wire.count(document)
        except OSError:
            tally.failed += wire.count(document)
    if error is not None or tally.sent:
        note(home, sink.name, error)
    return tally


# -- the flush ------------------------------------------------------------------------------------------------


def _configured(home: Path, name: str, state_root: Path | None) -> config.OtlpSink | None:
    """The sink as it is configured now: for the given state root, else for one of the machine's state roots."""
    roots: list[Path | None] = [state_root]
    roots += [Path(str(e.get("path"))) for e in read_index(home) if e.get("path")]
    for index, root in enumerate(roots):
        try:
            entries = sinks.otlp_entries(home, root)
        except sinks.SinkConfigError:
            if index == 0:
                raise
            continue
        for entry in entries:
            if str(entry.get("name")) == name:
                return config.read(entry, home)
    return None


def _read(path: Path) -> dict[str, Any] | None:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _send_waiting(home: Path, sink: config.OtlpSink, folder: Path, result: dict[str, Any]) -> None:
    """In name order; only an accepted file is removed, and a failed connection or a timeout ends it (TEL-B60)."""
    transport = wire.transport(sink)
    failed = False
    for path in sorted(folder.glob("*.json")):
        document = _read(path)
        if document is None:
            result["error"] = "failed"
            continue
        with contextlib.suppress(OSError):
            os.utime(folder / "flush.lock")  # a long flush is not a dead holder
        why = send(transport, document)
        if why is None:
            path.unlink(missing_ok=True)
            result["delivered"] += wire.count(document)
            continue
        failed, result["error"] = True, str(why)
        if isinstance(why, wire.Unreachable):
            break
    if failed:
        note(home, sink.name, result["error"])
    elif result["delivered"]:
        note(home, sink.name, None)


def _flush_one(home: Path, name: str, state_root: Path | None) -> dict[str, Any]:
    folder = outbox(home, name)
    result: dict[str, Any] = {"name": name, "delivered": 0, "kept": 0, "error": None}
    with sinks._locked(folder / "flush", wait_s=0.5) as got:
        if not got:
            result["error"] = _HELD
        else:
            try:
                sink = _configured(home, name, state_root)
            except sinks.SinkConfigError as exc:
                result["error"] = str(exc)
            else:
                if sink is None:
                    result["error"] = "no longer configured"
                elif sink.reason is not None:
                    result["error"] = sink.reason
                else:
                    _send_waiting(home, sink, folder, result)
        result["kept"] = sum(wire.count(_read(p) or {}) for p in folder.glob("*.json"))
    return result


def flush(home: Path, state_root: Path | None = None) -> list[dict[str, Any]]:
    """Sends every span outbox that holds a request (TEL-B37); one result per sink."""
    box = home / "outbox"
    folders = sorted(box.glob("*.otlp")) if box.is_dir() else []
    return [_flush_one(home, f.stem, state_root) for f in folders if any(f.glob("*.json"))]
