"""Rebuild the run statistics file from the rows published on the stats branch.

    python site/tools/run_stats.py SOURCE [--out PATH] [--commit HEX]

SOURCE is a rows file (one JSON row to a line) or a checkout of the stats branch
(its `accumulated/runs.jsonl` is read). The command reads nothing else: no run
store, no network, no clock and no git. It writes one sorted, deterministic JSON
file (`--out`, default `site/data/run-stats.json`). Exit 0: the file was written.
Exit 2: a refusal; every refused row is reported on the error stream by
`line <n>` and the field at fault (never the row's text), and no file
is written and an existing file is left as it was. The rules are in
`run-stats-counting-rules.md` beside this script (rule set `thread-first-segment-v2`).

What a row gives (spec PRR-B2) and how a figure reads it (spec RSA-B6). A row is one
segment. "thread so far" means the row gives the counter for the whole thread when
the segment ends, so a run takes the largest value; "segment alone" means the row
gives it for its own segment, so a run takes the sum.

| Fact                                  | Row field                                  | Reads as          |
|---------------------------------------|--------------------------------------------|-------------------|
| schema version                        | `schema_version` (must be 1)               |                   |
| machine, thread id, segment number    | `machine`, `thread_id`, `segment`          |                   |
| engine version, workflow version      | `engine_version`, `workflow_version`       |                   |
| start and end time                    | `started_at`, `ended_at` (ISO 8601; no     |                   |
|                                       | offset is UTC)                             |                   |
| exit code                             | `exit_code`                                |                   |
| exit reason (only when the code is 4) | `reason`                                   |                   |
| decision that started the segment     | `answered.decision`, `.cause`, `.unit`,    |                   |
|                                       | `.caller_kind` (`answered` null or absent: |                   |
|                                       | no decision)                               |                   |
| steps the segment reached             | keys of `by_unit` and `budgets[].unit`     |                   |
| counters of a step                    | `budgets[].used` for `budgets[].counter`   | thread so far     |
| cost                                  | `estimated_cost_usd`, `reported_cost_usd`  | segment alone     |
| running time (seconds)                | `wall_s`                                   | segment alone     |

A null counter, cost or running time is unmeasured, not zero. Any other field of a
row is not read.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, NamedTuple

SCHEMA_VERSIONS = (1,)
ROWS_FILE = Path("accumulated") / "runs.jsonl"
DEFAULT_OUT = Path(__file__).resolve().parents[1] / "data" / "run-stats.json"

_TEXT = re.compile(r"[A-Za-z0-9 <>_.:+=/-]{1,80}")
_HEX = re.compile(r"[0-9A-Fa-f]+")


class SourceError(Exception):
    """The source cannot be read as a set of rows at all (a refusal with no row)."""


class Answer(NamedTuple):
    caller_kind: str
    cause: str
    decision: str
    step: str


@dataclass(frozen=True)
class Segment:
    machine: str
    thread_id: str
    segment: int
    engine_version: str
    workflow_version: str
    started: datetime
    ended: datetime
    exit_code: int
    exit_reason: str | None
    answered: Answer | None
    steps: tuple[str, ...]
    counters: tuple[tuple[str, str, int | None], ...]
    estimated_cost_usd: float | None
    reported_cost_usd: float | None
    wall_s: float | None
    ended_at: str = field(default="", compare=False)


@dataclass
class Loaded:
    segments: dict[tuple[str, str, int], Segment]
    rows_read: int
    problems: list[str]


# --- reading one row --------------------------------------------------------------------


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and _TEXT.fullmatch(value) is not None and not value.startswith("/")


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or ("T" not in value and " " not in value):
        return None
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment


def _read_row(row: dict[str, Any]) -> tuple[Segment | None, list[str]]:
    """Return the segment the row gives, or the facts at fault (`<fact>: <why>`)."""
    if row.get("schema_version") not in SCHEMA_VERSIONS or isinstance(row.get("schema_version"), bool):
        return None, ["schema_version: not a version this command knows"]
    bad: list[str] = []

    def text(name: str) -> str:
        value = row.get(name)
        if value is None:
            bad.append(f"{name}: missing")
            return ""
        if not _is_text(value):
            bad.append(f"{name}: not a valid text")
            return ""
        return str(value)

    def count(name: str, value: Any, label: str | None = None) -> int:
        if value is None:
            bad.append(f"{label or name}: missing")
            return 0
        if not _is_count(value):
            bad.append(f"{label or name}: not a whole number")
            return 0
        return int(value)

    def measure(name: str) -> float | None:
        if name not in row:
            bad.append(f"{name}: missing")
            return None
        value = row[name]
        if value is None:
            return None
        if not _is_number(value):
            bad.append(f"{name}: not a number")
            return None
        return float(value)

    machine = text("machine")
    thread_id = text("thread_id")
    segment = count("segment", row.get("segment"))
    engine_version = text("engine_version")
    workflow_version = text("workflow_version")
    exit_code = count("exit_code", row.get("exit_code"))

    ended_at = row.get("ended_at")
    ended = _parse_time(ended_at)
    if ended_at is None:
        bad.append("ended_at: missing")
    elif ended is None:
        bad.append("ended_at: not an ISO 8601 date and time")

    started_at = row.get("started_at")
    started = _parse_time(started_at)
    if started_at is None:
        bad.append("started_at: missing")
    elif started is None:
        bad.append("started_at: not an ISO 8601 date and time")

    exit_reason: str | None = None
    if row.get("exit_code") == 4:
        exit_reason = text("reason")

    answered: Answer | None = None
    raw_answer = row.get("answered")
    if raw_answer is not None:
        if not isinstance(raw_answer, dict):
            bad.append("answered: not an object")
        else:
            parts: dict[str, str] = {}
            for name in ("caller_kind", "cause", "decision", "unit"):
                value = raw_answer.get(name)
                if value is None:
                    bad.append(f"answered.{name}: missing")
                elif not _is_text(value):
                    bad.append(f"answered.{name}: not a valid text")
                else:
                    parts[name] = value
            if len(parts) == 4:
                answered = Answer(parts["caller_kind"], parts["cause"], parts["decision"], parts["unit"])

    steps: set[str] = set()
    raw_units = row.get("by_unit")
    if raw_units is not None:
        if not isinstance(raw_units, dict):
            bad.append("by_unit: not an object")
        else:
            for unit in raw_units:
                if _is_text(unit):
                    steps.add(unit)
                else:
                    bad.append("by_unit step: not a valid text")

    counters: dict[tuple[str, str], int | None] = {}
    raw_budgets = row.get("budgets")
    if raw_budgets is not None:
        if not isinstance(raw_budgets, list):
            bad.append("budgets: not a list")
        else:
            for entry in raw_budgets:
                if not isinstance(entry, dict):
                    bad.append("budgets: an entry is not an object")
                    continue
                unit, kind, used = entry.get("unit"), entry.get("counter"), entry.get("used")
                ok = True
                if not _is_text(unit):
                    bad.append("budgets step: missing or not a valid text")
                    ok = False
                if not _is_text(kind):
                    bad.append("budgets counter: missing or not a valid text")
                    ok = False
                if used is not None and not _is_count(used):
                    bad.append("budgets used: not a whole number")
                    ok = False
                if not ok:
                    continue
                step_name, kind_name = str(unit), str(kind)
                steps.add(step_name)
                cell = (step_name, kind_name)
                if used is None:
                    counters.setdefault(cell, None)
                else:
                    previous = counters.get(cell)
                    counters[cell] = used if previous is None else max(previous, used)

    estimated = measure("estimated_cost_usd")
    reported = measure("reported_cost_usd")
    wall_s = measure("wall_s")

    if bad or ended is None or started is None:
        return None, bad
    return (
        Segment(
            machine=machine,
            thread_id=thread_id,
            segment=segment,
            engine_version=engine_version,
            workflow_version=workflow_version,
            started=started,
            ended=ended,
            exit_code=exit_code,
            exit_reason=exit_reason,
            answered=answered,
            steps=tuple(sorted(steps)),
            counters=tuple(sorted((u, k, v) for (u, k), v in counters.items())),
            estimated_cost_usd=estimated,
            reported_cost_usd=reported,
            wall_s=wall_s,
            ended_at=str(ended_at),
        ),
        [],
    )


def _first_difference(a: Segment, b: Segment) -> str:
    for name in (
        "engine_version",
        "workflow_version",
        "started",
        "ended",
        "exit_code",
        "exit_reason",
        "answered",
        "steps",
        "counters",
        "estimated_cost_usd",
        "reported_cost_usd",
        "wall_s",
    ):
        if getattr(a, name) != getattr(b, name):
            return {"ended": "ended_at", "started": "started_at"}.get(name, name)
    return "a fact"


# --- reading a source -------------------------------------------------------------------


def load(source: Path) -> Loaded:
    """Read a rows file, or a checkout's `accumulated/runs.jsonl`, into segments."""
    path = source / ROWS_FILE if source.is_dir() else source
    if not path.exists():
        raise SourceError(f"no rows file at {path}")
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise SourceError(f"cannot read {path}: {exc.__class__.__name__}") from exc

    segments: dict[tuple[str, str, int], Segment] = {}
    problems: list[str] = []
    rows_read = 0
    for number, raw in enumerate(text.split("\n"), start=1):
        line = raw.strip()
        if not line:
            continue
        rows_read += 1
        try:
            row = json.loads(line)
        except ValueError:
            problems.append(f"line {number}: not a JSON row")
            continue
        if not isinstance(row, dict):
            problems.append(f"line {number}: not a JSON object")
            continue
        label = f"line {number}"
        segment, bad = _read_row(row)
        if segment is None:
            problems.extend(f"{label}: {why}" for why in bad)
            continue
        key = (segment.machine, segment.thread_id, segment.segment)
        earlier = segments.get(key)
        if earlier is None:
            segments[key] = segment
        elif earlier != segment:
            problems.append(f"{label}: {_first_difference(earlier, segment)}: copies of the segment differ")
        elif segment.ended_at < earlier.ended_at:
            segments[key] = segment
    if rows_read == 0:
        raise SourceError(f"no rows in {path}")
    return Loaded(segments=segments, rows_read=rows_read, problems=problems)


