"""Spans on the wire and what waits when they are not accepted (TEL-B8 to TEL-B10, TEL-B35 to TEL-B37,
TEL-B55, TEL-B58, TEL-B60, CST-B31).

No host but loopback. A test that needs the optional packages skips with its reason; every criterion here is also
carried by a test that runs without them, through `wire.transport`, `wire.protobuf` and `wire.rejected` replaced.
The stub receiver and the replaced transports (`Receiver`, `Fake`, `recording`, `refusing`, `Hanging`,
`hanging`, `stand_in`) are for later telemetry test files too.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import socket
import stat
import threading
import time
from collections.abc import Iterator
from concurrent import futures
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from tempergraph.observe import sinks
from tempergraph.observe.telemetry import config, delivery, spans, wire
from tempergraph.store.layout import home_path

from .test_cli import cli

CANARY = "k-canary-9"


# -- stubs ----------------------------------------------------------------------------------------------------


class Receiver:
    """An HTTP stub receiver on loopback that keeps every request it gets."""

    def __init__(self, status: int = 200, body: bytes = b"", headers: dict[str, str] | None = None) -> None:
        self.status, self.body, self.headers = status, body, headers or {}
        self.requests: list[tuple[str, list[tuple[str, str]], bytes]] = []
        receiver = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                data = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                receiver.requests.append((self.path, list(self.headers.items()), data))
                self.send_response(receiver.status)
                for name, value in receiver.headers.items():
                    self.send_header(name, value)
                self.send_header("Content-Length", str(len(receiver.body)))
                self.end_headers()
                self.wfile.write(receiver.body)

            def log_message(self, *args: object) -> None:
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


class Fake:
    """A transport that records each document and raises what `answers` holds for that call, if anything."""

    def __init__(self, *answers: BaseException | None) -> None:
        self.answers = list(answers)
        self.sent: list[dict[str, Any]] = []
        self.schemes: list[str] = []

    def send(self, document: dict[str, Any], timeout_s: float | None = None) -> None:
        answer = self.answers.pop(0) if self.answers else None
        if answer is not None:
            if isinstance(answer, wire.Partial):  # the receiver took the request and refused some of its spans
                self.sent.append(document)
            raise answer
        self.sent.append(document)


def recording(monkeypatch: pytest.MonkeyPatch, *answers: BaseException | None) -> Fake:
    fake = Fake(*answers)

    def transport(sink: config.OtlpSink) -> Fake:
        fake.schemes.append(sink.scheme)
        return fake

    monkeypatch.setattr(wire, "transport", transport)
    monkeypatch.setattr(wire, "missing_extra", lambda: False)
    return fake


def refusing(monkeypatch: pytest.MonkeyPatch) -> None:
    """A receiver that is down: every request fails to connect."""

    class Refusing:
        def send(self, document: dict[str, Any], timeout_s: float | None = None) -> None:
            raise wire.Unreachable("ConnectionRefusedError")

    monkeypatch.setattr(wire, "transport", lambda sink: Refusing())
    monkeypatch.setattr(wire, "missing_extra", lambda: False)


class Hanging:
    """A transport whose receiver never answers: each request lasts its whole bound and then times out. `release`
    ends the waiting early, for a test that leaves a request in another thread."""

    def __init__(self) -> None:
        self.release = threading.Event()

    def send(self, document: dict[str, Any], timeout_s: float | None = None) -> None:
        self.release.wait(wire.TIMEOUT_S if timeout_s is None else timeout_s)
        raise wire.Unreachable("TimeoutError")


def hanging(monkeypatch: pytest.MonkeyPatch) -> Hanging:
    fake = Hanging()
    monkeypatch.setattr(wire, "transport", lambda sink: fake)
    monkeypatch.setattr(wire, "missing_extra", lambda: False)
    return fake


def stand_in(monkeypatch: pytest.MonkeyPatch) -> None:
    """The encoding and the reading of the answer without the optional packages: JSON in, `rejected` out."""
    monkeypatch.setattr(wire, "missing_extra", lambda: False)
    monkeypatch.setattr(wire, "protobuf", lambda document: json.dumps(document).encode())
    monkeypatch.setattr(wire, "rejected", lambda body: int(body or 0))


@pytest.fixture
def receiver() -> Iterator[Receiver]:
    out = Receiver()
    yield out
    out.close()


def made(count: int) -> list[spans.Span]:
    return [spans.Span(name=f"unit u{i}", kind="INTERNAL", trace_id="ab" * 16, span_id=f"{i + 1:016x}",
                       parent_id=None, start=1.0, end=2.0, segment=0, attributes={"tempergraph.unit": f"u{i}"})
            for i in range(count)]


RESOURCE = {"service.name": "tempergraph"}


def configured(endpoint: str, **settings: object) -> config.OtlpSink:
    """The sink `obs`, written to the home folder's `sinks.json` as an operator writes it."""
    entry = {"name": "obs", "kind": "otlp", "endpoint": endpoint, **settings}
    folder = home_path() / "config"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "sinks.json").write_text(json.dumps({"sinks": [entry]}), encoding="utf-8")
    return config.read(entry, home_path())


