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
