"""What an `otlp` sink keeps in the home folder's `outbox/` and how its spans get out (CST-B32, TEL-B36, TEL-B37,
TEL-B60, CST-B31).

`<sink>.key` is the sink's secret key. `<sink>.otlp/` holds the requests that were not accepted, one whole file of
OTLP JSON each, so a new one never races a flush. A request's file name ends in the mark of the state root it came
from, and `<mark>.root` holds that root's path: a flush sends the request only to the receiver that root's `sinks.json`
files give the sink's name, as a row's reference does. `<sink>.state.json` says since when sending has failed.
"""

from __future__ import annotations

import contextlib
import hashlib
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


def _write(path: Path, text: str) -> None:
    """A file of the outbox: written whole, owner-only, then renamed into place."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".", suffix=".tmp")  # mode 0600
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    finally:
        with contextlib.suppress(OSError):
            os.unlink(tmp)


def keep(home: Path, name: str, document: Mapping[str, Any], state_root: Path | None = None) -> None:
    """One request into the outbox, marked with the state root whose run made it; None for the home folder's own."""
    folder = outbox(home, name)
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    mark = ""
    if state_root is not None:
        root = str(state_root.resolve())
        mark = "." + hashlib.sha256(root.encode("utf-8")).hexdigest()[:16]
        _write(folder / f"{mark[1:]}.root", root)  # before the request, so no request lacks it
    _write(folder / f"{time.time_ns():020d}-{os.getpid()}-{secrets.token_hex(4)}{mark}.json", json.dumps(document))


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
    rejected: int = 0  # accepted by the receiver's answer and then named rejected (OTLP's `partial_success`)


def deliver(home: Path, sink: config.OtlpSink, resource: Mapping[str, Any], found: Sequence[Span],
            state_root: Path | None = None) -> Tally:
    """Sends `found` batch by batch. What is not accepted goes to the outbox, and after a failed connection or a
    timeout so does all that is left."""
    requests, failed = documents(resource, found)
    tally = Tally(failed=failed)
    transport = wire.transport(sink)
    error: str | None = None
    stopped = False
    for document in requests:
        why = None if stopped else send(transport, document)
        if isinstance(why, wire.Partial):  # taken: the rest is accepted and the receiver's refusals are not retried
            rejected = min(why.count, wire.count(document))
            tally.sent += wire.count(document) - rejected
            tally.rejected += rejected
            continue
        if why is not None:
            error = str(why)
            stopped = isinstance(why, wire.Unreachable)
        elif not stopped:
            tally.sent += wire.count(document)
            continue
        try:
            keep(home, sink.name, document, state_root)
            tally.queued += wire.count(document)
        except OSError:
            tally.failed += wire.count(document)
    if error is not None or tally.sent:
        note(home, sink.name, error)
    return tally


# -- the flush ------------------------------------------------------------------------------------------------


def _target(home: Path, name: str, folder: Path, mark: str) -> config.OtlpSink | str:
    """Where the requests with this mark go as things are configured now, or why they stay. A request of a state root
    goes where that root's files and the home folder's send the sink's name; of a root that is gone, nowhere, since
    what it named cannot be read."""
    try:
        root = Path((folder / f"{mark}.root").read_text(encoding="utf-8")) if mark else None
        entries = sinks.otlp_entries(home, root) if root is None or root.is_dir() else []
    except sinks.SinkConfigError as exc:
        return str(exc)
    except OSError:
        return "failed"
    for entry in entries:
        if str(entry.get("name")) == name:
            sink = config.read(entry, home)
            return sink.reason or sink
    return "no longer configured"


