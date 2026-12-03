"""Loop failure facts (LFF): a finding holds the facts its report shows (task fbody)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.improve import causes, digest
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


def _reports(records: list[dict[str, Any]], cause: str = "check_fail:plan", tmp_path: Path | None = None
             ) -> tuple[str, str]:
    """The run-log section of an issue and of a "seen again" comment for one finding over `records`."""
    from tempergraph.improve import filing
    from tempergraph.improve.codehost import MemoryCodeHost
    from tempergraph.improve.filing import Candidate, Outbox, decide

    from .test_filing import finding
    from .test_loop_issues import NOW, REPO, section

    host = MemoryCodeHost()
    assert tmp_path is not None
    for _ in range(2):
        c = Candidate(finding=finding(unit="plan", cause=cause, thread="demo/T-9"), confidence=0.9, attributed=True,
                      records=records)
        filing.file([decide(c, [], REPO)], host, Outbox.at(tmp_path), now=NOW)
    return section(host.issues[0]["body"], "## Run log"), section(host.comments[0]["body"], "## Run log")


def _lines(records: list[dict[str, Any]], cause: str = "check_fail:plan") -> tuple[list[str], int]:
    from tempergraph.improve import issue_context

    from .test_filing import finding

    return issue_context.log_lines(records, ["plan"], findings=[finding(unit="plan", cause=cause)])


def test_lff_ac9_failed_error_and_item_are_written_on_the_line(tmp_path: Path) -> None:  # LFF-AC9, AC 1
    rec = [_START, _rec(1, "check", result="FAIL", failed=["c-a", "c-b"], item="i2"),
           _rec(2, "engine_error", error="item_model")]
    for text in _reports(rec, tmp_path=tmp_path):
        assert "failed=c-a,c-b" in text and "item=i2" in text and "error=item_model" in text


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
