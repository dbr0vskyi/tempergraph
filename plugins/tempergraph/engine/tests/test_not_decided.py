"""A check's "not decided" at the gate, a judge's remarks, and the owner of a judge's block (HUM-B27, JDG-B29,
JDG-B30; issue 422). Every test drives the engine fixture workflow through `start` and `resume`."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult, Gate, Routing, Script, Workflow, callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding
from tempergraph.executors.standins import standin
from tempergraph.run.runner import resume

from .fixtures.workflows import crit, named, two_step
from .test_gate_back import _state_file, script_call  # noqa: F401  (the autouse state file)
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, records, registry


def undecided(ctx: Any) -> CheckResult:  # today's MAYBE, with a reason on its finding
    return CheckResult(result="MAYBE", evidence="the suite was cut short", findings=[
        CheckFinding(status="maybe", criterion="c-file", place="notes.md", message="the suite was cut short")])


def undecided_whole(ctx: Any) -> CheckResult:  # a MAYBE result with no finding
    return CheckResult(result="MAYBE", evidence="the tool printed nothing\nsecond line")


def nothing_ran(ctx: Any) -> CheckResult:
    ctx.run("cd newpkg && git status", at_base=True)  # a folder the base commit lacks: not started
    return CheckResult(result="MAYBE", evidence="the command did not start",
                       findings=[CheckFinding(status="maybe", criterion="c-file", message="no interpreter")])


def script_spec(check: Callable[[Any], CheckResult]) -> Any:
    """A script unit gated by its check alone: no judge to put the fact to."""
    units = {"s": Script(call=script_call, summary="A script unit", gate=Gate(check=check, criteria=[crit("c-file")]))}
    return named(Workflow(order=["s"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A script unit with a check")))


def spec_of(check: Callable[[Any], CheckResult]) -> Any:
    spec = two_step()
    units = dict(spec.units)
    gate = dataclasses.replace(units["draft"].gate, check=callable_ref(check))
    units["draft"] = dataclasses.replace(units["draft"], gate=gate)
    return dataclasses.replace(spec, units=units)


def block(status: str = "MET", place: str = "notes.md", remarks: list[str] | None = None, **row: Any) -> str:
    crit = {"n": 1, "status": status, "evidence": row.pop("evidence", "notes.md:1 shows it"), "place": place, "fix": "fix it", **row}
    body = {"criteria": [crit], "gap": False, "confidence": 0.8}
    if remarks is not None:
        body["remarks"] = remarks
    return "Reviewed.\n```json\n" + json.dumps(body) + "\n```"


def of(repo: Path, kind: str) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == kind]


def test_hum_b27_a_maybe_goes_to_the_judge_with_its_reason_and_passes_nothing(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(block()), judge(block())])
    out = go(repo, ex, spec_of(undecided))
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompt = next(c.request.prompt for c in ex.calls if c.request.kind == "judge")
    assert "The check did not decide this: the suite was cut short" in prompt
    assert "take its evidence as given" not in prompt
    first = of(repo, "check")[0]
    assert first["result"] == "MAYBE" and first["not_decided"] == [
        {"criterion": "c-file", "reason": "the suite was cut short"}]
    assert not [r for r in of(repo, "gate") if r.get("verdict") in ("RETRY", "BACK")]


def test_hum_b27_a_judge_block_after_a_maybe_is_still_the_judges_alone(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT] * 6, judges=[judge(block("UNMET"))] * 6)
    out = go(repo, ex, spec_of(undecided_whole))
    assert "The check did not decide its result" in next(c.request.prompt for c in ex.calls
                                                           if c.request.kind == "judge")
    assert out.exit_code is not ExitCode.FINISHED
    assert of(repo, "check")[0]["not_decided"] == [{"criterion": "check", "reason": "the tool printed nothing"}]


def test_hum_b27_a_command_that_proved_nothing_takes_the_environmental_route(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT], judges=[])
    out = go(repo, ex, spec_of(nothing_ran))
    assert out.exit_code is ExitCode.PAUSED
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "environmental"
    assert [c.request.kind for c in ex.calls] == ["step"]  # no judge session, no retry
    assert "not decided: no interpreter" in out.payload["blockers"][0]["problem"]


def test_hum_b27_a_maybe_with_no_judge_asks_a_person_and_resume_goes_on(repo: Path) -> None:
    spec = script_spec(undecided)
    ex = standin("claude", steps=[], judges=[])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "not_decided"
    assert out.payload["blockers"][0]["problem"] == "not decided: the suite was cut short"
    assert resume(spec, "T-1", repo, registry(ex), decision="proceed",
                  settings=NO_SLEEP).exit_code is ExitCode.FINISHED


def test_jdg_b29_a_remark_never_blocks_and_reaches_the_next_unit_as_a_note(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW],
                 judges=[judge(block(remarks=["Optionally, shorten the intro"])), judge(block())])
    out = go(repo, ex)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert "Optionally, shorten the intro" in [c.request for c in ex.calls if c.request.kind == "step"][1].prompt
    rec = of(repo, "judgement")[0]
    assert rec["remarks"] == 1 and "Optionally" not in json.dumps(rec)
    assert not [r for r in of(repo, "gate") if r.get("verdict") not in (None, "PROCEED")]


def test_jdg_b29_remarks_of_a_blocking_judgement_reach_the_retry(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW],
                 judges=[judge(block("UNMET", remarks=["the title could be plainer"])), judge(block()), judge(block())])
    out = go(repo, ex)
    assert out.exit_code is ExitCode.FINISHED, out.message
    retry = next(c.request for c in ex.calls if c.request.kind == "retry")
    assert "the title could be plainer" in retry.prompt


def test_jdg_b29_a_non_list_remarks_is_read_as_none(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(block().replace('"gap"', '"remarks": "x", "gap"')),
                                                          judge(block())])
    assert go(repo, ex).exit_code is ExitCode.FINISHED


def test_jdg_b30_a_partial_block_that_names_no_place_asks_a_person_not_a_retry(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT], judges=[judge(block("PARTIAL", place="", evidence="the section was thin"))])
    out = go(repo, ex)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "unplaced"
    assert [c.request.kind for c in ex.calls] == ["step", "judge"]
    assert of(repo, "judgement")[0]["owners"] == {"c-file": "unplaced"}


def test_jdg_b30_a_partial_block_that_names_a_place_still_retries_with_its_owner(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT] * 6, judges=[judge(block("PARTIAL"))] * 6)
    go(repo, ex)
    assert "retry" in [c.request.kind for c in ex.calls]
    assert of(repo, "judgement")[0]["owners"] == {"c-file": "step"}


def test_jdg_b30_a_block_that_names_the_criterion_asks_a_person(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT], judges=[judge(block("UNMET", owner="criterion"))])
    out = go(repo, ex)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "criterion_defect"
    assert of(repo, "judgement")[0]["owners"] == {"c-file": "criterion"}
    assert [c.request.kind for c in ex.calls] == ["step", "judge"]  # no retry of the step
