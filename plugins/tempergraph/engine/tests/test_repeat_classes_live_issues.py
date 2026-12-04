"""The causes of the three live loop issues (#382, #383, #384), rebuilt from records as the engine wrote them before
`marks` and `changed` existed, through `record_exit` and the loop child in a filing and in a dry run: which of their
findings file under the repeat rule (FFD-AC20, FFD-AC21, RPC-AC6, RPC-AC7). The ids are generic: no workflow, unit or
criterion of the issues is named; each group has the shape and the counts of its issue."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.improve import loop_summary

from .test_friction_replay import run_records_through_the_loop
from .test_run import with_outcome_spec

CANARY = "CANARY-7f3a-do-not-leak"

# The causes of the three issues, as `causes.derive` names them from the records below.
ISSUE_382 = "judge_blocked:k-read"  # a block of one criterion at a mapped unit: 34 blocks, 32 cleared by the next judgement
ISSUE_383 = "check_fail:ub"  # a check that fails two criteria at once, graded vague: the next check passes
ISSUE_384 = "judge_blocked:k-phase"  # a block of one criterion at another mapped unit: 38 blocks, 27 cleared
CLEARED = {ISSUE_382: 32, ISSUE_384: 27}
BLOCKS = {ISSUE_382: 34, ISSUE_384: 38}


def _block_group(unit: str, criterion: str, blocks: int, cleared: int) -> list[dict[str, Any]]:
    """`blocks` items of a mapped unit, each blocked on `criterion` (PARTIAL) and retried. The next judgement of
    `cleared` items does not block; that of the others blocks on the same criterion again and the item pauses.
    No judgement holds `marks` and no gate holds `changed`; free text sits in fields no cause reads."""
    recs: list[dict[str, Any]] = [{"kind": "unit_entered", "unit": unit}]
    for n in range(blocks):
        item = f"{unit}-i{n}"
        recs += [
            {"kind": "judgement", "unit": unit, "item": item, "blockers": [criterion], "statuses": {criterion: "PARTIAL"},
             "text": CANARY},
            {"kind": "gate", "unit": unit, "item": item, "verdict": "RETRY", "token": "RETRY", "route_target": ""},
        ]
        if n < cleared:
            recs += [{"kind": "judgement", "unit": unit, "item": item, "blockers": [], "text": CANARY},
                     {"kind": "gate", "unit": unit, "item": item, "verdict": "PROCEED", "token": "PROCEED",
                      "route_target": ""}]
        else:
            recs += [{"kind": "judgement", "unit": unit, "item": item, "blockers": [criterion], "text": CANARY},
                     {"kind": "pause", "unit": unit, "item": item, "pause_kind": "escalation", "reason": "gap"}]
    return recs


def old_records() -> list[dict[str, Any]]:
    """One segment holding the three issues' causes, written as the engine wrote them before the two fields."""
    check = [
        {"kind": "unit_entered", "unit": "ub"},
        {"kind": "check", "unit": "ub", "result": "FAIL", "environmental": False, "failed": ["k-c1", "k-c2"],
         "message": CANARY},
        {"kind": "gate", "unit": "ub", "verdict": "RETRY", "token": "RETRY", "route_target": ""},
        {"kind": "check", "unit": "ub", "result": "PASS", "environmental": False, "failed": []},
        {"kind": "gate", "unit": "ub", "verdict": "PROCEED", "token": "PROCEED", "route_target": ""},
    ]
    return (_block_group("ua", "k-read", BLOCKS[ISSUE_382], CLEARED[ISSUE_382]) + check
            + _block_group("uc", "k-phase", BLOCKS[ISSUE_384], CLEARED[ISSUE_384]))


