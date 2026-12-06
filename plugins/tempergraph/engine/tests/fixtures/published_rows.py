"""Fixture rows of the published run format (spec PRR-B2), built in a temporary folder.

Field names of a row are the ones the stats branch's `accumulated/runs.jsonl` holds:
`schema_version`, `machine`, `thread_id`, `segment`, `engine_version`,
`workflow_version`, `ended_at`, `exit_code`, `reason`, `answered{caller_kind,
cause, decision, unit}`, `budgets[{unit, counter, used}]`, `by_unit{<step>: ...}`,
`estimated_cost_usd`, `reported_cost_usd` and `wall_s`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

MISSING = object()
COMMIT = "b495dba042938a142deec1c6db6bacb31091d2fa"


def make_row(
    machine: str = "m1",
    thread: str = "wf/t1",
    segment: int = 0,
    **over: Any,
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "schema_version": 1,
        "machine": machine,
        "thread_id": thread,
        "segment": segment,
        "engine_version": "e1",
        "workflow_version": "w1",
        "started_at": "2026-01-01T09:00:00.000Z",
        "ended_at": "2026-01-01T10:00:00.000Z",
        "exit_code": 0,
        "reason": "pushed",
        "estimated_cost_usd": 1.0,
        "reported_cost_usd": 2.0,
        "wall_s": 10.0,
    }
    row.update(over)
    for key in [k for k, v in row.items() if v is MISSING]:
        del row[key]
    return row


def write_rows(path: Path, rows: list[Any], *, raw: list[str] | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = raw if raw is not None else [json.dumps(r) for r in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def at(hour: int, minute: int = 0) -> str:
    return f"2026-01-01T{hour:02d}:{minute:02d}:00.000Z"


def answer(cause: str, decision: str, unit: str, kind: str = "agent") -> dict[str, str]:
    return {"caller_kind": kind, "cause": cause, "decision": decision, "unit": unit}


def counter(unit: str, kind: str, used: int | None) -> dict[str, Any]:
    return {"unit": unit, "counter": kind, "cause": "x", "limit": 9, "used": used}


def fixture_rows() -> list[dict[str, Any]]:
    """Five runs on two machines; every expected number below is written out by hand.

    R1 m1 wf/t1: 3 segments (segment 1 published twice), engine e1 then e2.
    R2 m2 wf/t1: the same thread id on the other machine, reported cost only.
    R3 m1 wf/t3: stopped by request, resumed to exit 0, first segment on e2/w2.
    R4 m1 wf/t4: ended with exit code 5, a measured zero cost, no running time.
    R5 m2 wf/t5: resumed by the engine itself.
    """
    seg1 = make_row(
        "m1", "wf/t1", 1, engine_version="e2", workflow_version="w2", ended_at=at(11),
        exit_code=3, answered=answer("c1", "proceed", "a"),
        budgets=[counter("a", "retries", 3)], estimated_cost_usd=2.0, wall_s=20.0,
    )
    return [
        make_row(
            "m1", "wf/t1", 0, ended_at=at(10), exit_code=3, by_unit={"a": {}},
            budgets=[counter("a", "retries", 1)], estimated_cost_usd=1.0, wall_s=10.0,
        ),
        seg1,
        dict(seg1),
        make_row(
            "m1", "wf/t1", 2, engine_version="e2", workflow_version="w2", ended_at=at(12),
            exit_code=0, answered=answer("c2", "retry", "b"),
            budgets=[counter("b", "loops", 2)], estimated_cost_usd=3.0, wall_s=5.0,
        ),
        make_row(
            "m2", "wf/t1", 0, ended_at=at(10, 30), by_unit={"b": {}},
            budgets=[counter("b", "retries", 1)], estimated_cost_usd=None,
            reported_cost_usd=4.0, wall_s=7.0,
        ),
        make_row(
            "m1", "wf/t3", 0, engine_version="e2", workflow_version="w2", ended_at=at(9),
            exit_code=4, reason="stopped_by_request", estimated_cost_usd=None,
            reported_cost_usd=None, wall_s=3.0,
        ),
        make_row(
            "m1", "wf/t3", 1, engine_version="e2", workflow_version="w2", ended_at=at(9, 30),
            exit_code=0, answered=answer("c1", "proceed", "a"), estimated_cost_usd=1.0,
            reported_cost_usd=1.0, wall_s=4.0,
        ),
        make_row(
            "m1", "wf/t4", 0, ended_at=at(13), exit_code=5, by_unit={"a": {}},
            estimated_cost_usd=0, wall_s=None,
        ),
        make_row(
            "m2", "wf/t5", 0, ended_at=at(14), exit_code=3, by_unit={"b": {}},
            estimated_cost_usd=2.0, wall_s=1.0,
        ),
        make_row(
            "m2", "wf/t5", 1, ended_at=at(15), exit_code=0,
            answered=answer("c3", "reopen", "a", kind="engine"), estimated_cost_usd=2.0, wall_s=1.0,
        ),
    ]
