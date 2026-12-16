"""A check's result may state that a criterion cannot be met and name a back target (CNM-B8, CNM-B11, CBT-B2).

The fixture names no workflow package: a step `a`, then a script unit `s` whose gate has a check and no judge. The
check is a module-level function that returns the result its state file plans.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.contracts import CallableRef, CheckFinding, Criterion, GateSpec, WorkflowSpec
from tempergraph.executors.standins import answer, standin
from tempergraph.run.check_worker import result_from
from tempergraph.run.checks import CheckContext, run_check

from .fixtures.workflows import crit, named
from .test_run import go, judge, records

A_DONE = answer("Done", session_id="s-a")
STATE_ENV = "CHECK_STATES_CRITERION_STATE"


def _state() -> Path:
    return Path(os.environ[STATE_ENV])


@pytest.fixture(autouse=True)
def _state_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(STATE_ENV, str(tmp_path / "state.json"))
    _state().write_text(json.dumps({"plan": [], "checked": 0}))


def plan(*results: dict[str, Any]) -> None:
    _state().write_text(json.dumps({"plan": list(results), "checked": 0}))


def script_call(ctx: Any) -> dict[str, str]:
    return {}


def planned_check(ctx: Any) -> CheckResult:
    state = json.loads(_state().read_text())
    state["checked"] += 1
    _state().write_text(json.dumps(state))
    got = state["plan"][min(state["checked"], len(state["plan"])) - 1]
    return CheckResult(result=got.get("result", "PASS"), evidence="evidence",
                       findings=[CheckFinding(**f) for f in got.get("findings", [])],
                       back_to=got.get("back_to"), cannot_be_met=got.get("cannot_be_met", {}))


def fixture(**gate: Any) -> WorkflowSpec:
    fields: dict[str, Any] = {"check": planned_check, "criteria": [crit("c-s"), crit("c-t")]}
    fields.update(gate)
    units = {
        "a": Step(prompt="Do {request}", tools=["read"],
                  gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
        "s": Script(call=script_call, summary="A script unit", gate=Gate(**fields)),
    }
    return named(Workflow(order=["a", "s"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step and a script unit that states facts")))


def checks(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "check"]


def drive(repo: Path, *results: dict[str, Any], **gate: Any) -> list[dict[str, Any]]:
    plan(*results)
    go(repo, standin("claude", steps=[A_DONE, A_DONE], judges=[judge(), judge()]), fixture(**gate))
    return checks(repo)


def read_in_process(tmp_path: Path, result: dict[str, Any], **gate: Any) -> tuple[CheckResult, list[str]]:
    """The engine's own reading of one result, with no worker process between the check and the engine."""
    plan(result)
    spec = GateSpec(check=CallableRef(module=__name__, qualname="planned_check"),
                    criteria=(Criterion(text="-", id="c-s"), Criterion(text="-", id="c-t")), **gate)
    return run_check(spec, CheckContext(unit="s", workdir=tmp_path, request={}))


STATEMENTS = ["not an object", {"c-unknown": "fact"}, {"c-s": 7}, {"c-s": ["fact"]}]


@pytest.mark.parametrize("statement", STATEMENTS)
def test_the_engine_refuses_a_statement_it_cannot_read(tmp_path: Path, statement: Any) -> None:  # CNM-AC11
    res, notes = read_in_process(tmp_path, {"cannot_be_met": statement})
    assert res.result == "FAIL" and not res.environmental and res.cannot_be_met == {}
    assert notes and notes[0].startswith("check_statement_invalid")


def test_the_engine_keeps_a_statement_as_one_scrubbed_line(tmp_path: Path) -> None:  # CNM-AC8, CNM-AC11
    res, notes = read_in_process(tmp_path, {"cannot_be_met": {"c-s": "one\n two", "c-t": "  \n "}})
    assert res.result == "PASS" and notes == [] and res.cannot_be_met == {"c-s": "one two"}


