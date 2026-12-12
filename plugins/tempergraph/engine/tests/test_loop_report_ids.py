"""An `id` of a loop report names only what the workflow declares or the engine assigns (LRF-B3, LRF-B12, LRF-B13,
LRF-B21, LRF-AC2, LRF-AC10): a thread alias, an item, a failed id, a blocker and the session name of a map unit are in
no report. The workflow of the fixtures is an engine fixture that names no real workflow."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import child, filing, issue_context, record, report_fields
from tempergraph.improve.filing import Decision
from tempergraph.model import subworkflow

from .fixtures.subworkflows import home_dir, register_workflow
from .test_loop_report_fields import FACTS, NR, _candidate, _issue_six, friction_finding
from .test_subworkflow_run import parent

ALIAS, ITEM, FAILED, BLOCKER = "thread-alias-canary", "itemcanary7", "failcanary7", "blockcanary7"
MAP_SESSION = f"draft.{ITEM}.1"
DECLARED = {"workflow": "demo", "units": ["draft"], "criteria": ["c1"], "checks": [], "aliases": ["fast"]}


def _records() -> list[dict[str, Any]]:
    base = {"unit": "draft"}
    return [
        {"kind": "run_started", "ts": "2026-11-24T10:00:00+00:00", "engine_version": "1.4.0",
         "workflow_version": "2.0.1", "alias": ALIAS},
        {"kind": "attempt_start", **base, "attempt": 3, "visit": 1, "alias": "fast"},
        {"kind": "session_opened", **base, "model": "model-one", "session_key": "draft.1"},
        {"kind": "agent_run", **base, "executor": "claude", "cli_version": "3.2.0", "session_key": "draft.1",
         "usage": {"reported_cost_usd": 0.4}},
        {"kind": "agent_run", **base, "executor": "claude", "cli_version": "3.2.0", "session_key": MAP_SESSION,
         "item": ITEM},
        {"kind": "check", **base, "item": ITEM, "attempt": 3, "visit": 1, "result": "FAIL", "failed": [FAILED, "c1"]},
        {"kind": "judgement", **base, "attempt": 3, "visit": 1, "blockers": [BLOCKER, "c1"],
         "statuses": [{"id": BLOCKER, "status": "UNMET"}, {"id": "c1", "status": "UNMET"}]},
        {"kind": "pause", **base, "pause_kind": "escalation", "reason": "escalate"},
        {"kind": "gate", **base, "verdict": "ESCALATE"},
        {"kind": "run_exit", "exit_code": 3, "cost_so_far": 1.25, "ts": "2026-11-24T10:30:00+00:00"},
    ]


def _texts(declared: Any = DECLARED, *, records: list[dict[str, Any]] | None = None,
           facts: dict[str, str] | None = None, **finding: Any) -> list[str]:
    f = {**friction_finding("judge_blocked:c1", "fault", "workflow", workflow_version="2.0.1", failed=[FAILED, "c1"]),
         **finding}
    cand = dataclasses.replace(_candidate(f, records=records or _records(), facts=facts or {**FACTS, "item": ITEM}),
                               declared=declared)
    d = Decision(action="file", reason="fault", candidate=cand, repo=filing.ENGINE_REPOSITORY, counts={})
    return [filing.title(f), *filing._labels(f, declared), filing.body(d), filing.comment_body([d])]


@pytest.mark.parametrize("canary", [ALIAS, ITEM, FAILED, BLOCKER, MAP_SESSION])
def test_lrf_ac10_a_canary_that_only_a_user_or_a_record_chose_is_in_no_report(canary: str) -> None:  # LRF-AC10, AC 3
    texts = _texts()
    assert "## Summary" in texts[-2] and "**Seen again**" in texts[-1]
    for text in texts:
        assert canary not in text


def test_lrf_ac10_the_declared_the_thread_the_machine_and_an_unmapped_session_are_written() -> None:  # LRF-AC10, AC 3
    body = _texts()[-2]
    assert "`c1`" in body  # a declared criterion
    assert "demo/T-1" in body  # the thread's id
    assert "`m1`" in body  # the machine id
    assert "session_key=draft.1" in body  # the session of a unit that is no map unit
    assert f"session_key={MAP_SESSION}" not in body


def test_lrf_ac10_the_item_of_where_and_the_requirement_show_only_what_is_declared(tmp_path: Path) -> None:  # LRF-AC10
    body = _texts()[-2]
    _, where, req, *_ = _issue_six(body)
    assert f"item {NR}" in where and ITEM not in where
    # the failed id and the blocker no declaration names are not shown; the report goes to another repository than the
    # run's own, so the declared criterion shows no text (LRRP-B4)
    assert req.endswith(": `c1` (withheld)")
    assert "item=" not in body.split("## Run\n", 1)[1].split("\n## ", 1)[0]  # a pause's item fact is left out


def test_lrf_ac10_a_model_alias_only_a_record_holds_is_in_no_report_and_the_declared_one_is_written() -> None:
    # LRF-AC10, LRF-B3: the ticket declares only `fast`
    only_record = "recordalias7"
    recs = [*_records(), {"kind": "attempt_start", "unit": "draft", "attempt": 4, "visit": 1, "alias": only_record}]
    texts = _texts(records=recs)
    for text in texts:
        assert only_record not in text
    assert "alias=fast" in texts[-2]


def test_lrf_ac10_the_thread_a_finding_reran_is_written_and_the_alias_of_that_rerun_is_not() -> None:  # LRF-AC10
    texts = _texts(rerun_of="demo/T-0")
    assert "demo/T-0" in texts[-2]
    for text in texts:
        assert ALIAS not in text


def test_lrf_ac2_a_ticket_with_no_declared_names_reads_not_recorded_for_a_declared_id() -> None:  # LRF-AC2
    _, _, req, *_ = _issue_six(_texts(declared=None)[-2])
    assert req.endswith(f": {NR}")


def test_lrf_ac2_a_name_of_64_characters_is_admitted_and_one_of_65_is_not() -> None:  # LRF-AC2
    # digit-free: a name of 20 or more letters and digits holding a digit is credential shaped (LRG-B1)
    ok, too_long = "u" * 64, "u" * 65
    names = issue_context.declared_set({"units": [ok, too_long]})
    assert report_fields.admit("id", ok, names) == ok
    assert report_fields.admit("id", too_long, names) is None


def test_lrf_ac2_a_sub_workflow_unit_is_written_when_the_ticket_declares_it_and_not_recorded_otherwise() -> None:
    # LRF-AC2: `<child>/<unit>`, one `/` for a sub-workflow's unit
    rec = [{"kind": "run_started", "ts": "t"}, {"kind": "check", "child": "setup", "unit": "work", "result": "FAIL"}]
    f = {"child": "setup", "unit": "work", "workflow": "kid", "parent": "demo"}
    declared = {"workflow": "demo", "units": ["draft", "setup", "setup/work"], "criteria": ["c1"]}
    assert "setup/work" in issue_context.declared_set(declared)
    names = issue_context.names_of(rec, declared, findings=[f])
    assert report_fields.admit("id", "setup/work", names) == "setup/work"
    assert report_fields.admit("id", "setup/work", issue_context.names_of(rec, None)) == "setup/work"  # a record's own
    assert report_fields.admit("id", "setup/other", names) is None
    assert report_fields.admit("id", "a/b/c", issue_context.declared_set({"units": ["a/b/c"]})) is None


def test_lrf_ac2_the_ticket_holds_the_units_of_a_sub_workflow_as_child_slash_unit(tmp_path: Path) -> None:  # LRF-AC2
    register_workflow(home_dir(), tmp_path / "pkgs", "child", version="0.3.1", produces=["overview"])
    kid = subworkflow.read_child("child")
    assert isinstance(kid, subworkflow.Child)
    spec = parent()
    held = child.declared_names(spec)["units"]
    assert {"draft", "setup", "review"} <= set(held)
    assert {f"setup/{u}" for u in kid.spec.units} <= set(held) and kid.spec.units


def test_a_finding_about_a_sub_workflow_unit_keeps_every_failed_id(  # FFD-AC21, FFD-B20, SWF-B9
        tmp_path: Path) -> None:
    register_workflow(home_dir(), tmp_path / "pkgs", "child", version="0.3.1", produces=["overview"])
    names = child.declared_names(parent())
    assert "c-work" in names["criteria"]  # the child's own criterion is a name its parent's ticket holds
    recs = [{"kind": "run_started", "ts": "t"}, {"kind": "unit_entered", "unit": "work", "child": "setup"},
            {"kind": "check", "unit": "work", "child": "setup", "result": "FAIL", "environmental": False,
             "failed": ["c-work", FAILED]},
            {"kind": "pause", "unit": "work", "child": "setup", "pause_kind": "escalation", "reason": "check"}]
    log = tmp_path / "run.jsonl"
    log.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    root = tmp_path / ".tempergraph"
    root.mkdir()
    spec = parent()
    row = {"thread_id": f"{spec.name}/R-1", "workflow": spec.name, "workflow_version": "v1", "exit_code": 3}
    (root / "ledger.jsonl").write_text(json.dumps({"kind": "run_segment", **row}) + "\n", encoding="utf-8")
    record.record_exit(root, spec, "R-1", log, {}, row)
    held = [f for f in record.read_findings(root, spec.name, "R-1") if "failed" in f]
    # CFF-B1: one finding for each failed id, so the ids are read across the findings
    assert sorted(i for f in held for i in f["failed"]) == sorted(["c-work", FAILED])
    assert all(len(f["failed"]) == 1 for f in held)  # the id no declaration names stays in the record


def test_lrf_ac2_a_child_that_cannot_be_read_adds_no_unit(monkeypatch: pytest.MonkeyPatch) -> None:  # LRF-AC2
    monkeypatch.setattr(subworkflow, "read_child", lambda name, home=None: subworkflow.ChildUnknown(name, "gone"))
    held = child.declared_names(parent())["units"]
    assert set(held) == {"draft", "setup", "review"}


def test_a_failed_id_that_no_declaration_names_is_kept_in_a_finding_of_the_exit(  # FFD-AC21, FFD-B20
        tmp_path: Path) -> None:
    spec = parent()
    declared = issue_context.declared_set(child.declared_names(spec))
    assert "setup" in declared and FAILED not in declared
    recs = [{"kind": "run_started", "ts": "t"}, {"kind": "unit_entered", "unit": "draft"},
            {"kind": "check", "unit": "draft", "result": "FAIL", "environmental": False, "failed": [FAILED, "draft"]},
            {"kind": "pause", "unit": "draft", "pause_kind": "escalation", "reason": "check"}]
    log = tmp_path / "run.jsonl"
    log.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    root = tmp_path / ".tempergraph"
    root.mkdir()
    row = {"thread_id": f"{spec.name}/R-2", "workflow": spec.name, "workflow_version": "v1", "exit_code": 3}
    (root / "ledger.jsonl").write_text(json.dumps({"kind": "run_segment", **row}) + "\n", encoding="utf-8")
    record.record_exit(root, spec, "R-2", log, {}, row)
    held = [f for f in record.read_findings(root, spec.name, "R-2") if f.get("cause") == "check_fail:draft"]
    # CFF-B1: a finding for each failed id, each holding that id alone
    assert sorted(i for f in held for i in f["failed"]) == sorted([FAILED, "draft"])
    assert all(len(f["failed"]) == 1 for f in held)
