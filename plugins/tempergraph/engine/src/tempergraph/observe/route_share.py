"""How often each arm of each route is taken, per workflow version (RAS-B1 to RAS-B3). Model-free.

A run takes the arm of a route unit's first `route` record in the run. The arms a route could take are the arms its
runs took and the `alternatives` their records name; a run whose records name none leaves its route's arm set
`unknown` (RAS-B2).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any


@dataclass(kw_only=True)
class RunRoutes:
    """One run: its workflow and version, its total cost (None when unpriced) and its route records in order."""

    workflow: str
    version: str | None
    cost: float | None
    routes: Sequence[Mapping[str, Any]] = field(default_factory=list)


def shares(runs: Iterable[RunRoutes]) -> list[dict[str, Any]]:
    """RAS-B1: per workflow version and route unit, the runs and, for each arm, its runs, share and cost per run."""
    groups: dict[tuple[str, str, str], dict[str, Any]] = {}
    for r in runs:
        seen: set[str] = set()
        for rec in r.routes:
            unit = str(rec.get("unit") or "")
            if not unit or unit in seen or rec.get("arm") is None:
                continue
            seen.add(unit)
            g = groups.setdefault((r.workflow, str(r.version or "?"), unit),
                                  {"runs": 0, "arms": {}, "known": True, "alternatives": set()})
            g["runs"] += 1
            arm = g["arms"].setdefault(str(rec["arm"]), {"runs": 0, "cost": 0.0, "priced": 0})
            arm["runs"] += 1
            if r.cost is not None:
                arm["cost"] += r.cost
                arm["priced"] += 1
            alts = rec.get("alternatives")
            if isinstance(alts, list):
                g["alternatives"] |= {str(a) for a in alts}
            else:
                g["known"] = False
    out = []
    for (wf, version, unit), g in sorted(groups.items()):
        names = list(g["arms"]) + sorted(g["alternatives"] - set(g["arms"]))
        arms = []
        for name in sorted(names):
            a = g["arms"].get(name) or {"runs": 0, "cost": 0.0, "priced": 0}
            arms.append({"arm": name, "runs": a["runs"], "share": round(a["runs"] / g["runs"], 3),
                         "cost_per_run_usd": round(a["cost"] / a["priced"], 4) if a["priced"] else None})
        out.append({"workflow": wf, "version": version, "unit": unit, "runs": g["runs"],
                    "arms_known": g["known"], "arms": arms})
    return out


def text(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    """One line per route: each arm's runs, share and cost per run."""
    out = []
    for r in rows:
        parts = [f"{a['arm']} {a['runs']}/{r['runs']} ({a['share']:.0%}, "
                 + (f"${a['cost_per_run_usd']:.2f}/run" if a["cost_per_run_usd"] is not None else "cost unknown") + ")"
                 for a in r["arms"]]
        out.append(f"  route {r['workflow']}@{r['version']} {r['unit']}: " + ", ".join(parts)
                   + ("" if r["arms_known"] else "; other arms unknown"))
    return out