# --- counting ---------------------------------------------------------------------------

WINDOW = 20
COST_PLACES = 6
SECONDS_PLACES = 3

FORMAT_NAME = "tempergraph-run-stats"
FORMAT_VERSION = 2
RULE_SET = "thread-first-segment-v2"
MIN_RUNS_FOR_RATE = 10
RULES_DOCUMENT = "run-stats-counting-rules.md"

# Every string the command writes of its own: the words of the format (RSA-B15). All other
# strings of the file are the commit id it was told or a value a row holds (a version, a
# step, a cause, a decision, a counter kind, a time); a machine or thread name is never one.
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


def _operator_answers(run: Run) -> list[Answer]:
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
    """Count the accepted segments into the groups of the aggregate."""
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


# --- writing ----------------------------------------------------------------------------


def render(document: dict[str, Any]) -> bytes:
    """Sorted keys, indent 2, ASCII escapes, a final newline, UTF-8 with no byte-order mark."""
    return (json.dumps(document, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode("utf-8")


def write_output(path: Path, document: dict[str, Any]) -> None:
    """Write the whole file to a temporary name in its folder, then move it into place."""
    data = render(document)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".run-stats-", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


# --- the command ------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="run_stats.py",
        description="Rebuild the run statistics file from the rows published on the stats branch.",
    )
    parser.add_argument("source", help="a rows file, or a checkout of the stats branch")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="the file to write (default: site/data/run-stats.json)")
    parser.add_argument("--commit", default=None, help="the stats-branch commit id the rows were taken from (hexadecimal)")
    args = parser.parse_args(argv)

    commit: str | None = args.commit
    if commit is not None and _HEX.fullmatch(commit) is None:
        print("refused: --commit holds a character that is not a hexadecimal digit", file=sys.stderr)
        return 2
    try:
        loaded = load(Path(args.source))
    except SourceError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    if loaded.problems:
        for problem in loaded.problems:
            print(f"refused: {problem}", file=sys.stderr)
        print(f"refused: {len(loaded.problems)} problem(s); no file written", file=sys.stderr)
        return 2
    document = build(loaded, commit)
    write_output(Path(args.out), document)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
