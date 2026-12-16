"""Tests of the reader of published run rows (spec PRR-B1 to PRR-B14).

Fixtures are built in a temporary folder by `fixtures/published_rows.py`. Every
test names the criterion it proves (PRR-AC<n>) in its name, and the refusal
tests also name `AC 3` of the task ss4.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.observe.published_rows import SourceError, load

from .fixtures.published_rows import MISSING, make_row, write_rows

SECRET = "SECRET-7f3a"


# --- PRR-AC1: a rows file and a checkout give the same rows ---------------------------


def test_prr_ac1_rows_file_and_checkout_give_same_rows(tmp_path: Path) -> None:
    rows = [make_row(segment=i) for i in range(3)]
    plain = write_rows(tmp_path / "rows.jsonl", rows)
    checkout = tmp_path / "checkout"
    write_rows(checkout / "accumulated" / "runs.jsonl", rows)
    from_file = load(plain)
    from_checkout = load(checkout)
    assert not from_file.problems and not from_checkout.problems
    assert from_file.rows_read == 3
    assert from_file.segments == from_checkout.segments
    assert len(from_file.segments) == 3


def test_prr_ac1_rows_of_two_machines_are_read_whole(tmp_path: Path) -> None:
    rows = [make_row("m1", "wf/t", 0), make_row("m2", "wf/t", 0), make_row("m2", "wf/u", 0)]
    loaded = load(write_rows(tmp_path / "r.jsonl", rows))
    assert not loaded.problems
    assert loaded.rows_read == 3
    assert len(loaded.segments) == 3


# --- PRR-AC2: a field outside the facts is not read -----------------------------------


def test_prr_ac2_extra_field_is_not_read(tmp_path: Path) -> None:
    marker = "MARKER-7f3a"
    plain = write_rows(tmp_path / "a.jsonl", [make_row()])
    extra = write_rows(
        tmp_path / "b.jsonl",
        [make_row(note=marker, tokens={"input_tokens": 5}, person_wait_s=3.5)],
    )
    a = load(plain)
    b = load(extra)
    assert not b.problems
    assert a.segments == b.segments
    assert marker not in repr(b.segments)


def test_a_row_with_no_rulings_given_is_read_and_not_counted_as_zero(tmp_path: Path) -> None:  # RCW-AC13
    old = load(write_rows(tmp_path / "old.jsonl", [make_row()]))
    zero = load(write_rows(tmp_path / "zero.jsonl", [make_row(rulings_given=0)]))
    two = load(write_rows(tmp_path / "two.jsonl", [make_row(rulings_given=2)]))
    assert not old.problems and not two.problems and old.rows_read == 1
    # the reader holds no count of rulings: a row with none reads as the row with any count does, never as 0
    assert old.segments == two.segments == zero.segments


# --- PRR-AC9: a time with no offset is UTC ----------------------------------------------


def test_prr_ac9_time_with_no_offset_is_read_as_utc(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/naive", started_at="2026-01-10T09:00:00", ended_at="2026-01-10T09:30:00"),
        make_row(thread="wf/zulu", started_at="2026-01-10T09:00:00Z", ended_at="2026-01-10T09:30:00Z"),
        make_row(thread="wf/plus", started_at="2026-01-10T09:00:00+01:00", ended_at="2026-01-10T09:30:00+01:00"),
    ]
    loaded = load(write_rows(tmp_path / "r.jsonl", rows))
    assert not loaded.problems, loaded.problems
    by_thread = {key[1]: seg for key, seg in loaded.segments.items()}
    naive, zulu, plus = by_thread["wf/naive"], by_thread["wf/zulu"], by_thread["wf/plus"]
    assert naive.started == datetime(2026, 1, 10, 9, 0, tzinfo=UTC)
    assert naive.ended == datetime(2026, 1, 10, 9, 30, tzinfo=UTC)
    assert naive.started == zulu.started
    # the same clock time with the offset +01:00 is an hour earlier than the time with no offset
    assert plus.started < naive.started
    assert naive.started - plus.started == timedelta(hours=1)


# --- PRR-AC3: a segment published twice counts one; differing copies are refused --------


def test_prr_ac3_segment_published_twice_counts_one(tmp_path: Path) -> None:
    row = make_row()
    loaded = load(write_rows(tmp_path / "r.jsonl", [row, dict(row)]))
    assert not loaded.problems
    assert loaded.rows_read == 2
    assert len(loaded.segments) == 1


def test_prr_ac3_copies_with_different_end_time_are_refused(tmp_path: Path) -> None:
    a = make_row()
    b = make_row(ended_at="2026-01-01T11:00:00.000Z")
    loaded = load(write_rows(tmp_path / "r.jsonl", [a, b]))
    assert len(loaded.problems) == 1
    problem = loaded.problems[0]
    assert "line 2" in problem
    assert "ended_at" in problem


def test_prr_ac3_same_thread_and_segment_on_two_machines_count_two(tmp_path: Path) -> None:
    loaded = load(write_rows(tmp_path / "r.jsonl", [make_row("m1"), make_row("m2")]))
    assert not loaded.problems
    assert len(loaded.segments) == 2


# --- PRR-AC4: an unknown schema version is refused -------------------------------------


def test_prr_ac4_schema_version_2_is_refused(tmp_path: Path) -> None:
    loaded = load(write_rows(tmp_path / "r.jsonl", [make_row(schema_version=2)]))
    assert len(loaded.problems) == 1
    assert "line 1" in loaded.problems[0]
    assert "schema_version" in loaded.problems[0]


# PRR-AC4 and PRR-B6: a float, true or text version is not version 1; the integer 1 is read
@pytest.mark.parametrize("raw", ["1.0", "1e0", "true", '"1"'])
def test_prr_ac4_a_float_or_text_or_true_schema_version_is_refused(tmp_path: Path, raw: str) -> None:  # AC 2
    line = json.dumps(make_row()).replace('"schema_version": 1,', f'"schema_version": {raw},', 1)
    assert f'"schema_version": {raw},' in line
    loaded = load(write_rows(tmp_path / "r.jsonl", [], raw=[line]))
    assert loaded.problems == ["line 1: schema_version: not a version this reader knows"]
    assert not loaded.segments


def test_prr_ac4_integer_1_schema_version_is_read(tmp_path: Path) -> None:
    loaded = load(write_rows(tmp_path / "r.jsonl", [make_row(schema_version=1)]))
    assert loaded.problems == []
    assert len(loaded.segments) == 1


# --- PRR-AC5: a missing fact is refused, a null measure is unmeasured -------------------


@pytest.mark.parametrize(
    ("over", "fact"),
    [
        ({"ended_at": MISSING}, "ended_at"),
        ({"started_at": MISSING}, "started_at"),
        ({"thread_id": None}, "thread_id"),
        ({"exit_code": 4, "reason": MISSING}, "reason"),
        ({"engine_version": None}, "engine_version"),
        ({"answered": {"caller_kind": "agent", "decision": "proceed", "unit": "a"}}, "answered.cause"),
    ],
)
def test_prr_ac5_missing_fact_is_refused(tmp_path: Path, over: dict[str, Any], fact: str) -> None:
    loaded = load(write_rows(tmp_path / "r.jsonl", [make_row(**over)]))
    assert len(loaded.problems) == 1
    assert fact in loaded.problems[0]


def test_prr_ac5_exit_code_0_without_exit_reason_is_read(tmp_path: Path) -> None:
    loaded = load(write_rows(tmp_path / "r.jsonl", [make_row(exit_code=0, reason=MISSING)]))
    assert not loaded.problems
    assert len(loaded.segments) == 1


def test_prr_ac5_null_cost_is_unmeasured_and_zero_is_measured(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/null", estimated_cost_usd=None, reported_cost_usd=None),
        make_row(thread="wf/zero", estimated_cost_usd=0, reported_cost_usd=0.0),
    ]
    loaded = load(write_rows(tmp_path / "r.jsonl", rows))
    assert not loaded.problems
    by_thread = {seg.thread_id: seg for seg in loaded.segments.values()}
    assert by_thread["wf/null"].estimated_cost_usd is None
    assert by_thread["wf/null"].reported_cost_usd is None
    assert by_thread["wf/zero"].estimated_cost_usd == 0
    assert by_thread["wf/zero"].estimated_cost_usd is not None


def test_prr_ac5_segment_of_no_session_with_null_cost_costs_zero(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/idle", sessions=0, estimated_cost_usd=None, reported_cost_usd=None),
        make_row(thread="wf/busy", sessions=3, estimated_cost_usd=None, reported_cost_usd=None),
    ]
    loaded = load(write_rows(tmp_path / "r.jsonl", rows))
    assert not loaded.problems
    by_thread = {seg.thread_id: seg for seg in loaded.segments.values()}
    assert by_thread["wf/idle"].estimated_cost_usd == 0
    assert by_thread["wf/busy"].estimated_cost_usd is None
    assert by_thread["wf/busy"].reported_cost_usd is None


# --- PRR-AC6: a value outside its type is refused ---------------------------------------


def test_prr_ac6_step_of_81_characters_is_refused(tmp_path: Path) -> None:
    row = make_row(by_unit={"s" * 81: {}})
    loaded = load(write_rows(tmp_path / "r.jsonl", [row]))
    assert len(loaded.problems) == 1
    assert "line 1" in loaded.problems[0]
    assert "step" in loaded.problems[0]


def test_prr_ac6_step_beginning_with_a_slash_is_refused(tmp_path: Path) -> None:
    row = make_row(budgets=[{"unit": "/etc/passwd", "counter": "retries", "used": 1}])
    loaded = load(write_rows(tmp_path / "r.jsonl", [row]))
    assert len(loaded.problems) == 1
    assert "step" in loaded.problems[0]


def test_prr_ac6_version_with_a_plus_sign_is_read(tmp_path: Path) -> None:
    loaded = load(write_rows(tmp_path / "r.jsonl", [make_row(workflow_version="0.11.0+abc")]))
    assert not loaded.problems
    assert next(iter(loaded.segments.values())).workflow_version == "0.11.0+abc"


def test_prr_ac6_other_values_outside_their_type(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/a", segment=True),
        make_row(thread="wf/b", wall_s="fast"),
        make_row(thread="wf/c", ended_at="yesterday"),
        make_row(thread="wf/d", engine_version="bad;value"),
        make_row(thread="wf/e", exit_code=1.5),
    ]
    loaded = load(write_rows(tmp_path / "r.jsonl", rows))
    assert len(loaded.problems) == 5


# --- PRR-AC7 and AC 3: refused rows are reported by line and field, with no text ---------


def test_prr_ac7_ac3_two_refused_rows_are_both_reported(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/a", ended_at=MISSING),
        make_row(thread="wf/b", engine_version=None),
        make_row(thread="wf/ok"),
    ]
    loaded = load(write_rows(tmp_path / "r.jsonl", rows))
    assert len(loaded.problems) == 2
    assert any("line 1" in p and "ended_at" in p for p in loaded.problems)
    assert any("line 2" in p and "engine_version" in p for p in loaded.problems)


def test_refusal_report_holds_no_text_of_the_row(tmp_path: Path) -> None:
    rows = [
        make_row(SECRET, f"{SECRET}/../../etc", 4, ended_at=MISSING),
        make_row("m1", "wf/ok", 0, schema_version=7),
        make_row("m1", "wf/dup", 0),
        make_row("m1", "wf/dup", 0, ended_at="2026-01-01T11:00:00.000Z"),
        make_row("m1", "wf/step", 0, by_unit={SECRET + "x" * 80: {}}),
    ]
    loaded = load(write_rows(tmp_path / "r.jsonl", rows))
    assert len(loaded.problems) == 4
    report = "\n".join(loaded.problems)
    assert SECRET not in report and "m1" not in report and "wf/" not in report
    for number in (1, 2, 4, 5):
        assert any(p.startswith(f"line {number}:") for p in loaded.problems)


def test_prr_ac7_ac3_row_without_thread_id_and_non_object_line_are_reported_by_line(tmp_path: Path) -> None:
    raw = [
        json.dumps(make_row()),
        "",
        json.dumps(make_row(thread=MISSING)),
        "[1, 2]",
        "not json at all",
    ]
    loaded = load(write_rows(tmp_path / "r.jsonl", [], raw=raw))
    assert any(p.startswith("line 3:") and "thread_id" in p for p in loaded.problems)
    assert any(p.startswith("line 4:") for p in loaded.problems)
    assert any(p.startswith("line 5:") for p in loaded.problems)
    assert len(loaded.problems) == 3


def test_prr_ac7_ac3_source_without_rows_is_refused(tmp_path: Path) -> None:
    empty = tmp_path / "empty.jsonl"
    empty.write_text("\n\n", encoding="utf-8")
    with pytest.raises(SourceError, match="no rows"):
        load(empty)


def test_prr_ac7_ac3_checkout_without_rows_file_is_refused(tmp_path: Path) -> None:
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    with pytest.raises(SourceError, match="runs.jsonl"):
        load(checkout)


def test_prr_ac7_ac3_missing_source_is_refused(tmp_path: Path) -> None:
    with pytest.raises(SourceError):
        load(tmp_path / "nowhere.jsonl")


# --- PRR-AC8 and AC 3: sources and lines the reader refuses or reads as blank -----------


def test_prr_ac8_ac3_path_that_does_not_exist_is_refused(tmp_path: Path) -> None:
    with pytest.raises(SourceError):
        load(tmp_path / "does-not-exist")


def test_prr_ac8_ac3_folder_without_runs_file_is_refused(tmp_path: Path) -> None:
    folder = tmp_path / "folder"
    folder.mkdir()
    (folder / "other.jsonl").write_text(json.dumps(make_row()) + "\n", encoding="utf-8")
    with pytest.raises(SourceError, match="runs.jsonl"):
        load(folder)


def test_prr_ac8_ac3_rows_file_of_blank_lines_only_is_refused(tmp_path: Path) -> None:
    blank = tmp_path / "blank.jsonl"
    blank.write_text("\n  \n\n", encoding="utf-8")
    with pytest.raises(SourceError, match="no rows"):
        load(blank)


def test_prr_ac8_ac3_line_of_text_that_is_not_json_is_reported_by_line(tmp_path: Path) -> None:
    raw = [json.dumps(make_row()), "not json at all"]
    loaded = load(write_rows(tmp_path / "r.jsonl", [], raw=raw))
    assert loaded.problems == ["line 2: not a JSON row"]
    assert "not json" not in "\n".join(loaded.problems)


def test_prr_ac8_ac3_json_array_line_is_reported_by_line(tmp_path: Path) -> None:
    raw = [json.dumps(make_row()), "[1, 2]"]
    loaded = load(write_rows(tmp_path / "r.jsonl", [], raw=raw))
    assert loaded.problems == ["line 2: not a JSON object"]


def test_prr_ac8_ac3_deeply_nested_line_is_reported_by_line(tmp_path: Path) -> None:
    # thousands of `[` make the JSON parser recurse too deep; the line is a refused row, not a crash
    raw = [json.dumps(make_row()), "[" * 100_000]
    loaded = load(write_rows(tmp_path / "r.jsonl", [], raw=raw))
    assert loaded.problems == ["line 2: not a JSON row"]
    assert loaded.rows_read == 2
    assert len(loaded.segments) == 1


def test_prr_ac8_ac3_blank_line_between_two_rows_is_read_as_two_rows(tmp_path: Path) -> None:
    raw = [json.dumps(make_row(thread="wf/a")), "", json.dumps(make_row(thread="wf/b"))]
    loaded = load(write_rows(tmp_path / "r.jsonl", [], raw=raw))
    assert not loaded.problems
    assert loaded.rows_read == 2
    assert len(loaded.segments) == 2
