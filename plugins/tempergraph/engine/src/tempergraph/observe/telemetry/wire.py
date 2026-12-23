"""What leaves the machine for an `otlp` sink, and what that needs (TEL-B38)."""

from __future__ import annotations

from importlib.util import find_spec

EXTRA_MODULES = ("opentelemetry.sdk", "opentelemetry.exporter.otlp.proto.http",
                 "opentelemetry.exporter.otlp.proto.grpc")


def _found(module: str) -> bool:
    try:
        return find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def missing_extra() -> bool:
    """Whether a package of `tempergraph[otel]` cannot be found."""
    return not all(_found(m) for m in EXTRA_MODULES)
