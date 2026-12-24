"""A judge's faults are findings of the gate and criterion (JFF-AC1, JFF-AC2, JFF-AC4).

Run logs are written by hand in the real line shape; no model is called and no code host is read."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.improve import causes
from tempergraph.improve.record import read_findings, record_exit
from tempergraph.run.runner import resume
from tempergraph.store.layout import state_root_path

from .test_repeated_block_pause import drive, review_spec, rv
from .test_run import NO_SLEEP, registry, with_outcome_spec


def judged(unit: str, grades: dict[str, str], blockers: tuple[str, ...], *, attempt: int = 1,
           **extra: Any) -> dict[str, Any]:
    return {"kind": "judgement", "unit": unit, "item": None, "attempt": attempt, "blockers": list(blockers),
            "statuses": [{"n": i, "id": c, "status": s} for i, (c, s) in enumerate(grades.items(), 1)], **extra}


def paused(unit: str, reason: str, **extra: Any) -> dict[str, Any]:
    return {"kind": "pause", "unit": unit, "item": None, "pause_kind": "escalation", "reason": reason, **extra}


def entered(unit: str, visit: int) -> dict[str, Any]:
    return {"kind": "unit_entered", "unit": unit, "visit": visit}


def named(found: list[dict[str, Any]], base: str) -> dict[tuple[str, str], dict[str, Any]]:
    return {(f["unit"], f["cause"]): f for f in found if f["cause"].split(":", 1)[0] == base}


def test_jff_ac1_a_pause_names_the_criteria_it_pauses_for() -> None:
    """AC 5, JFF-AC1: unread place on two criteria, UNVERIFIABLE beside UNMET, a repeat beside a first block."""
    recs = [
        judged("a", {"c1": "PARTIAL", "c2": "UNMET"}, ("c1", "c2")), paused("a", "unread_place"),
        judged("b", {"c1": "UNVERIFIABLE", "c2": "UNMET"}, ("c1", "c2")), paused("b", "unresolved_gap"),
        entered("d", 1), judged("d", {"c1": "UNMET", "c2": "UNMET"}, ("c1", "c2")),
        paused("d", "block_repeat", block_repeat=[{"criterion": "c1", "visits": [{"visit": 1}, {"visit": 2}]}]),
    ]
    found = causes.derive(recs)
    unread = named(found, "judge_unread_place")
    assert set(unread) == {("a", "judge_unread_place:c1"), ("a", "judge_unread_place:c2")}
    assert all(f["count"] == 1 and f["failed"] == [f["cause"].split(":")[1]] for f in unread.values())
    assert set(named(found, "judge_unverifiable")) == {("b", "judge_unverifiable:c1")}
    assert set(named(found, "judge_repeated_block")) == {("d", "judge_repeated_block:c1")}
    for base in ("judge_unread_place", "judge_unverifiable", "judge_repeated_block", "judge_flip"):
        c = causes.cause_of(f"{base}:c1")
        assert (c.klass, c.side, c.detail) == ("fault", "workflow", "id") and c.remedy
    # the catch-all findings of the same pauses stay
    assert {f["cause"] for f in found if f["unit"] == "a"} >= {"escalation:unread_place"}
    assert "gap_escalation" in {f["cause"] for f in found if f["unit"] == "b"}
    assert "escalation:block_repeat" in {f["cause"] for f in found if f["unit"] == "d"}


def exit_of(tmp_path: Path, task: str, recs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    spec = with_outcome_spec()
    root = tmp_path / "state"
    root.mkdir(exist_ok=True)
    log = tmp_path / f"{task}.jsonl"
    log.write_text("", encoding="utf-8")
    row = {"thread_id": f"{spec.name}/{task}", "workflow": spec.name, "workflow_version": "v1", "exit_code": 3}
    with (root / "ledger.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"kind": "run_segment", **row}) + "\n")
    record_exit(root, spec, task, log, {}, row, seg=recs)
    return read_findings(root, spec.name, task)


def test_jff_ac1_a_flip_needs_the_cited_file_to_be_identical(tmp_path: Path) -> None:
    """JFF-AC1: PARTIAL then MET with the file identical makes `judge_flip:c1`, a changed file makes none."""
    def pair(changed: int) -> list[dict[str, Any]]:
        return [judged("a", {"c1": "PARTIAL"}, ("c1",)),
                judged("a", {"c1": "MET"}, (), attempt=2, files_since={"c1": {"cited": 1, "changed": changed}})]
    same = named(exit_of(tmp_path, "S-1", pair(0)), "judge_flip")
    assert set(same) == {("a", "judge_flip:c1")}
    (line,) = same.values()
    assert (line["class"], line["side"], line["count"], line["failed"]) == ("fault", "workflow", 1, ["c1"])
    assert named(exit_of(tmp_path, "S-2", pair(1)), "judge_flip") == {}


def test_jff_ac4_the_answer_reaches_the_finding_once_the_pause_is_answered(repo: Path) -> None:
    """AC 6, JFF-AC4 (JFF-B7): the finding is made at the exit that pauses, before any answer; the exit after the
    decision gives it the operator reason."""
    out, ex = drive(repo, [rv("UNMET", "MET"), rv("UNMET", "MET")])
    assert out.payload["reason"] == "block_repeat", out.message

    def answers() -> dict[str, int]:
        (f,) = [x for x in read_findings(state_root_path(repo), "demo", "T-1")
                if x["cause"] == "judge_repeated_block:c1"]
        return dict(f["repeat_facts"]["answers"])

    assert answers() == {"not answered": 1}
    resume(review_spec(), "T-1", repo, registry(ex), decision="stop",
           settings=dataclasses.replace(NO_SLEEP, operator_reason="plan"))
    assert answers() == {"plan": 1}


def test_jff_ac1_a_childs_flip_is_the_child_workflows_finding(tmp_path: Path) -> None:
    """JFF-AC1, JFF-AC2 (SWF-B9): a flip in a sub-workflow child's gate carries the child workflow's name and a
    fingerprint of its own, and a parent's grade and a child's of one unit name make no flip."""
    started = {"kind": "run_started", "children": {"sub": {"workflow": "kid", "workflow_version": "1"}}}
    first = judged("a", {"c1": "PARTIAL"}, ("c1",))
    then = judged("a", {"c1": "MET"}, (), attempt=2, files_since={"c1": {"cited": 1, "changed": 0}})
    (own,) = named(exit_of(tmp_path, "P-1", [first, then]), "judge_flip").values()
    (kid,) = named(exit_of(tmp_path, "K-1", [started, {**first, "child": "sub"}, {**then, "child": "sub"}]),
                   "judge_flip").values()
    assert (kid["workflow"], kid["child"]) == ("kid", "sub") and kid["fingerprint"] != own["fingerprint"]
    assert named(exit_of(tmp_path, "M-1", [started, first, {**then, "child": "sub"}]), "judge_flip") == {}


def test_jff_ac2_one_fingerprint_for_a_workflow_gate_criterion_and_fault_word(tmp_path: Path) -> None:
    """JFF-AC2: two threads, two visits, another criterion and another gate."""
    def fp(task: str, unit: str, crit: str, visit: int = 1) -> str:
        recs = [entered(unit, visit), judged(unit, {crit: "PARTIAL"}, (crit,)), paused(unit, "unread_place")]
        got = named(exit_of(tmp_path, task, recs), "judge_unread_place")
        return str(got[(unit, f"judge_unread_place:{crit}")]["fingerprint"])
    one = fp("T-1", "a", "c1")
    assert fp("T-2", "a", "c1") == one
    assert fp("T-3", "a", "c1", visit=2) == one
    assert len({one, fp("T-4", "a", "c2"), fp("T-5", "b", "c1")}) == 3


def test_jff_ac4_a_repeated_block_carries_the_facts_a_program_can_tell() -> None:
    """JFF-AC4: text, files and answers counts, and no other member."""
    recs: list[dict[str, Any]] = []
    plan = {  # visit: (digest, files_since, answer)
        1: ("A", None, None),
        2: ("A", {"c1": {"cited": 2, "changed": 1}}, {"operator_reason": "request"}),
        3: ("B", {"c1": {"cited": 1, "changed": 0}}, {}),
        4: (None, {"c1": {"cited": 0, "changed": 0}}, {"operator_reason": "judge_error"}),
        5: (None, None, None),
    }
    for v, (digest, since, answer) in plan.items():
        recs += [entered("g", v), judged("g", {"c1": "UNMET"}, ("c1",), attempt=1, **(
            {"digests": {"c1": {"digest": digest, "chars": 9}}} if digest else {}), **(
            {"files_since": since} if since else {}))]
        if v > 1:
            recs.append(paused("g", "block_repeat", block_repeat=[
                {"criterion": "c1", "visits": [{"visit": v - 1}, {"visit": v}]}]))
        if answer is not None:
            recs.append({"kind": "human", "unit": "g", "item": None, "decision": "retry", **answer})
    (f,) = [x for x in causes.derive(recs) if x["cause"] == "judge_repeated_block:c1"]
    assert f["count"] == 4
    assert f["repeat_facts"] == {
        "text": {"same": 1, "different": 1, "not recorded": 2},
        "files": {"changed": 1, "unchanged": 1, "not recorded": 2},
        "answers": {"request": 1, "not given": 1, "judge_error": 1, "not answered": 1},
    }
    assert [x for x in causes.derive(recs) if x["cause"] == "judge_unread_place:c1"] == []
