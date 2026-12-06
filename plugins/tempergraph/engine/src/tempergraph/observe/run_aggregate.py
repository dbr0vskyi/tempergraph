"""Count the published run segments into the run statistics aggregate (spec RSA-B4 to RSA-B17).

`build` takes the segments that `published_rows.load` read and gives the aggregate as a
dict; `render` gives its bytes. Steps, kinds of counter, causes, decisions and versions
come from the rows only. A run is one machine and thread id, counted under the versions
of its first segment (RSA-B4, RSA-B5). The figures are those of the expected
aggregate kept with the fixture (RSA-AC16), and no figure of `report --supervision` is computed here (RSA-B20).
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from tempergraph.observe.published_rows import Loaded, Segment

WINDOW = 20
COST_PLACES = 6
SECONDS_PLACES = 3

FORMAT_NAME = "tempergraph-run-stats"
FORMAT_VERSION = 2
RULE_SET = "thread-first-segment-v2"
MIN_RUNS_FOR_RATE = 10
RULES_DOCUMENT = "run-stats-counting-rules.md"

# Every string the aggregate holds of its own: the words of the format (RSA-B15). All other
# strings are the commit id it was given or a value a row holds (a version, a step, a cause,
# a decision, a counter kind, a time); a machine or thread name is never one.
FORMAT_WORDS: tuple[str, ...] = (
    FORMAT_NAME,
    RULE_SET,
    RULES_DOCUMENT,
    "format",
    "name",
    "version",
    "rule_set",
    "rules_document",
    "source",
    "rows_read",
    "segments_counted",
    "commit",
    "groups",
    "all_runs",
    "last_20_runs",
    "engine_versions",
    "workflow_versions",
    "machines",
    "runs",
    "segments",
    "period",
    "start",
    "end",
    "finished_without_operator_stop",
    "no_operator_answer",
    "answers",
    "answers_total",
    "answers_per_run",
    "counts_only",
    "min_runs_for_rate",
    "version_order",
    "by_last_exit",
    "finished",
    "paused",
    "stopped",
    "ended_on_budget_or_failure",
    "other",
    "events",
    "per_run",
    "kinds_summed",
    "runs_with_events",
    "friction_events_per_run",
    "by_cause",
    "by_decision",
    "by_step",
    "friction",
    "cost_usd",
    "running_time_s",
    "count",
    "denominator",
    "mean",
    "median",
    "measured",
)


@dataclass
class Run:
    """The segments of one machine and thread id, which is one run (RSA-B4)."""

    machine: str
    thread_id: str
    segments: list[Segment]

    @property
    def first(self) -> Segment:
        return self.segments[0]  # the lowest segment number decides the versions (RSA-B5)

    @property
    def started(self) -> datetime:
        return self.first.started  # the window is ordered by the first start (RSA-B7)

    @property
    def last(self) -> Segment:
        return self.segments[-1]


def _runs(loaded: Loaded) -> list[Run]:
    by_thread: dict[tuple[str, str], list[Segment]] = {}
    for segment in loaded.segments.values():
        by_thread.setdefault((segment.machine, segment.thread_id), []).append(segment)
    return [
        Run(machine, thread_id, sorted(segments, key=lambda s: s.segment))
        for (machine, thread_id), segments in sorted(by_thread.items())
    ]


def _finished_without_stop(run: Run) -> bool:
    stopped = any(
        s.exit_code == 4 and s.exit_reason in ("person", "stopped_by_request") for s in run.segments
    )
    return run.last.exit_code == 0 and not stopped


def _operator_answers(run: Run) -> list[Any]:
    return [s.answered for s in run.segments if s.answered is not None and s.answered.caller_kind != "engine"]


def _counters(run: Run) -> dict[tuple[str, str], int]:
    """A run's counter is the largest value its rows give (thread so far, RSA-B6)."""
    values: dict[tuple[str, str], int] = {}
    for segment in run.segments:
        for step, kind, used in segment.counters:
            if used is not None:
                values[(step, kind)] = max(values.get((step, kind), used), used)
    return values


def _steps(run: Run) -> set[str]:
    return {step for s in run.segments for step in s.steps}


def _total(values: list[float | None]) -> float | None:
    """The sum of a figure of one segment over a run; None when any row gives null."""
    if any(v is None for v in values):
        return None
    return math.fsum(sorted(v for v in values if v is not None))


def _run_cost(run: Run) -> float | None:
    estimated = _total([s.estimated_cost_usd for s in run.segments])
    if estimated is not None:
        return estimated
    return _total([s.reported_cost_usd for s in run.segments])


def _run_seconds(run: Run) -> float | None:
    return _total([s.wall_s for s in run.segments])


def _fraction(count: int, denominator: int) -> dict[str, int]:
    return {"count": count, "denominator": denominator}


def _measures(values: list[float | None], runs: int, places: int) -> dict[str, Any]:
    measured = sorted(v for v in values if v is not None)
    if not measured:
        return {"mean": None, "median": None, "measured": 0, "denominator": runs}
    middle = len(measured) // 2
    median = measured[middle] if len(measured) % 2 else (measured[middle - 1] + measured[middle]) / 2
    return {
        "mean": round(math.fsum(measured) / len(measured), places),
        "median": round(median, places),
        "measured": len(measured),
        "denominator": runs,
    }


