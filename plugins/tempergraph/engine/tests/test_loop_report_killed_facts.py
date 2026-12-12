"""The facts of each command a pause for a killed command names, in `## Run` of an issue and of a "seen again" comment
(specs loop-report-conditions LRC-B4, LRC-B5, LRC-B11; task l3 AC 2). Engine fixture workflows that name no workflow
(EWB)."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from .test_loop_report_conditions import NR, _both, _cand, _records

DECLARED = {"prefixes": ["make test", "pytest"]}


def _entry(prefix: str = "make test", **kw: Any) -> dict[str, Any]:
    full = {"prefix": prefix, "cwd": None, "at_base": False, "limit_s": 100, "elapsed_s": 100.2, "last_finished_s": 40,
            "output_path": "", "waited_s": 4, "overlapped": True, "reported_failure": False, **kw}
    return {k: v for k, v in full.items() if v is not ...}


def _pause(*entries: dict[str, Any], reason: str = "command_killed") -> dict[str, Any]:
    return {"kind": "pause", "unit": "draft", "pause_kind": "escalation", "reason": reason,
            "command_killed": list(entries)}


def _run(body: str) -> list[str]:
    return body.split("## Run\n", 1)[1].split("\n## ", 1)[0].splitlines()


def _killed(body: str) -> list[str]:
    return [ln for ln in _run(body) if ln.startswith("- Killed command")]


def _filed(tmp_path: Path, *entries: dict[str, Any], declared: dict[str, Any] | None = None,
           reason: str = "command_killed") -> tuple[str, str]:
    records = _records([], "in_place", [_pause(*entries, reason=reason)])
    return _both(tmp_path, _cand(records, DECLARED if declared is None else declared))


def test_lrc_ac3_each_killed_command_gives_its_seconds_its_turn_flag_and_its_declared_prefix(tmp_path: Path) -> None:  # LRC-AC3, AC 2
    for body in _filed(tmp_path, _entry(), _entry("pytest", limit_s=60, elapsed_s=61.5, last_finished_s=12, waited_s=0,
                                                  overlapped=False)):
        first, second = _killed(body)
        assert "given `100` s" in first and "ran `100.2` s" in first and "last finished run `40` s" in first
        assert "waited `4` s" in first and "held the turn `true`" in first and "prefix `make test`" in first
        assert "given `60` s" in second and "ran `61.5` s" in second and "waited `0` s" in second
        assert "held the turn `false`" in second and "prefix `pytest`" in second


def test_lrc_ac6_a_missing_fact_reads_not_recorded_never_zero_or_false(tmp_path: Path) -> None:  # LRC-AC6, LRC-B11
    old = _entry(waited_s=..., overlapped=...)  # an entry of a pause that predates the facts
    for body in _filed(tmp_path, old, _entry(last_finished_s=None)):
        first, second = _killed(body)
        assert f"waited {NR}" in first and f"held the turn {NR}" in first
        assert "waited `0`" not in first and "`false`" not in first
        assert f"last finished run {NR}" in second and "last finished run `0`" not in second
        assert "waited `4` s" in second  # the other facts of the entry are written


def test_lrc_ac3_a_prefix_only_the_repositorys_commands_file_declares_reads_not_recorded(tmp_path: Path) -> None:  # LRC-AC3, AC 2
    for body in _filed(tmp_path, _entry("make lint")):
        (line,) = _killed(body)
        assert f"prefix {NR}" in line and "make lint" not in body
        assert "given `100` s" in line and "ran `100.2` s" in line  # the other facts are written


def test_lrc_ac3_a_segment_that_ended_in_another_pause_leaves_none_of_the_facts(tmp_path: Path) -> None:  # LRC-AC3
    for body in _filed(tmp_path, _entry(), reason="approval"):
        assert _killed(body) == []


def test_lrc_ac3_the_pause_of_the_findings_unit_is_the_one_read_not_the_latest_pause_of_another_unit(tmp_path: Path) -> None:  # LRC-AC3
    # two units paused in one segment: the finding of `draft` reads the pause at `draft`, as its exit reason does
    killed = _pause(_entry())
    other = {**_pause(_entry("pytest", limit_s=7), reason="approval"), "unit": "review"}
    for body in _both(tmp_path / "a", _cand(_records([], "in_place", [killed, other]), DECLARED)):
        (line,) = _killed(body)
        assert "given `100` s" in line and "prefix `make test`" in line
    later_killed = {**_pause(_entry("pytest", limit_s=7)), "unit": "review"}
    for body in _both(tmp_path / "b", _cand(_records([], "in_place", [_pause(_entry(), reason="approval"), later_killed]),
                                            DECLARED)):
        assert _killed(body) == []  # the killed command of another unit is not a fact of this finding


def test_lrc_ac3_a_pause_of_a_later_segment_is_not_read(tmp_path: Path) -> None:  # LRC-AC3
    records = _records([], "in_place", [_pause(_entry())])
    later = [{"kind": "run_started", "ts": "2026-11-25T10:00:00+00:00", "engine_version": "1.4.0"},
             _pause(_entry(limit_s=7), reason="approval")]
    cand = _cand([*records, *later], DECLARED)
    cand = dataclasses.replace(cand, finding={**cand.finding, "segment_started": "2026-11-24T10:00:00+00:00"})
    for body in _both(tmp_path, cand):
        (line,) = _killed(body)
        assert "given `100` s" in line


def test_lrc_ac3_at_most_20_commands_are_written(tmp_path: Path) -> None:  # LRC-B4
    for body in _filed(tmp_path, *[_entry() for _ in range(25)]):
        assert len(_killed(body)) == 20


def test_lrc_ac6_a_pause_that_holds_no_command_entry_writes_no_fact_and_still_files(tmp_path: Path) -> None:  # LRC-AC6
    for body in _filed(tmp_path):
        assert _killed(body) == []
