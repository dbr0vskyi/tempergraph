"""The operator's choice of `antigravity` for a run (EXI-B16, EXI-B33 to EXI-B35).

The shipped registry holds `claude` only. A run whose operator layers set an `executor` to `antigravity` gets the
executor registered for that run alone, here and nowhere else; workflow data, a workflow's own profile and the
engine's defaults never count, so they leave it an unknown executor. Nothing here starts or probes `agy`: preflight
probes it, and only for a run that chose it.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from tempergraph.executors.registry import Registry
from tempergraph.settings import OPERATOR_LAYERS

NAME = "antigravity"


def chosen(settings: Mapping[str, Mapping[str, Mapping[str, Any]]]) -> bool:
    """True when an operator layer names `antigravity` as an `executor` value (a profile of the workflow itself is the
    workflow's own data and does not count)."""
    for layer in OPERATOR_LAYERS:
        for key, cell in (settings.get(layer) or {}).items():
            if not (key == "executor" or key.endswith(".executor")):
                continue
            if str(cell.get("ref", "")).startswith("workflow:"):
                continue
            if cell.get("value") == NAME:
                return True
    return False


def register_chosen(registry: Registry, settings: Mapping[str, Mapping[str, Mapping[str, Any]]]) -> bool:
    """Register `antigravity` in this run's registry when the operator chose it; once, and only then."""
    if not chosen(settings) or NAME in registry.available():
        return False
    from tempergraph.executors.antigravity_executor import AntigravityExecutor

    registry.register(AntigravityExecutor())
    return True
