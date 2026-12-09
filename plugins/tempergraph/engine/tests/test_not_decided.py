"""A check's `maybe` finding or `MAYBE` result is read as not decided, with a reason, on the `check` record (NDC-B1, NDC-B7).

The fixture names no workflow package: a step `a`, then a script unit `s` whose gate has a scripted check (read from a
state file) and no judge.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.contracts import CheckFinding, WorkflowSpec
from tempergraph.executors.standins import answer, standin
from tempergraph.run import checks as checkmod

from .fixtures.workflows import crit, named
from .test_run import go, judge, records

A_DONE = answer("Done", session_id="s-a")
STATE_ENV = "NOT_DECIDED_STATE"
KEY = "sk-ant-api03-" + "A1b2C3d4" * 6


def _state() -> Path:
    return Path(os.environ[STATE_ENV])


@pytest.fixture(autouse=True)
def _state_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(STATE_ENV, str(tmp_path / "not-decided-state.json"))
    _state().write_text(json.dumps({"plan": [], "checked": 0}))


def plan(*results: dict[str, Any]) -> None:
    state = json.loads(_state().read_text())
    state["plan"] = list(results)
    _state().write_text(json.dumps(state))


def script_call(ctx: Any) -> dict[str, str]:
    return {}


def planned_check(ctx: Any) -> CheckResult:
    state = json.loads(_state().read_text())
    state["checked"] += 1
    _state().write_text(json.dumps(state))
    got = state["plan"][min(state["checked"], len(state["plan"])) - 1]
    return CheckResult(result=got["result"], evidence="evidence", reason=got.get("reason", ""),
                       findings=[CheckFinding(**f) for f in got.get("findings", [])])


def fixture() -> WorkflowSpec:
    units = {
        "a": Step(prompt="Do {request}", tools=["read"],
                  gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
        "s": Script(call=script_call, summary="A script unit", gate=Gate(check=planned_check)),
    }
    return named(Workflow(order=["a", "s"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step and a script unit with a check")))


def check_record(repo: Path) -> dict[str, Any]:
    found = [r for r in records(repo) if r["kind"] == "check" and r.get("unit") == "s"]
    assert found, "no check record of the script unit"
    return found[0]


def run_once(repo: Path, result: dict[str, Any]) -> dict[str, Any]:
    plan(result)
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    go(repo, ex, fixture())
    return check_record(repo)


def maybe_finding(criterion: str | None, message: str) -> dict[str, Any]:
    return {"status": "maybe", "criterion": criterion, "message": message}


def test_ndc_ac1_a_maybe_finding_gives_its_message_as_the_reason(repo: Path) -> None:  # NDC-AC1 (NDC-B1)
    rec = run_once(repo, {"result": "MAYBE", "findings": [maybe_finding("c-a", "could not read the log")]})
    assert rec["result"] == "MAYBE"
    assert rec["not_decided"] == [{"criterion": "c-a", "reason": "could not read the log"}]


def test_ndc_ac1_a_maybe_result_gives_its_reason_with_no_finding(repo: Path) -> None:  # NDC-AC1 (NDC-B1)
    rec = run_once(repo, {"result": "MAYBE", "reason": "the service was down"})
    assert rec["not_decided"] == [{"criterion": "check", "reason": "the service was down"}]


def test_ndc_ac1_a_maybe_result_with_neither_reads_no_reason_given(repo: Path) -> None:  # NDC-AC1 (NDC-B1)
    rec = run_once(repo, {"result": "MAYBE"})
    assert rec["not_decided"] == [{"criterion": "check", "reason": "no reason given"}]


def test_ndc_ac1_a_finding_naming_no_criterion_reads_as_check(repo: Path) -> None:  # NDC-AC1 (NDC-B1)
    rec = run_once(repo, {"result": "MAYBE", "findings": [maybe_finding(None, "unsure")]})
    assert rec["not_decided"] == [{"criterion": "check", "reason": "unsure"}]


def test_ndc_ac1_a_pass_record_has_no_not_decided(repo: Path) -> None:  # NDC-AC1 (NDC-B7)
    rec = run_once(repo, {"result": "PASS", "findings": [{"status": "pass", "criterion": "c-a"}]})
    assert "not_decided" not in rec


def test_ndc_ac1_a_reason_is_scrubbed_and_cut_to_one_short_line(repo: Path) -> None:  # NDC-AC1 (NDC-B7)
    rec = run_once(repo, {"result": "MAYBE", "reason": f"line one {KEY}\nline two " + "x" * 400})
    reason = rec["not_decided"][0]["reason"]
    assert "A1b2C3d4" not in reason and "\n" not in reason and len(reason) <= 200


def test_ndc_ac1_a_record_written_before_the_field_reads_as_none(repo: Path) -> None:  # NDC-AC1 (NDC-B7)
    old = {"kind": "check", "unit": "s", "result": "MAYBE"}  # written before `not_decided` existed
    assert old.get("not_decided") is None
    assert checkmod.not_decided(CheckResult(result="PASS")) == []
    assert checkmod.not_decided(CheckResult(result="FAIL", reason="x")) == []
