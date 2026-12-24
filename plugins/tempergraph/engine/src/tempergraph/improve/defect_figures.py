"""The readings of the defect records (PPD-B10 to PPD-B14): a thread's listing, a workflow's table of criteria and the
per-run figure of `report --loop`.

Read-only and model-free: the state root is read, never written, and no code host is asked. The records are read once
and indexed, so no pass reads a run twice.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import defects
from tempergraph.improve.held import _lines
from tempergraph.improve.loop_reads import Reads

NOT_ENOUGH = "not enough runs"


def _workflow(rec: Mapping[str, Any]) -> str:
    return str(rec.get("workflow") or str(rec.get("thread") or "").split("/", 1)[0])


def _notes(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for r in _lines(root / defects.NOTES):
        if r.get("id") and isinstance(r.get("note"), str):
            out[str(r["id"])] = r["note"]
    return out


def _writers(recs: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    return {w: sum(1 for r in recs if r.get("writer") == w) for w in ("person", "agent")}


def listing(root: Path, thread: str) -> dict[str, Any]:
    """PPD-B10: the records that name the thread, oldest first, with their notes."""
    notes = _notes(root)
    rows = [{**{k: r.get(k) for k in ("id", "thread", "unit", "criterion", "defect_kind", "severity", "decidable",
                                       "writer", "fix_commit", "recorded_at")},
             "withdrawn": bool(r.get("withdrawn")), "note": notes.get(str(r.get("id")))}
            for r in defects.read(root) if r.get("thread") == thread]
    rows.sort(key=lambda r: str(r["recorded_at"]))
    return {"schema_version": 1, "thread": thread, "count": len(rows), "writer": _writers(rows), "records": rows}


def listing_text(doc: Mapping[str, Any]) -> str:
    who = doc["writer"]
    lines = [f"{doc['thread']}: {doc['count']} records (person {who['person']}, agent {who['agent']})"]
    for r in doc["records"]:
        lines.append(f"{r['id']} {r['recorded_at']} {r['unit']} {r['criterion']} {r['defect_kind']} {r['severity']} "
                     f"{r['decidable']} {r['writer']} {r['fix_commit'] or '-'}" + (" withdrawn" if r["withdrawn"] else ""))
        if r["note"]:
            lines.append(f"  note: {r['note']}")
    return "\n".join(lines) + "\n"


def table(root: Path, workflow: str) -> dict[str, Any]:
    """PPD-B11: one row for each criterion id of the workflow's records not withdrawn, the most records first and a
    tie by id, whatever the state of the record's thread."""
    by: dict[str, list[Mapping[str, Any]]] = {}
    for r in defects.read(root):
        if not r.get("withdrawn") and _workflow(r) == workflow:
            by.setdefault(str(r.get("criterion")), []).append(r)
    rows: list[dict[str, Any]] = [{"criterion": c, "count": len(rs),
             "severity": dict(Counter(str(r.get("severity")) for r in rs)),
             "decidable": dict(Counter(str(r.get("decidable")) for r in rs)),
             "writer": _writers(rs)}
            for c, rs in by.items()]
    rows.sort(key=lambda r: (-int(r["count"]), str(r["criterion"])))
    return {"schema_version": 1, "workflow": workflow, "count": sum(int(r["count"]) for r in rows), "criteria": rows}


def table_text(doc: Mapping[str, Any]) -> str:
    lines = [f"{doc['workflow']}: {doc['count']} records"]
    for r in doc["criteria"]:
        part = lambda m: ", ".join(f"{k} {v}" for k, v in sorted(m.items()))  # noqa: E731
        lines.append(f"{r['criterion']}: {r['count']} (severity {part(r['severity'])}; decidable "
                     f"{part(r['decidable'])}; person {r['writer']['person']}, agent {r['writer']['agent']})")
    return "\n".join(lines) + "\n"


def per_run(root: Path, workflow: str, since: datetime | None, reads: Reads | None = None) -> dict[str, Any]:
    """PPD-B12: records not withdrawn per real run of the workflow finished inside the window. With a holder of the
    report's reads the run logs come from it, each opened once for the report (IMD-B32)."""
    from tempergraph.improve import fixes

    ended = {task for task, at in fixes._ended(root, workflow, reads).items() if since is None or at >= since}
    mine = [r for r in defects.read(root) if not r.get("withdrawn") and _workflow(r) == workflow
            and str(r.get("thread") or "").split("/", 1)[-1] in ended]
    runs = len(ended)
    return {"value": round(len(mine) / runs, 3) if runs else None, "records": len(mine), **_writers(mine),
            "runs": runs, "not_derived": None if runs else NOT_ENOUGH}


def per_run_text(fig: Mapping[str, Any]) -> str:
    counts = f"{fig['records']} records, {fig['person']} person, {fig['agent']} agent"
    if fig["value"] is None:
        return f"{NOT_ENOUGH} ({counts})"
    return f"{fig['value']} per run ({counts}, {fig['runs']} runs)"
