"""Read the run rows published on a stats branch into segments (spec PRR).

SOURCE is a rows file (one JSON row to a line) or a checkout of the branch (its
`accumulated/runs.jsonl` is read). The reader reads nothing else: no run store,
no network, no clock and no git. A row gives one segment. "thread so far" means
the row gives the counter for the whole thread when the segment ends, so a run
takes the largest value; "segment alone" means the row gives it for its own
segment, so a run takes the sum (spec RSA-B6).

| Fact                                  | Row field                                  | Reads as          |
|---------------------------------------|--------------------------------------------|-------------------|
| schema version                        | `schema_version` (must be 1)              |                   |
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
| model sessions of the segment         | `sessions` (absent or null: not known)     | segment alone     |

A null counter, cost or running time is unmeasured, not zero, except that a segment
whose `sessions` is 0 ran no model session and so costs a measured 0 when its costs
are null (PRR-B8). Any other field of a
row is not read. A refused row is reported as `line <n>: <field>: <why>`, never
with the text of the row.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, NamedTuple

SCHEMA_VERSIONS = (1,)
ROWS_FILE = Path("accumulated") / "runs.jsonl"

_TEXT = re.compile(r"[A-Za-z0-9 <>_.:+=/-]{1,80}")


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
    version = row.get("schema_version")
    if type(version) is not int or version not in SCHEMA_VERSIONS:
        return None, ["schema_version: not a version this reader knows"]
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
    sessions = row.get("sessions")
    if sessions is not None and not _is_count(sessions):
        bad.append("sessions: not a whole number")
    elif sessions == 0 and estimated is None and reported is None:
        estimated = 0.0  # no model session ran, so nothing was spent (PRR-B8)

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
        except (ValueError, RecursionError):  # a line nested too deep is not a row either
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
