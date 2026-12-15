"""Loop failure facts (LFF): a finding holds the facts its report shows (task fbody)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import causes, digest, filing, issue_context
from tempergraph.improve.record import ANSWER_FIELDS, fingerprint


def _errors(*classes: Any, unit: str = "draft", child: str = "") -> list[dict[str, Any]]:
    seg = [{"kind": "engine_error", "unit": unit, "error": c, **({"child": child} if child else {})}
           for c in classes]
    return [f for f in causes.derive(seg) if f["cause"] == "engine_error"]


def test_lff_ac1_one_class_is_held() -> None:  # LFF-AC1, AC 1
    (f,) = _errors("workspace_refused")
    assert f["errors"] == ["workspace_refused"] and f["cause"] == "engine_error" and f["count"] == 1


def test_lff_ac1_two_classes_are_sorted_each_once() -> None:  # LFF-AC1, AC 1
    (f,) = _errors("zeta_error", "alpha_error", "zeta_error")
    assert f["errors"] == ["alpha_error", "zeta_error"] and f["count"] == 3


def test_lff_ac1_25_classes_are_cut_to_20() -> None:  # LFF-AC1, AC 1
    (f,) = _errors(*[f"class_{i:02d}" for i in range(25)])
    assert f["errors"] == [f"class_{i:02d}" for i in range(20)]


def test_lff_ac1_a_class_with_a_space_or_an_at_is_dropped() -> None:  # LFF-AC1, AC 1
    (f,) = _errors("bad class", "me@host", "good_class")
    assert f["errors"] == ["good_class"]
    (none,) = _errors("bad class", "me@host")
    assert "errors" not in none and none["count"] == 2


def test_lff_ac1_classes_change_no_cause_key_or_fingerprint() -> None:  # LFF-AC1, AC 1
    (a,) = _errors("first_class")
    (b,) = _errors("second_class")
    assert (a["unit"], a["cause"]) == (b["unit"], b["cause"])
    fp = [fingerprint("engine", "wf", f["cause"], f["unit"]) for f in (a, b)]
    assert fp[0] == fp[1]
    assert "errors" in ANSWER_FIELDS and "sessions" in ANSWER_FIELDS


def test_lff_ac1_the_causes_table_says_which_cause_holds_which_fact() -> None:  # LFF-AC1, AC 1
    facts = causes.CAUSE_FACTS
    assert facts["engine_error"] == "errors"
    assert facts["check_fail"] == "failed" and facts["retries_spent"] == "failed"
    assert facts["idle_burn"] == "sessions" and "declared_unused" not in facts and "gap_escalation" not in facts


# -- sessions ---------------------------------------------------------------------------------------------


def _step(key: str, **kw: Any) -> dict[str, Any]:
    return {"session_key": key, "unit": key.split(".")[0], "kind": "step", **kw}


_REPEAT = {"error_class": "not_found", "tool": "Bash", "count": 4}


def test_lff_ac2_idle_burn_holds_its_session_key() -> None:  # LFF-AC2, AC 3
    d = _step("draft.1.step", idle_spans=[{"first_turn": 1, "last_turn": 4, "minutes": 9.0, "tokens": 50}])
    (c,) = digest.causes([d])
    assert c["cause"] == "idle_burn" and c["sessions"] == [{"session": "draft.1.step"}]


def test_lff_ac2_tool_repeat_of_two_sessions_holds_two_keys() -> None:  # LFF-AC2, AC 3
    ds = [_step(f"draft.{n}.step", repeats=[_REPEAT]) for n in (1, 2)]
    (c,) = digest.causes(ds)
    assert c["count"] == 2 and c["sessions"] == [{"session": "draft.1.step"}, {"session": "draft.2.step"}]


def test_lff_ac2_tool_repeat_of_21_sessions_is_cut_to_20_entries() -> None:  # LFF-AC2, AC 3
    ds = [_step(f"draft.{n}.step", repeats=[_REPEAT]) for n in range(1, 22)]
    (c,) = digest.causes(ds)
    assert c["count"] == 21 and len(c["sessions"]) == 20


def test_lff_ac2_a_session_key_that_is_no_id_is_left_out() -> None:  # LFF-AC2, AC 3
    ds = [_step("draft.1.step", repeats=[_REPEAT]), _step("draft.2@x step", repeats=[_REPEAT], unit="draft")]
    (c,) = digest.causes(ds)
    assert c["count"] == 2 and c["sessions"] == [{"session": "draft.1.step"}]


def test_lff_ac2_declared_unused_holds_no_sessions(tmp_path: Path) -> None:  # LFF-AC2, AC 3
    for n in range(5):
        run = tmp_path / "runs" / "wf" / f"T-{n}"
        (run / "sessions" / "draft.1.step").mkdir(parents=True)
        (run / "run.jsonl").write_text(json.dumps({"kind": "run_started", "workflow_version": "v1"}) + "\n")
        (run / "sessions" / "draft.1.step" / "digest.json").write_text(
            json.dumps({"kind": "step", "unit": "draft", "declared_unused": ["helper"]}))
    got = digest.causes([_step("draft.1.step")], root=tmp_path, workflow="wf", version="v1",
                        units={"draft": {"tools": ["skill:x:helper"]}})
    (c,) = [c for c in got if c["cause"].startswith("declared_unused")]
    assert "sessions" not in c


def test_lff_ac3_judge_causes_hold_the_figures_they_were_computed_from() -> None:  # LFF-AC3, AC 3
    j = {"session_key": "draft.1.judge", "unit": "draft", "kind": "judge", "attempt": 1,
         "changed_total": 4, "changed_read": 0}
    (c,) = digest.causes([j], judged={"draft": {"passed": True}})
    assert c["cause"] == "judge_unread_pass"
    assert c["sessions"] == [{"session": "draft.1.judge", "changed_read": 0, "changed_total": 4}]
    p = {**j, "changed_total": 10, "changed_read": 1}
    (c,) = digest.causes([p], judged={"draft": {"passed": False, "gave": [1]}})
    assert c["cause"] == "judge_partial_read"
    assert c["sessions"] == [{"session": "draft.1.judge", "changed_read": 1, "changed_total": 10}]


def test_lff_ac6_retry_same_path_holds_prior_overlap_and_other_causes_no_figure() -> None:  # LFF-AC6, AC 3
    r = {"session_key": "draft.2.retry", "unit": "draft", "kind": "retry", "prior_overlap": 0.9}
    (c,) = digest.causes([r])
    assert c["cause"] == "retry_same_path"
    assert c["sessions"] == [{"session": "draft.2.retry", "prior_overlap": 0.9}]
    (i,) = digest.causes([_step("draft.1.step", idle_spans=[{"minutes": 9.0}])])
    assert i["sessions"] == [{"session": "draft.1.step"}]


# -- the run-log excerpt (phase 2) --------------------------------------------------------------------------

_START = {"kind": "run_started", "ts": "2026-11-25T04:00:00+00:00", "workflow_version": "v1"}


def _rec(n: int, kind: str, **kw: Any) -> dict[str, Any]:
    return {"kind": kind, "ts": f"2026-11-25T04:{n // 60:02d}:{n % 60:02d}+00:00", "unit": "plan", **kw}


def _declared(*ids: str) -> dict[str, Any]:
    """LRF-AC2: the names the fixtures' ticket declares: the workflow, the unit `plan`, the model aliases the run-log
    fixtures mark records with and the ids they assert."""
    return {"workflow": "demo", "units": ["plan"], "criteria": list(ids), "checks": [],
            "aliases": ["mark-a", "decoy-a"]}


# the criteria and checks the run-log fixtures below name; a failed id, a blocker or a status id that no declaration
# names is in no report (LRF-B3), so the fixtures declare each id they assert
_LOG_IDS = ("a", "b", "c-a", "c-b", "c-ok", "c-first", "c-old", "c-decoy", "c1", "c2", "c3", "c4", "c9",
            "discarded", "unknown", "c", "d", "draft.1.judge", "draft.2.retry", "draft.1.step",
            *(f"c{n:02d}" for n in range(60)))


def _reports(records: list[dict[str, Any]], cause: str = "check_fail:plan", tmp_path: Path | None = None,
             **kw: Any) -> tuple[str, str]:
    """The run-log section of an issue and of a "seen again" comment for one finding over `records`."""
    from tempergraph.improve import filing
    from tempergraph.improve.codehost import MemoryCodeHost
    from tempergraph.improve.filing import Candidate, Outbox, decide

    from .test_filing import finding
    from .test_loop_issues import NOW, REPO, section

    host = MemoryCodeHost()
    assert tmp_path is not None
    for _ in range(2):
        c = Candidate(finding=finding(unit="plan", cause=cause, thread="demo/T-9", **kw), confidence=0.9,
                      attributed=True, records=records, declared=_declared(*_LOG_IDS))
        filing.file([decide(c, [], REPO)], host, Outbox.at(tmp_path), now=NOW)
    return section(host.issues[0]["body"], "## Run log"), section(host.comments[0]["body"], "## Run log")


def _lines(records: list[dict[str, Any]], cause: str = "check_fail:plan", **kw: Any) -> tuple[list[str], int]:
    from .test_filing import finding

    return issue_context.log_lines(records, ["plan"], findings=[finding(unit="plan", cause=cause, **kw)],
                                   declared=_declared(*_LOG_IDS))  # LRF-B3: the ticket declares the ids asserted


def _lines_declared(records: list[dict[str, Any]], cause: str = "check_fail:plan", **kw: Any) -> tuple[list[str], int]:
    """As `_lines`, for a ticket that declares the criteria of the fixtures (for the tests added after trunk)."""
    from .test_filing import finding

    return issue_context.log_lines(records, ["plan"], findings=[finding(unit="plan", cause=cause, **kw)],
                                   declared=_declared(*_LOG_IDS))


def test_lff_ac9_failed_error_and_item_are_written_on_the_line(tmp_path: Path) -> None:  # LFF-AC9, AC 1
    rec = [_START, _rec(1, "check", result="FAIL", failed=["c-a", "c-b"], item="i2"),
           _rec(2, "engine_error", error="item_model")]
    for text in _reports(rec, tmp_path=tmp_path):
        assert "failed=c-a,c-b" in text and "item=" not in text and "error=item_model" in text  # LRF-B21: no item


def test_lff_ac9_failed_is_cut_at_20_ids() -> None:  # LFF-AC9, AC 1
    rec = [_START, _rec(1, "check", result="FAIL", failed=[f"c{n:02d}" for n in range(25)])]
    line = _lines(rec)[0][1]
    assert "c19" in line and "c20" not in line


def test_lff_ac9_a_value_with_a_space_an_at_or_a_canary_is_left_out(tmp_path: Path) -> None:  # LFF-AC9, AC 1
    from .test_filing import CANARY

    rec = [_START, _rec(1, "check", result="FAIL", failed=[f"bad {CANARY}", "a@b", "c-ok"], item=f"x {CANARY}"),
           _rec(2, "engine_error", error=f"two words {CANARY}")]
    for text in _reports(rec, tmp_path=tmp_path):
        assert "failed=c-ok" in text and CANARY not in text and "@" not in text
        assert "item=" not in text and "error=" not in text


def test_lff_ac9_item_is_on_the_line_of_its_record_and_on_no_other(tmp_path: Path) -> None:  # LFF-AC9, AC 1
    rec = [_START,
           _rec(1, "check", result="FAIL", failed=["a", "b"], item="i2"),
           _rec(2, "engine_error", error="item_model", item="i2"),
           _rec(3, "attempt_start", item="i3"),
           _rec(4, "agent_run", attempt=1)]  # LRF-B4: `attempt_end` is no record kind the engine writes
    # a record of a unit with no items holds no `item`
    for text in _reports(rec, tmp_path=tmp_path):
        rows = {kind: [ln for ln in text.splitlines() if f" {kind} " in f" {ln} "] for kind in
                ("check", "engine_error", "attempt_start", "agent_run")}
        assert all(len(v) == 1 for v in rows.values()), rows
        assert "failed=a,b" in rows["check"][0] and "item=" not in rows["check"][0]  # LRF-B21: an item is no name
        assert "error=item_model" in rows["engine_error"][0] and "item=" not in rows["engine_error"][0]
        assert "item=" not in rows["attempt_start"][0] and "i2" not in rows["attempt_start"][0]
        assert "item=" not in rows["agent_run"][0]


def _judgement(statuses: Any, blockers: list[str] | None = None) -> list[dict[str, Any]]:
    kw: dict[str, Any] = {"blockers": blockers} if blockers else {}
    return [_START, _rec(1, "judgement", statuses=statuses, **kw)]


def test_lff_ac10_a_list_and_a_map_of_statuses_give_one_line_blockers_first() -> None:  # LFF-AC10, AC 2
    as_list = [{"n": 1, "id": "c2", "status": "MET"}, {"n": 2, "id": "c1", "status": "UNMET"}]
    as_map = {"c2": "MET", "c1": "UNMET"}
    for given in (as_list, as_map):
        (line,) = _lines(_judgement(given, ["c1"]), cause="judge_blocked:c1")[0][1:]
        assert "statuses=c1:UNMET,c2:MET" in line and "statuses_left_out" not in line


def test_lff_ac10_25_graded_show_20_and_say_5_were_left_out() -> None:  # LFF-AC10, AC 2
    given = [{"n": n, "id": f"c{n:02d}", "status": "MET"} for n in range(25)]
    (line,) = _lines(_judgement(given))[0][1:]
    assert "c19:MET" in line and "c20:MET" not in line and "statuses_left_out=5" in line


def test_lff_ac10_not_applicable_is_shown_and_a_long_id_or_a_free_status_is_left_out() -> None:  # LFF-AC10, AC 2
    from .test_filing import CANARY

    given = [{"n": 1, "id": "c1", "status": "N/A"}, {"n": 2, "id": "x" * 65, "status": "MET"},
             {"n": 3, "id": "c3", "status": f"MET {CANARY}"}, {"n": 4, "id": "c4", "status": "UNVERIFIABLE"}]
    (line,) = _lines(_judgement(given))[0][1:]
    assert "statuses=c1:N/A,c4:UNVERIFIABLE" in line and CANARY not in line and "x" * 65 not in line


def test_lff_ac10_a_judgement_with_no_statuses_says_not_recorded() -> None:  # LFF-AC10, AC 2
    for given in ([], {}, [{"n": 1, "id": "x" * 70, "status": "MET"}]):
        (line,) = _lines(_judgement(given))[0][1:]
        assert "statuses=not recorded" in line
    (bare,) = _lines([_START, _rec(1, "judgement")])[0][1:]
    assert "statuses=not recorded" in bare


def test_lff_ac10_the_issue_and_the_comment_name_each_criterion_with_its_status(tmp_path: Path) -> None:  # LFF-AC10, AC 2
    given = [{"n": 1, "id": "c3", "status": "PARTIAL"}, {"n": 2, "id": "c1", "status": "UNMET"},
             {"n": 3, "id": "c2", "status": "MET"}]
    for text in _reports(_judgement(given, ["c1"]), cause="judge_blocked:c1", tmp_path=tmp_path):
        assert "statuses=c1:UNMET,c3:PARTIAL,c2:MET" in text and "statuses_left_out" not in text


def test_lff_ac10_the_issue_and_the_comment_name_20_of_25_with_the_blockers_among_them(tmp_path: Path) -> None:
    # LFF-AC10, AC 2
    given = [{"n": n, "id": f"c{n:02d}", "status": "UNMET" if n >= 23 else "MET"} for n in range(25)]
    for text in _reports(_judgement(given, ["c23", "c24"]), cause="judge_blocked:c23", tmp_path=tmp_path):
        assert "statuses=c23:UNMET,c24:UNMET,c00:MET" in text and "c17:MET" in text and "c18:MET" not in text
        assert "statuses_left_out=5" in text


def test_lff_ac10_the_issue_and_the_comment_say_not_recorded_for_a_judgement_with_no_statuses(
        tmp_path: Path) -> None:  # LFF-AC10, AC 2
    for n, given in enumerate(([], {}, None)):
        rec = [_START, _rec(1, "judgement")] if given is None else _judgement(given)
        for text in _reports(rec, cause="judge_blocked:c1", tmp_path=tmp_path / str(n)):
            assert "statuses=not recorded" in text and "statuses=," not in text


def test_lff_ac11_the_failing_record_is_kept_when_60_others_follow(tmp_path: Path) -> None:  # LFF-AC11, ISS-AC10, AC 3
    rec = [_START, _rec(1, "check", result="FAIL", failed=["c-first"])]
    rec += [_rec(n, "attempt_start", attempt=n) for n in range(2, 62)]
    lines, left = _lines(rec)
    assert len(lines) == 40 and left == 22 and any("failed=c-first" in ln for ln in lines)
    assert "attempt=61" in lines[-1]  # the latest others fill the rest, in order
    for text in _reports(rec, tmp_path=tmp_path):
        assert "failed=c-first" in text and "22" in text and "records left out" in text
        assert "earlier" not in text  # the records left out are not all earlier ones (row 3.8 writes the line)


def test_lff_ac11_50_failed_checks_leave_the_latest_40() -> None:  # LFF-AC11, ISS-AC10, AC 3
    rec = [_START] + [_rec(n, "check", result="FAIL", failed=[f"c{n:02d}"]) for n in range(1, 51)]
    lines, left = _lines(rec)
    assert len(lines) == 40 and left == 11
    assert "failed=c50" in lines[-1] and "failed=c11" in lines[0] and not any("failed=c10" in ln for ln in lines)


def test_lff_ac11_a_cause_no_record_made_keeps_the_last_40(tmp_path: Path) -> None:  # LFF-AC11, ISS-AC10, AC 3
    rec = [_START, _rec(1, "check", result="FAIL", failed=["c-old"])]
    rec += [_rec(n, "attempt_start", attempt=n) for n in range(2, 60)]
    lines, left = _lines(rec, cause="retry_burst")
    assert len(lines) == 40 and left == 20 and "attempt=59" in lines[-1]
    assert not any("c-old" in ln for ln in lines)
    for text in _reports(rec, cause="retry_burst", tmp_path=tmp_path):
        assert "20" in text and "records left out" in text and "earlier" not in text


def _others(first: int, n: int = 60) -> list[dict[str, Any]]:
    return [_rec(k, "attempt_start", attempt=k) for k in range(first, first + n)]


def test_lff_ac13_the_blocking_judgement_line_stays_after_200_records_and_the_cut_is_said() -> None:
    # LFF-AC13, ISS-AC10, AC 5
    # the engine writes no `visit` on a judgement record: the visit is that of the unit's latest `unit_entered`
    entered = _rec(0, "unit_entered", visit=2)
    before = [_rec(k, "attempt_start", attempt=k) for k in range(1, 201)]
    blocking = _rec(201, "judgement", blockers=["c1"], attempt=7, item="i3",
                    statuses=[{"n": 1, "id": "c1", "status": "UNMET"}])
    assert "visit" not in blocking
    gate = _rec(202, "gate", reason="needs_owner")
    rec = [_START, entered, *before, blocking, gate, *_others(203)]
    lines, left = _lines_declared(rec, cause="judge_blocked:c1")
    assert len(lines) == 40 and left == 224  # 264 matching records, 40 kept
    (jl,) = [ln for ln in lines if " judgement " in f" {ln} "]
    for part in ("statuses=c1:UNMET", "attempt=7", "visit=2", "blockers=c1"):
        assert part in jl, part


def test_lff_ac10_a_judgement_line_shows_the_visit_of_the_latest_unit_entered_before_it() -> None:  # LFF-AC10, AC 2
    judged = [{"n": 1, "id": "c1", "status": "UNMET"}]
    rec = [_START, _rec(1, "unit_entered", visit=1), _rec(2, "judgement", attempt=1, statuses=judged),
           _rec(3, "unit_entered", visit=3), _rec(4, "judgement", attempt=2, item="i1", statuses=judged)]
    lines, _ = _lines_declared(rec, cause="judge_blocked:c1")
    first, second = [ln for ln in lines if " judgement " in f" {ln} "]
    assert "visit=1" in first and "visit=3" not in first
    assert "visit=3" in second and "attempt=2" in second


def test_lff_ac13_the_latest_blocking_judgement_stays_among_more_than_40() -> None:  # LFF-AC13, ISS-AC10, AC 5
    rec = [_START] + [_rec(n, "judgement", blockers=["c1"], attempt=n,
                           statuses=[{"n": 1, "id": "c1", "status": "UNMET"}]) for n in range(1, 51)]
    rec += _others(51)
    lines, left = _lines_declared(rec, cause="judge_blocked:c1")
    assert len(lines) == 40 and left == 71
    assert any("attempt=50" in ln and " judgement " in f" {ln} " for ln in lines)


def test_lff_ac11_the_blocking_judgement_and_its_gate_are_kept_when_60_others_follow(
        tmp_path: Path) -> None:  # LFF-AC11, ISS-AC10, AC 3
    decoy = _rec(1, "judgement", blockers=["c9"], statuses=[{"n": 1, "id": "c9", "status": "UNMET"}])
    blocking = _rec(2, "judgement", blockers=["c1"], statuses=[{"n": 1, "id": "c1", "status": "UNMET"}])
    gate = _rec(3, "gate", reason="blocked")  # LRF-B4: a gate reason is a word of the closed list
    rec = [_START, decoy, blocking, gate, *_others(4)]
    lines, left = _lines(rec, cause="judge_blocked:c1")
    assert len(lines) == 40 and left == 24
    assert any("statuses=c1:UNMET" in ln for ln in lines) and any("gate" in ln and "reason=blocked" in ln for ln in lines)
    assert not any("c9:UNMET" in ln for ln in lines)
    for text in _reports(rec, cause="judge_blocked:c1", tmp_path=tmp_path):
        assert "statuses=c1:UNMET" in text and "reason=blocked" in text and "c9:UNMET" not in text
        assert "24" in text and "records left out" in text


def test_lff_ac11_the_engine_error_record_is_kept_when_60_others_follow(tmp_path: Path) -> None:
    # LFF-AC11, ISS-AC10, AC 3
    rec = [_START, _rec(1, "check", result="FAIL", failed=["c-decoy"]),
           _rec(2, "engine_error", error="item_model"), *_others(3)]
    lines, left = _lines(rec, cause="engine_error")
    assert len(lines) == 40 and left == 23
    assert any("error=item_model" in ln for ln in lines) and not any("c-decoy" in ln for ln in lines)
    for text in _reports(rec, cause="engine_error", tmp_path=tmp_path):
        assert "error=item_model" in text and "c-decoy" not in text
        assert "23" in text and "records left out" in text


def test_lff_ac11_the_records_of_the_sessions_of_a_finding_are_kept_when_60_others_follow(
        tmp_path: Path) -> None:  # LFF-AC11, ISS-AC10, AC 3
    sessions = [{"session": "plan.1.step"}]
    rec = [_START, _rec(1, "session_opened", session_key="plan.1.step", model="m1"),
           _rec(2, "session_opened", session_key="plan.2.step", model="m2"), *_others(3)]
    lines, left = _lines(rec, cause="idle_burn", sessions=sessions)
    assert len(lines) == 40 and left == 23
    assert any("session_key=plan.1.step" in ln for ln in lines) and not any("plan.2.step" in ln for ln in lines)
    for text in _reports(rec, cause="idle_burn", tmp_path=tmp_path, sessions=sessions):
        assert "session_key=plan.1.step" in text and "plan.2.step" not in text
        assert "23" in text and "records left out" in text


# Each cause below is made from run-log records of its unit that `causes.derive` reads (a pause, a gate, a session
# record, a decision's pause); with 60 later records of the unit the excerpt still holds them (LFF-B11).
_MADE = [
    ("trip_back:draft", [("gate", {"verdict": "BACK", "token": "BACK", "route_target": "draft"})]),
    ("loop_budget_spent", [("pause", {"pause_kind": "budget", "reason": "loop_budget"})]),
    ("approval", [("pause", {"pause_kind": "approval"})]),
    ("input", [("pause", {"pause_kind": "input"})]),
    ("gap_escalation", [("pause", {"reason": "unresolved_gap"})]),
    ("no_change", [("pause", {"reason": "no_change"})]),
    ("escalation:odd_reason", [("pause", {"reason": "odd_reason"})]),
    ("blocked", [("pause", {"reason": "blocked"})]),
    ("judge_unparsed", [("gate", {"token": "ESCALATE"})]),
    ("guard:discarded", [("judgement", {"guard": "discarded"})]),
    ("upstream_confirmed:draft", [("pause", {"reason": "blocked"})]),
    ("retry_passed_unchanged:blocked", [("gate", {"token": "PROCEED"})]),
    ("retry_same_failure", [("pause", {"reason": "blocked"})]),
    ("resume_no_progress", [("pause", {"reason": "blocked"})]),
    ("answer_overrode:check", [("pause", {"reason": "blocked"})]),
    ("retry_burst", [("attempt_start", {"session_kind": "retry"})]),
    ("usage_limit", [("agent_run", {"usage_limit": True})]),
    ("slow_host", [("agent_run", {"infra_cause": "slow_host"})]),
    ("infra:docker_down", [("agent_run", {"infra_cause": "docker_down"})]),
    ("step_timeout", [("agent_run", {"timed_out": True, "session_kind": "step"})]),
    ("executor_error:unknown", [("agent_run", {"error_kind": "unknown"})]),
    ("unknown_tool_name:Zed", [("agent_run", {"unknown_tools": ["Zed"]})]),
]


@pytest.mark.parametrize(("cause", "made"), _MADE, ids=[c for c, _ in _MADE])
def test_lff_ac11_the_records_of_any_derived_cause_are_kept_when_60_others_follow(
        tmp_path: Path, cause: str, made: list[tuple[str, dict[str, Any]]]) -> None:  # LFF-AC11, ISS-AC10, AC 3
    rec = [_START, _rec(1, "attempt_start", attempt=1, alias="decoy-a")]
    rec += [_rec(2 + k, kind, alias="mark-a", **kw) for k, (kind, kw) in enumerate(made)]
    rec += _others(2 + len(made))
    lines, left = _lines(rec, cause=cause)
    assert len(lines) == 40 and left > 0
    assert sum("alias=mark-a" in ln for ln in lines) == len(made) and not any("decoy-a" in ln for ln in lines)
    if cause.split(":")[0] in filing.COUNT_CAUSES:
        return  # HLF-AC5: `retry_passed_unchanged` files only on a pattern of runs (FFD-B7); the excerpt above is the one both writers show
    for text in _reports(rec, cause=cause, tmp_path=tmp_path):
        assert "alias=mark-a" in text and "decoy-a" not in text and "records left out" in text


def test_lff_ac11_a_run_level_cause_keeps_the_run_exit() -> None:  # LFF-AC11, ISS-AC10, AC 3
    rec = [_START, _rec(1, "run_exit", exit_code=4, reason="attempt_cap", unit=None), *_others(2)]
    lines, left = issue_context.log_lines(rec, ["plan"], findings=[{"unit": "", "cause": "attempt_cap", "count": 1}])
    assert left > 0 and any("run_exit" in ln for ln in lines)


# -- the evidence line (phase 3) ------------------------------------------------------------------------------


def _evidence(tmp_path: Path, records: list[dict[str, Any]] | None = None, **kw: Any) -> tuple[str, str]:
    """The `## Evidence` section of an issue and of a "seen again" comment for one finding."""
    from tempergraph.improve import filing
    from tempergraph.improve.codehost import MemoryCodeHost
    from tempergraph.improve.filing import Candidate, Outbox, decide

    from .test_filing import finding
    from .test_loop_issues import NOW, REPO

    host = MemoryCodeHost()
    base: dict[str, Any] = {"unit": "plan", "thread": "demo/T-9"}
    for _ in range(2):
        c = Candidate(finding=finding(**{**base, **kw}), confidence=0.9, attributed=True, records=records or [],
                      declared=_declared(*_LOG_IDS))
        filing.file([decide(c, [], REPO)], host, Outbox.at(tmp_path), now=NOW)
    return host.issues[0]["body"].split("## Evidence\n", 1)[1].split("\n## ", 1)[0], \
        host.comments[0]["body"].split("## Evidence\n", 1)[1].split("\n## ", 1)[0]


def test_lff_ac4_the_evidence_line_names_the_failed_ids(tmp_path: Path) -> None:  # LFF-AC4, AC 1
    for text in _evidence(tmp_path, cause="check_fail:plan", failed=["a", "b"]):
        assert "`a`" in text and "`b`" in text
    for text in _evidence(tmp_path / "r", cause="retries_spent", failed=["c", "d"]):
        assert "`c`" in text and "`d`" in text


def test_lff_ac5_the_evidence_line_names_the_error_classes(tmp_path: Path) -> None:  # LFF-AC5, AC 1
    for text in _evidence(tmp_path, cause="engine_error", errors=["ValueError", "workspace_refused"]):
        assert "`ValueError`" in text and "`workspace_refused`" in text


def test_lff_ac6_the_evidence_line_names_sessions_and_their_figures(tmp_path: Path) -> None:  # LFF-AC6, AC 3
    j = [{"session": "draft.1.judge", "changed_read": 0, "changed_total": 4}]
    for text in _evidence(tmp_path, cause="judge_unread_pass", sessions=j):
        assert "`draft.1.judge` changed_read 0, changed_total 4" in text
    r = [{"session": "draft.2.retry", "prior_overlap": 0.9}]
    for text in _evidence(tmp_path / "r", cause="retry_same_path", sessions=r):
        assert "`draft.2.retry` prior_overlap 0.9" in text
    for text in _evidence(tmp_path / "i", cause="idle_burn", sessions=[{"session": "draft.1.step"}]):
        assert "`draft.1.step`" in text and "changed_" not in text and "prior_" not in text


def test_lff_ac7_a_fact_that_is_not_held_is_not_recorded(tmp_path: Path) -> None:  # LFF-AC7, AC 4
    for n, (cause, kw) in enumerate((("check_fail:plan", {"failed": [], "criteria": {"c-1": 1}}),
                                     ("engine_error", {}), ("judge_unread_pass", {}))):
        for text in _evidence(tmp_path / str(n), cause=cause, **kw):
            assert "not recorded" in text, cause
    for n, cause in enumerate(("gap_escalation", "declared_unused:helper")):
        for text in _evidence(tmp_path / f"g{n}", cause=cause):
            # the cause's own line: the size and rate blocks of LRC-B6 to LRC-B8 read `not recorded` for a log with no records
            own = [ln for ln in text.splitlines() if not ln.startswith(("- `plan` input characters", "- `plan` values over", "- `plan` rate"))]
            assert own and "not recorded" not in "\n".join(own), cause


def test_lff_ac7_a_judgement_record_with_no_statuses_says_not_recorded_never_zero(tmp_path: Path) -> None:
    # LFF-AC7, AC 4
    rec = [_START, _rec(1, "judgement", blockers=["c1"])]
    for text in _reports(rec, cause="judge_blocked:c1", tmp_path=tmp_path):
        assert "statuses=not recorded" in text
        assert "statuses=0" not in text and "statuses=[]" not in text and "statuses=," not in text


def test_lff_ac8_a_canary_in_any_new_field_reaches_no_issue_or_comment(tmp_path: Path) -> None:  # LFF-AC8, AC 4
    from tempergraph.improve import filing
    from tempergraph.improve.codehost import MemoryCodeHost
    from tempergraph.improve.filing import Candidate, Outbox, decide

    from .test_filing import CANARY, finding
    from .test_loop_issues import NOW, REPO

    bad = f"two words {CANARY}"
    at = f"me@{CANARY}"
    records = [_START, _rec(1, "check", result="FAIL", failed=[bad, "c-ok"], item=bad, evidence=CANARY, notes=CANARY),
               _rec(2, "judgement", statuses=[{"n": 1, "id": "c1", "status": bad},
                                              {"n": 2, "id": "c2", "status": "N/A"}])]
    host = MemoryCodeHost()
    for cause, kw in (("check_fail:plan", {"failed": [bad, at, "c-ok"]}),
                      ("engine_error", {"errors": [bad, at, "ok_class"]}),
                      ("judge_unread_pass", {"sessions": [{"session": bad}, {"session": at}, {"session": "s.1"}]})):
        for _ in range(2):
            c = Candidate(finding=finding(unit="plan", cause=cause, thread="demo/T-9", **kw), confidence=0.9,
                          attributed=True, records=records, declared=_declared(*_LOG_IDS))
            filing.file([decide(c, [], REPO)], host, Outbox.at(tmp_path), now=NOW)
    texts = [i["body"] for i in host.issues] + [c["body"] for c in host.comments]
    assert texts
    for t in texts:
        assert CANARY not in t
    assert any("c-ok" in t for t in texts) and any("N/A" in t for t in texts)


def test_lff_ac12_the_evidence_line_names_the_class_and_each_signal_with_its_number(tmp_path: Path) -> None:
    # LFF-AC12, AC 2
    texts = _evidence(tmp_path, cause="judge_blocked:c1", repeat_class="avoidable",
                      signals={"repeated": 2, "repaired": 3})
    for text in texts:
        assert "avoidable" in text
        assert "`repeated` 2" in text and "`repaired` 3" in text


def test_lff_ac12_a_signal_word_that_is_no_id_is_left_out(tmp_path: Path) -> None:  # LFF-AC12, AC 2
    for text in _evidence(tmp_path, cause="judge_blocked:c1", repeat_class="avoidable",
                          signals={"repeated": 1, "two words": 4}):
        assert "`repeated` 1" in text
        assert "two words" not in text


def test_lff_ac12_a_finding_with_no_repeat_class_shows_neither(tmp_path: Path) -> None:  # LFF-AC12, AC 2
    for text in _evidence(tmp_path, cause="check_fail:plan", failed=["a"]):
        assert "avoidable" not in text and "polish" not in text and "signals" not in text
        assert "repeated" not in text and "repaired" not in text


def test_ac5_every_lff_criterion_is_carried_by_a_test_here() -> None:  # AC 5
    import re

    spec = Path(__file__).resolve().parents[2] / "docs" / "specs" / "loop-failure-facts.spec.md"
    ids = set(re.findall(r"^- (LFF-AC\d+) ", spec.read_text(encoding="utf-8"), re.M))
    assert len(ids) == 18
    # LFF-AC14 to LFF-AC18 (the pair lines of consecutive judgements) are proven in test_report_pairs.py
    mine = "\n".join(Path(__file__).with_name(n).read_text(encoding="utf-8")
                     for n in (Path(__file__).name, "test_report_pairs.py"))
    for i in sorted(ids):
        assert i in mine, i
