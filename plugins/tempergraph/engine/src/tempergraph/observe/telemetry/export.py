"""The export of one segment of a run while it executes, and its `export` records (TEL-B4, TEL-B34, TEL-B44,
TEL-B45, TEL-B56, TEL-B57, TSX-B3).

A feeder thread rebuilds the spans from the run's records and queues each closed one once; one sender thread per
sink takes them from a bounded queue. `close` does the last build on the run's thread and then waits for the senders
no longer than the sinks' `max_wait_s`; what they have not delivered goes to the outbox. No error leaves this
module: a failing export never changes a run, and an error is kept as a type name or a reason word only.
"""

from __future__ import annotations

import contextlib
import shlex
import sys
import threading
import time
from collections import deque
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from tempergraph.observe import sinks
from tempergraph.observe.telemetry import config, delivery, names, spans, wire
from tempergraph.run.log import RunLog

MAX_WAITING = 2048  # spans queued or in flight for one sink (TEL-B34)
WHOLE_FILE = "sinks.json"  # the sink name of an `export` record when the file is refused and names none
TRIGGERS = frozenset({"gate", "unit_entered", "pause", "run_exit"})  # the records that close spans


class _Lane:
    """One accepted sink: its queue, the thread that sends from it and the counts of the segment."""

    def __init__(self, home: Path, sink: config.OtlpSink, key: bytes, state_root: Path) -> None:
        self.home, self.sink, self.key = home, sink, key
        self.state_root = state_root  # whose `sinks.json` named this receiver; kept spans remember it
        self.transport = wire.transport(sink)
        self.resource: Mapping[str, Any] = {}
        self.queue: deque[dict[str, Any]] = deque()
        self.flight: list[dict[str, Any]] = []
        self.seen: set[str] = set()
        self.sent = 0
        self.outbox = 0
        self.dropped: dict[str, int] = {}
        self.error: str | None = None
        self.reason: str | None = None  # set when the spans could not be built
        self.closing = False  # nothing more will be queued
        self.abandoned = False  # the bound is spent: the sender's answer no longer counts
        self.halted = False  # the run ends: a feeder that waits for room stops waiting
        self.cond = threading.Condition()
        threading.Thread(target=self._send, daemon=True, name=f"export-{sink.name}").start()

    def drop(self, word: str, count: int = 1) -> None:
        with self.cond:
            self.dropped[word] = self.dropped.get(word, 0) + count

    def lost(self) -> int:
        with self.cond:
            return sum(self.dropped.values())

    def _room(self) -> bool:
        return len(self.queue) + len(self.flight) < MAX_WAITING or self.abandoned

    def wait_room(self, timeout: float) -> None:
        with self.cond:
            self.cond.wait_for(lambda: self._room() or self.halted, timeout)

    def halt(self) -> None:
        with self.cond:
            self.halted = True
            self.cond.notify_all()

    def offer(self, span: spans.Span, *, outer: bool = False, wait: bool = False) -> bool:
        """Queues one span once; False when `wait` is True, the queue is full and the span is left for a later try.
        The `outer` ones, the thread's and the segment's, take the place of the newest span of a full queue,
        so the trace keeps them; the segment's span then says what was dropped, that one included."""
        if span.span_id in self.seen:
            return True
        with self.cond:
            if wait and not outer and not self._room():
                return False
            self.seen.add(span.span_id)
            full = len(self.queue) + len(self.flight) >= MAX_WAITING
            if full and outer and self.queue:
                self.queue.pop()
                self.drop("full")
                full = False
            if names.SEGMENT in span.attributes:
                span.attributes[names.SPANS_DROPPED] = self.lost()  # TTM-B2: counted after the other spans are offered
            try:
                encoded = wire.span_json(span)
            except Exception:
                self.drop("failed")
                return True
            if full:
                self.drop("full")
                return True
            if outer:
                self.queue.appendleft(encoded)  # the newest ordinary span stays at the end that gives way
            else:
                self.queue.append(encoded)
            self.cond.notify_all()
            return True

    def _send(self) -> None:
        try:
            self._send_loop()
        except BaseException:  # nothing leaves this thread: no traceback on the run's error output (TEL-B4)
            with self.cond:
                self.reason = self.reason or "failed"
                self.abandoned = True
                left = [*self.flight, *self.queue]
                self.flight = []
                self.queue.clear()
                if left:
                    self._keep(left)
                self.cond.notify_all()

    def _send_loop(self) -> None:
        while True:
            with self.cond:
                self.cond.wait_for(lambda: self.queue or self.closing or self.abandoned)
                if self.abandoned or not self.queue:
                    return
                self.flight = [self.queue.popleft() for _ in range(min(delivery.BATCH, len(self.queue)))]
                batch = self.flight
            why = delivery.send(self.transport, wire.request_json(self.resource, batch))
            with self.cond:
                if self.abandoned:
                    return
                if isinstance(why, wire.Partial):  # taken; the receiver's refusals are dropped and not sent again
                    refused = min(why.count, len(batch))
                    self.sent += len(batch) - refused
                    self.dropped["rejected"] = self.dropped.get("rejected", 0) + refused
                elif why is None:
                    self.sent += len(batch)
                else:
                    self.error = str(why)
                    self._keep(batch)
                self.flight = []
                self.cond.notify_all()

    def _keep(self, encoded: list[dict[str, Any]]) -> None:
        for start in range(0, len(encoded), delivery.BATCH):
            chunk = encoded[start:start + delivery.BATCH]
            try:
                delivery.keep(self.home, self.sink.name, wire.request_json(self.resource, chunk), self.state_root)
                self.outbox += len(chunk)
            except Exception:
                self.drop("failed", len(chunk))

    def finish(self) -> None:
        with self.cond:
            self.closing = True
            self.cond.notify_all()

    def drain(self, deadline: float) -> None:
        """Waits for the sender until `deadline`; what it has not delivered by then goes to the outbox."""
        with self.cond:
            self.cond.wait_for(lambda: not self.queue and not self.flight, max(deadline - time.monotonic(), 0))
            self.abandoned = True
            left = [*self.flight, *self.queue]
            if left:
                self.error = self.error or "TimeoutError"
                self.flight = []
                self.queue.clear()
                self._keep(left)
            self.cond.notify_all()


