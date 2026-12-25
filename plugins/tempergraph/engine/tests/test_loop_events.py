"""The events of a segment, the events of a finding and the rank order (OEV-AC1, OEV-AC8), over fixture run logs."""

from __future__ import annotations

from typing import Any

from tempergraph.improve import causes, events


def rec(seq: int, kind: str, unit: str = "u", **kw: Any) -> dict[str, Any]:
    return {"seq": seq, "kind": kind, "unit": unit, "item": None, **kw}


def gate(seq: int, verdict: str, unit: str = "u") -> dict[str, Any]:
    return rec(seq, "gate", unit, verdict=verdict, token="BACK" if verdict == "BACK" else verdict)


def by_cause(found: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {f["cause"]: f for f in found}


def test_oev_ac1_events_are_told_by_record_number() -> None:
    """OEV-AC1: a retry, a trip back, a pause and an exit with no pause are each an event by their `seq`."""
    log = [rec(1, "run_started"), gate(2, "RETRY"), gate(3, "BACK"), gate(4, "PROCEED"),
           rec(5, "pause", pause_kind="escalation", reason="no_change"), rec(6, "run_exit", exit_code=3)]
    assert [(e["seq"], e["kind"]) for e in events.segment_events(log)] == [(2, "send_back"), (3, "send_back"),
                                                                           (5, "pause")]
    bare = [rec(1, "run_started"), rec(2, "run_exit", exit_code=4)]
    assert [(e["seq"], e["kind"]) for e in events.segment_events(bare)] == [(2, "exit")]


def test_oev_ac1_a_finding_takes_the_events_that_ended_its_attempts() -> None:
    """OEV-AC1: a check that failed on an attempt its gate sent back has that send-back; a passed attempt gives none."""
    sent_back = [rec(1, "run_started"), rec(2, "check", result="FAIL", failed=["c1"]), gate(3, "RETRY")]
    passed = [rec(1, "run_started"), rec(2, "check", result="FAIL", failed=["c1"]), gate(3, "PROCEED")]
    assert by_cause(causes.derive(sent_back))["check_fail:u"]["events"] == [3]
    assert "events" not in by_cause(causes.derive(passed))["check_fail:u"]


def test_oev_ac1_a_spent_budget_is_one_event_with_its_send_backs() -> None:
    """OEV-AC1: two failed attempts then a pause on the spent retry budget share their events; a repaired failure
    and a later pause at another unit do not."""
    log = [rec(1, "run_started"), rec(2, "unit_entered", "a"),
           rec(3, "check", "a", result="FAIL", failed=["c1"]), gate(4, "RETRY", "a"),
           rec(5, "check", "a", result="FAIL", failed=["c1"]), gate(6, "RETRY", "a"),
           rec(7, "pause", "a", pause_kind="budget", reason="retries"), rec(8, "run_exit", exit_code=3)]
    got = by_cause(causes.derive(log))
    assert got["check_fail:a"]["events"] == [4, 6]
    assert got["retries_spent"]["events"] == [4, 6, 7]
    repaired = [rec(1, "run_started"), rec(2, "unit_entered", "a"), rec(3, "check", "a", result="FAIL", failed=["c1"]),
                gate(4, "RETRY", "a"), gate(5, "PROCEED", "a"), rec(6, "unit_entered", "b"),
                rec(7, "pause", "b", pause_kind="budget", reason="retries"), rec(8, "run_exit", exit_code=3)]
    two = by_cause(causes.derive(repaired))
    assert not set(two["check_fail:a"]["events"]) & set(two["retries_spent"]["events"])


def test_oev_ac1_a_stored_finding_with_no_events_gets_them_from_the_run_log() -> None:
    """OEV-AC1: a finding made before events were kept is derived again from its segment of the run log."""
    log = [{**rec(1, "run_started"), "ts": "s1"}, rec(2, "check", result="FAIL", failed=["c1"]), gate(3, "RETRY")]
    stored = {"unit": "u", "cause": "check_fail:u", "segment_started": "s1"}
    assert events.of_finding(stored, log) == [3]
    assert events.of_finding({**stored, "events": [9]}, log) == [9]
    assert events.of_finding({**stored, "segment_started": "other"}, log) == []


def test_oev_ac8_the_rank_order_decides_the_leader() -> None:
    """OEV-AC8: a failing check leads a trip back, a spent budget and a pause finding; a refused tool leads a spent
    budget and `check_repeat`; a trip back leads a spent budget and `check_repeat`."""
    def lead(*codes: str) -> str:
        found = [{"cause": c, "unit": "u"} for c in codes]
        return codes[events.lead_order(found, [False] * len(found))[0]]

    assert lead("retries_spent", "trip_back:a", "check_repeat", "check_fail:u") == "check_fail:u"
    assert lead("retries_spent", "check_repeat", "tool_access:x") == "tool_access:x"
    assert lead("loop_budget_spent", "check_repeat", "trip_back:a") == "trip_back:a"


def test_oev_ac8_equal_ranks_are_led_by_a_tracked_cause_then_text_order() -> None:
    """OEV-AC8: of equals the one with an open issue leads, else the first in text order."""
    found = [{"cause": "judge_blocked:c2", "unit": "u"}, {"cause": "judge_blocked:c1", "unit": "u"}]
    assert events.lead_order(found, [False, False]) == [1, 0]
    assert events.lead_order(found, [True, False]) == [0, 1]


def test_oev_ac8_findings_join_through_shared_events_only_within_side_workflow_and_repository() -> None:
    """OEV-AC8: groups are the connected findings of one thread, side, workflow and repository."""
    base = {"thread": "w/t", "side": "workflow", "workflow": "w"}
    items = [({**base, "events": [1, 2]}, "r/a"), ({**base, "events": [2]}, "r/a"), ({**base, "events": [3]}, "r/a"),
             ({**base, "side": "engine", "events": [2]}, "r/a"), ({**base, "events": [2]}, "r/b"), ({**base}, "r/a")]
    assert events.groups(items) == [[0, 1], [2], [3], [4], [5]]
