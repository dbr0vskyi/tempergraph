"""CSL-B1 to CSL-B10: which criteria of a gate its judge is shown, chosen before the judge starts.

Model-free: it reads only each criterion's declared `applies` and the facts the run recorded (the arm a route or
switch took, the values steps stored, the facts checks recorded, the attempt's own check laid over its unit), so one
function serves every executor and every resume.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from tempergraph.contracts import CheckResult, Condition, Criterion


@dataclass(frozen=True, kw_only=True)
class Selection:
    selected: tuple[Criterion, ...] = ()  # in declared order: what the judge is shown
    decided: tuple[dict[str, str], ...] = ()  # CSL-B5: `id` and `status` of a criterion the check decided
    not_selected: dict[str, dict[str, Any]] = field(default_factory=dict)  # CSL-B7: id -> first condition that failed
    unevaluated: dict[str, dict[str, Any]] = field(default_factory=dict)  # CSL-B8: id -> condition with no fact


def describe(cond: Condition) -> dict[str, Any]:
    """A condition as the criterion declares it, as data for a record."""
    source = "route" if cond.route is not None else "value" if cond.value is not None else "fact"
    return {source: getattr(cond, source), "in": list(cond.in_)}


def _tested(cond: Condition, state: Mapping[str, Any], unit: str, check: CheckResult | None) -> str | None:
    """CSL-B1: the text the run recorded for the condition, None when nothing was recorded."""
    if cond.route is not None:
        arm = (((state.get("route") or {}).get(cond.route) or {}).get("pick") or {}).get("arm")
        return None if arm is None else str(arm)
    if cond.value is not None:
        found: str | None = None
        for vals in (state.get("values") or {}).values():
            if isinstance(vals, dict) and cond.value in vals:
                found = str(vals[cond.value])
        return found
    name, _, key = (cond.fact or "").partition(".")
    facts: dict[str, Any] = {}
    stored = (state.get("facts") or {}).get(name)
    if isinstance(stored, dict):
        facts.update(stored)
    if check is not None and name == unit:
        facts.update(check.facts or {})
    return str(facts[key]) if key in facts else None


def _decided(c: Criterion, check: CheckResult | None) -> str | None:
    if not (c.mechanical and c.id and check is not None):
        return None
    found = [f for f in check.findings if f.criterion == c.id]
    if any(f.status == "maybe" for f in found):  # CHK-B2: a `maybe` finding leaves the criterion to the judge
        return None
    if found and found[0].status in ("pass", "n_a"):
        return "MET" if found[0].status == "pass" else "N/A"
    return None


def select(gate: Any, state: Mapping[str, Any], unit: str, check: CheckResult | None = None) -> Selection:
    """CSL-B3, CSL-B4: the criteria of `gate` whose every condition holds, less those the check decided."""
    criteria: Sequence[Criterion] = gate.criteria
    chosen: list[Criterion] = []
    decided: list[dict[str, str]] = []
    left: dict[str, dict[str, Any]] = {}
    open_: dict[str, dict[str, Any]] = {}
    for n, c in enumerate(criteria, 1):
        status = _decided(c, check)
        if status is not None:
            decided.append({"id": str(c.id), "status": status})
            continue
        failed: Condition | None = None
        missing: Condition | None = None
        for cond in c.applies:
            text = _tested(cond, state, unit, check)
            if text is None:
                missing = missing or cond
            elif failed is None and text.strip().lower() not in {t.strip().lower() for t in cond.in_}:
                failed = cond
        cid = c.id or str(n)
        if missing is not None:  # CSL-B8: a fault never drops a criterion
            open_[cid] = describe(missing)
        elif failed is not None:
            left[cid] = describe(failed)
            continue
        chosen.append(c)
    return Selection(selected=tuple(chosen), decided=tuple(decided), not_selected=left, unevaluated=open_)