def test_rpc_ac6_rpc_ac7_the_live_causes_file_the_repeated_blocks_and_record_the_undecided_check(
        tmp_path: Path) -> None:
    # RPC-AC6, RPC-AC7, FFD-AC20, FFD-AC21 (AC 5)
    found, got, host = run_records_through_the_loop(tmp_path, old_records())
    assert set(found) >= {ISSUE_382, ISSUE_383, ISSUE_384}
    for cause in (ISSUE_382, ISSUE_384):  # the next judgement blocks again on a part of the items: a kind of cause
        blocks, cleared = BLOCKS[cause], CLEARED[cause]
        sig = found[cause]["signals"]
        assert found[cause]["repeat_class"] == "avoidable", cause
        assert sig["repeated"] == blocks - cleared, cause  # blocks the next judgement did not clear
        assert sig["unrecorded"] == cleared, cause  # cleared with no `marks` in the records: not decided
        assert got[cause]["op"] == "filed", cause
    assert found[ISSUE_383]["failed"] == ["k-c1", "k-c2"]  # both ids of the check stay in the one finding
    assert found[ISSUE_383]["repeat_class"] == "undecided"  # the next check passed, no record says the step changed files
    assert found[ISSUE_383]["signals"] == {"unrecorded": 1}
    assert (got[ISSUE_383]["op"], got[ISSUE_383]["reason"]) == ("recorded", "undecided")
    assert sorted(c for c, r in got.items() if r["op"] == "filed") == sorted([ISSUE_382, ISSUE_384])
    assert len(host.issues) == 2


def test_ffd_ac20_the_dry_run_of_the_live_causes_agrees_with_the_filing(tmp_path: Path) -> None:
    # FFD-AC20, FFD-AC21, RPC-AC6, RPC-AC7 (AC 5)
    _, filing, _ = run_records_through_the_loop(tmp_path / "a", old_records()) if _mk(tmp_path / "a") else (0, 0, 0)
    _, dry, host = run_records_through_the_loop(tmp_path / "b", old_records(), dry_run=True) if _mk(tmp_path / "b") \
        else (0, 0, 0)
    assert sorted(c for c, r in dry.items() if r["op"] == "would_file") == sorted([ISSUE_382, ISSUE_384])
    assert {c: r["reason"] for c, r in dry.items() if r["op"] == "recorded"} == {
        c: r["reason"] for c, r in filing.items() if r["op"] == "recorded"} == {
            ISSUE_383: "undecided", "gap_escalation": "no_failing_thing"}  # the pause of each repeated block's item
    for cause in (ISSUE_382, ISSUE_384):  # a dry run's `would_file` carries reason `fault`, a filed result none
        assert dry[cause]["reason"] == "fault" and filing[cause].get("reason") is None, cause
    assert {c: r["op"] for c, r in dry.items()} == {
        c: {"filed": "would_file"}.get(r["op"], r["op"]) for c, r in filing.items()}
    assert not host.issues and not host.comments


def _mk(path: Path) -> bool:
    path.mkdir(parents=True, exist_ok=True)
    return True


def test_ffd_ac21_the_summary_figures_are_those_of_findings_made_before_the_fields(tmp_path: Path) -> None:
    # FFD-AC21, FFD-AC20 (AC 5)
    _mk(tmp_path)
    _, got, _ = run_records_through_the_loop(tmp_path, old_records())
    results = list(got.values())
    stripped = [{k: v for k, v in r.items() if k not in ("repeat_class", "signals")} for r in results]
    name = with_outcome_spec().name
    now = loop_summary.build(tmp_path / ".tempergraph", name, "R-1", results)
    before = loop_summary.build(tmp_path / ".tempergraph", name, "R-1", stripped)
    for key in ("recorded", "filed", "capped", "withheld", "waiting", "sent", "review_failed"):
        assert now[key] == before[key], key
    assert now["recorded"] == 5 and now["filed"] == 2  # the three causes and a gap escalation at each repeating unit
    assert now["held_back"] == {"undecided": 1, "no_failing_thing": 1} == before["held_back"]


def test_ffd_ac21_no_text_of_the_records_reaches_a_finding_a_loop_record_or_an_issue(tmp_path: Path) -> None:
    # FFD-AC21, FFD-AC20 (AC 5)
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
