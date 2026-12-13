"""The repeat class and signal words of a finding made of repeats (RPC-B1 to RPC-B11, RPC-B13; task m4b AC 1, AC 3)."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding
from tempergraph.executors.standins import standin
from tempergraph.improve import causes

from .fixtures.workflows import crit, two_step
from .test_friction_causes import BACK, BACK_A, BACK_B, chain, of
from .test_run import DRAFT, REVIEW, go, judge

WORDS = {"defect_elsewhere", "paused", "judge_unread", "unchanged", "repeated", "repaired", "unrecorded"}


def fixed_check(ctx: Any) -> CheckResult:
    """Fails until the step has written `fixed.txt`."""
    ok = (Path(ctx.workdir) / "fixed.txt").exists()
    return CheckResult(result="PASS" if ok else "FAIL", evidence="fixed.txt",
                       findings=[CheckFinding(status="pass" if ok else "fail", criterion="c-file")])


def chk(result: str = "FAIL", item: Any = None, unit: str = "a", failed: list[str] | None = None,
        **kw: Any) -> dict[str, Any]:
    r: dict[str, Any] = {"kind": "check", "unit": unit, "result": result, "environmental": False, "item": item, **kw}
    if failed is not None:
        r["failed"] = failed
    return r


def jdg(blockers: list[str], marks: Any = {}, item: Any = None, unit: str = "a") -> dict[str, Any]:  # noqa: B006
    r: dict[str, Any] = {"kind": "judgement", "unit": unit, "item": item, "blockers": blockers}
    if marks is not None:
        r["marks"] = marks
    return r


def gate(changed: Any = "absent", verdict: str = "UNMET", token: str = "RETRY", item: Any = None,
         unit: str = "a", **kw: Any) -> dict[str, Any]:
    r: dict[str, Any] = {"kind": "gate", "unit": unit, "item": item, "verdict": verdict, "token": token, **kw}
    if changed != "absent":
        r["changed"] = changed
    return r


def back(unit: str = "a") -> dict[str, Any]:
    return gate(verdict="BACK", token="BACK", unit=unit, route_target="z")


def pause(item: Any = None, unit: str = "a", **kw: Any) -> dict[str, Any]:
    return {"kind": "pause", "unit": unit, "item": item, "pause_kind": "escalation", "reason": "check", **kw}


def entered(unit: str = "a") -> dict[str, Any]:
    return {"kind": "unit_entered", "unit": unit}


def one(recs: list[dict[str, Any]], prefix: str) -> dict[str, Any]:
    (f,) = [x for x in causes.derive(recs) if x["cause"].startswith(prefix)]
    return f


def words(recs: list[dict[str, Any]], prefix: str) -> dict[str, int]:
    return one(recs, prefix)["signals"]


def check_words(recs: list[dict[str, Any]]) -> dict[str, int]:
    return words(recs, "check_fail:")


def block_words(recs: list[dict[str, Any]]) -> dict[str, int]:
    return words(recs, "judge_blocked:c1")


# ---- RPC-B1, RPC-B11: the class from the signals


def test_rpc_ac1_a_check_that_a_retry_repaired_is_polish() -> None:  # RPC-AC1, AC 1
    f = one([chk(), gate(True), chk("PASS"), gate(True, "PROCEED", "PROCEED")], "check_fail:")
    assert f["repeat_class"] == "polish" and f["signals"] == {"repaired": 1} and "recovered" not in f


def test_rpc_ac1_a_fixture_run_whose_check_fails_once_and_is_repaired_is_polish(repo: Path) -> None:  # RPC-AC1, AC 1
    from .test_repeat_records import writes
    spec = two_step()
    units = dict(spec.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=Gate(
        check=fixed_check, judge=Judge(stance="Verify.", brief="Read notes.md"), criteria=[crit("c-file")]))
    ex = standin("claude", steps=[DRAFT, writes("fixed.txt"), REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, dataclasses.replace(spec, units=units))
    assert out.exit_code is ExitCode.FINISHED
    (f,) = of(repo, "check_fail")
    assert f["repeat_class"] == "polish" and f["signals"] == {"repaired": 1}


def test_rpc_ac1_a_trip_back_is_avoidable_with_defect_elsewhere(repo: Path) -> None:  # RPC-AC1, RPC-AC3, AC 1, AC 3
    ex = standin("claude", steps=[DRAFT, REVIEW, DRAFT, REVIEW], judges=[judge(), judge(BACK), judge(), judge()])
    assert go(repo, ex, chain()).exit_code is ExitCode.FINISHED
    (f,) = of(repo, "trip_back")
    assert f["repeat_class"] == "avoidable" and f["signals"] == {"defect_elsewhere": 1}
    assert f["failed"] == ["c-review"]  # RPC-AC9: the block that began the trip back


def test_rpc_ac3_a_gate_that_sends_the_run_back_twice_counts_two() -> None:  # RPC-AC3, AC 3
    recs = [entered(), back(), entered(), back()]
    assert one(recs, "trip_back:")["signals"] == {"defect_elsewhere": 2}


def test_rpc_ac3_a_spent_loop_budget_is_defect_elsewhere_once(repo: Path) -> None:  # RPC-AC3, AC 3
    # the second block is on the second criterion: a second block on one criterion pauses with `block_repeat` (RBP-B1)
    ex = standin("claude", steps=[DRAFT, REVIEW, DRAFT, REVIEW],
                 judges=[judge(), judge(BACK_A), judge(), judge(BACK_B)])
    assert go(repo, ex, chain(loop_budget=1, second=True)).exit_code is ExitCode.PAUSED
    (f,) = of(repo, "loop_budget_spent")
    assert f["repeat_class"] == "avoidable" and f["signals"] == {"defect_elsewhere": 1} and f["class"] == "fault"


def test_rpc_ac1_the_class_is_read_from_the_signals() -> None:  # RPC-AC1, AC 1
    assert causes.repeat_class({"repaired": 5, "repeated": 1}) == "avoidable"
    assert causes.repeat_class({"repaired": 5, "unrecorded": 1}) == "undecided"
    assert causes.repeat_class({"repaired": 5}) == "polish"
    assert causes.repeat_class({"repaired": 5, "unrecorded": 1, "paused": 1}) == "avoidable"


def test_rpc_ac1_the_catalog_gives_the_repeat_causes_class_fault() -> None:  # RPC-AC1, AC 1
    for code in ("check_fail:a", "judge_blocked:c1", "trip_back:a", "loop_budget_spent"):
        assert causes.cause_of(code).klass == "fault", code


def test_rpc_ac1_a_finding_of_another_cause_holds_neither_field() -> None:  # RPC-AC1, AC 1
    got = causes.derive([entered(), pause(reason="unresolved_gap")])
    (f,) = [x for x in got if x["cause"] == "gap_escalation"]
    assert "repeat_class" not in f and "signals" not in f and "recovered" not in f


# ---- RPC-B2: one word, the first that fits


def test_rpc_ac2_a_repeat_that_fits_several_words_takes_the_first() -> None:  # RPC-AC2, AC 3
    recs = [jdg(["c1"], {"c1": {"unread": True, "defect_in": "notes"}}), gate(False), jdg(["c1"]), gate(False)]
    assert block_words(recs) == {"defect_elsewhere": 1, "unrecorded": 1}  # the second block has no later record
    recs = [jdg(["c1"], {"c1": {"unread": True}}), gate(False), jdg(["c1"], {}), gate(True)]
    assert block_words(recs)["judge_unread"] == 1
    recs = [chk(), gate(False), chk(), gate(False)]
    assert check_words(recs)["unchanged"] == 1  # unchanged comes before repeated


def test_rpc_ac2_no_finding_holds_a_word_outside_the_seven() -> None:  # RPC-AC2, AC 3
    recs = [entered(), chk(), pause(), entered(), chk(), gate(True), chk("PASS"), jdg(["c1"], None), back()]
    for f in causes.derive(recs):
        assert set(f.get("signals", {})) <= WORDS


# ---- RPC-B3, RPC-B10


def test_rpc_ac3_a_gate_back_after_a_block_or_a_check_is_defect_elsewhere() -> None:  # RPC-AC3, AC 3
    assert block_words([jdg(["c1"]), back()]) == {"defect_elsewhere": 1}
    assert check_words([chk(), back()]) == {"defect_elsewhere": 1}


def test_rpc_ac3_a_gate_back_kept_by_the_spent_loop_budget_is_defect_elsewhere() -> None:  # RPC-AC3, AC 3
    kept = gate(verdict="BACK", token="ESCALATE")
    spent = pause(pause_kind="budget", reason="loop_budget")
    assert block_words([jdg(["c1"]), kept, spent]) == {"defect_elsewhere": 1}
    other = pause(pause_kind="escalation", reason="attempt_cap")
    assert block_words([jdg(["c1"]), kept, other]) == {"paused": 1}


def test_rpc_ac3_the_marks_defect_in_and_no_change_are_defect_elsewhere_under_a_retrying_gate() -> None:  # AC 3
    for marks in ({"c1": {"defect_in": "notes"}}, {"c1": {"no_change": True}}):
        assert block_words([jdg(["c1"], marks), gate(True), jdg([], {}), gate(True)]) == {"defect_elsewhere": 1}
    assert block_words([jdg(["c1"], {}), gate(True), jdg([], {}), gate(True)]) == {"repaired": 1}  # RPC-AC3: no mark


# ---- RPC-B4


def test_rpc_ac4_a_check_that_a_pause_ends_is_paused() -> None:  # RPC-AC4, AC 3
    assert check_words([entered(), chk(), pause()]) == {"paused": 1}
    assert check_words([entered(), chk(), gate(True, "ESCALATE", "ESCALATE"), pause()]) == {"paused": 1}


def test_rpc_ac4_a_pause_answered_with_retry_is_paused_in_the_first_segment() -> None:  # RPC-AC4, AC 3
    first = [entered(), chk(), pause()]
    resumed = [entered(), chk("PASS"), gate(True, "PROCEED", "PROCEED")]
    assert check_words(first) == {"paused": 1}
    assert not [f for f in causes.derive(resumed) if f["cause"].startswith("check_fail")]


def test_rpc_ac4_a_spent_retry_budget_with_no_pause_record_counts_paused() -> None:  # RPC-AC4, AC 3
    recs = [entered("a"), chk(), gate(True), entered("b"), chk(unit="b"), {"kind": "run_exit", "reason": "budget"}]
    got = {f["cause"]: f.get("signals") for f in causes.derive(recs) if f["cause"].startswith("check_fail")}
    assert got["check_fail:b"] == {"paused": 1}


def test_rpc_ac4_a_unit_entered_that_cuts_it_off_is_unrecorded() -> None:  # RPC-AC4, RPC-AC7, AC 3
    recs = [entered(), chk(), entered(), chk("PASS")]
    assert check_words(recs) == {"unrecorded": 1}  # RPC-B4: a later `unit_entered` is no pause; RPC-B9
    assert one(recs, "check_fail:")["repeat_class"] == "undecided"
    assert check_words([*recs, {"kind": "run_exit", "reason": "budget"}]) == {"unrecorded": 1}


def test_rpc_ac4_a_check_record_with_no_unit_finds_its_signals_by_its_session_key() -> None:  # RPC-AC4, AC 3
    r = chk()
    del r["unit"]
    r["session_key"] = "a.step"
    f = one([r, gate(True), {**chk("PASS"), "unit": "a"}, gate(True)], "check_fail:")
    assert f["cause"] == "check_fail:a" and f["signals"] == {"repaired": 1}


# ---- RPC-B5, RPC-B6


def test_rpc_ac5_a_block_marked_unread_is_judge_unread_and_empty_marks_are_not() -> None:  # RPC-AC5, AC 3
    assert block_words([jdg(["c1"], {"c1": {"unread": True}}), gate(True)]) == {"judge_unread": 1}
    assert block_words([jdg(["c1"], {}), gate(True), jdg([], {}), gate(True)]) == {"repaired": 1}


def test_rpc_ac5_a_next_attempt_that_changed_no_file_is_unchanged() -> None:  # RPC-AC5, AC 3
    assert check_words([chk(), gate(True), chk("PASS"), gate(False, "PROCEED", "PROCEED")]) == {"unchanged": 1}
    recs = [jdg(["c1"], {}), gate(True), jdg(["c1"], {}), gate(False)]
    assert block_words(recs)["unchanged"] == 1


def test_rpc_ac5_a_step_session_that_failed_between_is_skipped() -> None:  # RPC-AC5, AC 3
    failed = {"kind": "agent_run", "unit": "a", "item": None, "ok": False, "session_kind": "retry"}
    recs = [chk(), gate(True), failed, chk("PASS"), gate(False, "PROCEED", "PROCEED")]
    assert check_words(recs) == {"unchanged": 1}


# ---- RPC-B7, RPC-B8


def test_rpc_ac6_a_block_that_comes_again_is_repeated_and_one_that_does_not_is_repaired() -> None:  # RPC-AC6, AC 3
    again = [jdg(["c1"], {}), gate(True), jdg(["c1"], {}), gate(True, "PROCEED", "PROCEED")]
    assert block_words(again)["repeated"] == 1
    other = [jdg(["c1"], {}), gate(True), jdg(["c2"], {}), gate(True)]
    assert block_words(other) == {"repaired": 1}


def test_rpc_ac6_a_check_that_fails_again_is_repeated() -> None:  # RPC-AC6, AC 3
    got = check_words([chk(), gate(True), chk(), gate(True, "PROCEED", "PROCEED")])
    assert got == {"repeated": 1, "unrecorded": 1}


def test_rpc_ac6_a_repaired_check_and_a_block_with_no_marks_field() -> None:  # RPC-AC6, AC 3
    assert check_words([chk(), gate(True), chk("PASS"), gate(True)]) == {"repaired": 1}
    no_field = [jdg(["c1"], None), gate(True), jdg([], {}), gate(True)]
    assert block_words(no_field) == {"unrecorded": 1}


# ---- RPC-B9


def test_rpc_ac7_a_repeat_the_records_do_not_decide_is_unrecorded() -> None:  # RPC-AC7, AC 3
    assert check_words([chk()]) == {"unrecorded": 1}
    assert check_words([chk(), gate(True), chk("PASS"), gate()]) == {"unrecorded": 1}  # no `changed` on the gate
    assert check_words([chk(), gate(True), chk("PASS"), gate(None)]) == {"unrecorded": 1}  # none: no step session
    assert block_words([jdg(["c1"], None)]) == {"unrecorded": 1}
    assert one([chk()], "check_fail:")["repeat_class"] == "undecided"


# ---- the pairing is by unit and item


def test_rpc_ac2_an_item_of_a_mapped_unit_is_paired_with_its_own_item() -> None:  # RPC-AC2, AC 3
    recs = [chk(item="i1"), chk(item="i2"), gate(True, item="i2"), chk("PASS", item="i2"),
            gate(True, "PROCEED", "PROCEED", item="i2"), gate(True, item="i1"), chk("PASS", item="i1"),
            gate(False, "PROCEED", "PROCEED", item="i1")]
    assert check_words(recs) == {"repaired": 1, "unchanged": 1}


# ---- RPC-B13


def test_rpc_ac9_failed_names_the_last_attempts_ids() -> None:  # RPC-AC9, AC 3
    recs = [entered(), jdg(["c1"], {}), back()]
    assert one(recs, "trip_back:")["failed"] == ["c1"]
    spent = [entered(), chk(failed=["a", "b"]), gate(verdict="BACK", token="ESCALATE"),
             pause(pause_kind="budget", reason="loop_budget")]
    f = one(spent, "loop_budget_spent")
    assert f["failed"] == ["a", "b"] and f["signals"] == {"defect_elsewhere": 1} and f["repeat_class"] == "avoidable"
    assert "failed" not in one([entered(), back()], "trip_back:")  # the last attempt named no id


@pytest.mark.parametrize("cause", ["trip_back", "loop_budget_spent"])
def test_rpc_ac1_a_trip_back_and_a_spent_budget_are_class_fault(cause: str) -> None:  # RPC-AC1, AC 2
    assert causes.cause_of(cause).klass == "fault"
