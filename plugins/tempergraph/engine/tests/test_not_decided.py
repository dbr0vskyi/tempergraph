"""A check's `maybe` finding or `MAYBE` result is read as not decided, with a reason, on the `check` record (NDC-B1, NDC-B7).

The fixture names no workflow package: a step `a`, then a script unit `s` whose gate has a scripted check (read from a
state file) and no judge.
"""

from __future__ import annotations

import dataclasses
import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, WorkflowSpec
from tempergraph.executors.standins import answer, standin
from tempergraph.run import checks as checkmod
from tempergraph.run.commands import CommandRun
from tempergraph.run.judging import MECHANICAL_SENTENCE
from tempergraph.run.runner import resume

from .fixtures.workflows import crit, named
from .test_map_concurrent_writers import TWO, Writes, git, recs_of, writing
from .test_map_concurrent_writers import go as go_map
from .test_run import NO_SLEEP, go, judge, records, registry, verdict_block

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
    if got.get("run") == "not_started":
        ctx.runs.append(CommandRun(argv=("make", "test"), not_started=True))
    elif got.get("run") == "unfinished":
        ctx.runs.append(CommandRun(argv=("make", "test"), finished=False))
    return CheckResult(result=got["result"], evidence="evidence", reason=got.get("reason", ""),
                       environmental=bool(got.get("environmental")),
                       findings=[CheckFinding(**f) for f in got.get("findings", [])])


def joined_maybe(ctx: Any) -> CheckResult:
    """Passes every item of the map and returns `MAYBE` over the joined result (it runs in a worker process)."""
    if ctx.item is not None:
        return CheckResult(result="PASS", evidence="item", findings=[CheckFinding(status="pass", criterion="c-item")])
    return CheckResult(result="MAYBE", evidence="joined", findings=[
        CheckFinding(status="maybe", criterion="c-item", message="joined result unclear", place="one.txt")])


def joined_environmental(ctx: Any) -> CheckResult:
    if ctx.item is not None:
        return CheckResult(result="PASS", evidence="item", findings=[CheckFinding(status="pass", criterion="c-item")])
    return CheckResult(result="MAYBE", evidence="joined", environmental=True, findings=[
        CheckFinding(status="maybe", criterion="c-item", message="service down", place="one.txt")])


def judged_fixture(*criteria: Any) -> WorkflowSpec:
    """One step whose gate has a scripted check and a judge that grades `criteria`."""
    unit = Step(prompt="Do {request}", tools=["read"],
                gate=Gate(check=planned_check, judge=Judge(stance="V."), criteria=list(criteria) or [crit("c-a")]))
    return named(Workflow(order=["a"], units={"a": unit}, issue_repository="acme/x",
                          routing=Routing(description="A step with a check and a judge")))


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


# ---------------------------------------------------------------------------------------------
# What a gate does with a not-decided result (NDC-B2 to NDC-B6, NDC-B8)


def kinds(ex: Any) -> list[str]:
    return [c.request.kind for c in ex.calls]


def pause_at_a(repo: Path, spec: WorkflowSpec, result: dict[str, Any],
               judges: list[Any] | None = None) -> tuple[Any, Any]:
    plan(result)
    ex = standin("claude", steps=[A_DONE] * 3, judges=judges if judges is not None else [judge()] * 3)
    return go(repo, ex, spec), ex


def assert_no_retry_no_back(repo: Path, ex: Any) -> None:
    assert "retry" not in kinds(ex) and kinds(ex).count("step") == 1  # nothing re-ran, nothing was sent back
    assert not [r for r in records(repo) if r["kind"] in ("budget", "back")]  # no retry was spent


ENVIRONMENTAL = [
    pytest.param({"run": "not_started"}, id="not-started"),
    pytest.param({"run": "unfinished"}, id="unfinished"),
    pytest.param({"environmental": True}, id="marked"),
]


@pytest.mark.parametrize("how", ENVIRONMENTAL)
def test_ndc_ac2_a_maybe_result_takes_the_environmental_route(repo: Path, how: dict[str, Any]) -> None:  # NDC-AC2 (NDC-B3)
    out, ex = pause_at_a(repo, judged_fixture(), {
        "result": "MAYBE", "findings": [maybe_finding("c-a", "could not run the build")], **how})
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "environmental"
    assert [b["problem"] for b in out.payload["blockers"]] == ["could not run the build"]
    assert kinds(ex) == ["step"]  # no judge session
    assert_no_retry_no_back(repo, ex)


