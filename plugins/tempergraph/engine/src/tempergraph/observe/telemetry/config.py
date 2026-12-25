"""The settings of a sink of kind `otlp` and why it is refused (TEL-B49 to TEL-B51, TEL-B54, TEL-B59, TEL-B62).

A sink is read from its entry in the two `sinks.json` files and the header file in the home folder, and from
nothing else (TEL-B53). One reason word refuses or disables it, the first that applies; a refused sink holds no
header value and gets nothing, and no other sink is touched.
"""

from __future__ import annotations

import ipaddress
import math
import re
import socket
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SEMCONV = "1.41.0"
REASONS = ("not_local", "unresolved", "bad_setting", "not_in_release", "no_extra", "no_headers", "moved",
           "redirect", "full", "failed", "rejected")  # TEL-B51
PORTS = {"grpc": 4317, "grpcs": 4317, "http": 80, "https": 443}
MAX_LOOKUP_S = 5.0
_PROFILE = re.compile(r"[A-Za-z0-9_-]+")
_HEADER = re.compile(r"([!#$%&'*+.^_`|~0-9A-Za-z-]+):([\t\x20-\x7e]*)")


def _one_of(*values: str) -> Callable[[Any], bool]:
    return lambda v: isinstance(v, str) and v in values


def _list_of(v: Any, *values: str) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) and (not values or x in values) for x in v)


def _positive(v: Any, *types: type) -> bool:
    return isinstance(v, types) and not isinstance(v, bool) and isinstance(v, int | float) and math.isfinite(v) and v > 0


# setting: (default, whether a value is one it takes)
SETTINGS: dict[str, tuple[Any, Callable[[Any], bool]]] = {
    "headers_profile": (None, lambda v: isinstance(v, str) and _PROFILE.fullmatch(v) is not None),
    "signals": (["traces"], lambda v: bool(v) and _list_of(v, "traces", "metrics")),
    "semconv": (SEMCONV, _one_of(SEMCONV)),
    "local_only": (True, lambda v: isinstance(v, bool)),
    "content": ("none", _one_of("none", "messages", "tools")),
    "private_hosts": ([], _list_of),
    "conventions": ("genai", _one_of("genai", "both")),
    "max_text_chars": (16_000, lambda v: _positive(v, int)),
    "max_wait_s": (15, lambda v: _positive(v, int, float)),
    "user": ("hash", _one_of("name", "hash", "none")),
    "repo": ("hash", _one_of("name", "hash")),
}


@dataclass(frozen=True, kw_only=True)
class OtlpSink:
    name: str
    endpoint: str
    scheme: str
    host: str
    port: int
    headers_profile: str | None
    headers: tuple[tuple[str, str], ...] = field(default=(), repr=False)  # TEL-B10
    signals: tuple[str, ...]
    semconv: str
    local_only: bool
    content: str
    private_hosts: tuple[str, ...]
    conventions: str
    max_text_chars: int
    max_wait_s: float
    user: str
    repo: str
    reason: str | None = None  # one of `REASONS`; None for a sink that is used
    cause: str = ""  # what the reason is about: a setting's name or the host, never a value of a header
    preflight_s: float = 0.0  # the time the address lookup took, part of `max_wait_s` (TEL-B44)


def _url(endpoint: Any) -> tuple[str, str, int] | None:
    """Scheme, host and port of an endpoint, or None for one that is no such URL."""
    if not isinstance(endpoint, str):
        return None
    try:
        parts = urlsplit(endpoint)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in PORTS or not parts.hostname or port == 0:
        return None
    return parts.scheme, parts.hostname, port or PORTS[parts.scheme]


def resolve(host: str, port: int, timeout_s: float) -> list[str]:
    """The addresses of `host`; empty when it does not resolve within `timeout_s`."""
    found: list[str] = []

    def look() -> None:
        try:
            found.extend(str(info[4][0]) for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM))
        except (OSError, UnicodeError):
            return

    worker = threading.Thread(target=look, daemon=True)  # the resolver takes no timeout of its own
    worker.start()
    worker.join(timeout_s)
    return [] if worker.is_alive() else list(found)


def is_loopback(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address.partition("%")[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return ip.ipv4_mapped.is_loopback
    return ip.is_loopback


def _header_lines(home: Path, profile: str) -> tuple[tuple[str, str], ...] | None:
    """The header lines of `config/headers/<profile>` of the home folder (TEL-B59); None when unusable."""
    try:
        text = (home / "config" / "headers" / profile).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None
    out = []
    for line in text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        found = _HEADER.fullmatch(line)
        if found is None:
            return None
        out.append((found[1], found[2].strip()))
    return tuple(out)


def read(entry: dict[str, Any], home: Path) -> OtlpSink:
    """The sink of one raw `otlp` entry, with its defaults and at most one reason word."""
    values: dict[str, Any] = {}
    bad: list[str] = []
    for key, (default, takes) in SETTINGS.items():
        value = entry.get(key)
        if value is not None and not takes(value):
            bad.append(key)
            value = None
        value = default if value is None else value
        values[key] = tuple(value) if isinstance(value, list) else value
    url = _url(entry.get("endpoint"))
    if url is None:
        bad.insert(0, "endpoint")
    scheme, host, port = url or ("", "", 0)

    reason: str | None = None
    cause, preflight_s = "", 0.0
    headers: tuple[tuple[str, str], ...] = ()
    later: list[str] = [k for k in ("local_only", "private_hosts") if k in entry]  # TEL-B54
    later += ["content"] if values["content"] != "none" else []
    later += ["signals"] if "metrics" in values["signals"] else []
    if bad:
        reason, cause = "bad_setting", bad[0]
    elif later:
        reason, cause = "not_in_release", later[0]
    else:
        began = time.monotonic()
        addresses = resolve(host, port, min(values["max_wait_s"], MAX_LOOKUP_S))
        preflight_s = time.monotonic() - began
        if not addresses:
            reason, cause = "unresolved", host
        elif not all(is_loopback(a) for a in addresses):  # TEL-B62
            reason, cause = "not_in_release", host
    if reason is None:
        from tempergraph.observe.telemetry import wire

        if wire.missing_extra():
            reason, cause = "no_extra", "tempergraph[otel] is not installed"
    if reason is None and values["headers_profile"] is not None:
        lines = _header_lines(home, values["headers_profile"])
        if lines is None:
            reason, cause = "no_headers", f"header profile {values['headers_profile']}"
        else:
            headers = lines
    return OtlpSink(name=str(entry.get("name") or ""), endpoint=str(entry.get("endpoint") or ""), scheme=scheme,
                    host=host, port=port, headers=headers, reason=reason, cause=cause, preflight_s=preflight_s,
                    **values)