def _tally(per_run: list[list[str]], runs: int) -> dict[str, dict[str, int]]:
    """One cell for each name: `count` runs with at least one answer of that name (of
    `denominator` runs), and `answers`, how many answers of that name, on its own."""
    run_counts: dict[str, int] = {}
    answer_counts: dict[str, int] = {}
    for names in per_run:
        for name in names:
            answer_counts[name] = answer_counts.get(name, 0) + 1
        for name in set(names):
            run_counts[name] = run_counts.get(name, 0) + 1
    return {
        name: {"count": run_counts[name], "denominator": runs, "answers": answer_counts[name]}
        for name in sorted(answer_counts)
    }


def _last_exit(runs: list[Run]) -> dict[str, int]:
    """Plain counts of the group's runs by the exit code of the last published segment."""
    names = {0: "finished", 3: "paused", 4: "stopped", 5: "ended_on_budget_or_failure"}
    counts = {name: 0 for name in names.values()}
    counts["other"] = 0
    for run in runs:
        counts[names.get(run.last.exit_code, "other")] += 1
    return dict(sorted(counts.items()))


def _group(runs: list[Run]) -> dict[str, Any]:
    n = len(runs)
    segments = [s for r in runs for s in r.segments]
    ends = sorted((s.ended, s.ended_at) for s in segments)
    per_run = [_operator_answers(r) for r in runs]
    answers_total = sum(len(a) for a in per_run)

    reached: dict[str, int] = {}
    with_event: dict[str, dict[str, int]] = {}
    events: dict[str, dict[str, int]] = {}
    kinds: set[str] = set()
    event_total = 0
    runs_with_events = 0
    for run in runs:
        for step in _steps(run):
            reached[step] = reached.get(step, 0) + 1
        run_events = 0
        for (step, kind), value in _counters(run).items():
            events.setdefault(step, {})
            events[step][kind] = events[step].get(kind, 0) + value
            kinds.add(kind)
            run_events += value
            if value > 0:
                with_event.setdefault(step, {})
                with_event[step][kind] = with_event[step].get(kind, 0) + 1
        event_total += run_events
        runs_with_events += run_events > 0
    friction = {
        step: {
            kind: {
                "runs": with_event.get(step, {}).get(kind, 0),
                "denominator": reached[step],
                "events": events[step][kind],
            }
            for kind in sorted(events[step])
        }
        for step in sorted(events)
    }

    return {
        "machines": len({r.machine for r in runs}),
        "runs": n,
        "counts_only": n < MIN_RUNS_FOR_RATE,
        "segments": len(segments),
        "period": {
            "start": ends[0][1] if ends else None,
            "end": ends[-1][1] if ends else None,
        },
        "finished_without_operator_stop": _fraction(sum(_finished_without_stop(r) for r in runs), n),
        "no_operator_answer": _fraction(sum(not a for a in per_run), n),
        "by_last_exit": _last_exit(runs),
        "answers": {
            "answers_total": answers_total,
            "answers_per_run": round(answers_total / n, 3) if n else None,
            "by_cause": _tally([[a.cause for a in answers] for answers in per_run], n),
            "by_decision": _tally([[a.decision for a in answers] for answers in per_run], n),
            "by_step": _tally([[a.step for a in answers] for answers in per_run], n),
        },
        "friction": friction,
        "friction_events_per_run": {
            "events": event_total,
            "per_run": round(event_total / n, 3) if n else None,
            "runs": n,
            "runs_with_events": runs_with_events,
            "kinds_summed": sorted(kinds),
        },
        "cost_usd": _measures([_run_cost(r) for r in runs], n, COST_PLACES),
        "running_time_s": _measures([_run_seconds(r) for r in runs], n, SECONDS_PLACES),
    }


def _version_key(version: str) -> tuple[Any, ...]:
    """Order versions by their numbers ("0.9.0" before "0.10.0"), then by text."""
    parts = re.findall(r"\d+|[A-Za-z]+", version)
    return (tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in parts), version)


def build(loaded: Loaded, commit: str | None) -> dict[str, Any]:
    """Count the accepted segments into the groups of the aggregate (RSA-B4 to RSA-B17)."""
    runs = _runs(loaded)
    window = sorted(runs, key=lambda r: (r.started, r.thread_id, r.machine))[-WINDOW:]
    engines = sorted({r.first.engine_version for r in runs}, key=_version_key)
    workflows = sorted({r.first.workflow_version for r in runs}, key=_version_key)
    return {
        "format": {"name": FORMAT_NAME, "version": FORMAT_VERSION},
        "rule_set": RULE_SET,
        "rules_document": RULES_DOCUMENT,
        "min_runs_for_rate": MIN_RUNS_FOR_RATE,
        "version_order": {"engine_versions": engines, "workflow_versions": workflows},
        "source": {
            "rows_read": loaded.rows_read,
            "segments_counted": len(loaded.segments),
            "commit": commit,
        },
        "groups": {
            "all_runs": _group(runs),
            "last_20_runs": _group(window),
            "engine_versions": {
                v: _group([r for r in runs if r.first.engine_version == v]) for v in engines
            },
            "workflow_versions": {
                v: _group([r for r in runs if r.first.workflow_version == v]) for v in workflows
            },
        },
    }


def render(document: dict[str, Any]) -> bytes:
    """Sorted keys, indent 2, ASCII escapes, a final newline, UTF-8 with no byte-order mark."""
    return (json.dumps(document, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode("utf-8")
