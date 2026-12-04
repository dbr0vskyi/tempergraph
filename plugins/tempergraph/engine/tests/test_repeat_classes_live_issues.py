"""Records as the engine wrote them before `marks` and `changed` existed, through `record_exit` and the loop child, in a
filing and in a dry run: a block that comes again files, a block or a failed check the records do not decide is
recorded `undecided` and files nothing (FFD-AC20, FFD-AC21, RPC-AC6, RPC-AC7)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.improve import loop_summary

from .test_friction_replay import run_records_through_the_loop
from .test_run import with_outcome_spec

CANARY = "CANARY-7f3a-do-not-leak"


def old_records() -> list[dict[str, Any]]:
    """Three units. No judgement holds `marks` and no gate holds `changed`; free text sits in fields no cause reads."""
    return [
        {"kind": "unit_entered", "unit": "u1"},  # a block, then a judgement that blocks on the same criterion
        {"kind": "judgement", "unit": "u1", "blockers": ["k-1"], "text": CANARY},
        {"kind": "gate", "unit": "u1", "verdict": "RETRY", "token": "RETRY", "route_target": ""},
        {"kind": "judgement", "unit": "u1", "blockers": ["k-1"], "text": CANARY},
        {"kind": "pause", "unit": "u1", "pause_kind": "escalation", "reason": "gap"},
        {"kind": "unit_entered", "unit": "u2"},  # a block, then a judgement that does not block
        {"kind": "judgement", "unit": "u2", "blockers": ["k-2"], "text": CANARY},
        {"kind": "gate", "unit": "u2", "verdict": "RETRY", "token": "RETRY", "route_target": ""},
        {"kind": "judgement", "unit": "u2", "blockers": [], "text": CANARY},
        {"kind": "gate", "unit": "u2", "verdict": "PASS", "token": "PASS", "route_target": ""},
        {"kind": "unit_entered", "unit": "u3"},  # a failed check, then a check that passes
        {"kind": "check", "unit": "u3", "result": "FAIL", "environmental": False, "failed": ["k-3"],
         "message": CANARY},
        {"kind": "gate", "unit": "u3", "verdict": "RETRY", "token": "RETRY", "route_target": ""},
        {"kind": "check", "unit": "u3", "result": "PASS", "environmental": False, "failed": []},
        {"kind": "gate", "unit": "u3", "verdict": "PASS", "token": "PASS", "route_target": ""},
    ]


def test_rpc_ac6_rpc_ac7_the_live_records_file_the_repeat_and_record_the_undecided(tmp_path: Path) -> None:
    # RPC-AC6, RPC-AC7, FFD-AC20, FFD-AC21 (AC 8, 9, 10)
    found, got, host = run_records_through_the_loop(tmp_path, old_records())
    assert found["judge_blocked:k-1"]["repeat_class"] == "avoidable"
    assert found["judge_blocked:k-1"]["signals"]["repeated"] == 1
    for cause in ("judge_blocked:k-2", "check_fail:u3"):
        assert found[cause]["repeat_class"] == "undecided", cause
        assert found[cause]["signals"] == {"unrecorded": 1}, cause
        assert (got[cause]["op"], got[cause]["reason"]) == ("recorded", "undecided"), cause
    assert got["judge_blocked:k-1"]["op"] == "filed"
    filed_for = [c for c, r in got.items() if r["op"] == "filed"]
    assert "judge_blocked:k-2" not in filed_for and "check_fail:u3" not in filed_for
    assert len(host.issues) == len(filed_for)


def test_ffd_ac20_the_dry_run_of_the_live_records_agrees_with_the_filing(tmp_path: Path) -> None:
    # FFD-AC20, FFD-AC21, RPC-AC6, RPC-AC7 (AC 8, 9, 10)
    _, filing, _ = run_records_through_the_loop(tmp_path / "a", old_records()) if _mk(tmp_path / "a") else (0, 0, 0)
    _, dry, host = run_records_through_the_loop(tmp_path / "b", old_records(), dry_run=True) if _mk(tmp_path / "b") \
        else (0, 0, 0)
    assert dry["judge_blocked:k-1"]["op"] == "would_file"
    assert {c: r["reason"] for c, r in dry.items() if r["op"] == "recorded"} == {
        c: r["reason"] for c, r in filing.items() if r["op"] == "recorded"}
    assert dry["judge_blocked:k-1"]["reason"] == "fault" and filing["judge_blocked:k-1"].get("reason") is None
    assert {c: r["op"] for c, r in dry.items()} == {
        c: {"filed": "would_file"}.get(r["op"], r["op"]) for c, r in filing.items()}
    for cause in ("judge_blocked:k-2", "check_fail:u3"):
        assert (dry[cause]["op"], dry[cause]["reason"]) == ("recorded", "undecided")
    assert not host.issues and not host.comments


def _mk(path: Path) -> bool:
    path.mkdir(parents=True, exist_ok=True)
    return True


def test_ffd_ac21_the_summary_figures_are_those_of_findings_made_before_the_fields(tmp_path: Path) -> None:
    # FFD-AC21, FFD-AC20 (AC 8, 9)
    _mk(tmp_path)
    _, got, _ = run_records_through_the_loop(tmp_path, old_records())
    results = list(got.values())
    stripped = [{k: v for k, v in r.items() if k not in ("repeat_class", "signals")} for r in results]
    name = with_outcome_spec().name
    now = loop_summary.build(tmp_path / ".tempergraph", name, "R-1", results)
    before = loop_summary.build(tmp_path / ".tempergraph", name, "R-1", stripped)
    for key in ("recorded", "filed", "capped", "withheld", "waiting", "sent", "review_failed"):
        assert now[key] == before[key], key
    assert now["recorded"] == len(got) and now["filed"] == 1
    assert now["held_back"]["undecided"] == 2 and now["held_back"] == before["held_back"]


def test_ffd_ac21_no_text_of_the_records_reaches_a_finding_a_loop_record_or_an_issue(tmp_path: Path) -> None:
    # FFD-AC21, FFD-AC20 (AC 8)
    _, got, host = run_records_through_the_loop(tmp_path, old_records())
    for path in (tmp_path / ".tempergraph").rglob("*"):
        if path.is_file():
            assert CANARY not in path.read_text(encoding="utf-8", errors="ignore"), path
    assert all(CANARY not in str(i) for i in host.issues)
    assert all(CANARY not in str(c) for c in host.comments)
    for result in got.values():  # drafts and bodies the child returns
        assert CANARY not in str(result)
    _, _, dry = run_records_through_the_loop(tmp_path / "d", old_records(), dry_run=True) if _mk(tmp_path / "d") \
        else (0, 0, 0)
    assert CANARY not in str(dry.issues)
