"""A judge's faults are findings of the gate and criterion (JFF-AC1, JFF-AC2, JFF-AC4).

Runs use stand-in executors; the cases a run cannot script cheaply use run logs written by hand in the real line shape.
No model is called and no code host is read."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.improve import causes
from tempergraph.improve.record import read_findings, record_exit
from tempergraph.run.runner import resume
from tempergraph.store.layout import state_root_path

from .test_judge_cited_files_kept import run as cited_run
from .test_judge_cited_files_kept import touch
from .test_judge_grades_kept import block, met, three
from .test_repeated_block_pause import drive, review_spec, rv
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, registry, with_outcome_spec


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


def findings_of(repo: Path, task: str = "T-1") -> list[dict[str, Any]]:
    return read_findings(state_root_path(repo), "demo", task)


def unread_run(repo: Path, task: str = "T-1") -> None:
    """A run whose draft gate pauses for an unread place on its two blockers."""
    unread = {"status": "PARTIAL", "unread": True, "evidence": "not opened", "place": "notes.md", "fix": "open it"}
    ex = standin("claude", steps=[DRAFT], judges=[judge(block([unread, unread, met()]))] * 3)
    out = go(repo, ex, three(), task=task)
    assert out.payload["reason"] == "unread_place", out.message


def test_jff_ac1_a_pause_names_the_criteria_it_pauses_for(repo: Path) -> None:
    """AC 5, JFF-AC1: three real runs, an unread place on two criteria, UNVERIFIABLE beside UNMET, and a repeat
    beside a first block."""
    unread_run(repo)
    found = findings_of(repo)
    unread = named(found, "judge_unread_place")
    assert set(unread) == {("draft", "judge_unread_place:c-file"), ("draft", "judge_unread_place:c-two")}
    assert all((f["class"], f["side"], f["count"]) == ("fault", "workflow", 1)
               and f["failed"] == [f["cause"].split(":")[1]] for f in unread.values())
    assert "escalation:unread_place" in {f["cause"] for f in found}  # the catch-all finding of the pause stays

    gap = block([{"status": "UNVERIFIABLE", "evidence": "cannot run it"}, {"status": "UNMET", "evidence": "no"}, met()])
    out = go(repo, standin("claude", steps=[DRAFT], judges=[judge(gap)] * 3), three(), task="T-2")
    assert out.payload["reason"] == "unresolved_gap", out.message
    found = findings_of(repo, "T-2")
    assert set(named(found, "judge_unverifiable")) == {("draft", "judge_unverifiable:c-file")}
    assert "gap_escalation" in {f["cause"] for f in found}

    ex = standin("claude", steps=[DRAFT, REVIEW] * 2,
                 judges=[judge(), judge(rv("UNMET", "MET")), judge(), judge(rv("UNMET", "UNMET"))])
    out = go(repo, ex, review_spec(), task="T-3")
    assert out.payload["reason"] == "block_repeat", out.message
    found = findings_of(repo, "T-3")
    assert set(named(found, "judge_repeated_block")) == {("review", "judge_repeated_block:c1")}
    assert "escalation:block_repeat" in {f["cause"] for f in found}
    for base in ("judge_unread_place", "judge_unverifiable", "judge_repeated_block", "judge_flip"):
        c = causes.cause_of(f"{base}:c1")
        assert (c.klass, c.side, c.detail) == ("fault", "workflow", "id") and c.remedy


@pytest.mark.parametrize(("effect", "flips"), [(lambda work: None, {("draft", "judge_flip:c-file")}), (touch, set())],
                         ids=["identical", "changed"])
def test_jff_ac1_a_flip_needs_the_cited_file_to_be_identical(
        repo: Path, effect: Callable[[Path], None], flips: set[tuple[str, str]]) -> None:
    """JFF-AC1: a real run graded PARTIAL then MET with the file identical makes `judge_flip`, a changed file none."""
    cited_run(repo, "README.md:1", effect)
    got = named(findings_of(repo), "judge_flip")
    assert set(got) == flips
    assert all((f["class"], f["side"], f["count"], f["failed"]) == ("fault", "workflow", 1, ["c-file"])
               for f in got.values())


def test_jff_ac2_two_threads_give_one_fingerprint_and_another_criterion_another(repo: Path) -> None:
    """JFF-AC2: two real runs of one workflow."""
    unread_run(repo, "T-1")
    unread_run(repo, "T-2")
    one, two = ({f["cause"]: f["fingerprint"] for f in findings_of(repo, t)
                 if f["cause"].startswith("judge_unread_place:")} for t in ("T-1", "T-2"))
    assert one == two and len(set(one.values())) == len(one) == 2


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


def test_jff_ac2_the_same_pause_at_two_visits_and_another_gate(tmp_path: Path) -> None:
    """JFF-AC2: the visit is no part of the fingerprint, the gate is."""
    def fp(task: str, unit: str, crit: str, visit: int = 1) -> str:
        recs = [entered(unit, visit), judged(unit, {crit: "PARTIAL"}, (crit,)), paused(unit, "unread_place")]
        got = named(exit_of(tmp_path, task, recs), "judge_unread_place")
        return str(got[(unit, f"judge_unread_place:{crit}")]["fingerprint"])
    one = fp("T-1", "a", "c1")
    assert fp("T-3", "a", "c1", visit=2) == one
    assert fp("T-5", "b", "c1") != one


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
