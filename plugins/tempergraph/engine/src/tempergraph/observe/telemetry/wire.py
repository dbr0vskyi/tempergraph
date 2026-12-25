"""What leaves the machine for an `otlp` sink, and what that needs (TEL-B8, TEL-B38, TEL-B55, TEL-B58).

A request is an OTLP JSON document, made with the standard library alone, so an outbox and a replaced transport
need no optional package. The protobuf encoding and gRPC are imported inside the functions that use them. A
request goes to a loopback address of the endpoint's host, resolved again each time, with no proxy and no
redirect. An error is kept as a type name or a status only, never its message.
"""

from __future__ import annotations

import base64
import contextlib
import http.client
import json
import socket
import ssl
import threading
import time
from collections.abc import Mapping, Sequence
from importlib.util import find_spec
from typing import TYPE_CHECKING, Any, Protocol
from urllib.parse import urlsplit

from tempergraph.constants import ENGINE_VERSION
from tempergraph.observe.telemetry import config

if TYPE_CHECKING:
    from tempergraph.observe.telemetry.spans import Span

EXTRA_MODULES = ("opentelemetry.sdk", "opentelemetry.exporter.otlp.proto.http",
                 "opentelemetry.exporter.otlp.proto.grpc")
TIMEOUT_S = 10.0  # one request (TEL-B35)
KINDS = {"INTERNAL": 1, "CLIENT": 3}
TRACES_PATH = "/v1/traces"
EXPORT_METHOD = "/opentelemetry.proto.collector.trace.v1.TraceService/Export"
MAX_ANSWER = 65_536


def _found(module: str) -> bool:
    try:
        return find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def missing_extra() -> bool:
    """Whether a package of `tempergraph[otel]` cannot be found."""
    return not all(_found(m) for m in EXTRA_MODULES)


# -- OTLP JSON ------------------------------------------------------------------------------------------------


def _value(value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"boolValue": value}
    if isinstance(value, int):
        return {"intValue": str(value)}
    if isinstance(value, float):
        return {"doubleValue": value}
    if isinstance(value, str):
        return {"stringValue": value}
    if isinstance(value, list | tuple):
        return {"arrayValue": {"values": [_value(x) for x in value]}}
    raise TypeError(f"an attribute cannot hold a {type(value).__name__}")


