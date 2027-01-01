"""`improve analyses`: a workflow's cause analyses counted by the cause kind of their cluster (CAD-B9, CAD-B10).

Read-only: no model and no code host. A record counts under the kind of the listed cluster it names, a twin that a
listed cluster links in `twin_of` counting as listed; no listed cluster gives `unlisted`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from tempergraph.improve import analysis

UNLISTED = "unlisted"
NONE = "none"


def kind_of(cause: Any) -> str:
    """The cause up to its first `:`, or the whole cause when it holds none."""
    return str(cause).split(":", 1)[0]


def _empty(kind: str) -> dict[str, Any]:
    return {"kind": kind, "analyses": 0, "recorded": 0, "left_out": 0, "unparsed": {r: 0 for r in (*analysis.REASONS, NONE)}}


def rows(records: Sequence[Mapping[str, Any]], listed: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """One row per cause kind, sorted by kind: `analyses`, `recorded` and `unparsed` per reason (CAD-B9)."""
    owner: dict[str, Mapping[str, Any]] = {}
    for c in listed:
        owner[str(c["cluster_id"])] = c
        if c.get("twin_of"):
            owner.setdefault(str(c["twin_of"]), c)
    by_kind: dict[str, dict[str, Any]] = {}
    for rec in records:
        cl = owner.get(str(rec.get("cluster_id")))
        kind = kind_of(cl.get("cause")) if cl is not None else UNLISTED
        row = by_kind.setdefault(kind, _empty(kind))
        row["analyses"] += 1
        if rec.get("state") == "recorded":
            row["recorded"] += 1
            left = rec.get("sub_causes_left_out")
            if isinstance(left, list) and left:
                row["left_out"] += 1
        elif rec.get("refusal") == "unparsed":
            reason = rec.get("reason")
            row["unparsed"][reason if reason in analysis.REASONS else NONE] += 1
    return [by_kind[k] for k in sorted(by_kind)]


def count(root: Path, workflow: str, listed: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    return rows(analysis.list_records(root, workflow), listed)


def text(rs: Sequence[Mapping[str, Any]]) -> str:
    out = []
    for r in rs:
        un = ", ".join(f"{k} {v}" for k, v in r["unparsed"].items() if v)
        left = f", {r['left_out']} with a sub-cause left out" if r.get("left_out") else ""
        out.append(f"{r['kind']}: {r['analyses']} analyses, {r['recorded']} recorded{left}, unparsed "
                   + (un or "0"))
    return "".join(line + "\n" for line in out)
