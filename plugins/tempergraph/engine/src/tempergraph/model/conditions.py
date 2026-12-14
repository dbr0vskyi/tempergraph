"""What a criterion's `applies` may say (CON-B19, CON-B20, CON-B21). Model-free; one function for validation and the
outcome check, so no criterion is reported twice."""

from __future__ import annotations

from tempergraph.contracts import Condition, Criterion, UnitSpec, ValueKind, WorkflowSpec


def _value_keys(spec: WorkflowSpec) -> set[str]:
    keys: set[str] = set()
    for u in spec.units.values():
        sources = []
        if u.step is not None:
            sources.append(u.step.produces)
            sources.extend(sc.produces for sc in u.step.before + u.step.after)
        if u.script is not None:
            sources.append(u.script.produces)
        for src in sources:
            keys |= {k for k, kind in src.items() if kind == "value" or isinstance(kind, ValueKind)}
    return keys


def _arms(u: UnitSpec) -> set[str] | None:
    """The texts a unit's route can record: switch arms or route targets; None when the unit has neither."""
    if u.switch is not None:
        return set(u.switch.arms)
    if u.route is not None or u.kind == "route":
        return set(u.route_targets)
    return None


def condition_problems(c: Criterion, spec: WorkflowSpec) -> list[str]:
    """The problems of `c.applies` against `spec`; empty when `c` declares none or all are usable."""
    if not c.applies:
        return []
    who = repr(c.id) if c.id else repr(c.text[:30])
    out: list[str] = []
    if not c.id:
        out.append(f"criterion {who} declares `applies` and has no `id`")
    if c.mechanical or c.verified_by in ("check", "person", "none"):
        out.append(f"criterion {who} declares `applies` and is not graded by a judge")
    values = _value_keys(spec)
    for i, cond in enumerate(c.applies, 1):
        at = f"criterion {who} condition {i}"
        if not isinstance(cond, Condition):
            out.append(f"{at} is not a condition")
            continue
        named = [n for n, v in (("route", cond.route), ("value", cond.value), ("fact", cond.fact)) if v]
        if len(named) != 1:
            out.append(f"{at} must name exactly one of route, value and fact")
            continue
        texts = cond.in_
        if not isinstance(texts, tuple) or not texts or not all(isinstance(t, str) and t.strip() for t in texts):
            out.append(f"{at} must list at least one text in `in`")
            continue
        if cond.route:
            u = spec.units.get(cond.route)
            arms = _arms(u) if u is not None else None
            if arms is None:
                out.append(f"{at}: {cond.route!r} is no unit with a route or a switch")
            else:
                out.extend(f"{at}: {t!r} is no arm of {cond.route!r}" for t in texts if t not in arms)
        elif cond.value:
            if cond.value not in values:
                out.append(f"{at}: no unit produces {cond.value!r} as a value")
        else:
            unit, _, key = str(cond.fact).partition(".")
            if unit not in spec.units or not key:
                out.append(f"{at}: {cond.fact!r} is not `<unit>.<key>` of a unit the workflow has")
    return out
