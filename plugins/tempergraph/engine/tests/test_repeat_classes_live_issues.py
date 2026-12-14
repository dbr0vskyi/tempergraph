"""The causes of the three live loop issues (#382, #383, #384) under the repeat rule, through `record_exit` and the
loop child in a filing and in a dry run (FFD-AC20, FFD-AC21, RPC-AC6, RPC-AC7).

Two sources. `recorded_segment` is the run log of the thread that produced the three issues, as the engine wrote it
before `marks` and `changed` existed (`fixtures/recorded/thread-repeats-engine-0.11.0.jsonl`): its `run_started`,
`unit_entered`, `attempt_start`, `agent_run`, `check`, `judgement`, `gate`, `budget`, `pause` and `run_exit` records,
in their order, reduced to the fields a cause reads, with every unit, item and criterion id replaced by a generic one
and no text kept. `old_records` is built by hand in the same shape, with the counts each issue named on one machine.
No workflow, unit or criterion of the issues is named."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.improve import causes, loop_summary
from tempergraph.improve.record import read_findings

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
    both = [x for x in read_findings(tmp_path / ".tempergraph", found[ISSUE_383]["workflow"], "R-1")
            if x["cause"] == ISSUE_383]  # CFF-B1: a finding for each id of the check, with the unit's repeats on each
    assert sorted(x["failed"] for x in both) == [["k-c1"], ["k-c2"]]
    for x in both:
        assert x["repeat_class"] == "undecided"  # the next check passed, no record says the step changed files
        assert x["signals"] == {"unrecorded": 1}
    assert (got[ISSUE_383]["op"], got[ISSUE_383]["reason"]) == ("recorded", "undecided")
    assert sorted(c for c, r in got.items() if r["op"] == "filed") == sorted([ISSUE_382, ISSUE_384])
    assert len(host.issues) == 2


def test_ffd_ac20_the_dry_run_of_the_live_causes_agrees_with_the_filing(tmp_path: Path) -> None:  # AC 1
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
    # the three causes and a gap escalation at each repeating unit, and one more finding for the second id of the check
    # that fails two criteria (CFF-B1)
    assert now["recorded"] == 6 and now["filed"] == 2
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


RECORDED = Path(__file__).parent / "fixtures" / "recorded" / "thread-repeats-engine-0.11.0.jsonl"
# The three causes in the recorded thread's first segment, by their scrubbed ids.
REC_382 = "judge_blocked:k12"  # one item's block, graded PARTIAL, that the item's next judgement cleared
REC_383 = "check_fail:u10"  # two failed checks of one unit, one id each, in two visits with a trip back between
REC_384 = "judge_blocked:k66"  # one item blocked twice, graded PARTIAL, then a failed check and a pause


def recorded_segment(n: int) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in RECORDED.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if r["segment"] == n]


def test_rpc_ac6_rpc_ac7_the_recorded_thread_files_the_block_that_came_again_and_holds_back_the_other_two(
        tmp_path: Path) -> None:  # RPC-AC6, RPC-AC7, RPC-AC4, FFD-AC20 (AC 5)
    found, got, host = run_records_through_the_loop(tmp_path, recorded_segment(0))
    # #384: the next judgement blocked again, then the item paused on its spent retry budget: two kinds of cause
    assert found[REC_384]["count"] == 2 and found[REC_384]["repeat_class"] == "avoidable"
    assert found[REC_384]["signals"] == {"paused": 1, "repeated": 1}
    assert got[REC_384]["op"] == "filed"
    # #382: cleared by the next judgement, but no record of that engine says the retry changed files: not decided
    assert found[REC_382]["count"] == 1 and found[REC_382]["repeat_class"] == "undecided"
    assert found[REC_382]["signals"] == {"unrecorded": 1}
    assert (got[REC_382]["op"], got[REC_382]["reason"]) == ("recorded", "undecided")
    # #383: both failures were followed by an attempt the gate let through; CFF-B1: a finding for each id, each of
    # count 1, and the unit's two repeats are on both
    both = [x for x in read_findings(tmp_path / ".tempergraph", found[REC_383]["workflow"], "R-1")
            if x["cause"] == REC_383]
    assert sorted((x["failed"], x["count"]) for x in both) == [(["k51"], 1), (["k53"], 1)]
    assert all((x["repeat_class"], x["signals"]) == ("undecided", {"unrecorded": 2}) for x in both)
    assert (got[REC_383]["op"], got[REC_383]["reason"]) == ("recorded", "undecided")
    assert not any(REC_382 in str(i) or REC_383 in str(i) for i in host.issues)


def test_ffd_ac20_the_dry_run_of_the_recorded_thread_agrees_with_its_filing(tmp_path: Path) -> None:
    # FFD-AC20, RPC-AC8 (AC 5)
    _mk(tmp_path / "a"), _mk(tmp_path / "b")
    _, filing, _ = run_records_through_the_loop(tmp_path / "a", recorded_segment(0))
    _, dry, host = run_records_through_the_loop(tmp_path / "b", recorded_segment(0), dry_run=True)
    assert {c: r["op"] for c, r in dry.items()} == {
        c: {"filed": "would_file", "capped": "would_file"}.get(r["op"], r["op"])  # a create the daily cap keeps
        for c, r in filing.items()}
    assert {c: r.get("reason") for c, r in dry.items() if r["op"] == "recorded"} == {
        c: r.get("reason") for c, r in filing.items() if r["op"] == "recorded"}
    assert dry[REC_384]["op"] == "would_file" and dry[REC_382]["op"] == dry[REC_383]["op"] == "recorded"
    assert dry[REC_382]["reason"] == dry[REC_383]["reason"] == "undecided"
    assert not host.issues and not host.comments


def test_rpc_ac2_every_segment_of_the_recorded_thread_classifies_with_the_fixed_words() -> None:  # RPC-AC2, RPC-AC1
    seen: dict[str, int] = {}
    for n in range(8):
        for f in causes.derive(recorded_segment(n)):
            if f["cause"].split(":", 1)[0] in causes.REPEAT_CAUSES:
                assert f["repeat_class"] in ("polish", "avoidable", "undecided"), f
                assert f["signals"] and set(f["signals"]) <= set(causes.SIGNALS), f
                for word, count in f["signals"].items():
                    seen[word] = seen.get(word, 0) + count
            else:
                assert "repeat_class" not in f and "signals" not in f, f
    # No record of that engine says whether a retry changed files, so none of its repeats is `repaired` or `unchanged`
    assert seen == {"defect_elsewhere": 5, "paused": 6, "repeated": 4, "unrecorded": 9}  # CFF-B1: two more, the repeats of a split check on each of its findings
