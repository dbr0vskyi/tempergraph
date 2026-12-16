"""A gate with no judge sends a failed check back to the target the check's result names (CBT-B1 to CBT-B3).

The fixture names no workflow package: steps `a` and `b`, then a script unit `s` whose gate has a check and no judge.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, WorkflowSpec
from tempergraph.executors.standins import answer, standin
from tempergraph.run.runner import resume

from .fixtures.workflows import crit, named
from .test_run import NO_SLEEP, go, judge, records, registry

DONE = answer("Done", session_id="s-x")
STATE_ENV = "CHOSEN_BACK_STATE"


def _state() -> Path:
    return Path(os.environ[STATE_ENV])


def _load() -> dict[str, Any]:
    return json.loads(_state().read_text())  # type: ignore[no-any-return]


@pytest.fixture(autouse=True)
def _state_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(STATE_ENV, str(tmp_path / "chosen-back-state.json"))
    _state().write_text(json.dumps({"plan": [], "checked": 0}))


def plan(*results: dict[str, Any]) -> None:
    state = _load()
    state["plan"] = list(results)
    _state().write_text(json.dumps(state))


def script_call(ctx: Any) -> dict[str, str]:
    return {}


def planned_check(ctx: Any) -> CheckResult:
    state = _load()
    state["checked"] += 1
    _state().write_text(json.dumps(state))
    got = state["plan"][min(state["checked"], len(state["plan"])) - 1]
    if got.get("unfinished"):  # a command that did not start: the result is not marked environmental
        from tempergraph.run.commands import CommandRun
        ctx.runs.append(CommandRun(argv=("tool",), not_started=True, reason="runner missing"))
    return CheckResult(result=got["result"], evidence="evidence", environmental=got.get("environmental", False),
                       back_to=got.get("back_to"), findings=[CheckFinding(**f) for f in got["findings"]])


def finding(criterion: str, message: str, status: str = "fail") -> dict[str, Any]:
    return {"status": status, "criterion": criterion, "message": message, "place": None, "fix": None}


def fail(back_to: str | None, *findings: dict[str, Any], environmental: bool = False) -> dict[str, Any]:
    return {"result": "FAIL", "environmental": environmental, "back_to": back_to, "findings": list(findings)}


PASS = {"result": "PASS", "findings": [{"status": "pass", "criterion": "c-ok"}]}


def fixture(targets: tuple[str, ...] = ("a", "b"), **gate: Any) -> WorkflowSpec:
    fields: dict[str, Any] = {"check": planned_check, "on_fail": "back", "back_targets": list(targets),
                              "criteria": [crit(c) for c in ("c-a", "c-b", "c-x", "c-y")]}
    fields.update(gate)
    units: dict[str, Any] = {
        n: Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit(f"c-{n}")]))
        for n in ("a", "b")}
    units["s"] = Script(call=script_call, summary="A script unit", gate=Gate(**fields))
    return named(Workflow(order=["a", "b", "s"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Two steps and a script unit that goes back")))


def run(repo: Path, spec: WorkflowSpec) -> tuple[Any, Any]:
    ex = standin("claude", steps=[DONE] * 8, judges=[judge()] * 8)
    return go(repo, ex, spec), ex


def entered(repo: Path, unit: str) -> list[tuple[int, str]]:
    return [(r["visit"], r["entered_from"]) for r in records(repo) if r["kind"] == "unit_entered" and r["unit"] == unit]


def test_the_check_names_each_target_and_each_has_its_own_budget(repo: Path) -> None:
    # task AC 1; CBT-AC1, CBT-AC3, HUM-AC11, HUM-AC12: back to b, then to a (another target, own loop budget), no retry
    plan(fail("b", finding("c-b", "b problem"), finding("c-b", "second")), fail("a", finding("c-a", "a problem")), PASS)
    out, ex = run(repo, fixture())
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert (2, "back:s") in entered(repo, "b")
    assert (2, "back:s") in entered(repo, "a")
    revisit = ex.calls[4].request.prompt
    assert "1. [c-b]: b problem" in revisit and "2. [c-b]: second" in revisit


def test_a_second_trip_to_the_same_target_spends_its_budget(repo: Path) -> None:  # CBT-AC3, HUM-AC12
    plan(fail("b", finding("c-x", "first")), fail("b", finding("c-y", "second")))
    out, _ = run(repo, fixture())
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "budget"
    assert "second" in json.dumps(out.payload)


def test_the_same_block_twice_pauses_as_block_repeat(repo: Path) -> None:  # CBT-AC3, RBP-B1
    plan(fail("a", finding("c-x", "first")), fail("a", finding("c-x", "again")))
    out, _ = run(repo, fixture())
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message


def test_a_person_may_send_the_paused_run_to_each_listed_target(repo: Path) -> None:  # CBT-AC3, HUM-AC12
    plan(fail("b", finding("c-x", "first")), fail("b", finding("c-y", "second")), PASS)
    spec = fixture()
    out, ex = run(repo, spec)
    assert out.exit_code is ExitCode.PAUSED
    again = resume(spec, "T-1", repo, registry(ex), decision="back:a", settings=NO_SLEEP)
    assert again.exit_code is ExitCode.FINISHED, again.message
    assert any(e[1] == "back:s" for e in entered(repo, "a"))


@pytest.mark.parametrize("named_target", [None, "nowhere"])
def test_a_result_naming_no_usable_target_spends_a_retry_and_goes_nowhere(repo: Path, named_target: str | None) -> None:
    # CBT-AC2: refused as a workflow fault, never a guessed target
    plan(fail(named_target, finding("c-x", "problem")), PASS)
    out, _ = run(repo, fixture())
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [v for v, _ in entered(repo, "a")] == [1] and [v for v, _ in entered(repo, "b")] == [1]
    checks = [r for r in records(repo) if r["kind"] == "check" and r.get("unit") == "s"]
    assert [c["result"] for c in checks] == ["FAIL", "PASS"]  # the refused result is a FAIL, the retry then passes
    assert checks[0]["environmental"] is False
    assert any(n.startswith("check_back_target_invalid") for n in checks[0]["notes"])
    spent = [r for r in records(repo) if r["kind"] == "budget" and r.get("unit") == "s"]
    assert [(r["counter"], r["used"]) for r in spent] == [("retries", 1)]  # exactly one retry, no loop counted


@pytest.mark.parametrize("targets", [("a", "b"), ("a",)])
def test_a_failed_result_with_an_unfinished_command_naming_an_unlisted_target_is_refused(
        repo: Path, targets: tuple[str, ...]) -> None:
    # task AC 1; CBT-AC2: a command run that did not start does not exempt a result that is not marked environmental
    plan({**fail("nowhere", finding("c-x", "problem")), "unfinished": True}, PASS)
    out, _ = run(repo, fixture(targets=targets))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [v for v, _ in entered(repo, "a")] == [1] and [v for v, _ in entered(repo, "b")] == [1]  # nothing entered
    checks = [r for r in records(repo) if r["kind"] == "check" and r.get("unit") == "s"]
    assert [c["result"] for c in checks] == ["FAIL", "PASS"] and checks[0]["environmental"] is False
    assert any(n.startswith("check_back_target_invalid") for n in checks[0]["notes"])
    spent = [r for r in records(repo) if r["kind"] == "budget" and r.get("unit") == "s"]
    assert [(r["counter"], r["used"]) for r in spent] == [("retries", 1)]


@pytest.mark.parametrize("named_target", [None, "a"])
def test_a_gate_listing_one_target_goes_there_named_or_not(repo: Path, named_target: str | None) -> None:
    # CBT-AC1, HUM-AC11: one target behaves as before
    plan(fail(named_target, finding("c-a", "problem")), PASS)
    out, _ = run(repo, fixture(targets=("a",)))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert (2, "back:s") in entered(repo, "a")


def test_an_environmental_result_pauses_before_a_target_is_read(repo: Path) -> None:  # CBT-AC3, HUM-AC11
    plan(fail(None, finding("c-x", "no git"), environmental=True))
    out, _ = run(repo, fixture())
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "escalation"
    assert [v for v, _ in entered(repo, "a")] == [1]


def test_an_environmental_result_naming_an_unlisted_target_is_not_refused(repo: Path) -> None:
    # CBT-AC2: pauses as an environmental escalation at once; no retry is spent on a refusal
    plan(fail("nowhere", finding("c-x", "no git"), environmental=True))
    out, _ = run(repo, fixture())
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "escalation"
    assert [v for v, _ in entered(repo, "a")] == [1] and [v for v, _ in entered(repo, "b")] == [1]
    checks = [r for r in records(repo) if r.get("kind") == "check" and r.get("unit") == "s"]
    assert len(checks) == 1 and "check_back_target_invalid" not in json.dumps(checks[0])