def _warning(sink: str, word: str, cause: str) -> str:
    line = f"{word}: sink '{sink}': {cause}"
    if word == "no_extra":  # TEL-B38
        line += f"; install it with: {shlex.quote(sys.executable)} -m pip install 'tempergraph[otel]'"
    return line


class LiveExport:
    """The export of one segment to every `otlp` sink in force; `warnings` names each sink that gets nothing."""

    def __init__(self, folder: Path, home: Path, log: RunLog, entries: list[dict[str, Any]]) -> None:
        self.folder, self.home, self.log = folder, home, log
        self.warnings: list[str] = []
        self.lanes: list[_Lane] = []
        self.refused: list[tuple[str, str]] = []
        self.preflight_s = 0.0
        for entry in entries:
            self._open(entry)
        self._wake = threading.Event()
        self._stop = False
        self._feeder = threading.Thread(target=self._feed, daemon=True, name="export-feeder")
        self._feeder.start()

    def _open(self, entry: dict[str, Any]) -> None:
        name = str(entry.get("name") or "")
        word, cause = "failed", "the sink cannot be read"
        try:
            sink = config.read(entry, self.home)
            self.preflight_s += sink.preflight_s
            if sink.reason is None:
                key = delivery.sink_key(self.home, sink.name)
                self.lanes.append(_Lane(self.home, sink, key, self.folder.parents[2]))
                return
            word, cause = sink.reason, sink.cause
        except delivery.KeyUnavailable as exc:
            cause = str(exc)
        except Exception as exc:
            cause = type(exc).__name__
        self.refused.append((name, word))
        self.warnings.append(_warning(name, word, cause))

    def on_record(self, kind: str) -> None:
        if kind in TRIGGERS:
            self._wake.set()

    def _feed(self) -> None:
        while True:
            self._wake.wait()
            self._wake.clear()
            if self._stop:
                return
            if self._build(final=False):  # spans left for want of room: when the sender has made some, again
                for lane in self.lanes:
                    lane.wait_room(1.0)
                self._wake.set()

    def _build(self, *, final: bool, until: float | None = None) -> bool:
        """Queues the closed spans of this segment, and at the end all of them and the thread's own. The segment and
        thread spans wait for the end: records written after `run_exit` still move their end (TSX-B1). Before the end a
        span that finds the queue full is left for the next try, so a gate that closes more than 2 048 spans loses
        none to a receiver that is answering. At the end every sink is offered its spans in turn until `until`, so a
        silent sink does not use the time of a healthy one, and what still does not fit is dropped as `full`. True
        when some were left."""
        segment = self.log.segment
        if segment is None:
            return False
        waiting: dict[_Lane, list[spans.Span]] = {}
        last: dict[_Lane, list[spans.Span]] = {}  # the thread's span and the segment's, in that order
        for lane in self.lanes:
            try:
                trace = spans.build(self.folder, key=lane.key, sink=lane.sink, home=self.home,
                                    dropped={segment: lane.lost()})
                lane.resource = trace.resource
                last[lane] = []
                for span in trace.spans:
                    if span.segment not in (None, segment):
                        continue
                    if span.parent_id is None or names.SEGMENT in span.attributes:
                        last[lane].append(span)
                    elif final or span.closed:
                        waiting.setdefault(lane, []).append(span)
            except Exception:
                if final:
                    lane.reason = "failed"
                last.pop(lane, None)
        while waiting:
            for lane in list(waiting):
                waiting[lane] = [s for s in waiting[lane] if not lane.offer(s, wait=True)]
                if not waiting[lane]:
                    del waiting[lane]
            if not final or not waiting or until is None or time.monotonic() >= until:
                break
            time.sleep(0.02)
        left = bool(waiting)
        if final:
            for lane, rest in waiting.items():  # the time is spent: what does not fit goes the way of a full queue
                for span in rest:
                    lane.offer(span)
            for lane, ending in last.items():
                for span in ending:
                    lane.offer(span, outer=True)
        return left

    def close(self) -> None:
        """The last build, the bounded drain of every sink at once and one `export` record per sink (TEL-B45)."""
        with contextlib.suppress(Exception):
            self.log.export = None
            began = time.monotonic()
            self._stop = True
            self._wake.set()
            for lane in self.lanes:
                lane.halt()
            self._feeder.join()
            longest = max((ln.sink.max_wait_s for ln in self.lanes), default=0)
            self._build(final=True, until=began + longest * 0.9 - self.preflight_s)  # as the drain's bound below
            for lane in self.lanes:
                lane.finish()
            for lane in self.lanes:  # each sender runs on its own, so the bounds overlap and do not add up
                wait = lane.sink.max_wait_s
                with contextlib.suppress(Exception):  # a tenth is kept for writing what is left (TEL-B44)
                    lane.drain(began + wait - self.preflight_s - wait / 10)
                if lane.error is not None or lane.sent:
                    delivery.note(self.home, lane.sink.name, lane.error)
        for lane in self.lanes:
            self._record(lane.sink.name, lane.sent, lane.dropped, lane.outbox, lane.reason)
        for name, word in self.refused:  # TSX-B3
            self._record(name, 0, {}, 0, word)

    def _record(self, sink: str, sent: int, dropped: Mapping[str, int], outbox: int, reason: str | None) -> None:
        with contextlib.suppress(Exception):
            self.log.write("export", sink=sink, sent=sent, dropped=dict(dropped), outbox=outbox, reason=reason)