def _attributes(attributes: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [{"key": k, "value": _value(v)} for k, v in attributes.items()]


def _nanos(seconds: float) -> str:
    return str(round(seconds * 1_000_000) * 1000)


def span_json(span: Span) -> dict[str, Any]:
    """One span in OTLP JSON; raises on a value it cannot hold."""
    out: dict[str, Any] = {
        "traceId": span.trace_id, "spanId": span.span_id, "name": span.name, "kind": KINDS[span.kind],
        "startTimeUnixNano": _nanos(span.start), "endTimeUnixNano": _nanos(span.end),
        "attributes": _attributes(span.attributes),
        "events": [{"timeUnixNano": _nanos(e.time), "name": e.name, "attributes": _attributes(e.attributes)}
                   for e in span.events],
        "links": [{"traceId": x.trace_id, "spanId": x.span_id} for x in span.links]}
    if span.parent_id:
        out["parentSpanId"] = span.parent_id
    return out


def request_json(resource: Mapping[str, Any], encoded: Sequence[dict[str, Any]]) -> dict[str, Any]:
    return {"resourceSpans": [{"resource": {"attributes": _attributes(resource)}, "scopeSpans": [
        {"scope": {"name": "tempergraph", "version": ENGINE_VERSION}, "spans": list(encoded)}]}]}


def count(document: Mapping[str, Any]) -> int:
    return sum(len(s.get("spans") or ()) for r in document.get("resourceSpans") or ()
               for s in r.get("scopeSpans") or ())


# -- protobuf -------------------------------------------------------------------------------------------------


def protobuf(document: Mapping[str, Any]) -> bytes:
    """The request as `ExportTraceServiceRequest`. OTLP JSON writes ids in hex, protobuf's own JSON in base64."""
    from google.protobuf.json_format import ParseDict
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

    def ids(item: dict[str, Any]) -> None:
        for key in ("traceId", "spanId", "parentSpanId"):
            if key in item:
                item[key] = base64.b64encode(bytes.fromhex(item[key])).decode("ascii")

    copy = json.loads(json.dumps(document))
    for resource in copy["resourceSpans"]:
        for scope in resource["scopeSpans"]:
            for span in scope["spans"]:
                ids(span)
                for link in span.get("links") or ():
                    ids(link)
    return bytes(ParseDict(copy, ExportTraceServiceRequest()).SerializeToString())


def rejected(body: bytes) -> int:
    """The spans an accepting answer says it rejected; 0 for an answer that cannot be read as one."""
    try:
        from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceResponse

        return int(ExportTraceServiceResponse.FromString(body).partial_success.rejected_spans)
    except Exception:
        return 0


# -- the transports -------------------------------------------------------------------------------------------


class SendError(Exception):
    """A request that was not accepted; its text is a type name or a status, nothing the receiver or a file said."""


class Rejected(SendError):
    """The receiver answered and did not accept the request."""


class Partial(Rejected):
    """The receiver took the request and rejected `count` of its spans. Which ones is not said, and OTLP forbids
    sending the request again, so the rest count as accepted and `count` as dropped."""

    def __init__(self, count: int) -> None:
        super().__init__("partial_success")
        self.count = count


class Unreachable(SendError):
    """No connection, or no answer in time."""


class Transport(Protocol):
    def send(self, document: dict[str, Any], timeout_s: float | None = None) -> None:
        """Returns when the receiver accepted every span; raises `SendError` otherwise."""


def _addresses(sink: config.OtlpSink, deadline: float) -> list[str]:
    """The loopback addresses of the endpoint's host now (TEL-B55)."""
    found = config.resolve(sink.host, sink.port, max(deadline - time.monotonic(), 0))
    out = [a for a in dict.fromkeys(found) if config.is_loopback(a)]
    if not out:
        raise Unreachable("no_loopback_address")
    return out


def _deadline(timeout_s: float | None) -> float:
    return time.monotonic() + (TIMEOUT_S if timeout_s is None else min(TIMEOUT_S, timeout_s))


def _left(deadline: float) -> float:
    left = deadline - time.monotonic()
    if left <= 0:
        raise Unreachable("TimeoutError")
    return left


def _cut(sock: socket.socket) -> None:
    with contextlib.suppress(OSError):
        sock.shutdown(socket.SHUT_RDWR)


class _Connection(http.client.HTTPConnection):
    """Connects to `address` while `Host` and the TLS name stay the endpoint's host."""

    def __init__(self, sink: config.OtlpSink, address: str, timeout: float) -> None:
        self.tls = ssl.create_default_context() if sink.scheme == "https" else None
        self.default_port = 443 if self.tls else 80
        super().__init__(sink.host, sink.port, timeout=timeout)
        self.address = address

    def connect(self) -> None:
        sock = socket.create_connection((self.address, self.port), self.timeout)
        self.sock = self.tls.wrap_socket(sock, server_hostname=self.host) if self.tls else sock


class _Http:
    def __init__(self, sink: config.OtlpSink) -> None:
        self.sink = sink
        url = urlsplit(sink.endpoint)
        path = url.path.rstrip("/")
        path = path if path.endswith(TRACES_PATH) else path + TRACES_PATH  # TEL-B58
        self.path = f"{path}?{url.query}" if url.query else path

    def _connect(self, deadline: float) -> _Connection:
        failed = "OSError"
        for address in _addresses(self.sink, deadline):
            connection = _Connection(self.sink, address, _left(deadline))
            try:
                connection.connect()
                return connection
            except OSError as exc:
                failed = type(exc).__name__
                connection.close()
        raise Unreachable(failed)

    def send(self, document: dict[str, Any], timeout_s: float | None = None) -> None:
        deadline = _deadline(timeout_s)
        body = protobuf(document)
        connection = self._connect(deadline)
        watch: threading.Timer | None = None
        try:
            left = _left(deadline)
            connection.sock.settimeout(left)
            watch = threading.Timer(left, _cut, (connection.sock,))  # a socket's timeout is per read
            watch.daemon = True
            watch.start()
            connection.putrequest("POST", self.path)
            connection.putheader("Content-Type", "application/x-protobuf")
            connection.putheader("Content-Length", str(len(body)))
            for name, value in self.sink.headers:
                connection.putheader(name, value)
            connection.endheaders(body)
            response = connection.getresponse()  # a redirect is an answer like any other and is not followed
            status, answer = response.status, response.read(MAX_ANSWER)
        except SendError:
            raise
        except Exception as exc:
            raise Unreachable(type(exc).__name__) from None
        finally:
            if watch is not None:
                watch.cancel()
            connection.close()
        if not 200 <= status < 300:
            raise Rejected(f"http_{status}")
        if count := rejected(answer):
            raise Partial(count)


class _Grpc:
    def __init__(self, sink: config.OtlpSink) -> None:
        self.sink = sink

    def send(self, document: dict[str, Any], timeout_s: float | None = None) -> None:
        deadline = _deadline(timeout_s)
        body = protobuf(document)
        addresses = _addresses(self.sink, deadline)
        for index, address in enumerate(addresses):
            try:
                self._call(address, body, _left(deadline))
                return
            except Unreachable:
                if index == len(addresses) - 1:
                    raise

    def _call(self, address: str, body: bytes, timeout_s: float) -> None:
        import grpc

        sink = self.sink
        host = f"[{sink.host}]" if ":" in sink.host else sink.host
        target = f"ipv6:[{address}]:{sink.port}" if ":" in address else f"ipv4:{address}:{sink.port}"
        options: list[tuple[str, Any]] = [("grpc.enable_http_proxy", 0),
                                          ("grpc.default_authority", f"{host}:{sink.port}")]
        try:
            if sink.scheme == "grpcs":
                options.append(("grpc.ssl_target_name_override", sink.host))
                channel = grpc.secure_channel(target, grpc.ssl_channel_credentials(), options)
            else:
                channel = grpc.insecure_channel(target, options)
            with channel:
                answer = channel.unary_unary(EXPORT_METHOD)(
                    body, timeout=timeout_s, metadata=[(n.lower(), v) for n, v in sink.headers])
        except grpc.RpcError as exc:
            code = exc.code()
            if code in (grpc.StatusCode.UNAVAILABLE, grpc.StatusCode.DEADLINE_EXCEEDED):
                raise Unreachable(code.name.lower()) from None
            raise Rejected(code.name.lower()) from None
        except Exception as exc:
            raise Unreachable(type(exc).__name__) from None
        if count := rejected(answer):
            raise Partial(count)


def transport(sink: config.OtlpSink) -> Transport:
    """The transport the endpoint's scheme names (TEL-B8)."""
    return _Grpc(sink) if sink.scheme in ("grpc", "grpcs") else _Http(sink)
