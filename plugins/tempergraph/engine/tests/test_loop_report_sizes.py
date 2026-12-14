"""The characters of each input of a unit's latest attempt and the values over their declared size in `## Evidence` of
an issue and of a "seen again" comment (specs loop-report-conditions LRC-B6, LRC-B7, LRC-B11, LRC-B12; task l3 AC 3).
Engine fixture workflows that name no workflow (EWB)."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox

from .test_filing import NOW
from .test_loop_report_conditions import _cand
from .test_loop_report_fields import REPO

NR = "not recorded"
OUTPUTS = {"outputs": ["a", "b", "c"]}


def _start(kind: str, chars: dict[str, int] | None, attempt: int = 1, item: str | None = None) -> dict[str, Any]:
    rec: dict[str, Any] = {"kind": "attempt_start", "unit": "draft", "attempt": attempt, "session_kind": kind,
                           "session_key": f"draft.{attempt}.{kind}", "item": item}
    if chars is not None:
        rec["input_chars"] = chars
    return rec


def _over(key: str, outcome: str, chars: int = 150, limit: int = 100) -> dict[str, Any]:
    return {"kind": "value_overflow", "unit": "draft", "attempt": 1, "key": key, "chars": chars, "max_chars": limit,
            "outcome": outcome}


def _records(*extra: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"kind": "run_started", "ts": "2026-11-24T10:00:00+00:00", "engine_version": "1.4.0"}, *extra,
            {"kind": "gate", "unit": "draft", "verdict": "ESCALATE"}]


def _cand_of(records: list[dict[str, Any]], declared: dict[str, Any] | None = None) -> Candidate:
    return _cand(records, {**OUTPUTS, **(declared or {})})


def _both(tmp_path: Path, cand: Candidate) -> tuple[str, str]:
    d = filing.decide(cand, [], REPO, now=NOW)
    assert d.action == "file"
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]  # LRC-B12: filed, not withheld
    return host.issues[0]["body"], host.comments[0]["body"]


def _evidence(body: str) -> list[str]:
    return body.split("## Evidence\n", 1)[1].split("\n## ", 1)[0].splitlines()


def _line(body: str, label: str) -> str:
    (got,) = [ln for ln in _evidence(body) if ln.startswith(f"- `draft` {label}:")]
    return got


def test_lrc_ac4_each_key_of_the_latest_attempts_step_and_judge_sessions_is_written_with_its_characters(
        tmp_path: Path) -> None:  # LRC-AC4, AC 3
    records = _records(_start("step", {"a": 999}, 1), _start("step", {"a": 120, "b": 40}, 2),
                       _start("judge", {"a": 120}, 2))
    for body in _both(tmp_path, _cand_of(records)):
        assert _line(body, "input characters") == "- `draft` input characters: step `a` 120, `b` 40; judge `a` 120"


def test_lrc_ac4_the_sizes_and_overflows_of_a_later_segment_do_not_replace_those_of_the_findings_segment(
        tmp_path: Path) -> None:  # LRC-AC4, AC 3
    first = "2026-11-24T10:00:00+00:00"
    records = [*_records(_start("step", {"a": 120}), _over("a", "kept")),
               {"kind": "run_started", "ts": "2026-11-25T10:00:00+00:00", "engine_version": "1.4.0"},
               _start("step", {"a": 7, "z": 1}, 2), _over("a", "failed", 900, 800)]
    cand = _cand_of(records)
    cand = dataclasses.replace(cand, finding={**cand.finding, "segment_started": first})
    for body in _both(tmp_path, cand):
        assert _line(body, "input characters") == "- `draft` input characters: step `a` 120"
        assert "900" not in "\n".join(_evidence(body)) and "`z`" not in "\n".join(_evidence(body))


def test_lrc_ac4_a_judge_reask_and_reread_do_not_replace_the_steps_or_the_judges_sizes(
        tmp_path: Path) -> None:  # LRC-AC4, AC 3
    """A re-ask session names no value and writes `{}`; it is neither the unit's step row nor its judge row. A re-read
    holds the judge's values again."""
    records = _records(_start("step", {"a": 120, "b": 40}), _start("judge", {"a": 120}),
                       _start("judge_reread", {"a": 120}), _start("judge_reask", {}))
    for body in _both(tmp_path, _cand_of(records)):
        assert _line(body, "input characters") == "- `draft` input characters: step `a` 120, `b` 40; judge `a` 120"


def test_lrc_ac4_at_most_20_keys_of_a_session_are_written(tmp_path: Path) -> None:  # LRC-AC4
    keys = [f"k{n:02d}" for n in range(25)]
    records = _records(_start("step", {k: n + 1 for n, k in enumerate(keys)}))
    for body in _both(tmp_path, _cand_of(records, {"outputs": keys})):
        line = _line(body, "input characters")
        assert sum(f"`{k}`" in line for k in keys) == 20


def test_lrc_ac4_a_value_over_its_declared_size_is_written_with_the_size_and_the_three_counts(
        tmp_path: Path) -> None:  # LRC-AC4, AC 3
    records = _records(_start("step", {"a": 150}), _over("a", "failed"), _over("a", "failed"), _over("a", "kept"))
    for body in _both(tmp_path, _cand_of(records)):
        assert _line(body, "values over their size") == \
            "- `draft` values over their size: `a` size 100, went over 3, refused 2, kept whole 1"


def test_lrc_ac6_a_unit_none_of_whose_values_went_over_reads_none(tmp_path: Path) -> None:  # LRC-AC6
    for body in _both(tmp_path, _cand_of(_records(_start("step", {"a": 5})))):
        assert _line(body, "values over their size") == "- `draft` values over their size: none"


def test_lrc_ac6_a_log_with_no_input_chars_reads_not_recorded_for_the_sizes_and_the_counts(tmp_path: Path) -> None:  # LRC-AC6
    records = _records(_start("step", None), _over("a", "failed"))
    for body in _both(tmp_path, _cand_of(records)):
        assert _line(body, "input characters") == f"- `draft` input characters: {NR}"
        assert _line(body, "values over their size") == f"- `draft` values over their size: {NR}"


def test_lrc_ac6_a_unit_with_no_attempt_start_reads_not_recorded(tmp_path: Path) -> None:  # LRC-AC6
    for body in _both(tmp_path, _cand_of(_records())):
        assert _line(body, "input characters") == f"- `draft` input characters: {NR}"


def test_lrc_ac6_a_prompt_that_named_no_value_reads_none(tmp_path: Path) -> None:  # LRC-AC6
    records = _records(_start("step", {}), _start("judge", {"a": 7}))
    for body in _both(tmp_path, _cand_of(records)):
        assert _line(body, "input characters") == "- `draft` input characters: step none; judge `a` 7"


def test_lrc_ac4_a_map_unit_shows_its_latest_attempt_and_a_key_the_run_does_not_declare_is_left_out(
        tmp_path: Path) -> None:  # LRC-AC4
    records = _records(_start("step", {"a": 1}, 1, "first"), _start("step", {"b": 2, "zq9canary": 3}, 1, "second"))
    for body in _both(tmp_path, _cand_of(records)):
        assert _line(body, "input characters") == "- `draft` input characters: step `b` 2"
        assert "zq9canary" not in body
