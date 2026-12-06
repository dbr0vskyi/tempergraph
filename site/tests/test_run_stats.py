"""Tests of the run statistics aggregator `site/tools/run_stats.py`.

Fixtures are built in a temporary folder. Field names of a row are the ones the
stats branch's `accumulated/runs.jsonl` holds (read from a sample of that file):
`schema_version`, `machine`, `thread_id`, `segment`, `engine_version`,
`workflow_version`, `ended_at`, `exit_code`, `reason`, `answered{caller_kind,
cause, decision, unit}`, `budgets[{unit, counter, used}]`, `by_unit{<step>: ...}`,
`estimated_cost_usd`, `reported_cost_usd` and `wall_s`.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest

SITE = Path(__file__).resolve().parents[1]
SCRIPT = SITE / "tools" / "run_stats.py"

MISSING = object()


def _load_script() -> Any:
    spec = importlib.util.spec_from_file_location("run_stats", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["run_stats"] = module
    spec.loader.exec_module(module)
    return module


rs = _load_script()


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


# --- PRR-AC1: a rows file and a checkout give the same rows ---------------------------


def test_prr_ac1_rows_file_and_checkout_give_same_rows(tmp_path: Path) -> None:
    rows = [make_row(segment=i) for i in range(3)]
    plain = write_rows(tmp_path / "rows.jsonl", rows)
    checkout = tmp_path / "checkout"
    write_rows(checkout / "accumulated" / "runs.jsonl", rows)
    from_file = rs.load(plain)
    from_checkout = rs.load(checkout)
    assert not from_file.problems and not from_checkout.problems
    assert from_file.rows_read == 3
    assert from_file.segments == from_checkout.segments
    assert len(from_file.segments) == 3


# --- PRR-AC2: a field outside the facts is not read -----------------------------------


def test_prr_ac2_extra_field_is_not_read(tmp_path: Path) -> None:
    marker = "MARKER-7f3a"
    plain = write_rows(tmp_path / "a.jsonl", [make_row()])
    extra = write_rows(
        tmp_path / "b.jsonl",
        [make_row(note=marker, tokens={"input_tokens": 5}, person_wait_s=3.5)],
    )
    a = rs.load(plain)
    b = rs.load(extra)
    assert not b.problems
    assert a.segments == b.segments
    assert marker not in repr(b.segments)


# --- PRR-AC3: a segment published twice counts one; differing copies are refused ------


def test_prr_ac3_segment_published_twice_counts_one(tmp_path: Path) -> None:
    row = make_row()
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", [row, dict(row)]))
    assert not loaded.problems
    assert loaded.rows_read == 2
    assert len(loaded.segments) == 1


def test_prr_ac3_copies_with_different_end_time_are_refused(tmp_path: Path) -> None:
    a = make_row()
    b = make_row(ended_at="2026-01-01T11:00:00.000Z")
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", [a, b]))
    assert len(loaded.problems) == 1
    problem = loaded.problems[0]
    assert "line 2" in problem
    assert "ended_at" in problem


def test_prr_ac3_same_thread_and_segment_on_two_machines_count_two(tmp_path: Path) -> None:
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", [make_row("m1"), make_row("m2")]))
    assert not loaded.problems
    assert len(loaded.segments) == 2


# --- PRR-AC4: an unknown schema version is refused -------------------------------------


def test_prr_ac4_schema_version_2_is_refused(tmp_path: Path) -> None:
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", [make_row(schema_version=2)]))
    assert len(loaded.problems) == 1
    assert "line 1" in loaded.problems[0]
    assert "schema_version" in loaded.problems[0]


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
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", [make_row(**over)]))
    assert len(loaded.problems) == 1
    assert fact in loaded.problems[0]


def test_prr_ac5_exit_code_0_without_exit_reason_is_read(tmp_path: Path) -> None:
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", [make_row(exit_code=0, reason=MISSING)]))
    assert not loaded.problems
    assert len(loaded.segments) == 1


def test_prr_ac5_null_cost_is_unmeasured_and_zero_is_measured(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/null", estimated_cost_usd=None, reported_cost_usd=None),
        make_row(thread="wf/zero", estimated_cost_usd=0, reported_cost_usd=0.0),
    ]
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", rows))
    assert not loaded.problems
    by_thread = {seg.thread_id: seg for seg in loaded.segments.values()}
    assert by_thread["wf/null"].estimated_cost_usd is None
    assert by_thread["wf/null"].reported_cost_usd is None
    assert by_thread["wf/zero"].estimated_cost_usd == 0
    assert by_thread["wf/zero"].estimated_cost_usd is not None


# --- PRR-AC6: a value outside its type is refused ---------------------------------------


def test_prr_ac6_step_of_81_characters_is_refused(tmp_path: Path) -> None:
    row = make_row(by_unit={"s" * 81: {}})
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", [row]))
    assert len(loaded.problems) == 1
    assert "line 1" in loaded.problems[0]
    assert "step" in loaded.problems[0]


def test_prr_ac6_step_beginning_with_a_slash_is_refused(tmp_path: Path) -> None:
    row = make_row(budgets=[{"unit": "/etc/passwd", "counter": "retries", "used": 1}])
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", [row]))
    assert len(loaded.problems) == 1
    assert "step" in loaded.problems[0]


def test_prr_ac6_version_with_a_plus_sign_is_read(tmp_path: Path) -> None:
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", [make_row(workflow_version="0.11.0+abc")]))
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
    loaded = rs.load(write_rows(tmp_path / "r.jsonl", rows))
    assert len(loaded.problems) == 5


# --- PRR-AC7 and AC 3: a refused build reports every row and writes nothing ------------


def test_prr_ac7_ac3_two_refused_rows_are_both_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [
        make_row(thread="wf/a", ended_at=MISSING),
        make_row(thread="wf/b", engine_version=None),
        make_row(thread="wf/ok"),
    ]
    src = write_rows(tmp_path / "r.jsonl", rows)
    out = tmp_path / "out" / "stats.json"
    assert rs.main([str(src), "--out", str(out)]) == 2
    err = capsys.readouterr().err
    assert "line 1" in err and "ended_at" in err
    assert "line 2" in err and "engine_version" in err
    assert not out.exists()


def test_refusal_message_holds_no_text_of_the_row(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    secret = "SECRET-thread/../../etc"
    rows = [
        make_row("SECRET-machine", secret, 4, ended_at=MISSING),
        make_row("m1", "wf/ok", 0, schema_version=7),
        make_row("m1", "wf/dup", 0),
        make_row("m1", "wf/dup", 0, ended_at="2026-01-01T11:00:00.000Z"),
        make_row("m1", "wf/step", 0, by_unit={"SECRET-step" + "x" * 80: {}}),
    ]
    src = write_rows(tmp_path / "r.jsonl", rows)
    assert rs.main([str(src), "--out", str(tmp_path / "o.json")]) == 2
    err = capsys.readouterr().err
    assert "SECRET" not in err and "m1" not in err and "wf/" not in err
    assert "line 1" in err and "line 2" in err and "line 4" in err and "line 5" in err


def test_prr_ac7_ac3_row_without_thread_id_and_non_object_line_are_reported_by_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw = [
        json.dumps(make_row()),
        "",
        json.dumps(make_row(thread=MISSING)),
        "[1, 2]",
        "not json at all",
    ]
    src = write_rows(tmp_path / "r.jsonl", [], raw=raw)
    out = tmp_path / "stats.json"
    assert rs.main([str(src), "--out", str(out)]) == 2
    err = capsys.readouterr().err
    assert "line 3" in err and "thread_id" in err
    assert "line 4" in err
    assert "line 5" in err
    assert not out.exists()


def test_prr_ac7_ac3_existing_output_keeps_its_bytes(tmp_path: Path) -> None:
    out = tmp_path / "stats.json"
    out.write_bytes(b"old bytes\n")
    src = write_rows(tmp_path / "r.jsonl", [make_row(schema_version=2)])
    assert rs.main([str(src), "--out", str(out)]) == 2
    assert out.read_bytes() == b"old bytes\n"


def test_prr_ac7_ac3_source_without_rows_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    empty = tmp_path / "empty.jsonl"
    empty.write_text("\n\n", encoding="utf-8")
    out = tmp_path / "stats.json"
    assert rs.main([str(empty), "--out", str(out)]) == 2
    assert "no rows" in capsys.readouterr().err
    assert not out.exists()


def test_prr_ac7_ac3_checkout_without_rows_file_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    out = tmp_path / "stats.json"
    assert rs.main([str(checkout), "--out", str(out)]) == 2
    assert "runs.jsonl" in capsys.readouterr().err
    assert not out.exists()


def test_prr_ac7_ac3_missing_source_is_refused(tmp_path: Path) -> None:
    out = tmp_path / "stats.json"
    assert rs.main([str(tmp_path / "nowhere.jsonl"), "--out", str(out)]) == 2
    assert not out.exists()


# === Phase 2: counting ====================================================================


def build_doc(tmp_path: Path, rows: list[dict[str, Any]], commit: str | None = None) -> dict[str, Any]:
    loaded = rs.load(write_rows(tmp_path / "rows.jsonl", rows))
    assert not loaded.problems, loaded.problems
    doc: dict[str, Any] = rs.build(loaded, commit)
    return doc


def figure(fig: dict[str, Any]) -> tuple[int, int]:
    return fig["count"], fig["denominator"]


def day(n: int) -> str:
    return f"2026-01-{n:02d}T00:00:00.000Z"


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


# RSA-AC3 (and AC 2): a run is one machine and thread id, counted under its first segment's versions
def test_rsa_ac3_ac2_runs_and_first_segment_versions(tmp_path: Path) -> None:
    doc = build_doc(tmp_path, fixture_rows())
    groups = doc["groups"]
    # one thread id on two machines is two runs: five runs, not four
    assert groups["all_runs"]["runs"] == 5
    # R1's second and third segments ran on e2/w2, yet it counts under e1/w1 only
    assert groups["engine_versions"]["e1"]["runs"] == 4
    assert groups["engine_versions"]["e2"]["runs"] == 1
    assert groups["workflow_versions"]["w1"]["runs"] == 4
    assert groups["workflow_versions"]["w2"]["runs"] == 1
    assert sorted(groups["engine_versions"]) == ["e1", "e2"]
    assert sum(g["runs"] for g in groups["engine_versions"].values()) == groups["all_runs"]["runs"]
    # R1's answers, friction and cost are in e1 and in no figure of e2
    assert groups["engine_versions"]["e2"]["answers"]["answers_total"] == 1
    assert groups["engine_versions"]["e2"]["friction"] == {}


def test_rsa_ac3_ac2_run_whose_rows_start_at_segment_2_takes_that_segments_versions(
    tmp_path: Path,
) -> None:
    rows = [
        make_row(segment=2, engine_version="e7", workflow_version="w7"),
        make_row(segment=3, engine_version="e8", workflow_version="w8"),
    ]
    groups = build_doc(tmp_path, rows)["groups"]
    assert sorted(groups["engine_versions"]) == ["e7"]
    assert sorted(groups["workflow_versions"]) == ["w7"]


# RSA-AC4 (and AC 2): a counter takes the largest value, a figure of one segment is summed
def test_rsa_ac4_ac2_largest_counter_and_summed_running_time(tmp_path: Path) -> None:
    rows = [
        make_row(segment=0, exit_code=3, budgets=[counter("a", "retries", 1)], wall_s=10.0),
        make_row(segment=1, ended_at=at(11), budgets=[counter("a", "retries", 3)], wall_s=20.0),
    ]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert group["friction"]["a"]["retries"] == {"runs": 1, "denominator": 1, "events": 3}
    assert group["running_time_s"]["mean"] == 30.0
    assert group["running_time_s"]["median"] == 30.0


def test_rsa_ac4_ac2_counter_a_later_row_does_not_give_keeps_its_value(tmp_path: Path) -> None:
    rows = [
        make_row(segment=0, exit_code=3, budgets=[counter("a", "retries", 2)]),
        make_row(segment=1, ended_at=at(11)),
    ]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert group["friction"]["a"]["retries"] == {"runs": 1, "denominator": 1, "events": 2}


def window_rows(count: int) -> list[dict[str, Any]]:
    return [make_row("m1", f"wf/r{n:02d}", 0, started_at=day(n), ended_at=day(n)) for n in range(1, count + 1)]


# RSA-AC5 (and AC 2): the last-20 window is ordered by the end of each run's first segment
def test_rsa_ac5_ac2_window_of_25_runs_holds_the_20_latest(tmp_path: Path) -> None:
    group = build_doc(tmp_path, window_rows(25))["groups"]["last_20_runs"]
    assert group["runs"] == 20
    assert group["segments"] == 20
    assert group["period"] == {"start": day(6), "end": day(25)}


def test_rsa_ac5_ac2_window_of_12_runs_holds_all_12(tmp_path: Path) -> None:
    group = build_doc(tmp_path, window_rows(12))["groups"]["last_20_runs"]
    assert group["runs"] == 12


def test_rsa_ac5_ac2_a_run_keeps_the_place_of_its_first_segment(tmp_path: Path) -> None:
    rows = window_rows(23)[1:]  # runs ended on days 2 to 23, 22 runs
    rows += [
        make_row("m1", "wf/late", 0, started_at=day(1), ended_at=day(1), exit_code=3),
        make_row("m1", "wf/late", 1, started_at=day(28), ended_at=day(28)),
    ]
    doc = build_doc(tmp_path, rows)
    window = doc["groups"]["last_20_runs"]
    # 23 runs; the 20 latest first segments are days 4 to 23; "late" (day 1) is outside
    assert window["runs"] == 20
    assert window["period"] == {"start": day(4), "end": day(23)}
    assert doc["groups"]["all_runs"]["period"]["end"] == day(28)


# RSA-AC6 (and AC 2): every group states machines, runs, segments, period, count and denominator
def test_rsa_ac6_ac2_groups_state_machines_runs_segments_and_period(tmp_path: Path) -> None:
    groups = build_doc(tmp_path, fixture_rows())["groups"]
    all_runs = groups["all_runs"]
    assert (all_runs["machines"], all_runs["runs"], all_runs["segments"]) == (2, 5, 9)
    assert all_runs["period"] == {"start": at(9), "end": at(15)}
    assert groups["last_20_runs"]["runs"] == 5
    e1, e2 = groups["engine_versions"]["e1"], groups["engine_versions"]["e2"]
    assert (e1["machines"], e1["runs"], e1["segments"]) == (2, 4, 7)
    assert e1["period"] == {"start": at(10), "end": at(15)}
    assert (e2["machines"], e2["runs"], e2["segments"]) == (1, 1, 2)
    assert e2["period"] == {"start": at(9), "end": at(9, 30)}
    # every figure holds its count and its denominator
    assert figure(all_runs["finished_without_operator_stop"]) == (3, 5)
    assert figure(all_runs["no_operator_answer"]) == (3, 5)


def test_rsa_ac6_ac2_group_of_one_segment_has_that_segments_end_time(tmp_path: Path) -> None:
    group = build_doc(tmp_path, [make_row(ended_at=at(8, 15))])["groups"]["all_runs"]
    assert group["period"] == {"start": at(8, 15), "end": at(8, 15)}


# RSA-AC7 (and AC 2): runs finished without an operator's stop and runs with no operator answer
def test_rsa_ac7_ac2_finished_without_stop_and_no_operator_answer(tmp_path: Path) -> None:
    # R1 finished after pauses; R2 is one segment; R3 stopped by request and resumed;
    # R4 ended with exit code 5; R5 was resumed by the engine itself
    group = build_doc(tmp_path, fixture_rows())["groups"]["all_runs"]
    assert figure(group["finished_without_operator_stop"]) == (3, 5)  # R1, R2, R5
    assert figure(group["no_operator_answer"]) == (3, 5)  # R2, R4, R5 (engine caller)


def test_rsa_ac7_ac2_person_stop_is_an_operator_stop(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/p", segment=0, exit_code=4, reason="person"),
        make_row(thread="wf/p", segment=1, ended_at=at(11)),
        make_row(thread="wf/q", segment=0, exit_code=4, reason="command_killed"),
        make_row(thread="wf/q", segment=1, ended_at=at(11)),
    ]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert figure(group["finished_without_operator_stop"]) == (1, 2)  # only wf/q


# RSA-AC8 (and AC 2): a cell counts whole runs; the answers are reported on their own
def test_rsa_ac8_ac2_answers_in_total_and_by_cause_decision_and_step(tmp_path: Path) -> None:
    answers = build_doc(tmp_path, fixture_rows())["groups"]["all_runs"]["answers"]
    # R1 has two answers (c1 and c2), R3 one (c1); the engine's re-open of R5 is none
    assert answers["answers_total"] == 3
    assert answers["answers_per_run"] == 0.6
    assert answers["by_cause"] == {
        "c1": {"count": 2, "denominator": 5, "answers": 2},
        "c2": {"count": 1, "denominator": 5, "answers": 1},
    }
    assert answers["by_decision"] == {
        "proceed": {"count": 2, "denominator": 5, "answers": 2},
        "retry": {"count": 1, "denominator": 5, "answers": 1},
    }
    assert answers["by_step"] == {
        "a": {"count": 2, "denominator": 5, "answers": 2},
        "b": {"count": 1, "denominator": 5, "answers": 1},
    }


def answering_rows() -> list[dict[str, Any]]:
    """Run A has four answers (c1 twice, c2 twice); run B has one (c1); run C none."""
    kinds = [("c1", "proceed", "a"), ("c1", "retry", "a"), ("c2", "proceed", "b"), ("c2", "proceed", "b")]
    rows = [make_row(thread="wf/A", segment=0, exit_code=3, ended_at=at(8))]
    for n, (cause, decision, unit) in enumerate(kinds, start=1):
        rows.append(
            make_row(thread="wf/A", segment=n, ended_at=at(8, n), exit_code=3 if n < 4 else 0,
                     answered=answer(cause, decision, unit))
        )
    rows += [
        make_row(thread="wf/B", segment=0, exit_code=3),
        make_row(thread="wf/B", segment=1, ended_at=at(11), answered=answer("c1", "proceed", "a")),
        make_row(thread="wf/C", segment=0),
    ]
    return rows


def test_a_count_never_exceeds_its_denominator_in_any_breakdown(tmp_path: Path) -> None:
    doc = build_doc(tmp_path, answering_rows() + fixture_rows())
    cells = 0
    for group in [doc["groups"]["all_runs"], doc["groups"]["last_20_runs"],
                  *doc["groups"]["engine_versions"].values(), *doc["groups"]["workflow_versions"].values()]:
        for table in ("by_cause", "by_decision", "by_step"):
            for cell in group["answers"][table].values():
                cells += 1
                assert 0 < cell["count"] <= cell["denominator"] == group["runs"]
                assert cell["count"] <= cell["answers"]
        for steps in group["friction"].values():
            for cell in steps.values():
                assert 0 <= cell["runs"] <= cell["denominator"] <= group["runs"]
    assert cells > 10


def test_answers_are_reported_separately_and_add_up(tmp_path: Path) -> None:
    group = build_doc(tmp_path, answering_rows())["groups"]["all_runs"]
    answers = group["answers"]
    assert group["runs"] == 3
    assert answers["answers_total"] == 5
    assert answers["answers_per_run"] == 1.667
    assert answers["by_cause"] == {
        "c1": {"count": 2, "denominator": 3, "answers": 3},
        "c2": {"count": 1, "denominator": 3, "answers": 2},
    }
    for table in ("by_cause", "by_decision", "by_step"):
        assert sum(c["answers"] for c in answers[table].values()) == answers["answers_total"]
    assert figure(group["no_operator_answer"]) == (1, 3)


def test_rsa_ac8_ac2_segment_with_no_decision_adds_no_answer(tmp_path: Path) -> None:
    answers = build_doc(tmp_path, [make_row()])["groups"]["all_runs"]["answers"]
    assert answers["answers_total"] == 0
    assert answers["answers_per_run"] == 0.0
    assert answers["by_cause"] == {}


# RSA-AC9 (and AC 2): friction per step and kind against the runs that reached the step
def test_rsa_ac9_ac2_friction_denominator_is_the_runs_that_reached_the_step(tmp_path: Path) -> None:
    friction = build_doc(tmp_path, fixture_rows())["groups"]["all_runs"]["friction"]
    # step a: reached by R1 and R4 (2 of 5 runs); R1's counter 1 then 3 adds 3
    assert friction["a"] == {"retries": {"runs": 1, "denominator": 2, "events": 3}}
    # step b: reached by R1, R2 and R5; two kinds stay two cells and are never summed
    assert friction["b"] == {
        "loops": {"runs": 1, "denominator": 3, "events": 2},
        "retries": {"runs": 1, "denominator": 3, "events": 1},
    }


def test_rsa_ac9_ac2_three_runs_two_reached_the_step(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/x", segment=0, exit_code=3, budgets=[counter("a", "retries", 1)]),
        make_row(thread="wf/x", segment=1, ended_at=at(11), budgets=[counter("a", "retries", 2)]),
        make_row(thread="wf/y", by_unit={"a": {}}),
        make_row(thread="wf/z"),
    ]
    friction = build_doc(tmp_path, rows)["groups"]["all_runs"]["friction"]
    assert friction == {"a": {"retries": {"runs": 1, "denominator": 2, "events": 2}}}


# RSA-AC10 (and AC 2): mean and median over the measured runs with their number and the denominator
def test_rsa_ac10_ac2_cost_and_time_over_the_measured_runs(tmp_path: Path) -> None:
    group = build_doc(tmp_path, fixture_rows())["groups"]["all_runs"]
    # costs: R1 6.0 (the republished segment counts once), R2 4.0 (reported), R3 unmeasured,
    # R4 0.0 (a measured zero), R5 4.0
    assert group["cost_usd"] == {"mean": 3.5, "median": 4.0, "measured": 4, "denominator": 5}
    # times: R1 35, R2 7, R3 7, R4 unmeasured, R5 2
    assert group["running_time_s"] == {"mean": 12.75, "median": 7.0, "measured": 4, "denominator": 5}


def test_rsa_ac10_ac2_group_with_nothing_measured_has_null_mean_and_median(tmp_path: Path) -> None:
    rows = [make_row(estimated_cost_usd=None, reported_cost_usd=None, wall_s=None)]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert group["cost_usd"] == {"mean": None, "median": None, "measured": 0, "denominator": 1}
    assert group["running_time_s"] == {"mean": None, "median": None, "measured": 0, "denominator": 1}


# RSA-AC13: the friction cell and the headline figure are not shares
def test_friction_cell_and_headline_figure_shape(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/x", budgets=[counter("a", "retries", 3), counter("a", "loops:code", 1)]),
        make_row(thread="wf/y", by_unit={"a": {}}),
        make_row(thread="wf/z", budgets=[counter("b", "retries", 0)]),
    ]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert group["friction"]["a"]["retries"] == {"runs": 1, "denominator": 2, "events": 3}
    assert group["friction"]["a"]["loops:code"] == {"runs": 1, "denominator": 2, "events": 1}
    assert group["friction"]["b"]["retries"] == {"runs": 0, "denominator": 1, "events": 0}
    assert group["friction_events_per_run"] == {
        "events": 4,
        "per_run": 1.333,
        "runs": 3,
        "runs_with_events": 1,
        "kinds_summed": ["loops:code", "retries"],
    }
    # the events of the cells add up to the headline figure
    cells = [c["events"] for step in group["friction"].values() for c in step.values()]
    assert sum(cells) == group["friction_events_per_run"]["events"]


# RSA-AC14: the last 20 runs are chosen by the first start, ties by thread id
def test_window_is_chosen_by_first_start_with_a_tie_by_thread_id(tmp_path: Path) -> None:
    # 19 runs start and end on days 5 to 23; two start together on day 2; one starts first
    # and ends last, so a window by end time would hold other runs
    rows = [make_row("m1", f"wf/r{n:02d}", 0, started_at=day(n), ended_at=day(n)) for n in range(5, 24)]
    rows += [
        make_row("m1", "wf/tieB", 0, started_at=day(2), ended_at=day(4)),
        make_row("m1", "wf/tieA", 0, started_at=day(2), ended_at=day(3)),
        make_row("m1", "wf/early", 0, started_at=day(1), ended_at=day(28)),  # started first, ended last
    ]
    doc = build_doc(tmp_path, rows)
    window = doc["groups"]["last_20_runs"]
    assert doc["groups"]["all_runs"]["runs"] == 22
    assert window["runs"] == 20
    # ordered by (start, thread id): early, tieA, tieB, r05 ... so early and tieA are out, tieB is in
    assert window["period"] == {"start": day(4), "end": day(23)}
    # the same rows in the other order give the same window
    again = build_doc(tmp_path / "again", list(reversed(rows)))
    assert again["groups"]["last_20_runs"] == window


# RSA-AC15: counts_only below 10 runs, the threshold named, versions in version order
@pytest.mark.parametrize(("runs", "counts_only"), [(9, True), (10, False), (11, False)])
def test_counts_only_below_the_threshold(tmp_path: Path, runs: int, counts_only: bool) -> None:
    doc = build_doc(tmp_path, window_rows(runs))
    assert doc["min_runs_for_rate"] == 10
    assert doc["groups"]["all_runs"]["runs"] == runs
    assert doc["groups"]["all_runs"]["counts_only"] is counts_only
    assert doc["groups"]["last_20_runs"]["counts_only"] is counts_only


def test_versions_are_listed_in_version_order(tmp_path: Path) -> None:
    rows = [
        make_row(thread=f"wf/{v}", engine_version=v, workflow_version=v)
        for v in ("0.10.0", "0.9.0", "0.2.0", "0.11.0", "0.9.0+abc")
    ]
    doc = build_doc(tmp_path, rows)
    wanted = ["0.2.0", "0.9.0", "0.9.0+abc", "0.10.0", "0.11.0"]
    assert doc["version_order"] == {"engine_versions": wanted, "workflow_versions": wanted}
    assert sorted(doc["groups"]["engine_versions"]) == sorted(wanted)


def test_runs_are_counted_by_last_exit(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/done"),
        make_row(thread="wf/paused", exit_code=3, reason="input"),
        make_row(thread="wf/stopped", exit_code=4, reason="person"),
        make_row(thread="wf/budget", exit_code=5, reason="budget"),
        make_row(thread="wf/re", segment=0, exit_code=3, reason="input"),
        make_row(thread="wf/re", segment=1, ended_at=at(11)),
    ]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert group["by_last_exit"] == {
        "ended_on_budget_or_failure": 1, "finished": 2, "other": 0, "paused": 1, "stopped": 1,
    }
    assert sum(group["by_last_exit"].values()) == group["runs"]


# === Phase 3: the file ====================================================================

import datetime as _datetime
import re
import socket
import subprocess
import time
from collections.abc import Iterator

COMMIT = "b495dba042938a142deec1c6db6bacb31091d2fa"
DATE_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T")
COMMITTED = SITE / "data" / "run-stats.json"


def run_command(src: Path, out: Path, *extra: str) -> int:
    code: int = rs.main([str(src), "--out", str(out), *extra])
    return code


def strings_of(node: Any) -> Iterator[str]:
    """Every string of a JSON document: each key and each string value."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from strings_of(value)
    elif isinstance(node, list):
        for item in node:
            yield from strings_of(item)
    elif isinstance(node, str):
        yield node