def test_the_engine_refuses_a_back_target_it_cannot_use(tmp_path: Path) -> None:  # CBT-AC2
    fail = {"status": "fail", "criterion": "c-s", "message": "bad"}
    judged = {"on_fail": "back", "back_targets": ("a", "b")}
    for result in ({"result": "FAIL", "findings": [fail], "back_to": "z"}, {"result": "FAIL", "findings": [fail]}):
        res, notes = read_in_process(tmp_path, result, **judged)
        assert res.result == "FAIL" and not res.environmental
        assert notes and notes[0].startswith("check_back_target_invalid")
    res, notes = read_in_process(tmp_path, {"result": "FAIL", "findings": [fail], "back_to": "b"}, **judged)
    assert notes == [] and res.back_to == "b"
    res, notes = read_in_process(tmp_path, {"result": "FAIL", "findings": [fail], "back_to": "z"})  # on_fail retry
    assert notes == [] and res.back_to == "z"  # nothing reads it there, nothing refuses it


def test_a_statement_is_kept_as_scrubbed_one_line_texts(repo: Path) -> None:  # CNM-AC8
    canary = "api_key=" + "Zq9" * 8
    long = "x" * 400
    got = drive(repo, {"cannot_be_met": 5},  # refused: a retry is spent and its record holds no key
                {"cannot_be_met": {"c-s": f"line one\n  line two {canary}", "c-t": long}})
    assert "cannot_be_met" not in got[0]
    held = got[1]["cannot_be_met"]
    assert held["c-s"] == "line one line two api_key=[redacted]" and "\n" not in held["c-s"]
    assert canary not in json.dumps(got[1])
    assert held["c-t"] == "x" * 300


def test_a_check_with_no_statement_has_no_key(repo: Path) -> None:  # CNM-AC8
    got = drive(repo, {"result": "PASS"}, {"cannot_be_met": {"c-s": "   "}})
    assert "cannot_be_met" not in got[0]


def test_a_text_of_blanks_states_nothing(repo: Path) -> None:  # CNM-AC11
    got = drive(repo, {"cannot_be_met": {"c-s": " \n\t "}}, {"result": "PASS"})
    assert "cannot_be_met" not in got[0] and got[0]["result"] == "PASS"
    assert not any(n.startswith("check_statement_invalid") for n in got[0]["notes"])


@pytest.mark.parametrize("statement", ["not an object", {"c-unknown": "fact"}, {"c-s": 7}, {"c-s": ["fact"]}])
def test_a_statement_that_cannot_be_read_is_refused_as_a_raising_check(  # CNM-AC11
        repo: Path, statement: Any) -> None:
    got = drive(repo, {"cannot_be_met": statement})
    first = got[0]
    assert first["result"] == "FAIL" and first["environmental"] is False
    assert any(n.startswith("check_statement_invalid") for n in first["notes"])
    assert "cannot_be_met" not in first
    assert len(got) > 1  # a retry was spent


def test_a_back_target_the_gate_does_not_list_is_refused(repo: Path) -> None:  # CBT-AC2
    finding = {"status": "fail", "criterion": "c-s", "message": "bad"}
    got = drive(repo, {"result": "FAIL", "findings": [finding], "back_to": "elsewhere"},
                on_fail="back", back_targets=["a"])
    first = got[0]
    assert first["result"] == "FAIL" and first["environmental"] is False
    assert any(n.startswith("check_back_target_invalid") for n in first["notes"])


def test_a_listed_back_target_is_not_refused(repo: Path) -> None:  # CBT-AC2
    finding = {"status": "fail", "criterion": "c-s", "message": "bad"}
    got = drive(repo, {"result": "FAIL", "findings": [finding], "back_to": "a"}, {"result": "PASS"},
                on_fail="back", back_targets=["a"])
    assert not any(n.startswith("check_back_target_invalid") for r in got for n in r["notes"])


def test_the_worker_document_carries_both_fields() -> None:  # CNM-AC8, CBT-AC2
    res = result_from({"result": "FAIL", "back_to": "a", "cannot_be_met": {"c-s": "fact"}})
    assert res.back_to == "a" and res.cannot_be_met == {"c-s": "fact"}
    bare = result_from({"result": "PASS"})
    assert bare.back_to is None and bare.cannot_be_met == {}