def headers_file(text: str) -> None:
    folder = home_path() / "config" / "headers"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "obs").write_text(text, encoding="utf-8")


def deliver(sink: config.OtlpSink, count: int) -> delivery.Tally:
    return delivery.deliver(home_path(), sink, RESOURCE, made(count))


def waiting() -> list[Path]:
    return sorted(delivery.outbox(home_path(), "obs").glob("*.json"))


def spans_of(document: dict[str, Any]) -> list[dict[str, Any]]:
    return [s for r in document["resourceSpans"] for scope in r["scopeSpans"] for s in scope["spans"]]


def waiting_spans() -> int:
    return sum(len(spans_of(json.loads(p.read_text(encoding="utf-8")))) for p in waiting())


def closed_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def everything_written(caplog: pytest.LogCaptureFixture) -> str:
    files = [p for p in home_path().rglob("*") if p.is_file() and "headers" not in p.parts]
    return caplog.text + "".join(p.read_text(encoding="utf-8", errors="replace") for p in files)


# -- batches, path and headers (TEL-AC6, TEL-AC7, AC 3) ---------------------------------------------------------


def test_spans_go_in_batches_of_at_most_100(monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC6, AC 3
    fake = recording(monkeypatch)
    tally = deliver(configured("grpc://127.0.0.1:4317"), 250)
    assert (tally.sent, tally.queued, tally.failed) == (250, 0, 0)
    assert [len(spans_of(d)) for d in fake.sent] == [100, 100, 50]
    assert {s["spanId"] for d in fake.sent for s in spans_of(d)} == {s.span_id for s in made(250)}
    assert fake.schemes and set(fake.schemes) == {"grpc"}


@pytest.mark.parametrize(("suffix", "path"), [
    ("", "/v1/traces"), ("/v1/traces", "/v1/traces"), ("/api/public/otel", "/api/public/otel/v1/traces")])
def test_http_sends_to_the_path_with_the_header_lines(monkeypatch: pytest.MonkeyPatch, receiver: Receiver,
                                                      suffix: str, path: str) -> None:  # TEL-AC6, TEL-AC7, AC 3
    stand_in(monkeypatch)
    headers_file(f"X-Api-Key: {CANARY}\nX-Other: two\n")
    sink = configured(f"http://localhost:{receiver.port}{suffix}", headers_profile="obs")
    assert deliver(sink, 150).sent == 150
    assert [r[0] for r in receiver.requests] == [path, path]
    for _, got, _ in receiver.requests:
        assert ("X-Api-Key", CANARY) in got and ("X-Other", "two") in got
    assert [len(spans_of(json.loads(r[2]))) for r in receiver.requests] == [100, 50]


def test_a_rejected_request_leaves_no_header_value_behind(monkeypatch: pytest.MonkeyPatch,
                                                         caplog: pytest.LogCaptureFixture) -> None:  # TEL-AC7, AC 3
    stand_in(monkeypatch)
    caplog.set_level(logging.DEBUG)
    receiver = Receiver(status=401, body=CANARY.encode())
    try:
        headers_file(f"x-api-key: {CANARY}\n")
        sink = configured(f"http://127.0.0.1:{receiver.port}", headers_profile="obs")
        tally = deliver(sink, 3)
        flushed = delivery.flush(home_path())
    finally:
        receiver.close()
    assert (tally.sent, tally.queued) == (0, 3) and flushed[0]["kept"] == 3
    assert CANARY not in everything_written(caplog) + json.dumps(flushed) + repr(sink)


def test_the_real_encoding_over_http(receiver: Receiver) -> None:  # TEL-AC6, AC 3
    pb2 = pytest.importorskip("opentelemetry.proto.collector.trace.v1.trace_service_pb2",
                              reason="tempergraph[otel] is not installed")
    assert deliver(configured(f"http://127.0.0.1:{receiver.port}"), 2).sent == 2
    message = pb2.ExportTraceServiceRequest.FromString(receiver.requests[0][2])
    got = message.resource_spans[0].scope_spans[0].spans
    assert [s.span_id.hex() for s in got] == [s.span_id for s in made(2)]
    assert got[0].trace_id.hex() == "ab" * 16 and got[0].attributes[0].value.string_value == "u0"


@contextlib.contextmanager
def grpc_receiver(seen: list[tuple[list[tuple[str, str]], int]]) -> Iterator[int]:
    grpc = pytest.importorskip("grpc", reason="tempergraph[otel] is not installed")
    pb2 = pytest.importorskip("opentelemetry.proto.collector.trace.v1.trace_service_pb2",
                              reason="tempergraph[otel] is not installed")

    def export(request: Any, context: Any) -> Any:
        count = sum(len(s.spans) for r in request.resource_spans for s in r.scope_spans)
        seen.append(([(k, v) for k, v in context.invocation_metadata()], count))
        return pb2.ExportTraceServiceResponse()

    handler = grpc.method_handlers_generic_handler("opentelemetry.proto.collector.trace.v1.TraceService", {
        "Export": grpc.unary_unary_rpc_method_handler(export, pb2.ExportTraceServiceRequest.FromString,
                                                      pb2.ExportTraceServiceResponse.SerializeToString)})
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=2))
    server.add_generic_rpc_handlers((handler,))
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    try:
        yield port
    finally:
        server.stop(None)


