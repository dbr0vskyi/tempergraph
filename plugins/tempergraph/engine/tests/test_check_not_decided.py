"""A check result that is not decided: never a pass, never the step's failure, and one route for every workflow
(HUM-B27, HUM-B28; HUM-AC20, HUM-AC21; task q2 AC 1, AC 2). The fixture workflows name no workflow package
(ADR `the-engine-names-no-workflow`); every check and judge is scripted and every record comes from a run."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult, Gate, Judge, Routing, Script, Step, Value, Workflow, callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding
from tempergraph.executors.standins import answer, standin
from tempergraph.run.judging import MECHANICAL_SENTENCE
from tempergraph.run.runner import resume, start

from .fixtures.workflows import crit, named
from .test_check_at_base import ABSENT
from .test_check_repeat import spec_of, steps, writes
from .test_run import NO_SLEEP, go, judge, records, registry


def kinds(repo: Path, kind: str, task: str = "T-1") -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == kind]


# -- checks --------------------------------------------------------------------------------------------------


def undecided_whole(ctx: Any) -> CheckResult:  # today's MAYBE: no finding, no route word
    return CheckResult(result="MAYBE", reason="the registry gave no answer", evidence="registry: silent")


def maybe_and_fail(ctx: Any) -> CheckResult:
    return CheckResult(result="MAYBE", evidence="one open point, one failure", findings=[
        CheckFinding(status="maybe", criterion="c-file", message="could not tell"),
        CheckFinding(status="fail", criterion="c-file", place="notes.md", fix="write it", message="missing")])


def proved_nothing(ctx: Any) -> CheckResult:
    """The command ends before it runs anything, with the same exit in the workspace and at the base: the two equal
    codes say nothing about the change, so the check says so instead of calling it environmental."""
    if ctx.attempt > 1:
        return CheckResult(result="PASS", evidence="the corrected command ran", findings=[
            CheckFinding(status="pass", criterion="c-file")])
    here, there = ctx.run(ABSENT), ctx.run(ABSENT, at_base=True)
    return CheckResult(result="MAYBE", not_decided="command",
                       reason=f"the command ended before it ran anything (exit {here.exit_code} here, "
                              f"{there.exit_code} at the base)",
                       evidence=f"`{ABSENT}` exit {here.exit_code} at the gate and {there.exit_code} at the base")


def unstarted_command(ctx: Any) -> CheckResult:
    got = ctx.run("git status", min_start_s=10**6)  # no time left for it: it never starts (CHK-B4)
    return CheckResult(result="MAYBE", evidence=f"not started: {got.not_started}", findings=[
        CheckFinding(status="maybe", criterion="c-file", message="the lint command did not run")])


def open_point_for_the_judge(ctx: Any) -> CheckResult:
    return CheckResult(result="MAYBE", evidence="the notes file exists", findings=[
        CheckFinding(status="maybe", criterion="c-file", place="notes.md",
                     message="cannot tell whether the version line is the release's")])


def open_point_for_a_person(ctx: Any) -> CheckResult:
    return CheckResult(result="MAYBE", evidence="the licence needs a person", findings=[
        CheckFinding(status="maybe", criterion="c-file", not_decided="person",
                     message="whether the licence text may be quoted")])


# -- a gate with no judge ------------------------------------------------------------------------------------


def probe(ctx: Any) -> dict[str, str]:
    return {}


def script_spec() -> Any:
    units: dict[str, Any] = {
        "probe": Script(call=probe, produces={}, side_effects="none", gate=Gate(check=undecided_whole)),
        "marker": Step(prompt="Mark the run for {request}", tools=["read"], produces={"mark": Value(choices=["no", "yes"])},
                       gate=Gate(judge=Judge(stance="Verify.", brief="Read the mark"), criteria=[crit("c-mark")])),
    }
    return named(Workflow(order=["probe", "marker"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Probe then mark"), allow_commands=["git status"]))


def test_hum_ac20_a_maybe_at_a_gate_with_no_judge_is_not_a_pass(repo: Path) -> None:  # AC 1, AC 2
    ex = standin("claude", steps=[answer("Marked\nARTIFACT mark: yes", session_id="s-0")], judges=[judge()])
    out = start(script_spec(), "T-1", {"request": "notes"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["unit"] == "probe" and out.payload["kind"] == "escalation"
    assert out.payload["reason"] == "not_decided"
    assert ex.calls == []  # the next unit did not start
    (check,) = kinds(repo, "check")
    assert check["result"] == "MAYBE"
    want = {"route": "person", "items": [{"criterion": None, "reason": "the registry gave no answer"}]}
    assert check["not_decided"] == want
    (gate,) = kinds(repo, "gate")
    assert gate["verdict"] == "ESCALATE" and gate["not_decided"] == want
    assert not kinds(repo, "budget")  # no retry spent
    done = resume(script_spec(), "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message  # a person decided; the run goes on


def test_hum_ac20_a_maybe_beside_a_failing_finding_is_a_fail(repo: Path) -> None:  # AC 1
    ex = standin("claude", steps=steps(writes("a1.txt"), writes("a2.txt"), n=4), judges=[judge()] * 4)
    out = go(repo, ex, spec_of(maybe_and_fail, retry_budget=1), task="F-1")
    assert [c.kind for c in ex.calls][:2] == ["step", "step"]  # retried as a FAIL, with no judge between
    assert "not_decided" not in kinds(repo, "check", "F-1")[0]
    assert out.exit_code is ExitCode.PAUSED


# -- the three routes ----------------------------------------------------------------------------------------


def test_hum_ac21_a_command_that_proved_nothing_takes_the_environmental_route(repo: Path) -> None:  # AC 2 (#416)
    spec = dataclasses.replace(spec_of(proved_nothing), allow_commands=("pytest", "git show"))
    ex = standin("claude", steps=steps(writes("a1.txt"), writes("a2.txt"), DRAFT_REVIEW, n=4),
                 judges=[judge(), judge()])
    out = go(repo, ex, spec, task="E-1")
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"
    assert [c.kind for c in ex.calls] == ["step"]  # no judge session, no retry
    (gate,) = kinds(repo, "gate", "E-1")
    assert gate["not_decided"]["route"] == "environment"
    assert "ended before it ran anything (exit 128 here, 128 at the base)" in gate["not_decided"]["items"][0]["reason"]
    assert not kinds(repo, "budget", "E-1")
    again = resume(spec, "E-1", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert again.exit_code is ExitCode.FINISHED, again.message  # the corrected attempt passes its check and judge


DRAFT_REVIEW = answer("Looks fine\nARTIFACT verdict: ok", session_id="s-review")


def test_hum_ac21_a_command_that_did_not_start_takes_the_environmental_route(repo: Path) -> None:  # AC 2
    ex = standin("claude", steps=steps(writes("a1.txt")), judges=[judge()])
    out = go(repo, ex, spec_of(unstarted_command), task="E-2")
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"
    assert [c.kind for c in ex.calls] == ["step"]
    (gate,) = kinds(repo, "gate", "E-2")
    assert gate["not_decided"] == {"route": "environment",
                                   "items": [{"criterion": "c-file", "reason": "the lint command did not run"}]}


def mechanical_spec(check: Any) -> Any:
    spec = spec_of(check)
    units = dict(spec.units)
    gate = units["draft"].gate
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(
        gate, criteria=(dataclasses.replace(gate.criteria[0], mechanical=True),)))
    return dataclasses.replace(spec, units=units)


def test_hum_ac21_an_open_point_the_judge_grades_is_put_to_the_judge(repo: Path) -> None:  # AC 2
    ex = standin("claude", steps=steps(writes("a1.txt"), DRAFT_REVIEW), judges=[judge(), judge()])
    out = go(repo, ex, mechanical_spec(open_point_for_the_judge), task="J-1")
    assert out.exit_code is ExitCode.FINISHED, out.message  # the judge graded the open point MET
    prompt = next(c.request.prompt for c in ex.calls if c.kind == "judge")
    assert "## What the check could not decide" in prompt
    assert "c-file: cannot tell whether the version line is the release's" in prompt
    assert MECHANICAL_SENTENCE not in prompt  # an open point is never shown as verified
    gate = kinds(repo, "gate", "J-1")[0]
    assert gate["not_decided"]["route"] == "judge"


def test_hum_ac21_an_open_point_for_a_person_asks_a_person(repo: Path) -> None:  # AC 2
    ex = standin("claude", steps=steps(writes("a1.txt")), judges=[judge()])
    out = go(repo, ex, spec_of(open_point_for_a_person), task="P-1")
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "not_decided"
    assert [c.kind for c in ex.calls] == ["step"]
    assert [b["problem"] for b in out.payload["blockers"]] == ["not decided: whether the licence text may be quoted"]


def test_hum_b27_a_check_reference_keeps_the_route_word() -> None:
    """The route word survives the check worker's document both ways (HUM-B27)."""
    from tempergraph.run import checks as checkmod
    from tempergraph.run.check_worker import result_from

    res = open_point_for_a_person(None)
    back = result_from(checkmod.to_json(res))
    assert back.findings[0].not_decided == "person"
    whole = result_from(checkmod.to_json(proved_nothing_record()))
    assert whole.not_decided == "command" and whole.reason == "ended early"
    assert callable_ref(undecided_whole)  # the fixture checks are importable by reference


def proved_nothing_record() -> CheckResult:
    return CheckResult(result="MAYBE", not_decided="command", reason="ended early")
