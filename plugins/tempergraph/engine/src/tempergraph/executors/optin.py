"""The operator's choice of `antigravity` for a run (EXI-B16, EXI-B33 to EXI-B35).

The shipped registry holds `claude` only. A run whose operator layers set the `executor` of a session scope to
`antigravity` gets the executor registered for that run, offered to those sessions alone; workflow data, a workflow's
own profile and the engine's defaults never count, so a session whose winning `executor` comes from them is an unknown
executor at preflight, whatever the operator chose for another session. Nothing here starts or probes `agy`: preflight
probes it, and only for a run that chose it.
"""

from __future__ import annotations

from tempergraph.contracts import ResolvedSettings, WorkflowSpec
from tempergraph.executors.registry import Registry
from tempergraph.settings import OPERATOR_LAYERS

NAME = "antigravity"


def chosen_sessions(declared: WorkflowSpec, resolved: ResolvedSettings) -> frozenset[str]:
    """The keys of the sessions whose winning `executor` is an operator's setting naming `antigravity` (a profile of the
    workflow itself is the workflow's own data and does not count): the unit's name for a step, a map or a contest;
    `<unit>.member:<name>` and `<unit>.chair` for the members and the chair of a council that declare no executor of
    their own; `judge:<unit>` for a judge. `declared` is the workflow before the settings were applied."""
    won = {r.key for r in resolved.rows
           if r.layer in OPERATOR_LAYERS and r.value == NAME and not str(r.ref).startswith("workflow:")
           and (r.key.endswith(".executor"))}
    keys: set[str] = set()
    for unit, u in declared.units.items():
        if f"{unit}.executor" in won:
            if u.kind in ("step", "map", "contest"):
                keys.add(unit)
            if u.kind == "council" and u.council is not None:
                keys.update(f"{unit}.member:{m.name}" for m in u.council.members if m.executor is None)
                if u.council.chair is not None and u.council.chair.executor is None:
                    keys.add(f"{unit}.chair")
        if f"judge:{unit}.executor" in won:
            keys.add(f"judge:{unit}")
    return frozenset(keys)


def register_chosen(registry: Registry, declared: WorkflowSpec, resolved: ResolvedSettings) -> bool:
    """Make this run's registry hold `antigravity` as the operator chose it, and for no other run: registered and
    offered to the sessions of `chosen_sessions` when there are any, and taken out again when this run has none (a
    registry that served an earlier run offers nothing to this one). An executor a test put there itself is left alone.
    True when the executor was added."""
    from tempergraph.executors.antigravity_executor import AntigravityExecutor

    keys = chosen_sessions(declared, resolved)
    held = registry.get(NAME) if NAME in registry.available() else None
    ours = isinstance(held, AntigravityExecutor) and held.offered is not None  # registered here, not by a test
    if not keys:
        if ours:
            registry.unregister(NAME)
        return False
    if ours:
        held.offered = keys  # type: ignore[union-attr]
        return False
    if held is not None:
        return False
    fresh = AntigravityExecutor()
    fresh.offered = keys
    registry.register(fresh)
    return True