def test_grpc_carries_the_header_lines_in_lower_case(monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC6, TEL-AC7
    seen: list[tuple[list[tuple[str, str]], int]] = []
    with grpc_receiver(seen) as port:
        monkeypatch.setenv("HTTPS_PROXY", f"http://127.0.0.1:{closed_port()}")  # TEL-AC19: not used
        monkeypatch.setenv("grpc_proxy", f"http://127.0.0.1:{closed_port()}")
        headers_file(f"X-Api-Key: {CANARY}\n")
        assert deliver(configured(f"grpc://localhost:{port}", headers_profile="obs"), 101).sent == 101
    assert [count for _, count in seen] == [100, 1]
    assert all(("x-api-key", CANARY) in metadata for metadata, _ in seen)


# -- loopback only, no proxy, no redirect, a bound on each request (TEL-AC19, AC 3) -------------------------


def test_no_byte_goes_to_a_proxy(monkeypatch: pytest.MonkeyPatch, receiver: Receiver) -> None:  # TEL-AC19, AC 3
    stand_in(monkeypatch)
    proxy = Receiver()
    try:
        for name in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy"):
            monkeypatch.setenv(name, f"http://127.0.0.1:{proxy.port}")
        assert deliver(configured(f"http://localhost:{receiver.port}"), 1).sent == 1
    finally:
        proxy.close()
    assert proxy.requests == [] and len(receiver.requests) == 1


def test_a_redirect_is_not_followed(monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC19, AC 3
    stand_in(monkeypatch)
    target = Receiver()
    first = Receiver(status=307, headers={"Location": f"http://127.0.0.1:{target.port}/v1/traces"})
    try:
        tally = deliver(configured(f"http://127.0.0.1:{first.port}"), 2)
    finally:
        first.close()
        target.close()
    assert (tally.sent, tally.queued, waiting_spans()) == (0, 2, 2)
    assert target.requests == []


def test_a_host_that_left_loopback_gets_no_byte(monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC19, AC 3
    stand_in(monkeypatch)
    sink = configured("http://localhost:6006")
    connected: list[Any] = []
    monkeypatch.setattr(socket, "create_connection", lambda *a, **k: connected.append(a))
    monkeypatch.setattr(socket, "getaddrinfo",
                        lambda host, port, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", port))])
    tally = deliver(sink, 2)
    assert (tally.sent, tally.queued, waiting_spans()) == (0, 2, 2)
    assert connected == []


@pytest.mark.parametrize(("status", "body", "sent"), [(500, b"", 0), (200, b"1", 0), (200, b"", 2), (202, b"0", 2)])
def test_only_an_accepted_request_counts_as_sent(monkeypatch: pytest.MonkeyPatch, status: int, body: bytes,
                                                 sent: int) -> None:  # TEL-AC19, TEL-AC11
    stand_in(monkeypatch)
    receiver = Receiver(status=status, body=body)  # the body stands for the count of rejected spans
    try:
        tally = deliver(configured(f"http://127.0.0.1:{receiver.port}"), 2)
    finally:
        receiver.close()
    if body == b"1":  # a receiver that takes a request and refuses one span of it: the other is accepted (TEL-B60)
        assert (tally.sent, tally.queued, tally.rejected) == (1, 0, 1)
    else:
        assert (tally.sent, tally.queued) == (sent, 2 - sent)


def test_a_partial_success_of_the_real_answer_counts_its_rejections() -> None:  # TEL-AC11
    pb2 = pytest.importorskip("opentelemetry.proto.collector.trace.v1.trace_service_pb2",
                              reason="tempergraph[otel] is not installed")
    answer = pb2.ExportTraceServiceResponse()
    answer.partial_success.rejected_spans = 1
    receiver = Receiver(body=answer.SerializeToString())
    try:
        tally = deliver(configured(f"http://127.0.0.1:{receiver.port}"), 2)
        assert (tally.sent, tally.queued, tally.rejected) == (1, 0, 1)  # not kept to be sent again
    finally:
        receiver.close()


def test_a_silent_receiver_is_given_up_on(monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC19, AC 3
    stand_in(monkeypatch)
    assert wire.TIMEOUT_S == 10  # TEL-B35
    monkeypatch.setattr(wire, "TIMEOUT_S", 0.3)
    with socket.socket() as silent:  # takes the connection and never answers
        silent.bind(("127.0.0.1", 0))
        silent.listen(8)
        began = time.monotonic()
        tally = deliver(configured(f"http://127.0.0.1:{silent.getsockname()[1]}"), 150)
        took = time.monotonic() - began
    assert (tally.sent, tally.queued, waiting_spans()) == (0, 150, 150)
    assert took < 5


def test_after_a_timeout_the_rest_waits_without_being_sent(monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC19, AC 3
    hanging(monkeypatch)
    monkeypatch.setattr(wire, "TIMEOUT_S", 0.5)
    sink = configured("http://127.0.0.1:6006")
    began = time.monotonic()
    tally = deliver(sink, 500)  # five requests: waiting out each of them would take 2.5 s
    took = time.monotonic() - began
    assert (tally.sent, tally.queued, waiting_spans()) == (0, 500, 500)
    assert took < 2


# -- the outbox and the flush (TEL-AC11, CST-AC18, AC 6) -------------------------------------------------------


def test_a_failed_batch_waits_as_owner_only_otlp_json(monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC11, AC 6
    stand_in(monkeypatch)
    tally = deliver(configured(f"http://127.0.0.1:{closed_port()}"), 150)
    assert (tally.sent, tally.queued) == (0, 150)
    files = waiting()
    assert files and all(stat.S_IMODE(os.stat(p).st_mode) == 0o600 for p in files)
    documents = [json.loads(p.read_text(encoding="utf-8")) for p in files]
    assert [len(spans_of(d)) for d in documents] == [100, 50]
    first = spans_of(documents[0])[0]
    assert (first["traceId"], first["spanId"], first["name"]) == ("ab" * 16, f"{1:016x}", "unit u0")


def test_stats_flush_sends_the_outbox_once_the_receiver_is_back(monkeypatch: pytest.MonkeyPatch,
                                                               repo: Path) -> None:  # TEL-AC11, AC 6
    fake = recording(monkeypatch, wire.Unreachable("ConnectionRefusedError"))
    assert deliver(configured("http://127.0.0.1:6006"), 150).queued == 150
    assert fake.sent == []
    code, doc, err = cli(repo, None, "stats", "flush")
    assert code == 0, err
    assert doc["sinks"] == [{"name": "obs", "delivered": 150, "kept": 0, "error": None}]
    assert sum(len(spans_of(d)) for d in fake.sent) == 150 and waiting() == []


def test_a_flush_keeps_what_was_not_accepted(monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC11, AC 6
    down = wire.Unreachable("ConnectionRefusedError")
    fake = recording(monkeypatch, down)
    sink = configured("http://127.0.0.1:6006")
    deliver(sink, 300)
    assert waiting_spans() == 300
    fake.answers = [None, wire.Rejected("http_500"), None]  # it goes on after a rejection
    assert delivery.flush(home_path())[0] | {"error": ""} == {"name": "obs", "delivered": 200, "kept": 100,
                                                              "error": ""}
    fake.answers = [down]
    deliver(sink, 200)
    fake.sent.clear()
    fake.answers = [None, wire.Unreachable("TimeoutError"), None]  # it stops at a failed connection
    result = delivery.flush(home_path())[0]
    assert (result["delivered"], result["kept"], len(fake.sent)) == (100, 200, 1)
    assert result["error"] and waiting_spans() == 200


@pytest.mark.parametrize(("entry", "word"), [
    ({"content": "messages"}, "not_in_release"), ({}, "no_extra"), (None, "no longer configured")])
def test_a_flush_keeps_the_spans_of_a_sink_it_cannot_use(monkeypatch: pytest.MonkeyPatch,
                                                         entry: dict[str, Any] | None, word: str) -> None:  # AC 6
    fake = recording(monkeypatch, wire.Unreachable("ConnectionRefusedError"))
    deliver(configured("http://127.0.0.1:6006"), 3)
    if entry is None:
        (home_path() / "config" / "sinks.json").write_text('{"sinks": []}', encoding="utf-8")
    else:
        configured("http://127.0.0.1:6006", **entry)
    if word == "no_extra":  # TEL-AC22
        monkeypatch.setattr(wire, "missing_extra", lambda: True)
    assert delivery.flush(home_path()) == [{"name": "obs", "delivered": 0, "kept": 3, "error": word}]
    assert fake.sent == [] and waiting_spans() == 3


def test_the_in_process_flusher_sends_no_spans(monkeypatch: pytest.MonkeyPatch) -> None:  # AC 6
    refusing(monkeypatch)
    deliver(configured("http://127.0.0.1:6006"), 3)
    fake = recording(monkeypatch)  # the receiver is back
    monkeypatch.setenv("TEMPERGRAPH_FLUSHER", "inline")
    sinks.start_flusher(home_path())
    assert fake.sent == [] and waiting_spans() == 3


def test_8_days_of_failures_warn_once_until_a_send_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:  # CST-AC18, AC 6
    down = wire.Unreachable("ConnectionRefusedError")
    fake = recording(monkeypatch, down, down)
    deliver(configured("http://127.0.0.1:6006"), 3)
    delivery.flush(home_path())
    later = time.time() + 8 * 86_400
    [line] = sinks.warnings(home_path(), now=later)
    assert "obs" in line
    assert sinks.warnings(home_path()) == []
    fake.answers = []
    delivery.flush(home_path())
    assert sinks.warnings(home_path(), now=later) == []
