"""Fixtures of the site's tests: data files of the run statistics page, built in the committed file's shape.

`site/` goes on `sys.path` so a test imports the page's module (`statspage`) the way `site/build.py` does.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

SITE = Path(__file__).resolve().parents[1]
if str(SITE) not in sys.path:
    sys.path.insert(0, str(SITE))

Measured = tuple[int, float | None, float | None]  # (runs measured, mean, median)

DEFAULT_EXIT_KEYS = ("ended_on_budget_or_failure", "finished", "other", "paused", "stopped")


def _group(
    runs: int,
    *,
    finished: int | None = None,
    no_answer: int | None = None,
    answers_total: int = 0,
    answers_per_run: float | None = None,
    events: int = 0,
    events_per_run: float | None = None,
    cost: Measured | None = None,
    time: Measured | None = None,
    by_last_exit: dict[str, int] | None = None,
    by_cause: dict[str, tuple[int, int]] | None = None,
    machines: int = 1,
    period: dict[str, str] | None = None,
    friction: dict[str, dict[str, tuple[int, int, int]]] | None = None,
    by_decision: dict[str, tuple[int, int]] | None = None,
    by_step: dict[str, tuple[int, int]] | None = None,
) -> dict[str, Any]:
    """A group in the shape the aggregate writes: `by_cause` maps a cause to (runs, answers).

    `friction` maps a step to a kind to (runs with an event, runs that reached the step, events); the default is one
    step `code` with one kind `retries`.
    """
    if friction is None:
        friction = {"code": {"retries": (1, runs, 1)}}
    cells = {
        step: {kind: {"denominator": den, "events": ev, "runs": hit} for kind, (hit, den, ev) in kinds.items()}
        for step, kinds in friction.items()
    }
    finished = runs if finished is None else finished
    no_answer = runs if no_answer is None else no_answer
    cost = (runs, 1.0, 1.0) if cost is None else cost
    time = (runs, 3600.0, 3600.0) if time is None else time
    if by_last_exit is None:
        by_last_exit = {k: 0 for k in DEFAULT_EXIT_KEYS}
        by_last_exit["finished"] = finished
        by_last_exit["stopped"] = runs - finished
    causes = {c: {"answers": a, "count": n, "denominator": runs} for c, (n, a) in (by_cause or {}).items()}
    by_decision = {"proceed": (1, 1), "back:code": (1, 1)} if by_decision is None else by_decision
    by_step = {"code": (1, 1)} if by_step is None else by_step

    def counted(held: dict[str, tuple[int, int]]) -> dict[str, Any]:
        return {n: {"answers": a, "count": c, "denominator": runs} for n, (c, a) in held.items()}

    return {
        "answers": {"answers_per_run": answers_per_run, "answers_total": answers_total, "by_cause": causes,
                    "by_decision": counted(by_decision), "by_step": counted(by_step)},
        "by_last_exit": by_last_exit,
        "cost_usd": {"denominator": runs, "mean": cost[1], "measured": cost[0], "median": cost[2]},
        "counts_only": runs < 10,
        "finished_without_operator_stop": {"count": finished, "denominator": runs},
        "friction": cells,
        "friction_events_per_run": {"events": events, "kinds_summed": ["command_killed", "loops:code", "retries"],
                                    "per_run": events_per_run, "runs": runs},
        "machines": machines,
        "no_operator_answer": {"count": no_answer, "denominator": runs},
        "period": period or {"start": "2026-11-25T21:29:47.365Z", "end": "2026-12-05T12:05:49.917Z"},
        "running_time_s": {"denominator": runs, "mean": time[1], "measured": time[0], "median": time[2]},
        "runs": runs,
    }


def _data(
    all_runs: dict[str, Any] | None = None,
    last_20: dict[str, Any] | None = None,
    engines: dict[str, int | dict[str, Any]] | None = None,
    workflows: dict[str, int] | None = None,
    commit: str | None = "625f0f553ed79ef6b96212f2a6800b23ee5c7acc",
) -> dict[str, Any]:
    all_runs = all_runs or _group(40, answers_total=100, answers_per_run=2.5, events=200, events_per_run=5.0)
    last_20 = last_20 or _group(20, answers_total=30, answers_per_run=1.5, events=60, events_per_run=3.0)
    engines = {"0.1.0": 12, "0.2.0": 28} if engines is None else engines
    workflows = {"0.1.0": 18, "0.2.0": 12, "0.3.0": 10} if workflows is None else workflows
    return {
        "format": {"name": "tempergraph-run-stats", "version": 2},
        "groups": {
            "all_runs": all_runs,
            "last_20_runs": last_20,
            "engine_versions": {v: (n if isinstance(n, dict) else _group(n)) for v, n in engines.items()},
            "workflow_versions": {v: _group(n) for v, n in workflows.items()},
        },
        "min_runs_for_rate": 10,
        "source": {"commit": commit, "rows_read": 100, "segments_counted": 100},
        "version_order": {"engine_versions": list(engines), "workflow_versions": list(workflows)},
    }


def _write(folder: Path, data: Any, name: str = "run-stats.json") -> Path:
    path = folder / name
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def _digits_only(markup: str) -> str:
    """The markup with every number replaced by `#`, so two builds compare in digits only."""
    return re.sub(r"\d+(?:[.,]\d+)*", "#", markup)


@pytest.fixture
def make_group() -> Callable[..., dict[str, Any]]:
    # RSP-AC4, AC 1: a group of 7 runs for the window of fewer than 10 runs, as the aggregate writes a group
    return _group


@pytest.fixture
def make_data() -> Callable[..., dict[str, Any]]:
    # RSP-AC9, AC 3: two files, one where the last 20 runs hold the higher number of every figure and one the lower
    return _data


@pytest.fixture
def write_json() -> Callable[..., Path]:
    return _write


@pytest.fixture
def digits_only() -> Callable[[str], str]:
    return _digits_only
