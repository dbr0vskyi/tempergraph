"""The stop document (STD-B6 to STD-B17, STD-B20): the facts of a thread that is not running.

Real threads (a run through the stand-in executors) give the state, exit and resume facts; the shapes of a pause, of an
attempt's records and of the status row that a run does not easily produce are fed to `assemble`, the part of the builder
that takes the three sources as values (the status row, the checkpoint's snapshot, the run log's records).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Routing, Workflow
from tempergraph.constants import SCHEMA, ExitCode
from tempergraph.durability.checkpoint import Snapshot
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document
from tempergraph.observe.stop_document import assemble, build
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import named, two_step
from .test_detail import CANARY
from .test_detail_pause_block import FINDINGS, RESUME, interrupt, payload
from .test_parallel import step
from .test_run import DRAFT, REVIEW, go, judge, verdict_block
from .test_stop_at_pause import paused_on_retries, stop
from .test_stop_resume import stopped_run

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
REASONS = "engine_defect|judge_error|environment|plan|request|other"


def doc_of(repo: Path, task: str = "T-1") -> dict[str, Any]:
    return build(state_root_path(repo), two_step(), f"demo/{task}", now=NOW)


def status_row(*gates: dict[str, Any], state: str = "paused", **more: Any) -> dict[str, Any]:
    return {"thread_id": "demo/T-1", "workflow": "demo", "state": state, "alive": False, "pending_gates": list(gates),
            **more}


def gate(unit: str = "review", kind: str = "escalation", item: str | None = None, resume: str = RESUME) -> dict[str, Any]:
    return {"unit": unit, "item": item, "kind": kind, "resume": resume}


def rec(kind: str, seq: int, **fields: Any) -> dict[str, Any]:
    return {"kind": kind, "seq": seq, "ts": "2026-11-29T11:00:00+00:00", "unit": None, "item": None, "attempt": None,
            **fields}


def made(row: dict[str, Any], snap: Snapshot | None = None, recs: list[dict[str, Any]] | None = None,
         root: Path | None = None, spec: Any = None) -> dict[str, Any]:
    return assemble(root or Path("/nonexistent-state-root"), spec or two_step(), "demo/T-1", row,
                    snap or Snapshot(exists=True), recs or [], NOW)


def stopped_snap(unit: str = "review") -> Snapshot:
    """A checkpoint that holds the stop the thread recorded (STD-B7)."""
    return Snapshot(exists=True, values={"run": {"stopped": {"unit": unit}}})


def started(seq: int = 1) -> dict[str, Any]:
    return rec("run_started", seq, segment=0)


def exited(code: int, reason: str, seq: int = 99) -> dict[str, Any]:
    return rec("run_exit", seq, segment=0, exit_code=code, reason=reason)


# -- STD-AC4: state, exit, unit and item ---------------------------------------------------------------------


def test_std_ac4_a_thread_paused_at_a_gate_gives_state_exit_unit_and_no_item(repo: Path) -> None:  # STD-AC4
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex).exit_code is ExitCode.PAUSED
    doc = doc_of(repo)
    assert doc["thread_id"] == "demo/T-1" and doc["workflow"] == "demo"
    assert doc["state"] == "paused" and doc["exit_code"] == 3 and doc["exit_reason"]
    assert doc["unit"] == "draft" and doc["item"] is None and doc["runner_lost"] is False


def test_std_ac4_a_thread_paused_at_one_item_of_a_map_names_the_map_and_the_item() -> None:  # STD-AC4
    row = status_row(gate("review.i2", item="i2"))
    snap = interrupt(payload(item="i2", slot="review.i2"), "review.i2")
    doc = made(row, snap, [started(), exited(3, "paused")])
    assert doc["state"] == "paused" and doc["exit_code"] == 3
    assert doc["unit"] == "review" and doc["item"] == "i2"


def test_std_ac4_a_thread_a_person_stopped_is_stopped_with_exit_4_and_the_reason_person(repo: Path) -> None:  # STD-AC4
    ex = paused_on_retries(repo, "T-1")
    assert stop(repo, "T-1", ex).exit_code is ExitCode.STOPPED
    doc = doc_of(repo)
    assert doc["state"] == "stopped" and doc["exit_code"] == 4 and doc["exit_reason"] == "person"
    assert doc["unit"] == "draft" and doc["item"] is None and doc["runner_lost"] is False


def test_std_ac4_a_thread_a_stop_request_left_unfinished_names_the_unit_of_its_next_step(repo: Path) -> None:  # STD-AC4
    out, _ = stopped_run(repo, "drain")
    assert out.exit_code is ExitCode.STOPPED
    doc = doc_of(repo)
    assert doc["state"] == "unfinished" and doc["exit_code"] == 4 and doc["exit_reason"] == "stopped_by_request"
    assert doc["unit"] == "review" and doc["item"] is None


def test_std_ac4_a_finished_thread_has_exit_0_and_no_unit(repo: Path) -> None:  # STD-AC4
    assert go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])).exit_code == 0
    doc = doc_of(repo)
    assert doc["state"] == "finished" and doc["exit_code"] == 0
    assert doc["unit"] is None and doc["item"] is None and doc["runner_lost"] is False


def test_std_ac4_a_thread_lost_after_a_resume_shows_no_exit_code_and_no_exit_reason() -> None:  # STD-AC4
    recs = [started(1), exited(3, "paused", 2), rec("run_started", 3, segment=1),
            rec("unit_entered", 4, unit="review", visit=2, entered_from="proceed")]
    doc = made(status_row(state="unfinished", next=["review"]), None, recs)
    assert doc["exit_code"] is None and doc["exit_reason"] is None  # not those of the pause
    assert doc["runner_lost"] is True and doc["unit"] == "review"


def test_std_ac4_a_thread_killed_before_its_exit_is_not_recorded_as_exited(repo: Path) -> None:  # STD-AC4
    with pytest.raises(AssertionError):
        go(repo, standin("claude", steps=[DRAFT], judges=[]))  # the judge call raises: the process dies mid-run
    doc = doc_of(repo)
    assert doc["exit_code"] is None and doc["exit_reason"] is None and doc["runner_lost"] is True


def test_std_ac4_a_thread_whose_lock_is_held_gives_only_its_state(repo: Path) -> None:  # STD-B2 (via STD-AC4)
    from tempergraph.durability.lock import RunLock
    from tempergraph.store.layout import lock_path

    assert go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])).exit_code == 0
    lock = RunLock(lock_path(state_root_path(repo), "demo", "T-1"))
    lock.acquire()
    try:
        doc = doc_of(repo)
    finally:
        lock.release()
    assert doc == {"thread_id": "demo/T-1", "workflow": "demo", "state": "running"}


# -- STD-AC5: pause and resume ---------------------------------------------------------------------------------


def test_std_ac5_a_pause_of_each_kind_gives_its_kind_reason_and_decision_words() -> None:  # STD-AC5
    cases = {
        "escalation": payload(),
        "approval": payload(kind="approval", reason="approval", decisions=["proceed", "retry", "stop"]),
        "input": payload(kind="input", reason="input", decisions=["answer:<name>=<value>", "proceed", "stop"],
                         questions=[{"name": "n", "text": "t", "kind": "text", "choices": [], "required": True,
                                     "default": None, "answered": False}]),
        "budget": payload(kind="budget", reason="retry_budget", decisions=["retry", "stop"]),
    }
    for kind, p in cases.items():
        doc = made(status_row(gate(kind=kind)), interrupt(p), [started(), exited(3, "paused")])
        assert doc["pause"]["kind"] == kind and doc["pause"]["reason"] == p["reason"], kind
        assert doc["pause"]["decisions"] == p["decisions"], kind


def test_std_ac5_a_breakpoint_gives_the_reason_breakpoint_and_the_words_proceed_and_stop() -> None:  # STD-AC5
    pause = rec("pause", 5, unit="review", pause_kind="breakpoint", decisions=["proceed", "stop"],
                resume="tempergraph resume demo T-1", reason="breakpoint")
    doc = made(status_row(gate(kind="breakpoint", resume="g")), Snapshot(exists=True), [started(), pause,
                                                                                         exited(3, "paused")])
    assert doc["pause"]["kind"] == "breakpoint" and doc["pause"]["reason"] == "breakpoint"
    assert doc["pause"]["decisions"] == ["proceed", "stop"]


def test_std_ac5_two_gates_pending_give_the_command_of_each_naming_its_unit() -> None:  # STD-AC5
    a = "tempergraph resume demo T-1 --decision <proceed|stop> --reason <other> # a"
    b = "tempergraph resume demo T-1 --decision <proceed|stop> --reason <other> # b"
    doc = made(status_row(gate("a", resume=a), gate("b", resume=b)), interrupt(payload(unit="a"), "a"),
               [started(), exited(3, "paused")])
    assert doc["resume"] == [a, b] and doc["pause"]["kind"] == "escalation"
    assert doc["unit"] == "a"  # the first pending gate


def test_std_ac5_a_stopped_thread_gives_the_decision_command_with_the_six_reason_words(repo: Path) -> None:  # STD-AC5
    ex = paused_on_retries(repo, "T-1")
    assert stop(repo, "T-1", ex).exit_code is ExitCode.STOPPED
    doc = doc_of(repo)
    assert doc["resume"] == [
        f"tempergraph resume demo T-1 --decision <retry|back:<unit>|rewind:<unit>> --reason <{REASONS}>"]
    assert doc["pause"] is None  # a pause that was answered and then stopped: STD-B8


def test_std_ac5_an_unfinished_thread_gives_the_command_of_its_row_with_no_decision(repo: Path) -> None:  # STD-AC5
    stopped_run(repo, "drain")
    doc = doc_of(repo)
    assert doc["resume"] == ["tempergraph resume demo T-1"] and doc["pause"] is None


def test_std_ac5_a_finished_thread_has_no_resume_command(repo: Path) -> None:  # STD-AC5
    assert go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])).exit_code == 0
    assert doc_of(repo)["resume"] == [] and doc_of(repo)["pause"] is None


# -- STD-AC6: blockers, tool access, guard, questions ---------------------------------------------------------


def test_std_ac6_two_findings_give_two_numbered_lines_of_four_and_of_two_parts() -> None:  # STD-AC6
    p = payload(blockers=FINDINGS, blockers_left_out=3)
    doc = made(status_row(gate()), interrupt(p), [started(), exited(3, "paused")])
    assert doc["pause"]["blockers"] == [
        "1. [c-file] a.py:3: the file is missing (fix: write it)", "2. [c-text]: the text is short"]
    assert doc["left_out"] == {"blockers": 3}  # the gate's own count is carried to the left-out counts (STD-B21)


def test_std_ac6_a_refused_read_gives_its_name_class_and_path_class() -> None:  # STD-AC6
    access = [{"name": "Read", "capability": "read", "class": "outside_workspace", "path_class": "outside"}]
    doc = made(status_row(gate()), interrupt(payload(tool_access=access)), [started(), exited(3, "paused")])
    assert doc["pause"]["tool_access"] == [{"name": "Read", "class": "outside_workspace", "path_class": "outside"}]
    assert "guard" not in doc["pause"] and "questions" not in doc["pause"]


def test_std_ac6_a_discarded_judgement_gives_the_guard_with_reason_tool_and_subagent_flag() -> None:  # STD-AC6
    guard = {"reason": "outside_call", "tool": "Bash", "subagent": False, "prefix": None}
    doc = made(status_row(gate()), interrupt(payload(guard=guard)), [started(), exited(3, "paused")])
    assert doc["pause"]["guard"] == {"reason": "outside_call", "tool": "Bash", "subagent": False}
    assert "tool_access" not in doc["pause"]


def test_std_ac6_an_ask_gives_only_its_unanswered_questions_with_choices_default_and_required_flag() -> None:  # STD-AC6
    qs = [{"name": "env", "text": "Which?", "kind": "choice", "choices": ["staging", "prod"], "required": True,
           "default": "staging", "answered": False},
          {"name": "note", "text": "Any note?", "kind": "text", "choices": [], "required": False, "default": None,
           "answered": False},
          {"name": "done", "text": "Done?", "kind": "text", "choices": [], "required": True, "default": None,
           "answered": True}]
    p = payload(kind="input", reason="input", decisions=["proceed", "stop"], questions=qs)
    doc = made(status_row(gate(kind="input")), interrupt(p), [started(), exited(3, "paused")])
    assert doc["pause"]["questions"] == [
        {"name": "env", "text": "Which?", "choices": ["staging", "prod"], "default": "staging", "required": True},
        {"name": "note", "text": "Any note?", "choices": [], "default": None, "required": False}]


def test_std_ac6_an_approval_has_no_blocker_tool_access_guard_or_question_key() -> None:  # STD-AC6
    p = payload(kind="approval", reason="approval")
    doc = made(status_row(gate(kind="approval")), interrupt(p), [started(), exited(3, "paused")])
    assert doc["pause"]["kind"] == "approval"
    assert not {"tool_access", "guard", "questions"} & set(doc["pause"])
    assert doc["pause"].get("blockers", []) == [] and doc["left_out"] == {}


# -- STD-AC7: the attempt, its check and its judgement ------------------------------------------------------------


def attempt_records(unit: str = "review", n: int = 1, item: str | None = None, **check: Any) -> list[dict[str, Any]]:
    return [rec("attempt_start", 10 + n, unit=unit, item=item, attempt=n, session_key=f"{unit}.{n}.step",
                session_kind="step"),
            rec("check", 20 + n, unit=unit, item=item, attempt=n, result="FAIL", environmental=False,
                evidence="x", **check)]


def judged(unit: str = "review", n: int = 1, item: str | None = None, statuses: list[Any] | None = None,
           **more: Any) -> dict[str, Any]:
    rows = statuses or [{"n": 1, "id": "c1", "status": "MET"}]
    return rec("judgement", 30 + n, unit=unit, item=item, attempt=n, statuses=rows, blockers=[],
               **{"confidence": 0.8, "confidence_source": "judge", "guard": "ok", **more})


def test_std_ac7_an_infrastructure_failure_after_a_judged_attempt_gives_attempt_2_with_nothing_else() -> None:  # STD-AC7
    recs = [started(), *attempt_records(n=1), judged(n=1),
            rec("attempt_start", 50, unit="review", attempt=2, session_key="review.2.step", session_kind="step"),
            exited(5, "infrastructure")]
    doc = made(status_row(state="stopped"), stopped_snap(), recs)
    assert doc["unit"] == "review"
    assert doc["attempt"]["number"] == 2
    assert doc["attempt"]["check"] is None and doc["attempt"]["judge"] is None


def test_std_ac7_a_failed_check_after_a_command_gives_its_ids_clipped_evidence_and_the_logs_command(
        tmp_path: Path) -> None:  # STD-AC7
    folder = run_dir(tmp_path, "demo", "T-1") / "checks" / "review" / "1"
    folder.mkdir(parents=True)
    (folder / "pytest.out").write_text("output")
    recs = [started(), *attempt_records(failed=["c1", "c2"]), judged(statuses=[
        {"n": 1, "id": "c1", "status": "MET"}, {"n": 2, "id": "c2", "status": "UNMET"},
        {"n": 3, "id": None, "status": "UNVERIFIABLE"}])]
    recs[2]["evidence"] = "e" * 300
    doc = made(status_row(state="stopped"), stopped_snap(), [*recs, exited(5, "retry_budget")], root=tmp_path)
    chk = doc["attempt"]["check"]
    assert chk["result"] == "FAIL" and chk["environmental"] is False and chk["failed"] == ["c1", "c2"]
    assert chk["evidence"] == "e" * 199 + "…"
    assert chk["output"] == "tempergraph logs demo/T-1 --kind check --session review.1"
    assert doc["attempt"]["judge"] == {"met": 1, "total": 3, "not_applicable": 0, "unmet": [
        {"id": "c2", "status": "UNMET"}, {"id": 3, "status": "UNVERIFIABLE"}]}


def test_std_ac7_a_check_that_ran_no_command_has_no_output_command(tmp_path: Path) -> None:  # STD-AC7
    doc = made(status_row(state="stopped"), stopped_snap(), [started(), *attempt_records(failed=["c1"]), exited(5, "x")],
               root=tmp_path)
    assert doc["attempt"]["check"]["output"] is None and doc["attempt"]["check"]["failed"] == ["c1"]


def test_std_ac7_a_spent_retry_budget_after_a_judged_attempt_keeps_the_judgement() -> None:  # STD-AC7
    recs = [started(), *attempt_records(), judged(), exited(5, "retry_budget")]
    doc = made(status_row(state="stopped"), stopped_snap(), recs)
    assert doc["attempt"]["judge"] == {"met": 1, "total": 1, "not_applicable": 0, "unmet": []}


def test_std_ac7_a_criterion_graded_na_is_not_unmet_and_is_counted_apart_in_both_forms() -> None:  # STD-AC7, AC 3
    statuses = [{"n": 1, "id": "c1", "status": "MET"}, {"n": 2, "id": "c2", "status": "N/A"},
                {"n": 3, "id": "c3", "status": "N/A"}, {"n": 4, "id": "c4", "status": "UNMET"}]
    recs = [started(), *attempt_records(), judged(statuses=statuses), exited(5, "retry_budget")]
    doc = made(status_row(state="stopped"), stopped_snap(), recs)
    judge_ = doc["attempt"]["judge"]
    assert judge_["unmet"] == [{"id": "c4", "status": "UNMET"}] and judge_["not_applicable"] == 2
    text = stop_document.to_text(doc)
    assert "c2" not in text and "c3" not in text and "2 not applicable" in text
    assert json.loads(stop_document.to_json(doc))["attempt"]["judge"]["not_applicable"] == 2


def test_std_ac4_a_stopped_thread_names_the_unit_its_checkpoint_recorded_not_the_last_record_s() -> None:  # STD-AC4
    recs = [started(), rec("attempt_start", 2, unit="b", attempt=1, session_key="b.1.step", session_kind="step")]
    doc = made(status_row(state="stopped"), stopped_snap("a"), recs)
    assert doc["unit"] == "a" and doc["item"] is None


def test_std_ac4_a_stopped_thread_with_no_stop_falls_back_to_the_last_unit_of_the_path() -> None:  # STD-AC4
    snap = Snapshot(exists=True, values={"run": {"path": {"units": ["a", "b"]}}})
    doc = made(status_row(state="stopped"), snap, [started()])
    assert doc["unit"] == "b"


def test_std_ac4_a_stopped_thread_with_neither_stop_nor_path_has_no_unit_whatever_the_log_holds() -> None:  # STD-AC4
    recs = [started(), rec("attempt_start", 2, unit="b", attempt=1, session_key="b.1.step", session_kind="step")]
    doc = made(status_row(state="stopped"), None, recs)
    assert doc["unit"] is None


# -- STD-AC14: which attempt ---------------------------------------------------------------------------------------


def test_std_ac14_a_map_paused_at_its_item_i2_gives_the_newest_attempt_of_i2_though_i1_ran_later() -> None:  # STD-AC14
    recs = [started(),
            rec("attempt_start", 2, unit="review", item="i2", attempt=1, session_key="review.i2.1.step",
                session_kind="step"),
            rec("attempt_start", 3, unit="review", item="i2", attempt=2, session_key="review.i2.2.step",
                session_kind="step"),
            rec("attempt_start", 4, unit="review", item="i1", attempt=1, session_key="review.i1.1.step",
                session_kind="step"),
            rec("attempt_start", 5, unit="review", item="i1", attempt=2, session_key="review.i1.2.step",
                session_kind="step"),
            exited(3, "paused")]
    doc = made(status_row(gate("review.i2", item="i2")), interrupt(payload(item="i2"), "review.i2"), recs)
    assert doc["item"] == "i2" and doc["attempt"]["number"] == 2


def contest_records(winner: int | None) -> list[dict[str, Any]]:
    out = [started(), rec("unit_entered", 2, unit="pick", visit=1, entered_from="start")]
    for n, slot in enumerate(("s1", "s2"), 1):
        out.append(rec("attempt_start", 2 + n, unit="pick", item=slot, attempt=n + 3,
                       session_key=f"pick.{slot}.{n + 3}.step", session_kind="step"))
    out.append(rec("contest", 9, unit="pick", visit=1, attempt=1, winner=winner, slots=[
        {"slot": 1, "name": "s1", "attempt": 4, "verdict": "RETRY", "keys": {}},
        {"slot": 2, "name": "s2", "attempt": 5, "verdict": "PROCEED", "keys": {}}]))
    out.append(exited(3, "paused"))
    return out


def test_std_ac14_a_contest_gives_the_slot_its_pick_kept_and_the_first_slot_when_it_kept_none() -> None:  # STD-AC14
    from .test_contest_run import contest_spec

    spec = contest_spec(slots=2, then=False)
    row = status_row(gate("pick"))
    second = made(row, interrupt(payload(unit="pick"), "pick"), contest_records(2), spec=spec)
    assert second["attempt"]["number"] == 5
    none_kept = made(row, interrupt(payload(unit="pick"), "pick"), contest_records(None), spec=spec)
    assert none_kept["attempt"]["number"] == 4


def test_std_ac14_a_pause_inside_a_child_gives_the_newest_attempt_of_the_childs_unit_by_its_records() -> None:  # STD-AC14
    child = {"child": "setup"}
    recs = [started(),
            rec("attempt_start", 2, unit="survey", attempt=1, session_key="setup/survey.1.step", session_kind="step",
                **child),
            rec("attempt_start", 3, unit="survey", attempt=2, session_key="setup/survey.2.step", session_kind="step",
                **child),
            rec("attempt_start", 4, unit="review", attempt=7, session_key="review.7.step", session_kind="step"),
            exited(3, "paused")]
    doc = made(status_row(gate("setup/survey")), interrupt(payload(unit="setup/survey"), "setup/survey"), recs)
    assert doc["unit"] == "setup/survey" and doc["attempt"]["number"] == 2



# -- STD-AC15: the check of a gate that has no attempt ----------------------------------------------------------


def test_std_ac15_a_real_pause_at_a_gate_with_no_step_gives_that_gates_check(repo: Path) -> None:  # STD-AC15
    from .test_run import MET, with_outcome_spec

    spec = with_outcome_spec("person")
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("MET", "MET")), judge(MET)])
    assert go(repo, ex, spec, task="O-1").exit_code is ExitCode.PAUSED
    doc = stop_document.fit(build(state_root_path(repo), spec, "demo/O-1", now=NOW))
    assert doc["state"] == "paused" and doc["unit"] and doc["attempt"] is not None, doc
    assert doc["attempt"]["number"] is None and doc["attempt"]["judge"] is None
    assert doc["attempt"]["check"]["result"] == "PASS" and doc["attempt"]["check"]["output"] is None
    text = stop_document.to_text(doc)
    assert "attempt: not recorded" in text and "check: PASS" in text and "nothing was judged" in text


def test_std_ac15_a_failed_check_of_a_gate_with_no_attempt_gives_its_ids_and_no_check_gives_none() -> None:  # STD-AC15
    recs = [started(), rec("unit_entered", 2, unit="review", visit=1),
            rec("check", 3, unit="review", result="PASS", failed=[]),
            rec("unit_entered", 4, unit="review", visit=2),
            rec("check", 5, unit="review", result="FAIL", environmental=True, failed=["c1", "c2"], evidence="c1: no"),
            rec("pause", 6, unit="review", pause_kind="escalation", reason="environmental"), exited(3, "escalation")]
    doc = made(status_row(gate()), recs=recs)
    assert doc["attempt"] == {"number": None, "judge": None, "gate": None, "repeat_cause": None, "earlier": [],
                              "check": {"result": "FAIL", "environmental": True, "failed": ["c1", "c2"],
                                        "evidence": "c1: no", "output": None}}
    assert "failed criteria:\n  c1\n  c2" in stop_document.to_text(doc)
    bare = [started(), rec("unit_entered", 2, unit="review", visit=1), exited(3, "escalation")]
    assert made(status_row(gate()), recs=bare)["attempt"] is None


def commands_of(*states: str) -> dict[str, Any]:
    return {"commands": [{"state": s, "prefix": "git log", "cwd": ".", "at_base": False} for s in states],
            "command_count": len(states), "command_digest": "d" * 64}


def test_std_ac20_a_real_pause_after_a_check_with_a_run_and_a_reused_command_counts_them(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # STD-AC20, AC 5
    from .test_check_record_commands import LOG, PLAN_ENV, call, flow

    monkeypatch.setenv(PLAN_ENV, json.dumps([call(LOG, reuse=True), call(LOG, reuse=True)]))
    spec = flow()
    ex = standin("claude", steps=[DRAFT] * 3, judges=[judge(verdict_block("UNVERIFIABLE"))] * 3)
    assert go(repo, ex, spec, task="C-1").exit_code is ExitCode.PAUSED
    doc = stop_document.fit(build(state_root_path(repo), spec, "demo/C-1", now=NOW))
    assert doc["attempt"]["check"]["commands"] == {"count": 2, "run": 1, "reused": 1, "killed": 0, "not_started": 0}
    assert "commands: 2 (1 run, 1 reused)" in stop_document.to_text(doc)


def test_std_ac20_a_check_record_with_no_commands_gives_no_commands_key_and_no_line() -> None:  # STD-AC20, AC 5
    recs = [started(), *attempt_records(failed=["c1"]), exited(5, "x")]
    doc = made(status_row(state="stopped"), stopped_snap(), recs)
    assert "commands" not in doc["attempt"]["check"]
    assert "commands:" not in stop_document.to_text(doc)


def test_std_ac20_a_gate_with_no_attempt_counts_the_reused_command_of_its_check_record() -> None:  # STD-AC20, AC 5
    recs = [started(), rec("unit_entered", 2, unit="review", visit=1),
            rec("check", 3, unit="review", result="PASS", failed=[], **commands_of("run", "reused", "killed")),
            rec("pause", 4, unit="review", pause_kind="escalation", reason="x"), exited(3, "escalation")]
    doc = made(status_row(gate()), recs=recs)
    assert doc["attempt"]["check"]["commands"] == {"count": 3, "run": 1, "reused": 1, "killed": 1, "not_started": 0}
    assert "commands: 3 (1 run, 1 reused, 1 killed)" in stop_document.to_text(doc)


# -- STD-AC8: cost and what is not recorded -------------------------------------------------------------------------


def test_std_ac8_cost_holds_the_reported_and_estimated_figures_and_the_incomplete_flag_of_the_row() -> None:  # STD-AC8
    row = status_row(state="stopped", cost={"reported": 0.42, "estimated": 0.5, "incomplete": True,
                                            "counters": {"sessions": 5}})
    doc = made(row, None, [started(), exited(4, "person")])
    assert doc["cost"] == {"reported": 0.42, "estimated": 0.5, "incomplete": True, "sessions": 5}


def test_std_ac8_a_row_with_no_cost_figure_and_no_exit_record_shows_none_and_never_zero() -> None:  # STD-AC8
    row = status_row(state="stopped", cost={"reported": None, "estimated": None, "incomplete": False})
    doc = made(row, None, [started()])
    assert doc["cost"]["reported"] is None and doc["cost"]["estimated"] is None
    assert doc["exit_code"] is None and doc["exit_reason"] is None
    bare = made(status_row(state="stopped"), None, [started()])
    assert bare["cost"] == {"reported": None, "estimated": None, "incomplete": None, "sessions": None}


def test_std_ac8_a_real_run_gives_the_cost_of_its_status_row(repo: Path) -> None:  # STD-AC8
    from tempergraph.durability.status import row

    assert go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])).exit_code == 0
    expected = row(state_root_path(repo), two_step(), "demo/T-1")["cost"]
    assert doc_of(repo)["cost"]["reported"] == expected["reported"]


# -- STD-AC10: scrubbed and clipped ---------------------------------------------------------------------------------


def test_std_ac10_a_canary_in_a_blocker_a_question_and_an_evidence_line_is_in_no_part_of_the_model() -> None:  # STD-AC10
    finding = {"criterion": "c1", "problem": f"leaked {CANARY}", "fix": f"rotate {CANARY}"}
    ask = {"name": "q", "text": f"token {CANARY}?", "kind": "text", "choices": [CANARY], "required": True,
           "default": CANARY, "answered": False}
    p = payload(kind="input", blockers=[finding], questions=[ask])
    recs = [started(), *attempt_records(), exited(3, "paused")]
    recs[2]["evidence"] = f"saw {CANARY}"
    doc = made(status_row(gate(kind="input")), interrupt(p), recs)
    dump = json.dumps(doc, ensure_ascii=False)
    assert CANARY not in dump and "CANARY0123456789" not in dump
    assert doc["pause"]["blockers"] and doc["attempt"]["check"]["evidence"]


def test_std_ac10_a_500_character_question_is_its_first_199_characters_and_an_ellipsis() -> None:  # STD-AC10
    ask = {"name": "q", "text": "q" * 500, "kind": "text", "choices": [], "required": True, "default": None,
           "answered": False}
    doc = made(status_row(gate(kind="input")), interrupt(payload(kind="input", questions=[ask])),
               [started(), exited(3, "paused")])
    assert doc["pause"]["questions"][0]["text"] == "q" * 199 + "…"


def test_std_ac10_a_300_character_resume_command_is_whole() -> None:  # STD-AC10
    command = "tempergraph resume demo T-1 --decision proceed --reason other # " + "x" * 240
    assert len(command) > 300 - 1
    doc = made(status_row(gate(resume=command)), interrupt(payload(resume=command)), [started(), exited(3, "paused")])
    assert doc["resume"] == [command]


def test_the_builder_module_has_the_functions_the_verb_uses() -> None:
    assert callable(stop_document.build) and callable(stop_document.assemble)
    assert callable(stop_document.fit) and callable(stop_document.to_text) and callable(stop_document.to_json)


# -- STD-AC11, STD-AC12, STD-AC13, STD-AC9: the two forms and the size bound ---------------------------------------

BOUND = 4000
ESCALATION_REASONS = ["judge_unresolved", "environmental", "outside_call", "same_session", "usage_limit",
                      "retry_budget", "loop_budget", "repeated", "command_killed", "infrastructure"]


def text_of(model: dict[str, Any]) -> str:
    return stop_document.to_text(stop_document.fit(model))


def long_findings(n: int, size: int) -> list[dict[str, Any]]:
    return [{"criterion": f"c{i}", "place": f"f{i}.py:1", "problem": "p" * size, "fix": "f" * size} for i in range(n)]


def long_questions(n: int, size: int) -> list[dict[str, Any]]:
    return [{"name": f"q{i}", "text": "t" * size, "kind": "choice", "choices": ["a" * size, "b" * size],
             "required": True, "default": "a" * size, "answered": False} for i in range(n)]


def paused(p: dict[str, Any], kind: str = "escalation") -> dict[str, Any]:
    return made(status_row(gate(kind=kind)), interrupt(p), [started(), exited(3, "paused")])


def test_std_ac11_a_pause_of_each_escalation_reason_fits_4000_characters_also_with_20_long_blockers() -> None:  # STD-AC11
    for reason in ESCALATION_REASONS:
        for p in (payload(reason=reason), payload(reason=reason, blockers=long_findings(20, 1000)),
                  payload(reason=reason, blockers=long_findings(20, 1000), blockers_left_out=5,
                          tool_access=[{"name": "Read", "class": "outside_workspace", "path_class": "outside"}] * 20)):
            assert len(text_of(paused(p))) <= BOUND, reason


def test_std_ac11_a_budget_an_approval_an_event_wait_and_a_breakpoint_fit_4000_characters() -> None:  # STD-AC11
    for kind in ("budget", "approval", "event", "breakpoint"):
        p = payload(kind=kind, reason=kind, blockers=long_findings(20, 1000))
        assert len(text_of(paused(p, kind))) <= BOUND, kind


def test_std_ac11_an_ask_of_20_questions_of_500_characters_fits_4000_characters() -> None:  # STD-AC11
    p = payload(kind="input", reason="input", decisions=["proceed", "stop"], questions=long_questions(20, 500))
    assert len(text_of(paused(p, "input"))) <= BOUND


def stopped_doc(reason: str, code: int, state: str = "stopped", **row: Any) -> dict[str, Any]:
    recs = [started(), *attempt_records(failed=[f"c{i}" for i in range(300)]),
            judged(statuses=[{"n": i, "id": f"c{i}", "status": "UNMET"} for i in range(300)]), exited(code, reason)]
    recs[2]["evidence"] = "e" * 1000
    return made(status_row(state=state, cost={"reported": 1.5, "estimated": 2.0, "incomplete": False}, **row),
                stopped_snap() if state == "stopped" else None, recs)


def test_std_ac12_a_thread_stopped_on_each_stop_kind_fits_4000_characters() -> None:  # STD-AC12
    cases = [("person", 4, "stopped"), ("retry_budget", 5, "stopped"), ("loop_budget", 5, "stopped"),
             ("infrastructure", 5, "stopped"), ("attempt_cap", 5, "stopped"), ("cost_cap", 5, "stopped"),
             ("stopped_by_request", 4, "unfinished"), ("paused", 0, "finished")]
    for reason, code, state in cases:
        extra = {"next": ["review"], "resume": "tempergraph resume demo T-1"} if state == "unfinished" else {}
        assert len(text_of(stopped_doc(reason, code, state, **extra))) <= BOUND, reason


def worst_case(reason: str, code: int, state: str, **row: Any) -> dict[str, Any]:
    """STD-AC12: the stopped document built from records: 12 charged budgets of 200-character causes, seven units that
    ran a session, four attempts of `review` (two listed before the newest, one counted), six last records of 200
    characters, over the 300 failed criteria of the newest attempt."""
    failed = [f"c{i}" for i in range(300)]
    recs = [started()]
    for i in range(12):
        recs.append(rec("budget", 100 + i, unit=f"u{i}", counter="retries", used=3, limit=3, cause="retry_budget" * 30))
    for i in range(6):
        unit = f"x{i}"
        recs += attempt_records(unit=unit, failed=failed[:5])
        recs.append(rec("agent_run", 150 + i, unit=unit, session_key=f"{unit}.1.step",
                        usage={"reported_cost_usd": 1.0 + i}, tools=[]))
    for n in (1, 2, 3):
        recs += attempt_records(n=n, failed=failed)
        recs.append(rec("gate", 40 + n, unit="review", attempt=n, verdict="RETRY"))
    recs += attempt_records(n=4, failed=failed)
    recs.append(judged(n=4, statuses=[{"n": i, "id": f"c{i}", "status": "UNMET"} for i in range(300)]))
    for i in range(6):
        recs.append(rec("pause", 200 + i, unit="review", pause_kind="budget", resume="r" * 300))
    recs.append(exited(code, reason))
    return made(status_row(state=state, cost={"reported": 1.5, "estimated": 2.0, "incomplete": False}, **row),
                stopped_snap() if state == "stopped" else None, recs)


def test_std_ac12_the_worst_case_of_each_stop_kind_with_the_run_facts_fits_4000_characters() -> None:  # STD-AC12, AC 5
    cases = [("person", 4, "stopped"), ("retry_budget", 5, "stopped"), ("loop_budget", 5, "stopped"),
             ("infrastructure", 5, "stopped"), ("attempt_cap", 5, "stopped"), ("cost_cap", 5, "stopped"),
             ("stopped_by_request", 4, "unfinished"), ("paused", 0, "finished")]
    for reason, code, state in cases:
        extra = {"next": ["review"], "resume": "tempergraph resume demo T-1"} if state == "unfinished" else {}
        fitted = stop_document.fit(worst_case(reason, code, state, **extra))
        assert len(stop_document.to_text(fitted)) <= BOUND, reason
        check_same_facts(worst_case(reason, code, state, **extra))


def test_std_ac13_the_new_lists_are_counted_and_left_out_from_their_end_events_first_among_equals() -> None:  # STD-AC13
    model = worst_case("retry_budget", 5, "stopped")
    assert (len(model["budgets"]), len(model["units"]), len(model["events"]), len(model["attempt"]["earlier"])) == (
        12, 4, 6, 2) and model["left_out"] == {"earlier": 1, "units": 3}  # `assemble` read them from the records
    fitted = stop_document.fit(model)
    out = fitted["left_out"]
    assert out.get("events", 0) >= 1 and out["events"] + len(fitted["events"]) == 6
    assert out.get("budgets", 0) + len(fitted["budgets"]) == 12
    assert out.get("earlier", 0) + len(fitted["attempt"]["earlier"]) == 2 + 1  # 1 older one counted by `assemble`
    assert out.get("units", 0) + len(fitted["units"]) == 4 + 3
    assert fitted["events"] == model["events"][: len(fitted["events"])]  # left out from the end
    assert fitted["budgets"] == model["budgets"][: len(fitted["budgets"])]
    last = stop_document.to_text(fitted).splitlines()[-1]
    for name, n in out.items():
        assert f"{name} {n}" in last
    assert json.loads(stop_document.to_json(fitted))["schema_version"] == 1  # STD-AC9
    assert stop_document.fit(fitted) == fitted


def test_std_ac13_lists_of_equal_size_are_left_out_in_the_order_of_std_b21_events_first() -> None:  # STD-AC13
    """STD-B21 names budgets, earlier, units, events (after the six old ones); among lists of equal size the one named
    last loses an item first, so with all four equal the counts fall in the order events, units, earlier, budgets."""
    size = 300

    def sized(name: str, make: Any) -> Any:
        return make(size - len(stop_document._item(name, make(0))))

    def many(name: str, make: Any) -> list[Any]:
        return [sized(name, make) for _ in range(5)]

    model = {"thread_id": "demo/T-1", "workflow": "demo", "state": "stopped", "unit": "review",
             "attempt": {"number": 1, "check": None, "judge": None, "gate": None, "repeat_cause": None,
                         "earlier": many("earlier", lambda p: {"number": 1, "check": "FAIL", "failed": ["f" * p],
                                                               "met": 1, "total": 2, "gate": "RETRY"})},
             "budgets": many("budgets", lambda p: {"name": "b", "used": 1, "limit": 1, "cause": "c" * p}),
             "units": many("units", lambda p: {"name": "u" + "x" * p, "figure": 1, "completeness": "complete"}),
             "events": many("events", lambda p: "e" * p), "events_command": "tempergraph events demo/T-1 --since 1",
             "left_out": {}}
    assert len(stop_document.to_text(model)) > BOUND
    out = stop_document.fit(model)["left_out"]
    assert out["events"] >= out["units"] >= out["earlier"] >= out["budgets"] and out["events"] - out["budgets"] <= 1
    assert stop_document.COUNTED[-4:] == ("budgets", "earlier", "units", "events")
    last = stop_document.to_text(stop_document.fit(model)).splitlines()[-1]
    assert last.index("budgets") < last.index("earlier") < last.index("units") < last.index("events")


def test_std_ac12_a_lost_runner_fits_4000_characters() -> None:  # STD-AC12
    recs = [started(), *attempt_records(failed=[f"c{i}" for i in range(400)])]
    doc = made(status_row(state="unfinished", next=["review"], resume="tempergraph resume demo T-1"), None, recs)
    assert doc["runner_lost"] is True and len(text_of(doc)) <= BOUND


def test_std_ac13_25_blockers_of_which_the_gate_lists_20_count_every_item_shown_or_left_out() -> None:  # STD-AC13
    model = stop_document.fit(paused(payload(blockers=long_findings(20, 1000), blockers_left_out=5)))
    shown = len(model["pause"]["blockers"])
    assert 0 < shown < 20 and model["left_out"]["blockers"] + shown == 25
    last = stop_document.to_text(model).splitlines()[-1]
    assert f"blockers {model['left_out']['blockers']}" in last and last.startswith("left out")


def test_std_ac13_20_questions_of_500_characters_count_every_item_shown_or_left_out() -> None:  # STD-AC13
    p = payload(kind="input", reason="input", decisions=["proceed", "stop"], questions=long_questions(20, 500))
    model = stop_document.fit(paused(p, "input"))
    shown = len(model["pause"]["questions"])
    assert 0 < shown < 20 and model["left_out"]["questions"] + shown == 20
    assert f"questions {model['left_out']['questions']}" in stop_document.to_text(model).splitlines()[-1]


def test_std_ac13_blockers_and_tool_access_of_equal_size_are_left_out_in_turn_tool_access_first() -> None:  # STD-AC13
    blockers = [{"criterion": "c", "problem": "p" * 170} for _ in range(12)]
    access = [{"name": "N" * 150, "class": "outside_workspace"} for _ in range(12)]
    model = stop_document.fit(paused(payload(blockers=blockers, tool_access=access)))
    out = model["left_out"]
    assert out.get("tool_access", 0) >= 1 and out.get("blockers", 0) >= 1
    assert abs(out["tool_access"] - out["blockers"]) <= 1  # in turn, whichever list then takes most characters
    assert len(stop_document.to_text(model)) <= BOUND


def test_std_ac13_a_document_that_fits_has_no_left_out_entry_and_no_last_line() -> None:  # STD-AC13
    model = stop_document.fit(paused(payload(blockers=FINDINGS)))
    text = stop_document.to_text(model)
    assert model["left_out"] == {} and not any(line.startswith("left out") for line in text.splitlines())
    assert len(text) < 1500


def test_std_ac13_fitting_twice_changes_nothing() -> None:  # STD-AC13
    once = stop_document.fit(paused(payload(blockers=long_findings(20, 1000))))
    assert stop_document.fit(once) == once


def test_std_ac9_the_json_of_a_pause_with_blockers_holds_every_fact_of_the_text_and_no_other() -> None:  # STD-AC9
    p = payload(blockers=FINDINGS, blockers_left_out=3,
                tool_access=[{"name": "Read", "class": "outside_workspace", "path_class": "outside"}],
                guard={"reason": "outside_call", "tool": "Bash", "subagent": False})
    check_same_facts(paused(p))


def test_std_ac9_the_json_of_an_ask_holds_every_fact_of_the_text_and_no_other() -> None:  # STD-AC9
    qs = [{"name": "env", "text": "Which?", "kind": "choice", "choices": ["staging", "prod"], "required": True,
           "default": "staging", "answered": False},
          {"name": "note", "text": "Any note?", "kind": "text", "choices": [], "required": False, "default": None,
           "answered": False}]
    model = paused(payload(kind="input", reason="input", decisions=["proceed", "stop"], questions=qs), "input")
    check_same_facts(model)
    text = stop_document.to_text(stop_document.fit(model))
    for needle in ("env", "Which?", "staging", "prod", "note", "Any note?", "required", "optional"):
        assert needle in text


def test_std_ac9_the_json_of_a_cut_document_holds_the_same_left_out_counts_as_the_text() -> None:  # STD-AC9
    check_same_facts(paused(payload(blockers=long_findings(20, 1000), blockers_left_out=5)))


def check_same_facts(model: dict[str, Any]) -> None:
    fitted = stop_document.fit(model)
    text = stop_document.to_text(fitted)
    doc = json.loads(stop_document.to_json(fitted))
    assert next(iter(doc)) == "schema_version" and doc["schema_version"] == SCHEMA["stop"]
    assert {k: v for k, v in doc.items() if k != "schema_version"} == fitted
    leaves: list[Any] = []

    def walk(v: Any) -> None:
        if isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif v is not None and not isinstance(v, bool):
            leaves.append(v)

    walk({k: v for k, v in doc.items() if k != "schema_version"})
    for leaf in leaves:
        assert str(leaf) in text, leaf
    for name, n in doc["left_out"].items():
        assert f"{name} {n}" in text.splitlines()[-1]


UNVERIFIABLE_ROWS = [{"n": 1, "id": "c1", "status": "MET"}, {"n": 2, "id": "c2", "status": "UNVERIFIABLE"}]


def gap_doc(**more: Any) -> dict[str, Any]:
    recs = [started(), *attempt_records(), judged(statuses=UNVERIFIABLE_ROWS, **more), exited(5, "retry_budget")]
    return made(status_row(state="stopped"), stopped_snap(), recs)


def test_std_ac17_a_flagged_judgement_gives_the_clipped_statement_beside_the_unmet_criterion() -> None:  # STD-AC17, AC 4
    doc = gap_doc(gap=True, gap_statement=f"{CANARY} out of reach " + "y" * 400)
    judge_block = doc["attempt"]["judge"]
    assert judge_block["unmet"] == [{"id": "c2", "status": "UNVERIFIABLE"}]
    statement = judge_block["gap_statement"]
    assert len(statement) == 200 and statement.endswith("…") and "CANARY" not in statement
    check_same_facts(doc)
    assert f"gap statement: {statement}" in stop_document.to_text(doc)


def test_std_ac17_a_flag_with_no_recorded_statement_reads_not_recorded() -> None:  # STD-AC17, AC 4
    doc = gap_doc(gap=True)
    assert doc["attempt"]["judge"]["gap_statement"] is None
    assert "gap statement: not recorded" in stop_document.to_text(doc)
    check_same_facts(doc)


@pytest.mark.parametrize("more", [{"gap": False, "gap_statement": "left over"}, {},
                                  {"gap": True, "confidence_source": "engine_placeholder", "gap_statement": "x"}])
def test_std_ac17_no_flag_or_an_unread_judgement_gives_no_statement_key(more: dict[str, Any]) -> None:  # STD-AC17, AC 4
    doc = gap_doc(**more)
    assert "gap_statement" not in doc["attempt"]["judge"]
    assert "gap statement" not in stop_document.to_text(doc)


def test_std_ac17_a_real_pause_on_an_unverifiable_blocker_names_the_statement(repo: Path) -> None:  # STD-AC17, AC 4
    text = verdict_block("UNVERIFIABLE").replace('"gap": false', '"gap": true').replace(
        '"confidence": 0.8', f'"confidence": 0.8, "summary": "could not open the registry {CANARY}"')
    assert '"gap": true' in text and "registry" in text
    ex = standin("claude", steps=[DRAFT, DRAFT], judges=[judge(text), judge(text)])
    out = go(repo, ex, two_step())
    assert out.exit_code is ExitCode.PAUSED, out.message
    doc = doc_of(repo)
    statement = doc["attempt"]["judge"]["gap_statement"]
    assert statement.startswith("could not open the registry") and "CANARY" not in statement
    assert doc["attempt"]["judge"]["unmet"]


def test_std_ac9_a_running_thread_has_a_one_line_text_and_a_json_of_four_keys() -> None:  # STD-AC9
    model = {"thread_id": "demo/T-1", "workflow": "demo", "state": "running"}
    assert stop_document.to_text(stop_document.fit(model)).count("\n") <= 1
    assert list(json.loads(stop_document.to_json(model))) == ["schema_version", "thread_id", "workflow", "state"]


def test_std_ac9_a_fact_that_is_not_recorded_reads_not_recorded_and_an_attempt_without_records_says_so() -> None:  # STD-AC9
    recs = [started(), rec("attempt_start", 5, unit="review", attempt=2, session_key="review.2.step",
                           session_kind="step")]
    text = stop_document.to_text(stop_document.fit(made(status_row(state="stopped"), stopped_snap(), recs)))
    assert "not recorded" in text and "no check recorded" in text and "nothing was judged" in text


# -- the run facts and the attempt history, from hand-built records (AC 1, AC 2) -----------------------------------


def counters_snap(**counters: Any) -> Snapshot:
    return Snapshot(exists=True, values={"counters": counters, "run": {"stopped": {"unit": "review"}}})


def budget_rec(seq: int, unit: str, counter: str, used: int, limit: int, cause: str) -> dict[str, Any]:
    return rec("budget", seq, unit=unit, counter=counter, used=used, limit=limit, cause=cause)


def stopped(snap: Snapshot | None = None, recs: list[dict[str, Any]] | None = None, **row: Any) -> dict[str, Any]:
    return made(status_row(state="stopped", **row), snap or stopped_snap(), [started(), *(recs or []), exited(5, "x")])


def test_std_ac8_budgets_name_each_counter_once_with_used_limit_and_cause_in_the_order_of_the_units() -> None:  # SDR-AC1
    snap = counters_snap(review={"retries": 2, "loops": {"draft": 1}}, draft={"retries": 1})
    recs = [budget_rec(5, "review", "retries", 2, 2, "retry_budget"), budget_rec(6, "review", "loops:draft", 1, 1, "loop_budget"),
            budget_rec(7, "review", "command_killed", 1, 3, "command_killed")]
    doc = stopped(snap, recs)
    assert doc["budgets"] == [
        {"name": "draft.retries", "used": 1, "limit": 2, "cause": None},  # no `budget` record: the cause is not recorded
        {"name": "review.retries", "used": 2, "limit": 2, "cause": "retry_budget"},
        {"name": "review.loops.draft", "used": 1, "limit": 1, "cause": "loop_budget"},
        {"name": "review.command_killed", "used": 1, "limit": 3, "cause": "command_killed"}]
    text = stop_document.to_text(doc)
    assert "review.retries: used 2 of 2, cause retry_budget" in text and "draft.retries: used 1 of 2, cause not recorded" in text
    check_same_facts(doc)


def test_std_ac8_a_counter_at_zero_and_a_thread_with_no_counter_give_no_budget() -> None:  # SDR-AC1
    assert stopped(counters_snap(draft={"retries": 0}))["budgets"] == []
    bare = stopped()
    assert bare["budgets"] == [] and "budgets: none charged" in stop_document.to_text(bare)


def six_units() -> Any:
    names = [f"u{i}" for i in range(1, 7)]
    return named(Workflow(order=names, units={n: step(f"Do {n} for {{request}}") for n in names},
                          issue_repository="acme/x", routing=Routing(description="Six steps in a row")))


def session_recs(unit: str, n: int, cost: float | None) -> list[dict[str, Any]]:
    key = f"{unit}.{n}.step"
    return [rec("attempt_start", 100 + n, unit=unit, attempt=n, session_key=key, session_kind="step"),
            rec("agent_run", 200 + n, unit=unit, attempt=n, session_key=key,
                usage={"reported_cost_usd": cost} if cost is not None else None)]


def test_std_ac8_units_hold_the_four_costliest_largest_first_equal_figures_in_declared_order() -> None:  # SDR-AC2
    figures = {"u1": 0.5, "u2": 0.1, "u3": 0.9, "u4": 0.1, "u5": 0.3}  # u6 ran no session
    recs = [r for i, (u, c) in enumerate(figures.items(), 1) for r in session_recs(u, i, c)]
    doc = made(status_row(state="stopped"), stopped_snap("u5"), [started(), *recs, exited(5, "x")], spec=six_units())
    assert doc["units"] == [{"name": "u3", "figure": 0.9, "completeness": "complete"},
                            {"name": "u1", "figure": 0.5, "completeness": "complete"},
                            {"name": "u5", "figure": 0.3, "completeness": "complete"},
                            {"name": "u2", "figure": 0.1, "completeness": "complete"}]
    assert doc["left_out"] == {"units": 1}
    text = stop_document.to_text(doc)
    assert "u3: 0.9 (complete)" in text and "u6" not in text and "units 1" in text.splitlines()[-1]
    check_same_facts(doc)


def test_std_ac8_an_unread_run_log_gives_units_run_events_and_the_command_as_not_recorded() -> None:  # SDR-AC2, SDR-AC3
    snap = counters_snap(draft={"retries": 1})
    doc = assemble(Path("/nonexistent-state-root"), two_step(), "demo/T-1", status_row(state="stopped", engine="1.2.3"),
                   snap, None, NOW)  # type: ignore[arg-type]
    assert doc["units"] is None and doc["events"] is None and doc["events_command"] is None
    assert doc["run"] == {"engine": "1.2.3", "segment": None, "last_seq": None}
    assert doc["budgets"][0]["name"] == "draft.retries" and doc["last_pause"] is None
    text = stop_document.to_text(doc)
    assert "units by cost: not recorded" in text and "last records: not recorded" in text
    check_same_facts(doc)


def test_std_ac8_the_session_count_is_the_status_rows_and_not_recorded_when_the_row_has_none() -> None:  # SDR-AC2
    assert stopped(cost={"counters": {"sessions": 5}})["cost"]["sessions"] == 5
    doc = stopped(cost={"reported": 1.0})
    assert doc["cost"]["sessions"] is None and "sessions not recorded" in stop_document.to_text(doc)


def test_std_ac8_run_holds_the_engine_of_the_row_the_newest_segment_and_the_newest_sequence_number() -> None:  # SDR-AC3
    recs = [rec("run_started", 1, segment=0), rec("run_started", 40, segment=2), exited(5, "x", seq=77)]
    doc = made(status_row(state="stopped", engine="9.8.7"), stopped_snap(), recs)
    assert doc["run"] == {"engine": "9.8.7", "segment": 2, "last_seq": 77}
    assert "run: engine 9.8.7, segment 2, last seq 77" in stop_document.to_text(doc)
    bare = made(status_row(state="stopped"), stopped_snap(), [])
    assert bare["run"] == {"engine": None, "segment": None, "last_seq": None}
    assert "run: engine not recorded, segment not recorded, last seq not recorded" in stop_document.to_text(bare)


def test_std_ac8_events_hold_the_last_six_narrated_records_newest_first_clipped_with_the_command_that_reads_on() -> None:  # SDR-AC4
    recs = [rec("unit_entered", 10 + i, unit="review", visit=i, entered_from="resume") for i in range(30)]
    recs.insert(5, rec("agent_run", 50, unit="review"))  # not a record of the detail document's last records
    recs.append(rec("stop_requested", 200, mode=f"{CANARY} " + "m" * 300))
    doc = made(status_row(state="stopped"), stopped_snap(), recs)
    assert len(doc["events"]) == 6 and doc["events"][1].startswith("39 ") and doc["events"][5].startswith("35 ")
    assert doc["events"][0].startswith("200 ") and len(doc["events"][0]) == 200 and doc["events"][0].endswith("…")
    assert "CANARY" not in doc["events"][0]
    assert doc["events_command"] == "tempergraph events demo/T-1 --since 34"
    text = stop_document.to_text(doc)
    assert "read on with: tempergraph events demo/T-1 --since 34" in text
    check_same_facts(doc)


def test_std_ac8_three_narrated_records_give_three_and_none_gives_no_command() -> None:  # SDR-AC4
    recs = [rec("unit_entered", 10 + i, unit="review", visit=i, entered_from="resume") for i in range(3)]
    doc = made(status_row(state="stopped"), stopped_snap(), recs)
    assert len(doc["events"]) == 3 and doc["events_command"] == "tempergraph events demo/T-1 --since 9"
    none = made(status_row(state="stopped"), stopped_snap(), [started()])
    assert none["events"] == [] and none["events_command"] is None
    assert "last records: none recorded" in stop_document.to_text(none)


def test_std_ac8_last_pause_pairs_a_decision_with_the_newest_earlier_pause_of_its_unit() -> None:  # SDR-AC5
    recs = [rec("pause", 2, unit="a", pause_kind="escalation", reason="environmental"),
            rec("pause", 3, unit="b", pause_kind="approval", reason="approval"),
            rec("human", 4, unit="a", decision="retry")]
    doc = stopped(recs=recs)
    assert doc["last_pause"] == {"unit": "a", "item": None, "kind": "escalation", "reason": "environmental"}
    assert "last answered pause: a, escalation, reason environmental" in stop_document.to_text(doc)
    check_same_facts(doc)


def test_std_ac8_last_pause_names_the_item_of_a_map_and_the_child_of_a_sub_workflow() -> None:  # SDR-AC5
    mapped = stopped(recs=[rec("pause", 2, unit="m", item="i2", pause_kind="escalation", reason="r"),
                           rec("human", 3, unit="m", decision="retry")])
    assert mapped["last_pause"]["unit"] == "m" and mapped["last_pause"]["item"] == "i2"
    assert "last answered pause: m item i2, escalation" in stop_document.to_text(mapped)
    nested = stopped(recs=[rec("pause", 2, unit="work", child="setup", pause_kind="approval", reason="approval"),
                           rec("human", 3, unit="work", child="setup", decision="proceed")])
    assert nested["last_pause"]["unit"] == "setup/work"


def test_std_ac8_a_thread_with_no_answered_pause_says_none_recorded_and_a_paused_one_holds_none() -> None:  # SDR-AC5
    unanswered = stopped(recs=[rec("pause", 2, unit="a", pause_kind="escalation", reason="r")])
    assert unanswered["last_pause"] is None
    assert "last answered pause: none recorded" in stop_document.to_text(unanswered)
    answered = [rec("pause", 2, unit="review", pause_kind="escalation", reason="r"), rec("human", 3, unit="review",
                                                                                         decision="retry"),
                rec("pause", 4, unit="review", pause_kind="escalation", reason="r")]
    paused_doc = made(status_row(gate()), recs=[started(), *answered, exited(3, "paused")])
    assert paused_doc["last_pause"] is None and "last answered pause" not in stop_document.to_text(paused_doc)


def visit_records(newest_gate: dict[str, Any] | None, newest_blockers: list[str] | None = None) -> list[dict[str, Any]]:
    """Four attempts of `review` in one visit: 1 whole, 2 ended before its check, 3 whole, 4 the newest."""
    def whole(n: int, failed: list[str], met: int, total: int, verdict: str, target: str = "review.step") -> list[Any]:
        rows = [{"n": i, "id": f"c{i}", "status": "MET" if i <= met else "UNMET"} for i in range(1, total + 1)]
        return [*attempt_records(n=n, failed=failed), judged(n=n, statuses=rows),
                rec("gate", 40 + n, unit="review", attempt=n, verdict=verdict, route_target=target)]

    newest = [*attempt_records(n=4, failed=["c9"]),
              rec("judgement", 34, unit="review", attempt=4, statuses=[{"n": 1, "id": "c1", "status": "UNMET"}],
                  blockers=newest_blockers or [], confidence=0.8, confidence_source="judge", guard="ok")]
    if newest_gate is not None:
        newest.append(rec("gate", 44, unit="review", attempt=4, **newest_gate))
    return [rec("unit_entered", 9, unit="review", visit=1, entered_from="resume"), *whole(1, ["c1"], 1, 2, "RETRY"),
            rec("attempt_start", 12, unit="review", attempt=2, session_key="review.2.step", session_kind="step"),
            *whole(3, ["c1"], 3, 5, "RETRY"), *newest]


def test_sdh_ac1_the_newest_attempt_gives_its_gate_verdict_its_route_target_and_its_repeat_cause() -> None:  # SDH-AC1
    doc = stopped(recs=visit_records({"verdict": "RETRY", "route_target": "review.step"}))
    assert doc["attempt"]["number"] == 4
    assert doc["attempt"]["gate"] == {"verdict": "RETRY", "route_target": "review"}
    assert doc["attempt"]["repeat_cause"] == "check:FAIL"
    text = stop_document.to_text(doc)
    assert "gate: RETRY -> review" in text and "repeat cause: check:FAIL" in text
    check_same_facts(doc)
    blocked = stopped(recs=visit_records({"verdict": "RETRY", "route_target": "review.step"}, ["c3", "c5"]))
    assert blocked["attempt"]["repeat_cause"] == "blocker:c3"


def test_sdh_ac1_an_escalated_gate_has_no_repeat_cause_and_no_gate_record_gives_no_verdict() -> None:  # SDH-AC1, SDH-AC2
    escalated = stopped(recs=visit_records({"verdict": "ESCALATE", "route_target": "human"}))
    assert escalated["attempt"]["gate"]["verdict"] == "ESCALATE" and escalated["attempt"]["repeat_cause"] is None
    bare = stopped(recs=visit_records(None))
    assert bare["attempt"]["gate"] is None and bare["attempt"]["repeat_cause"] is None
    assert "no gate verdict recorded" in stop_document.to_text(bare)
    check_same_facts(bare)


def test_sdh_ac2_the_two_attempts_before_the_newest_give_one_entry_each_and_the_older_one_is_counted() -> None:  # SDH-AC2
    doc = stopped(recs=visit_records({"verdict": "RETRY", "route_target": "review.step"}))
    assert doc["attempt"]["earlier"] == [
        {"number": 3, "check": "FAIL", "failed": ["c1"], "met": 3, "total": 5, "gate": "RETRY"},
        {"number": 2, "check": None, "failed": None, "met": None, "total": None, "gate": None}]
    assert doc["left_out"] == {"earlier": 1}
    text = stop_document.to_text(doc)
    assert "attempt 3: check FAIL, failed c1, 3 of 5 met, gate RETRY" in text
    assert "attempt 2: check not recorded, failed not recorded, judged not recorded, gate not recorded" in text
    assert "earlier 1" in text.splitlines()[-1]
    check_same_facts(doc)


# -- RCW: the sentence of a ruling and the continuation command ------------------------------------------------


def _by_state() -> dict[str, dict[str, Any]]:
    unfinished = {"next": ["review"], "resume": "tempergraph resume demo T-1"}
    return {
        "paused": made(status_row(gate()), recs=[started(), exited(3, "paused")]),
        "stopped": made(status_row(state="stopped"), stopped_snap(), [started(), exited(4, "person")]),
        "unfinished": made(status_row(state="unfinished", **unfinished), None, [started(), exited(4, "stopped_by_request")]),
        "finished": made(status_row(state="finished"), None, [started(), exited(0, "paused")]),
    }


def test_rcw_ac1_ac3_ac5_ac6_ac7_the_sentence_is_the_paused_threads_and_the_command_is_every_continuable_threads() -> None:
    # RCW-AC1, RCW-AC3, RCW-AC5, RCW-AC6, AC 2
    from tempergraph.ruling_words import RULING_WORDS, continuation_command

    command = continuation_command("demo/T-1")
    for state, model in _by_state().items():
        doc = json.loads(stop_document.to_json(stop_document.fit(model)))
        text = stop_document.to_text(stop_document.fit(model))
        assert doc["continue_with"] == command, state
        assert f"continue with: {command}" in text.splitlines(), state
        assert command not in doc["resume"], state
        if state == "paused":
            assert doc["ruling_words"] == RULING_WORDS and f"ruling: {RULING_WORDS}" in text.splitlines()
        else:
            assert "ruling_words" not in doc and RULING_WORDS not in text, state
    running = {"thread_id": "demo/T-1", "workflow": "demo", "state": "running"}
    assert "continue_with" not in stop_document.fit(running)
    assert "continue with" not in stop_document.to_text(stop_document.fit(running))


def test_rcw_ac7_a_person_and_an_agent_read_one_continuation_command(repo: Path) -> None:  # RCW-AC7, AC 2
    from tempergraph.ruling_words import continuation_command

    from .test_cli import PERSON, cli

    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, agent_run, err = cli(repo, ex, "run", "demo", "notes", "--task-id", "T-1", "--as-agent", "--json")
    assert code == ExitCode.PAUSED, err
    agent_env = ({"CLAUDECODE": "1"}, False)  # an agent inside a Claude Code session
    reads = {
        "run as agent": agent_run["stop"],
        "why as person": cli(repo, None, "why", "demo/T-1", "--json", signals=PERSON)[1],
        "why as agent": cli(repo, None, "why", "demo/T-1", "--json", signals=agent_env)[1],
    }
    command = continuation_command("demo/T-1")
    assert {name: doc["continue_with"] for name, doc in reads.items()} == dict.fromkeys(reads, command)
    assert reads["why as person"] == reads["why as agent"] == reads["run as agent"]
    person_text = cli(repo, None, "why", "demo/T-1", signals=PERSON)[1]
    agent_text = cli(repo, None, "why", "demo/T-1", signals=agent_env)[1]
    assert person_text == agent_text and f"continue with: {command}" in person_text.splitlines()


def test_rcw_ac6_a_thread_that_is_still_running_has_no_continue_with_in_why_and_in_build(repo: Path) -> None:
    # RCW-AC6, AC 2
    from tempergraph.durability.lock import RunLock
    from tempergraph.store.layout import lock_path

    from .test_cli import PERSON, cli

    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex).exit_code is ExitCode.PAUSED
    lock = RunLock(lock_path(state_root_path(repo), "demo", "T-1"))
    lock.acquire()  # the runner of the thread holds its lock: the thread is running
    try:
        built = doc_of(repo)
        _, why_doc, err = cli(repo, None, "why", "demo/T-1", "--json", signals=PERSON)
        _, why_text, _ = cli(repo, None, "why", "demo/T-1", signals=PERSON)
    finally:
        lock.release()
    assert built["state"] == "running" and "continue_with" not in built
    assert why_doc["state"] == "running" and "continue_with" not in why_doc, err
    assert "continue with" not in why_text


def test_rcw_ac4_blockers_alone_over_4000_characters_leave_the_sentence_and_the_command_in_4000() -> None:  # RCW-AC4
    from tempergraph.ruling_words import RULING_WORDS, continuation_command

    model = paused(payload(blockers=long_findings(20, 1000), blockers_left_out=5))
    text = text_of(model)
    assert len(text) <= BOUND
    assert f"ruling: {RULING_WORDS}" in text.splitlines()
    assert f"continue with: {continuation_command('demo/T-1')}" in text.splitlines()
