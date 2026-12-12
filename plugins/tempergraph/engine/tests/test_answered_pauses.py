"""The detail document gives each unit its answered pauses (RDD-AC16, RDD-AC17, RDD-AC18), read after the thread
moved on, with and without `--unit`, from state that real runs of fixture workflows wrote."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Ask, CheckFinding, CheckResult, Gate, Judge, Question, Routing, Step, Workflow
from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.durability import engine_file
from tempergraph.durability.checkpoint import pause_history
from tempergraph.executors.standins import answer, standin
from tempergraph.run.log import RunLog
from tempergraph.run.runner import resume, start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, named, two_step
from .test_agent_reason import PERSON, decide
from .test_cli import cli
from .test_map_concurrent import THREE, ByItem, concurrent
from .test_map_concurrent import go as map_go
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, registry, verdict_block
from .test_subworkflow_pause import paused  # noqa: F401, F811  (a fixture: a parent paused inside its child)
from .test_subworkflow_run import parent

CANARY = "sk-ant-CANARY0123456789abcdef"
UNV = judge(verdict_block("UNVERIFIABLE"))
KEYS = {"kind", "reason", "item", "decisions", "blockers", "tool_access", "guard", "questions", "answer"}


def _detail(repo: Path, spec: Any, name: str = "demo", task: str = "T-1", *extra: str) -> dict[str, Any]:
    code, doc, err = cli(repo, None, "status", f"{name}/{task}", "--detail", "--json", *extra,
                         catalog=Catalog(specs={name: spec}))
    assert code == 0, err
    assert isinstance(doc, dict)
    return doc


def _unit(doc: dict[str, Any], name: str) -> dict[str, Any]:
    (u,) = [u for u in doc["units"] if u["name"] == name]
    return u


def _both(repo: Path, spec: Any, unit: str, task: str = "T-1", name: str = "demo") -> list[list[dict[str, Any]]]:
    """The unit's answered pauses read without and with `--unit`: the two builds agree."""
    plain = _unit(_detail(repo, spec, name, task), unit)["answered_pauses"]
    scoped = _unit(_detail(repo, spec, name, task, "--unit", unit), unit)["answered_pauses"]
    assert plain == scoped
    return [plain]


def _log_path(repo: Path, task: str = "T-1", name: str = "demo") -> Path:
    return run_dir(state_root_path(repo), name, task) / "run.jsonl"


def _twice(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW, REVIEW, REVIEW], judges=[judge(), UNV, UNV, judge()])
    assert go(repo, ex).exit_code is ExitCode.PAUSED
    assert decide(repo, ex, "retry", PERSON, operator_reason="judge_error").exit_code is ExitCode.PAUSED
    assert decide(repo, ex, "proceed", PERSON).exit_code is ExitCode.FINISHED


def test_rdd_ac16_the_history_holds_the_pause_with_its_blockers(repo: Path) -> None:  # RDD-AC16, AC 2
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), UNV])
    assert go(repo, ex).exit_code is ExitCode.PAUSED
    got = pause_history(engine_file.checkpoint_of(state_root_path(repo), "demo", "T-1"), two_step(), "demo/T-1")
    assert got is not None
    (held,) = [e["payload"] for e in got if e["unit"] == "review"]
    assert isinstance(held["blockers"], list) and "decisions" in held


def test_rdd_ac16_a_gate_answered_and_paused_again_gives_both_pauses_in_the_order_asked(repo: Path) -> None:  # RDD-AC16, AC 2
    _twice(repo)
    (pauses,) = _both(repo, two_step(), "review")
    assert len(pauses) == 2
    for p in pauses:
        assert set(p) >= KEYS
        assert p["kind"] == "escalation" and p["item"] is None and "proceed" in p["decisions"]
        assert isinstance(p["blockers"], list) and isinstance(p["tool_access"], list)
        assert isinstance(p["questions"], list)
    assert [p["answer"] for p in pauses] == [
        {"decision": "retry", "operator_reason": "judge_error"}, {"decision": "proceed", "operator_reason": None}]
    assert _unit(_detail(repo, two_step()), "draft")["answered_pauses"] == []  # a unit that never paused


def test_rdd_ac16_an_approval_gives_no_blockers_and_the_word_it_was_answered_with(repo: Path) -> None:  # RDD-AC16, RDD-AC18, AC 2
    base = two_step()
    review = base.units["review"]
    spec = dataclasses.replace(base, units={**base.units, "review": dataclasses.replace(
        review, gate=dataclasses.replace(review.gate, approval=True))})
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "approval", out.message
    done = resume(spec, "T-1", repo, registry(ex), decision="proceed",
                  settings=dataclasses.replace(NO_SLEEP, caller=PERSON, operator_reason="plan"))
    assert done.exit_code is ExitCode.FINISHED, done.message
    (pauses,) = _both(repo, spec, "review")
    (p,) = pauses
    assert p["kind"] == "approval" and p["blockers"] == [] and p["questions"] == []
    assert p["answer"] == {"decision": "proceed", "operator_reason": "plan"}