def refusals(home: Path, state_root: Path | None) -> list[str]:
    """The warning of each `otlp` sink in force that a run would refuse or disable, for `run --check`."""
    try:
        entries = sinks.otlp_entries(home, state_root)
    except sinks.SinkConfigError:
        if not _mentions_otlp(home, state_root):
            return []
        return [_warning(WHOLE_FILE, "bad_setting", "the file is refused as a whole, so no `otlp` sink exports; "
                                                     "`tempergraph stats export` names the cause")]
    out: list[str] = []
    for entry in entries:
        try:
            sink = config.read(entry, home)
            if sink.reason is not None:
                out.append(_warning(sink.name, sink.reason, sink.cause))
        except Exception as exc:
            out.append(_warning(str(entry.get("name") or ""), "failed", type(exc).__name__))
    return out


def _mentions_otlp(home: Path, state_root: Path | None) -> bool:
    """Whether a `sinks.json` in force names the kind `otlp` at all, so that a file refused for a folder sink only
    stays unsaid here."""
    for folder in (home, state_root):
        try:
            if folder is not None and '"otlp"' in (folder / "config" / sinks.SINKS_FILE).read_text(encoding="utf-8"):
                return True
        except OSError:
            continue
    return False


def start(folder: Path, home: Path, state_root: Path, log: RunLog) -> LiveExport | None:
    """The live export of the segment that `log` is about to write; None when no `otlp` sink is configured. A
    `sinks.json` that is refused as a whole gives an export with no sink, one warning and one `export` record
    (TSX-B3): the file's cause is told by `stats export`, and no path is put in the warning."""
    try:
        entries = sinks.otlp_entries(home, state_root)
        return LiveExport(folder, home, log, entries) if entries else None
    except sinks.SinkConfigError:
        try:
            if not _mentions_otlp(home, state_root):
                return None
            out = LiveExport(folder, home, log, [])
            out.refused.append((WHOLE_FILE, "bad_setting"))
            out.warnings.append(_warning(WHOLE_FILE, "bad_setting", "the file is refused as a whole, so no `otlp` "
                                         "sink exports; `tempergraph stats export` names the cause"))
            return out
        except Exception:
            return None
    except Exception:
        return None