def test_ndc_ac2_a_person_answers_a_not_decided_pause_and_the_run_goes_on(repo: Path) -> None:  # NDC-AC2 (NDC-B5)
    out, ex = pause_at_a(repo, judged_fixture(), {"result": "MAYBE", "environmental": True})
    assert out.payload["reason"] == "environmental"
    done = resume(judged_fixture(), "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message


def test_ndc_ac3_the_judge_is_given_the_finding_its_reason_and_the_sentence(repo: Path) -> None:  # NDC-AC3 (NDC-B4); AC 2
    mech = dataclasses.replace(crit("c-m"), mechanical=True)
    spec = judged_fixture(crit("c-a"), mech)
    f = {"status": "maybe", "criterion": "c-m", "message": "the log was unreadable", "place": "build.log"}
    out, ex = pause_at_a(repo, spec, {"result": "MAYBE", "findings": [f]},
                         judges=[judge(verdict_block("MET", "MET"))])
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert kinds(ex) == ["step", "judge"]  # exactly one judge session
    prompt = ex.calls[1].request.prompt
    assert "the log was unreadable" in prompt and "build.log" in prompt and "could not decide" in prompt
    assert MECHANICAL_SENTENCE not in prompt  # the check's evidence is not taken as given
    assert_no_retry_no_back(repo, ex)


def test_ndc_ac3_a_passing_mechanical_finding_keeps_its_sentence(repo: Path) -> None:  # NDC-AC3 (NDC-B4)
    mech = dataclasses.replace(crit("c-m"), mechanical=True)
    out, ex = pause_at_a(repo, judged_fixture(crit("c-a"), mech), {
        "result": "PASS", "findings": [{"status": "pass", "criterion": "c-m", "message": "fine"}]},
        judges=[judge(verdict_block("MET", "MET"))])
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompt = ex.calls[1].request.prompt
    assert MECHANICAL_SENTENCE in prompt and "could not decide" not in prompt


def test_ndc_ac3_a_criterion_the_judge_cannot_verify_pauses_with_unresolved_gap(repo: Path) -> None:  # NDC-AC3 (NDC-B4)
    out, ex = pause_at_a(repo, judged_fixture(), {
        "result": "MAYBE", "findings": [maybe_finding("c-a", "unclear")]},
        judges=[judge(verdict_block("UNVERIFIABLE"))])
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "unresolved_gap"
    assert_no_retry_no_back(repo, ex)


def assert_asks_a_person(repo: Path, out: Any, ex: Any, problems: list[str], criteria: list[str]) -> None:
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "not_decided"
    assert [b["problem"] for b in out.payload["blockers"]] == problems
    assert [b["criterion"] for b in out.payload["blockers"]] == criteria
    assert_no_retry_no_back(repo, ex)


def test_ndc_ac4_a_gate_with_no_judge_asks_a_person(repo: Path) -> None:  # NDC-AC4 (NDC-B2, NDC-B5); AC 1
    plan({"result": "MAYBE", "findings": [maybe_finding("c-a", "could not decide")]})
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, fixture())  # the unit `s` has a check and no judge
    assert_asks_a_person(repo, out, ex, ["could not decide"], ["c-a"])
    assert kinds(ex) == ["step", "judge"]  # the judge of `a` only; none for `s`


def test_ndc_ac4_a_finding_with_no_criterion_asks_a_person_though_a_judge_exists(repo: Path) -> None:  # NDC-AC4 (NDC-B2)
    out, ex = pause_at_a(repo, judged_fixture(), {"result": "MAYBE", "findings": [maybe_finding(None, "unsure")]})
    assert_asks_a_person(repo, out, ex, ["unsure"], ["check"])
    assert kinds(ex) == ["step"]  # no judge session


def test_ndc_ac4_a_maybe_result_with_no_finding_and_no_reason_asks_a_person(repo: Path) -> None:  # NDC-AC4 (NDC-B6)
    out, ex = pause_at_a(repo, judged_fixture(), {"result": "MAYBE"})
    assert_asks_a_person(repo, out, ex, ["no reason given"], ["check"])
    assert kinds(ex) == ["step"]


def test_ndc_ac4_a_finding_of_a_criterion_the_judge_does_not_grade_asks_a_person(repo: Path) -> None:  # NDC-AC4 (NDC-B2)
    out, ex = pause_at_a(repo, judged_fixture(), {"result": "MAYBE", "findings": [maybe_finding("c-other", "odd")]})
    assert_asks_a_person(repo, out, ex, ["odd"], ["c-other"])
    assert kinds(ex) == ["step"]


def map_run(repo: Path, check: Any) -> tuple[Any, Writes]:
    ex = Writes(TWO, {"p1": {"one.txt": "1\n"}, "p2": {"two.txt": "2\n"}})
    return go_map(repo, writing(check=check), ex), ex


@pytest.mark.parametrize(("check", "reason"), [(joined_maybe, "not_decided"), (joined_environmental, "environmental")])
def test_ndc_ac5_a_not_decided_joined_check_blocks_the_map(repo: Path, check: Any, reason: str) -> None:  # NDC-AC5 (NDC-B8)
    out, ex = map_run(repo, check)
    assert out.exit_code is ExitCode.PAUSED, out.message
    payload = out.payload
    assert payload["unit"] == "phase" and payload["item"] is None and payload["reason"] == reason
    assert [(b["problem"], b["place"]) for b in payload["blockers"]] in (
        [("joined result unclear", "one.txt")], [("service down", "one.txt")])
    joined = [r for r in recs_of(repo, "check") if r["unit"] == "phase" and r["item"] is None]
    assert len(joined) == 1 and joined[0]["result"] == "MAYBE" and joined[0]["not_decided"]
    assert not [r for r in recs_of(repo, "budget") if r["unit"] == "phase"]  # no retry was spent
    assert len(ex.calls) == 6 and ex.calls[-1][0] == "judge"  # no item and no model session after the check
    assert not [c for c in ex.calls if c[1] == "join"]
    assert len(git(repo, "log", "--merges", "--format=%H", "tg/demo/M-1").split()) == 2  # the merges stay