def _asking(text: str = "Which environment?") -> Any:
    units = {"details": Ask(questions=[Question("env", text), Question("ticket", "Which ticket?")]),
             "plan": Step(prompt="Plan for {request}", tools=["read"],
                          gate=Gate(judge=Judge(stance="V."), criteria=[crit("c1")]))}
    return named(Workflow(order=["details", "plan"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Ask, then plan")))


def _answer_questions(repo: Path, spec: Any) -> None:
    ex = standin("claude", steps=[answer("Planned.", session_id="s")], judges=[judge()])
    out = start(spec, "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    done = resume(spec, "T-1", repo, registry(ex), settings=dataclasses.replace(
        NO_SLEEP, answers={"env": "staging", "ticket": "PRJ-SECRET-1"}))
    assert done.exit_code is ExitCode.FINISHED, done.message


def test_rdd_ac16_a_question_set_gives_its_questions_and_the_decision_word_never_the_answer(repo: Path) -> None:  # RDD-AC16, AC 2
    spec = _asking()
    _answer_questions(repo, spec)
    (pauses,) = _both(repo, spec, "details")
    (p,) = pauses
    assert p["kind"] == "input" and [q["name"] for q in p["questions"]] == ["env", "ticket"]
    assert p["questions"][0]["text"] == "Which environment?"
    assert "PRJ-SECRET-1" not in json.dumps(p) and p["answer"]["decision"] in ("proceed", "answer")
    assert p["answer"]["operator_reason"] is None


def test_rdd_ac17_a_canary_in_a_question_is_in_no_part_of_the_detail_and_long_text_is_cut(repo: Path) -> None:  # RDD-AC17, AC 4
    spec = _asking(f"{CANARY} " + "x" * (500 - len(CANARY) - 1))
    _answer_questions(repo, spec)
    doc = _detail(repo, spec)
    assert CANARY not in json.dumps(doc)
    (p,) = _unit(doc, "details")["answered_pauses"]
    text = p["questions"][0]["text"]
    assert len(text) <= 200 and text.endswith("…")
    assert all(CANARY not in str(r) for r in json.loads("[" + ",".join(
        _log_path(repo).read_text().splitlines()) + "]") if r["kind"] == "pause")


def _failing_check(ctx: Any) -> CheckResult:
    return CheckResult(result="FAIL", evidence="e", findings=[CheckFinding(
        status="fail", criterion="c1", place="a.py:1", message=f"{CANARY} " + "y" * 500, fix="z" * 500)])


def _blocked(repo: Path) -> Any:
    units = {"work": Step(prompt="Do {request}", tools=["read"], gate=Gate(
        check=_failing_check, judge=Judge(stance="V."), criteria=[crit("c1")], retry_budget=0))}
    spec = named(Workflow(order=["work"], units=units, issue_repository="acme/x", routing=Routing(description="Work")))
    ex = standin("claude", steps=[answer("Done.", session_id="s")] * 2, judges=[judge()] * 2)
    out = start(spec, "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    done = resume(spec, "T-1", repo, registry(ex), decision="proceed",
                  settings=dataclasses.replace(NO_SLEEP, caller=PERSON))
    assert done.exit_code is ExitCode.FINISHED, done.message
    return spec


def test_rdd_ac17_a_canary_in_a_blocker_is_in_no_part_of_the_detail_and_long_text_is_cut(repo: Path) -> None:  # RDD-AC17, AC 4
    spec = _blocked(repo)
    doc = _detail(repo, spec)
    assert CANARY not in json.dumps(doc)
    (p,) = _unit(doc, "work")["answered_pauses"]
    assert p["blockers"], p
    for b in p["blockers"]:
        for value in b.values():
            assert not isinstance(value, str) or len(value) <= 200
    assert any(isinstance(v, str) and v.endswith("…") for b in p["blockers"] for v in b.values())
    pause = [json.loads(x) for x in _log_path(repo).read_text().splitlines() if '"kind": "pause"' in x or '"kind":"pause"' in x]
    assert pause and all("blockers" not in r and "y" * 50 not in json.dumps(r) for r in pause)


@pytest.mark.parametrize("history", [None, []])
def test_rdd_ac18_with_no_history_to_read_blockers_and_questions_are_null(
        repo: Path, monkeypatch: pytest.MonkeyPatch, history: Any) -> None:  # RDD-AC18, AC 2
    """The store cannot be read (None) or holds no `pause` entry for the pause ([]): the texts are null, never `[]`."""
    _twice(repo)
    monkeypatch.setattr("tempergraph.observe.detail.pause_history", lambda *a, **k: history)
    (pauses,) = _both(repo, two_step(), "review")
    assert len(pauses) == 2
    for p in pauses:
        assert p["blockers"] is None and p["questions"] is None and p["tool_access"] is None and p["guard"] is None
        assert p["kind"] == "escalation" and p["decisions"]
    assert pauses[0]["answer"]["decision"] == "retry"


def test_rdd_ac18_no_reason_on_the_record_gives_null_with_no_fallback_to_the_ledger(repo: Path) -> None:  # RDD-AC18, AC 2
    _twice(repo)
    path = _log_path(repo)
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    for r in rows:
        if r["kind"] == "human":
            r.pop("operator_reason", None)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    (pauses,) = _both(repo, two_step(), "review")
    assert [p["answer"]["operator_reason"] for p in pauses] == [None, None]
    assert "judge_error" in (state_root_path(repo) / "ledger.jsonl").read_text()  # the ledger row still holds it


def test_rdd_ac18_an_answer_with_no_open_pause_of_its_unit_is_ignored(repo: Path) -> None:  # RDD-AC18, AC 2
    _twice(repo)
    RunLog(_log_path(repo)).write("human", unit="draft", decision="proceed", caller=None, feedback=False,
                                  operator_reason="plan")
    doc = _detail(repo, two_step())
    assert _unit(doc, "draft")["answered_pauses"] == []
    assert len(_unit(doc, "review")["answered_pauses"]) == 2


def test_rdd_ac16_a_pause_inside_a_child_run_is_read_from_the_childs_namespace(
        paused: tuple[Path, Any]) -> None:  # noqa: F811  # RDD-AC16, AC 2
    repo, _ = paused
    ex = standin("claude", steps=[REVIEW], judges=[judge(), judge()])
    out = resume(parent(), "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    (pauses,) = _both(repo, parent(), "setup", name="deliver")
    (p,) = pauses
    assert p["kind"] == "approval" and p["blockers"] == [] and p["questions"] == []
    assert p["answer"]["decision"] == "proceed"


def test_rdd_ac16_two_paused_items_of_one_map_unit_are_paired_by_order(repo: Path) -> None:  # RDD-AC16, AC 2
    ex = ByItem(THREE[:2], touch={"phase.p1": "leak1.txt", "phase.p2": "leak2.txt"})
    spec = concurrent(concurrency=1, retry_budget=0)
    out = map_go(repo, spec, ex)
    assert out.exit_code is ExitCode.PAUSED, out.message
    for slot in ("phase.p1", "phase.p2"):  # two gates wait at once: each answer names its own
        out = resume(spec, "M-1", repo, registry(ex), decision="proceed", settings=dataclasses.replace(
            NO_SLEEP, caller=PERSON, unit=slot))
        assert out.exit_code in (ExitCode.PAUSED, ExitCode.FINISHED), out.message
    (pauses,) = _both(repo, spec, "phase", task="M-1")
    assert len(pauses) >= 2 and all(p["kind"] == "budget" for p in pauses)
    assert {p["item"] for p in pauses} == {"p1", "p2"}
    assert all(p["blockers"] and p["blockers"][0]["problem"] == "branch_changed_the_workspace" for p in pauses)


def test_rdd_ac16_two_paused_items_answered_out_of_order_each_keep_their_own_answer(repo: Path) -> None:  # RDD-AC16, RDD-B26, AC 2
    """Two items of one concurrent map wait at once; the person answers the second first and gives each its own reason."""
    ex = ByItem(THREE[:2], touch={"phase.p1": "leak1.txt", "phase.p2": "leak2.txt"})
    spec = concurrent(concurrency=1, retry_budget=0)
    out = map_go(repo, spec, ex)
    assert out.exit_code is ExitCode.PAUSED, out.message
    for slot, why in (("phase.p2", "plan"), ("phase.p1", "request")):
        out = resume(spec, "M-1", repo, registry(ex), decision="proceed", settings=dataclasses.replace(
            NO_SLEEP, caller=PERSON, unit=slot, operator_reason=why))
        assert out.exit_code in (ExitCode.PAUSED, ExitCode.FINISHED), out.message
    (pauses,) = _both(repo, spec, "phase", task="M-1")
    answered = {p["item"]: p["answer"]["operator_reason"] for p in pauses}
    assert answered["p1"] == "request" and answered["p2"] == "plan", pauses
    human = [json.loads(x) for x in _log_path(repo, "M-1").read_text().splitlines() if '"kind": "human"' in x
             or '"kind":"human"' in x]
    assert {h["item"]: h["operator_reason"] for h in human if h.get("item")} == {"p1": "request", "p2": "plan"}