def _read(path: Path) -> dict[str, Any] | None:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _send_waiting(home: Path, name: str, folder: Path, result: dict[str, Any]) -> None:
    """In name order; only an accepted file is removed, and a failed connection or a timeout ends the sending to that
    receiver (TEL-B60)."""
    targets: dict[str, tuple[str, wire.Transport] | str] = {}  # by mark: the receiver and the way to it
    down: set[str] = set()
    failure: str | None = None
    for path in sorted(folder.glob("*.json")):
        mark = path.stem.partition(".")[2]
        if mark not in targets:
            found = _target(home, name, folder, mark)
            targets[mark] = found if isinstance(found, str) else (found.endpoint, wire.transport(found))
        target = targets[mark]
        if isinstance(target, str):
            result["error"] = target
            continue
        endpoint, transport = target
        if endpoint in down:
            continue
        document = _read(path)
        if document is None:
            result["error"] = "failed"
            continue
        with contextlib.suppress(OSError):
            os.utime(folder / "flush.lock")  # a long flush is not a dead holder
        why = send(transport, document)
        if why is None or isinstance(why, wire.Partial):  # a partial answer is not sent again
            rejected = min(why.count, wire.count(document)) if why is not None else 0
            path.unlink(missing_ok=True)
            result["delivered"] += wire.count(document) - rejected
            if rejected:  # the key is there only when a receiver refused spans of an accepted request
                result["rejected"] = result.get("rejected", 0) + rejected
            continue
        failure = result["error"] = str(why)
        if isinstance(why, wire.Unreachable):
            down.add(endpoint)
    if failure is not None:
        note(home, name, failure)
    elif result["delivered"]:
        note(home, name, None)


def _flush_one(home: Path, name: str) -> dict[str, Any]:
    folder = outbox(home, name)
    result: dict[str, Any] = {"name": name, "delivered": 0, "kept": 0, "error": None}
    with sinks._locked(folder / "flush", wait_s=0.5) as got:
        if not got:
            result["error"] = _HELD
        else:
            _send_waiting(home, name, folder, result)
        result["kept"] = sum(wire.count(_read(p) or {}) for p in folder.glob("*.json"))
    return result


def flush(home: Path) -> list[dict[str, Any]]:
    """Sends every span outbox that holds a request (TEL-B37); one result per sink."""
    box = home / "outbox"
    folders = sorted(box.glob("*.otlp")) if box.is_dir() else []
    return [_flush_one(home, f.stem) for f in folders if any(f.glob("*.json"))]


# -- what waits, and what a gone state root leaves ------------------------------------------------------------


def waiting(home: Path) -> list[dict[str, Any]]:
    """The spans that wait in each span outbox, by sink name, with whether the sink is configured anywhere in force
    now (a state root's own file counts when its root is still there). Reads only."""
    box = home / "outbox"
    out: list[dict[str, Any]] = []
    for folder in sorted(box.glob("*.otlp")) if box.is_dir() else []:
        count = sum(wire.count(_read(p) or {}) for p in folder.glob("*.json"))
        if not count:
            continue
        name = folder.stem
        roots = {Path(r.read_text(encoding="utf-8")) for r in folder.glob("*.root") if r.is_file()}
        configured = False
        for root in (None, *sorted(r for r in roots if r.is_dir())):
            with contextlib.suppress(Exception):
                configured = configured or any(str(e.get("name")) == name for e in sinks.otlp_entries(home, root))
        out.append({"sink": name, "spans": count, "configured": configured})
    return out


def forget_gone(home: Path, check: bool) -> list[dict[str, Any]]:
    """The waiting requests of a state root whose folder is gone, counted by sink and, unless `check`, removed
    with that root's mark. A request of the home folder's own, or of a root that is there, stays."""
    box = home / "outbox"
    out: list[dict[str, Any]] = []
    for folder in sorted(box.glob("*.otlp")) if box.is_dir() else []:
        gone: dict[str, int] = {}
        for marker in folder.glob("*.root"):
            try:
                root = Path(marker.read_text(encoding="utf-8"))
            except OSError:
                continue
            if root.is_dir():
                continue
            spans = 0
            for path in folder.glob(f"*.{marker.stem}.json"):
                spans += wire.count(_read(path) or {})
                if not check:
                    path.unlink(missing_ok=True)
            if not check:
                marker.unlink(missing_ok=True)
            gone[str(root)] = spans
        out += [{"sink": folder.stem, "state_root": r, "spans": n} for r, n in gone.items()]
    return out