def row_values(rows: list[dict[str, Any]]) -> set[str]:
    """The values of the rows that may appear in a file: versions, steps, causes, times."""
    values: set[str] = set()
    for row in rows:
        values.update({row["engine_version"], row["workflow_version"], row["ended_at"]})
        answered = row.get("answered")
        if answered:
            values.update({answered["cause"], answered["decision"], answered["unit"]})
        values.update(row.get("by_unit", {}))
        for budget in row.get("budgets", []):
            values.update({budget["unit"], budget["counter"]})
    return values


# RSA-AC1 (and AC 1): the same rows, in any order, give the same bytes; each time is a row's end time
def test_rsa_ac1_ac1_same_rows_same_bytes_in_any_order(tmp_path: Path) -> None:
    rows = fixture_rows()
    first = write_rows(tmp_path / "a.jsonl", rows)
    reverse = write_rows(tmp_path / "b.jsonl", list(reversed(rows)))
    out1, out2, out3 = (tmp_path / n for n in ("o1.json", "o2.json", "o3.json"))
    assert run_command(first, out1) == 0
    assert run_command(first, out2) == 0
    assert run_command(reverse, out3) == 0
    assert out1.read_bytes() == out2.read_bytes() == out3.read_bytes()
    assert out1.read_bytes().endswith(b"\n")
    # every time in the file is the end time of a row
    ended = {r["ended_at"] for r in rows}
    times = [s for s in strings_of(json.loads(out1.read_text())) if DATE_TIME.match(s)]
    assert times and set(times) <= ended
    # one row more changes the file
    more = write_rows(tmp_path / "c.jsonl", [*rows, make_row("m3", "wf/new", 0, ended_at=at(16))])
    out4 = tmp_path / "o4.json"
    assert run_command(more, out4) == 0
    assert out4.read_bytes() != out1.read_bytes()


