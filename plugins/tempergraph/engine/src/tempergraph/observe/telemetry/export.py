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
        self.cond = threading.Condition()
        threading.Thread(target=self._send, daemon=True, name=f"export-{sink.name}").start()

    def drop(self, word: str, count: int = 1) -> None:
        with self.cond:
            self.dropped[word] = self.dropped.get(word, 0) + count

    def lost(self) -> int:
        with self.cond:
            return sum(self.dropped.values())

    def offer(self, span: spans.Span, *, outer: bool = False) -> None:
        """Queues one span once. The `outer` ones, the thread's and the segment's, take the place of the newest span of
        a full queue, so the trace keeps them; the segment's span then says what was dropped, that one included."""
        if span.span_id in self.seen:
            return
        self.seen.add(span.span_id)
        with self.cond:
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
                return
            if full:
                self.drop("full")
                return
            if outer:
                self.queue.appendleft(encoded)  # the newest ordinary span stays at the end that gives way
            else:
                self.queue.append(encoded)
            self.cond.notify_all()

    def _send(self) -> None:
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
                if why is None:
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
            self._build(final=False)

    def _build(self, *, final: bool) -> None:
        """Queues the closed spans of this segment, and at the end all of them and the thread's own. The segment and
        thread spans wait for the end: records written after `run_exit` still move their end (TSX-B1)."""
        segment = self.log.segment
        if segment is None:
            return
        for lane in self.lanes:
            try:
                trace = spans.build(self.folder, key=lane.key, sink=lane.sink, home=self.home,
                                    dropped={segment: lane.lost()})
                lane.resource = trace.resource
                last: list[spans.Span] = []  # the thread's span and the segment's, in that order
                for span in trace.spans:
                    if span.segment not in (None, segment):
                        continue
                    if span.parent_id is None or names.SEGMENT in span.attributes:
                        last.append(span)
                    elif final or span.closed:
                        lane.offer(span)
                if final:
                    for span in last:
                        lane.offer(span, outer=True)
            except Exception:
                if final:
                    lane.reason = "failed"

    def close(self) -> None:
        """The last build, the bounded drain of every sink at once and one `export` record per sink (TEL-B45)."""
        with contextlib.suppress(Exception):
            self.log.export = None
            began = time.monotonic()
            self._stop = True
            self._wake.set()
            self._feeder.join()
            self._build(final=True)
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


def start(folder: Path, home: Path, state_root: Path, log: RunLog) -> LiveExport | None:
    """The live export of the segment that `log` is about to write; None when no `otlp` sink is configured."""
    try:
        entries = sinks.otlp_entries(home, state_root)
        return LiveExport(folder, home, log, entries) if entries else None
    except Exception:  # a sink file the engine refuses is told by the `stats` verbs (TEL-B4)
        return None
