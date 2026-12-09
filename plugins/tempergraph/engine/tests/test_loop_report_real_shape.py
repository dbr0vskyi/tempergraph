"""The fixed lines read the keys a real run log carries (LRF-B11, LRF-B17, LRF-AC6, task AC 5).

The fixture has the shape of `tests/fixtures/recorded/thread-repeats-engine-0.11.0.jsonl`: a `segment` and a null `item`
on every record, a `check` with `result` and `failed`, a `judgement` with `statuses` and `blockers` and no verdict, and a
`gate` with `verdict`, `token` and `route_target`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.improve import issue_context

from .test_loop_report_fields import (
    NR,
    _candidate,
    _comment_six,
    _file_twice,
    _finding_for,
    _issue_six,
)


def _rec(kind: str, unit: str, **kw: Any) -> dict[str, Any]:
    return {"kind": kind, "segment": 0, "unit": unit, "item": None, **kw}


def _gate(unit: str, verdict: str | None, token: str | None = None, target: str = "draft.step") -> dict[str, Any]:
    return _rec("gate", unit, verdict=verdict, token=token or verdict, route_target=target)


def _unit_records(unit: str) -> list[dict[str, Any]]:
    """What one unit of a real run writes: a check, a judgement, no model, cost or executor facts."""
    return [
        _rec("attempt_start", unit, attempt=2, session_kind="step", session_key=f"{unit}.2.step"),
        _rec("check", unit, attempt=None, result="FAIL", environmental=False, failed=["c1"]),
        _rec("judgement", unit, blockers=["c1"], statuses={"c1": "UNMET"}),
    ]


def _real_records(verdicts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"kind": "run_started", "segment": 0}, *_unit_records("draft"), *verdicts]


def test_lrf_ac6_the_verdicts_of_gate_records_show_in_log_order_from_a_real_shaped_log(tmp_path: Path) -> None:  # LRF-AC6, AC 5
    gates = [_gate("draft", "RETRY"), _gate("draft", "BACK", target="plan.step"), _gate("draft", "PROCEED")]
    f = _finding_for("judge_blocked:c1", failed=[])
    got = _file_twice(tmp_path, _candidate(f, records=_real_records(gates)), [])
    assert got is not None
    happened = _issue_six(got[0])[0]
    assert "RETRY, BACK, PROCEED" in happened and f"verdicts {NR}" not in happened
    assert _comment_six(got[1])[0] == happened  # the comment reads the same records


def test_lrf_ac6_a_gate_record_with_no_verdict_adds_none_and_a_word_outside_the_list_is_left_out(
        tmp_path: Path) -> None:  # LRF-AC6
    gates = [_gate("draft", "RETRY"), _gate("draft", None, token="ESCALATE"), _gate("draft", "zq9canary"),
             _gate("draft", "STOP")]
    f = _finding_for("judge_blocked:c1", failed=[])
    got = _file_twice(tmp_path, _candidate(f, records=_real_records(gates)), [])
    assert got is not None
    happened = _issue_six(got[0])[0]
    assert "verdicts RETRY, STOP" in happened
    assert "zq9canary" not in got[0] + got[1] and "ESCALATE" not in happened


def test_lrf_ac6_the_latest_20_gate_verdicts_show(tmp_path: Path) -> None:  # LRF-AC6
    words = [("RETRY" if n % 3 else "BACK") for n in range(23)]
    f = _finding_for("judge_blocked:c1", failed=[])
    got = _file_twice(tmp_path, _candidate(f, records=_real_records([_gate("draft", w) for w in words])), [])
    assert got is not None
    happened = _issue_six(got[0])[0]
    assert ", ".join(words[-20:]) in happened and ", ".join(words[-21:]) not in happened


def test_lrf_ac6_a_unit_with_a_check_and_a_judgement_and_no_gate_record_reads_not_recorded(tmp_path: Path) -> None:  # LRF-AC6
    other_unit_gate = [_gate("plan", "PROCEED")]  # a gate of another unit is not this unit's verdict
    f = _finding_for("judge_blocked:c1", failed=[])
    got = _file_twice(tmp_path, _candidate(f, records=_real_records(other_unit_gate)), [])
    assert got is not None
    happened = _issue_six(got[0])[0]
    assert f"verdicts {NR}" in happened and "PROCEED" not in happened
    assert _comment_six(got[1])[0] == happened


def test_lrf_ac6_the_other_lines_are_answered_from_the_keys_a_real_log_carries() -> None:  # LRF-AC6
    f = _finding_for("judge_blocked:c1", failed=[])
    records = _real_records([_gate("draft", "RETRY")])
    got = issue_context.answers(records, [f], ["draft"], facts=None, declared=_candidate(f).declared)
    assert got["what_happened"].endswith("verdicts RETRY")
    assert "`draft`" in got["where"] and f"item {NR}" in got["where"]
    assert "attempt 2" in got["where"] and f"visit {NR}" in got["where"]  # `attempt_start` holds the attempt, no visit
    assert "`c1`" in got["requirement"]


def test_lrf_ac6_a_part_whose_records_lack_the_fact_reads_not_recorded_never_zero_or_empty() -> None:  # LRF-AC6
    f = _finding_for("judge_blocked:c1", failed=[], workflow_version="")
    records = _real_records([_gate("draft", "RETRY")])  # no executor, model, cost, engine version or pause record
    got = issue_context.answers(records, [f], ["draft"], facts={}, declared=_candidate(f).declared)
    assert got["conditions"].count(NR) == 5  # engine, workflow, executor with CLI, model
    assert got["cost"] == f"run {NR}; units {NR}" or got["cost"].count(NR) == 2
    assert got["answered"] == f"decision {NR}; reason {NR}; feedback {NR}"
    for line in got.values():
        assert line.strip() and "[]" not in line and "{}" not in line and "`0`" not in line