def test_prr_ac2_marker_in_an_unread_field_gives_the_same_bytes(tmp_path: Path) -> None:
    marker = "MARKER-7f3a"
    plain = write_rows(tmp_path / "a.jsonl", fixture_rows())
    marked_rows = [{**r, "note": marker, "tokens": {"x": marker}} for r in fixture_rows()]
    marked = write_rows(tmp_path / "b.jsonl", marked_rows)
    out_a, out_b = tmp_path / "a.json", tmp_path / "b.json"
    assert run_command(plain, out_a) == 0
    assert run_command(marked, out_b) == 0
    assert out_a.read_bytes() == out_b.read_bytes()
    assert marker not in out_b.read_text()


# RSA-AC2 (and AC 1): no network, run store or clock is read
def test_rsa_ac2_ac1_nothing_but_the_rows_is_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = write_rows(tmp_path / "rows.jsonl", fixture_rows())
    plain = tmp_path / "plain.json"
    assert run_command(src, plain, "--commit", COMMIT) == 0

    def unreachable(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("the build reached for the network, the run store or the clock")

    class AnotherDay(_datetime.datetime):
        @classmethod
        def now(cls, tz: Any = None) -> Any:  # type: ignore[override]
            unreachable()

        @classmethod
        def utcnow(cls) -> Any:
            unreachable()

        @classmethod
        def today(cls) -> Any:
            unreachable()

    gone = tmp_path / "no-such-folder"
    out = tmp_path / "patched.json"
    with monkeypatch.context() as patch:
        patch.setenv("TEMPERGRAPH_HOME", str(gone))
        patch.setenv("HOME", str(gone))
        patch.setattr(socket, "getaddrinfo", unreachable)
        patch.setattr(socket, "socket", unreachable)
        patch.setattr(time, "time", unreachable)
        patch.setattr(time, "localtime", unreachable)
        patch.setattr(rs, "datetime", AnotherDay)
        assert run_command(src, out, "--commit", COMMIT) == 0
    assert out.read_bytes() == plain.read_bytes()
    assert not gone.exists()


# RSA-AC11 (and AC 4): every string is a word of the format, the commit id or a value the rows hold
def test_rsa_ac11_ac4_every_string_is_a_format_word_the_commit_or_a_row_value(tmp_path: Path) -> None:
    rows = [
        {**r, "machine": f"secret-machine-{r['machine']}", "thread_id": f"secret/{r['thread_id']}", "note": "MARKER-7f3a"}
        for r in fixture_rows()
    ]
    out = tmp_path / "out.json"
    assert run_command(write_rows(tmp_path / "r.jsonl", rows), out, "--commit", COMMIT) == 0
    allowed = set(rs.FORMAT_WORDS) | {COMMIT} | row_values(rows)
    found = set(strings_of(json.loads(out.read_text())))
    assert found - allowed == set()
    assert not any("secret" in s or "MARKER" in s for s in found)
    assert "m1" not in found and "m2" not in found and "wf/t1" not in found


# RSA-AC12 (and AC 4): the file states its format, rule set, rows read, segments counted and commit id
def test_rsa_ac12_ac4_file_names_its_format_rules_and_source(tmp_path: Path) -> None:
    row = make_row()
    src = write_rows(tmp_path / "r.jsonl", [row, dict(row), make_row(segment=1, ended_at=at(11)),
                                            make_row(thread="wf/t2"), make_row(machine="m2")])
    out = tmp_path / "out.json"
    assert run_command(src, out, "--commit", COMMIT) == 0
    doc = json.loads(out.read_text())
    assert doc["format"] == {"name": "tempergraph-run-stats", "version": 2}
    assert doc["rule_set"] == "thread-first-segment-v2"
    assert doc["rules_document"] == "run-stats-counting-rules.md"
    assert doc["source"] == {"rows_read": 5, "segments_counted": 4, "commit": COMMIT}


def test_rsa_ac12_ac4_no_commit_given_is_stated(tmp_path: Path) -> None:
    out = tmp_path / "out.json"
    assert run_command(write_rows(tmp_path / "r.jsonl", [make_row()]), out) == 0
    assert json.loads(out.read_text())["source"]["commit"] is None


def test_rsa_ac12_ac4_commit_that_is_not_hexadecimal_is_refused(tmp_path: Path) -> None:
    src = write_rows(tmp_path / "r.jsonl", [make_row()])
    out = tmp_path / "out.json"
    for bad in ("main", "", "abc/def", "12g4"):
        assert run_command(src, out, "--commit", bad) == 2
        assert not out.exists()


def test_rsa_ac1_ac1_command_line_writes_the_file_and_refuses_with_exit_2(tmp_path: Path) -> None:
    src = write_rows(tmp_path / "r.jsonl", [make_row()])
    out = tmp_path / "deep" / "folder" / "out.json"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), str(src), "--out", str(out)], check=False, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
    assert json.loads(out.read_text())["groups"]["all_runs"]["runs"] == 1
    bad = write_rows(tmp_path / "bad.jsonl", [make_row(schema_version=9)])
    refused = subprocess.run(
        [sys.executable, str(SCRIPT), str(bad), "--out", str(out)], check=False, capture_output=True, text=True
    )
    assert refused.returncode == 2
    assert "schema_version" in refused.stderr


def test_ac5_committed_file_names_its_source_and_its_document() -> None:
    doc = json.loads(COMMITTED.read_text(encoding="utf-8"))
    assert doc["format"] == {"name": "tempergraph-run-stats", "version": 2}
    assert doc["rule_set"] == "thread-first-segment-v2"
    commit = doc["source"]["commit"]
    assert isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{7,64}", commit)
    assert isinstance(doc["source"]["rows_read"], int) and doc["source"]["rows_read"] > 0
    # the same walk over its strings: no path, no thread name, no free text
    for text in strings_of(doc):
        assert "/" not in text, text
        assert (
            text in rs.FORMAT_WORDS
            or text == commit
            or re.fullmatch(r"[A-Za-z0-9 <>_.:+=-]{1,80}", text) is not None
        ), text
    document = SITE / "tools" / doc["rules_document"]
    assert document.is_file()
    words = document.read_text(encoding="utf-8")
    for needed in ("thread-first-segment-v2", "RSA-B4", "RSA-B5", "RSA-B6", "RSA-B10", "RSA-B11", "RSA-B13"):
        assert needed in words, needed
