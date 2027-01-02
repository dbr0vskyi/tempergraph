"""The recorded duration of a command (CLRD-B2): the longest duration of the finished runs of the command that waited
for no turn and overlapped no other run's hold, read from the `command_runs.jsonl` of every thread of one workflow.

A file is parsed again only when its size or its modification time changed since it was last read (the cache of
`_parse`). A line that does not parse, a file that cannot be read and a thread folder removed between two reads count
for nothing and raise nothing.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

STORE_NAME = "command_runs.jsonl"

# the file path -> (size, modification time in nanoseconds, the run documents of its rows)
_CACHE: dict[Path, tuple[int, int, list[dict[str, Any]]]] = {}


def _read_rows(path: Path) -> list[dict[str, Any]]:
    """The run documents of the rows of one store file, in order; none when the file cannot be read."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return []
    runs: list[dict[str, Any]] = []
    for ln in text.splitlines():
        try:
            row = json.loads(ln)
        except ValueError:
            continue  # a row cut short by an append in progress
        if isinstance(row, dict) and isinstance(row.get("run"), dict):
            runs.append(row["run"])
    return runs


def _parse(path: Path) -> list[dict[str, Any]]:
    try:
        st = path.stat()
    except OSError:
        return []
    hit = _CACHE.get(path)
    if hit is not None and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
        return hit[2]
    runs = _read_rows(path)
    _CACHE[path] = (st.st_size, st.st_mtime_ns, runs)
    return runs


def thread_rows(runs_root: Path | None) -> list[dict[str, Any]]:
    """The run documents of every thread's store under `runs_root` (the workflow's `runs/<workflow>` folder), in
    thread order; none when the folder is missing or None."""
    if runs_root is None:
        return []
    try:
        threads = sorted(p for p in runs_root.iterdir() if p.is_dir())
    except OSError:
        return []
    out: list[dict[str, Any]] = []
    for thread in threads:
        out.extend(_parse(thread / STORE_NAME))
    return out


def answered_by_source(run: Mapping[str, Any]) -> bool:
    """OCR-B15: whether a source answered the run. The machine's own run after a source that gave no answer also names
    the source (OCR-B17), but its `outside_result` is not `answered` and its seconds are the machine's."""
    return bool(run.get("source")) and run.get("outside_result") == "answered"


def _qualifies(run: dict[str, Any]) -> bool:
    """CLRD-B2: a run that finished, was not killed, waited for no turn and overlapped no other run's hold."""
    if not run.get("finished", True) or run.get("outcome") == "killed" or answered_by_source(run):  # OCR-B15
        return False
    return not (float(run.get("waited_s") or 0) != 0 or run.get("overlapped") is True)


def recorded_duration(runs_root: Path | None, argv: Sequence[str], cwd: str | None) -> float | None:
    """CLRD-B2: the longest `duration_s` among the finished runs of the command (same argument list and folder,
    in the workspace or at the base) that waited for no turn, were not killed and overlapped no other run's hold;
    a row with neither `waited_s` nor `overlapped` counts. None when no run qualifies."""
    wanted = list(argv)
    best: float | None = None
    for run in thread_rows(runs_root):
        if list(run.get("argv") or []) != wanted or (run.get("cwd") or None) != (cwd or None):
            continue
        if not _qualifies(run):
            continue
        seconds = float(run.get("duration_s") or 0)
        best = seconds if best is None or seconds > best else best
    return best


def usual_time(runs_root: Path | None, source: str, argv: Sequence[str], cwd: str | None) -> float | None:
    """OSS-B1: 1.25 times the longest of the `reported_s` above 0 of the answered rows of the source and the `bound_s`
    above 0 of its rows cut at their bound (`outside_result` `unavailable`), for the same argument list and folder,
    over every thread under `runs_root`. None when no such row gives seconds above 0. The product is taken on the
    numbers as written, so a whole number of seconds does not round up by one."""
    wanted = list(argv)
    best = Decimal(0)
    for run in thread_rows(runs_root):
        if run.get("source") != source:
            continue
        if list(run.get("argv") or []) != wanted or (run.get("cwd") or None) != (cwd or None):
            continue
        result = run.get("outside_result")
        field = "reported_s" if result == "answered" else "bound_s" if result == "unavailable" else None
        if field is None:
            continue
        try:
            seconds = Decimal(str(float(run.get(field) or 0)))
        except (TypeError, ValueError, ArithmeticError):
            continue
        if seconds.is_finite():
            best = max(best, seconds)
    return float(Decimal("1.25") * best) if best > 0 else None


# the file path -> (size, modification time in nanoseconds, the (unit, run document) pairs of its rows)
_UNIT_CACHE: dict[Path, tuple[int, int, list[tuple[str | None, dict[str, Any]]]]] = {}


def _read_unit_rows(path: Path) -> list[tuple[str | None, dict[str, Any]]]:
    """The `(unit, run document)` pairs of the rows of one store file, in order; none when the file cannot be read.
    A row with no `unit` field (written before it existed) has the unit None."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return []
    out: list[tuple[str | None, dict[str, Any]]] = []
    for ln in text.splitlines():
        try:
            row = json.loads(ln)
        except ValueError:
            continue  # a row cut short by an append in progress
        if isinstance(row, dict) and isinstance(row.get("run"), dict):
            unit = row.get("unit")
            out.append((unit if isinstance(unit, str) else None, row["run"]))
    return out


def _parse_units(path: Path) -> list[tuple[str | None, dict[str, Any]]]:
    try:
        st = path.stat()
    except OSError:
        return []
    hit = _UNIT_CACHE.get(path)
    if hit is not None and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
        return hit[2]
    pairs = _read_unit_rows(path)
    _UNIT_CACHE[path] = (st.st_size, st.st_mtime_ns, pairs)
    return pairs


def recorded_by_unit(runs_root: Path | None) -> dict[str, float]:
    """CLRD-B10: for each gate's `unit`, the longest `duration_s` among the qualifying runs (CLRD-B2) of the rows
    that carry that unit, over every thread of the workflow under `runs_root`. A row with no unit, or the unit None
    (a script's command), counts for nothing; a unit with no qualifying run is absent. Nothing when the folder is
    missing or None."""
    if runs_root is None:
        return {}
    try:
        threads = sorted(p for p in runs_root.iterdir() if p.is_dir())
    except OSError:
        return {}
    best: dict[str, float] = {}
    for thread in threads:
        for unit, run in _parse_units(thread / STORE_NAME):
            if unit is None or not _qualifies(run):
                continue
            seconds = float(run.get("duration_s") or 0)
            if unit not in best or seconds > best[unit]:
                best[unit] = seconds
    return best
