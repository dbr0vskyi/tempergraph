"""The memory of blocked visits (RBP-B1 to RBP-B5): per unit and criterion, the visits whose gate decided BACK on it.

Pure rules, no I/O but `visit_costs`, which reads the run log. The memory is the run channel `blocks`
(unit -> criterion -> visit numbers); no trip back, rewind or answer clears it.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from tempergraph.contracts import UnitSpec

VisitCost = Callable[[int], tuple[float | None, str]]


def criterion_ids(u: UnitSpec) -> list[str]:
    """The ids of the gate's declared criteria; a criterion with no id is named by its number."""
    return [c.id or str(i) for i, c in enumerate(u.gate.criteria, 1)]


def blocked_on(u: UnitSpec, blockers: list[dict[str, Any]] | None) -> list[str]:
    """RBP-B2: the declared criteria a BACK decision's failing blockers name, in the order of the gate's criteria;
    a blocker that names no declared criterion counts as none."""
    named = {str(b.get("criterion")) for b in blockers or []}
    return [cid for cid in criterion_ids(u) if cid in named]


def graded_met(u: UnitSpec, judged: Mapping[str, Any]) -> set[str]:
    """RBP-B3: the criteria this attempt's statuses (judge or check) grade MET; N/A and not graded are not."""
    known = set(criterion_ids(u))
    out: set[str] = set()
    for s in judged.get("statuses") or []:
        if not isinstance(s, Mapping) or str(s.get("status")).upper() != "MET":
            continue
        cid = str(s.get("id") or "")
        if not cid and s.get("n") is not None:
            cid = criterion_ids(u)[int(s["n"]) - 1] if 0 < int(s["n"]) <= len(u.gate.criteria) else ""
        if cid in known:
            out.add(cid)
    return out


def held(state: Mapping[str, Any], unit: str) -> dict[str, list[int]]:
    return {str(c): [int(v) for v in vs] for c, vs in ((state.get("blocks") or {}).get(unit) or {}).items()
            if isinstance(vs, list)}


def repeating(state: Mapping[str, Any], unit: str, blocked: list[str]) -> list[str]:
    """RBP-B1: the criteria of `blocked` that an earlier visit of the unit also ended blocked on."""
    memory = held(state, unit)
    return [c for c in blocked if memory.get(c)]


def write(state: Mapping[str, Any], unit: str, visit: int, met: set[str], blocked: list[str] | None) -> dict[str, Any]:
    """The `blocks` update of one decision: each criterion graded MET is forgotten and, on a BACK (`blocked` is not
    None), the visit is added to each criterion blocked on. Empty when nothing changes."""
    memory = held(state, unit)
    out: dict[str, Any] = {c: None for c in met if c in memory}
    for c in blocked or []:
        out[c] = sorted({*memory.get(c, []), visit})
    return {unit: out} if out else {}


def entries(state: Mapping[str, Any], unit: str, repeats: list[str], visit: int, cost: VisitCost | None
           ) -> list[dict[str, Any]]:
    """RBP-B5: one entry for each repeating criterion with its visits (the present one included), the cost of each and
    the total. A cost that is not complete is never a 0: a visit with no figure shows `None`."""
    memory = held(state, unit)
    out = []
    for c in repeats:
        visits = sorted({*memory.get(c, []), visit})
        rows: list[dict[str, Any]] = []
        known: list[float] = []
        for v in visits:
            figure, flag = cost(v) if cost is not None else (None, "incomplete")
            rows.append({"visit": v, "cost": figure, "completeness": flag})
            if figure is not None:
                known.append(figure)
        flags = {r["completeness"] for r in rows}
        total = "incomplete" if "incomplete" in flags else "estimated" if "estimated" in flags else "complete"
        out.append({"criterion": c, "visits": rows, "cost": round(sum(known), 6) if known else None,
                    "completeness": total})
    return out


def visit_costs(log_path: Path, unit: str) -> dict[int, tuple[float | None, str]]:
    """The cost of each visit of `unit`, from the `agent_run` records of the run log that follow its `unit_entered`
    record (RDD-B9): reported, else estimated, as the run's own totals count. A visit with no session has no figure."""
    visit = 1
    sums: dict[int, list[Any]] = {}
    try:
        lines = log_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("unit") != unit:
            continue
        if r.get("kind") == "unit_entered" and isinstance(r.get("visit"), int):
            visit = r["visit"]
        elif r.get("kind") == "agent_run":
            usage = r.get("usage") if isinstance(r.get("usage"), dict) else {}
            rep, est = usage.get("reported_cost_usd"), usage.get("estimated_cost_usd")
            row = sums.setdefault(visit, [0.0, 0, 0, 0])  # figure, sessions, reported, unmeasured
            row[1] += 1
            if isinstance(rep, int | float):
                row[0] += rep
                row[2] += 1
            elif isinstance(est, int | float):
                row[0] += est
            else:
                row[3] += 1
    out: dict[int, tuple[float | None, str]] = {}
    for v, (figure, sessions, reported, unmeasured) in sums.items():
        flag = "incomplete" if unmeasured else "complete" if reported == sessions else "estimated"
        out[v] = (round(figure, 6) if figure or not unmeasured else None, flag)
    return out
