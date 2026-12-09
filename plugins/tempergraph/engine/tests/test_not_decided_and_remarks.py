"""A check result that is not decided, a judge's remarks and the owner of a judge's block (UND-B1 to UND-B11;
UND-AC1 to UND-AC6). Every test drives the engine's fixture workflow through `start` and `resume` with a scripted
check and a scripted judge."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Routing, Script, Workflow, callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding
from tempergraph.executors.standins import ScriptedExecutor, standin
from tempergraph.run.checks import proved_nothing
from tempergraph.run.runner import resume

from .fixtures.workflows import named, two_step
from .test_run import DRAFT, MET, NO_SLEEP, REVIEW, go, judge, records, registry

ABSENT = "git show HEAD:absent.txt"  # ends before it runs anything, with exit 128, in the workspace and at the base


# --- scripted checks -------------------------------------------------------------------------------------------


def undecided_finding(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence="read notes.md", findings=[
        CheckFinding(status="maybe", criterion="c-file", place="notes.md",
                     message="the version line names no release the check knows")])


def undecided_result(ctx: Any) -> CheckResult:
    return CheckResult(result="MAYBE", evidence="the changelog could not be matched\nsecond line")


def fails_the_same_at_the_base(ctx: Any) -> CheckResult:
    here = ctx.run(ABSENT)
    there = ctx.run(ABSENT, reuse=True, at_base=True)
    return CheckResult(result="MAYBE", evidence=f"exit {here.exit_code} here and {there.exit_code} at the base")




def noop(ctx: Any) -> dict[str, str]:
    return {}


def spec_of(check: Callable[[Any], CheckResult] | None = None, judged: bool = True) -> Any:
    if not judged:  # a script unit: its gate has a check and no judge
        base = two_step()
        units = {"probe": Script(call=noop, produces={}, side_effects="none", gate=Gate(check=check)),
                 "draft": base.units["draft"], "review": base.units["review"]}
        return named(Workflow(order=["probe", "draft", "review"], units=units, issue_repository="acme/x",
                              routing=Routing(description="A probe, then a draft and its review"),
                              allow_commands=["pytest", "git status"]))
    spec = two_step()
    units = dict(spec.units)
    gate = units["draft"].gate
    gate = dataclasses.replace(gate, check=callable_ref(check) if check else gate.check)
    units["draft"] = dataclasses.replace(units["draft"], gate=gate)
    return dataclasses.replace(spec, units=units, allow_commands=("pytest", "git status", "git show"))


def kinds(ex: ScriptedExecutor) -> list[str]:
    return [c.request.kind for c in ex.calls]


def of_kind(repo: Path, kind: str, task: str = "T-1") -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == kind]


def answer(rows: list[dict[str, Any]], remarks: Any = None, gap: bool = False) -> str:
    doc: dict[str, Any] = {"criteria": rows, "gap": gap, "confidence": 0.8, "summary": "one line"}
    if remarks is not None:
        doc["remarks"] = remarks
    return "Reviewed.\n```json\n" + json.dumps(doc) + "\n```"


def row(status: str = "MET", **kw: Any) -> dict[str, Any]:
    return {"n": 1, "status": status, "evidence": "notes.md:1 shows it", "place": "notes.md", "fix": "", **kw}


# --- UND-AC1, UND-AC2: not decided at a gate ----------------------------------------------------------------------


@pytest.mark.parametrize("check, reason", [
    (undecided_finding, "the version line names no release the check knows"),
    (undecided_result, "the changelog could not be matched"),
])
def test_und_ac1_not_decided_with_no_judge_asks_a_person_and_spends_no_retry(
        repo: Path, check: Callable[[Any], CheckResult], reason: str) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, spec_of(check, judged=False))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "not_decided"
    assert kinds(ex) == [] and out.payload["unit"] == "probe"  # never a pass, never a retry, never sent back
    assert [b["problem"] for b in out.payload["blockers"]] == [f"not decided: {reason}"]
    check_rec = of_kind(repo, "check")[0]
    assert check_rec["result"] == "MAYBE" and [u["reason"] for u in check_rec["undecided"]] == [reason]
    assert not of_kind(repo, "budget")  # no retry spent
    done = resume(spec_of(check, judged=False), "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert kinds(ex)[:2] == ["step", "judge"]


def test_und_ac2_not_decided_at_a_judged_gate_is_put_to_the_judge_with_its_reason(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, spec_of(undecided_finding))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert kinds(ex) == ["step", "judge", "step", "judge"]  # the judge decided; no retry
    prompt = ex.calls[1].request.prompt
    assert "did not decide" in prompt and "the version line names no release the check knows" in prompt
    assert [u["reason"] for u in of_kind(repo, "check")[0]["undecided"]] == [
        "the version line names no release the check knows"]


def test_und_ac2_a_judge_that_fails_an_undecided_point_retries_as_its_own_verdict(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(answer([row("UNMET", evidence="no version")])),
                                                                  judge(), judge()])
    out = go(repo, ex, spec_of(undecided_finding))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert kinds(ex)[:3] == ["step", "judge", "retry"]


# --- UND-AC3: a command that could not start or proved nothing -----------------------------------------------------


def test_und_ac3_a_command_that_proved_nothing_takes_the_environmental_route(repo: Path) -> None:
    check = fails_the_same_at_the_base
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge()])
    out = go(repo, ex, spec_of(check))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"
    assert kinds(ex) == ["step"]  # no judge session although the gate has a judge, no retry
    assert "proceed" in out.payload["decisions"]
    assert of_kind(repo, "check")[0]["undecided"]
    done = resume(spec_of(check), "T-1", repo, registry(ex), decision="stop", settings=NO_SLEEP)
    assert done.exit_code is not ExitCode.PAUSED


# --- UND-AC4: remarks -----------------------------------------------------------------------------------------------


def test_und_ac4_a_remark_never_blocks_and_reaches_the_next_unit_as_a_note(repo: Path) -> None:
    text = answer([row()], remarks=["the intro could be shorter", {"place": "notes.md:3", "text": "a link is long"}])
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(text), judge()])
    out = go(repo, ex, spec_of(undecided_finding))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert kinds(ex) == ["step", "judge", "step", "judge"]  # no retry, no pause
    rec = of_kind(repo, "judgement")[0]
    assert rec["remarks"] == ["the intro could be shorter", "notes.md:3: a link is long"]
    assert rec["blockers"] == [] and not of_kind(repo, "pause")
    nxt = ex.calls[2].request.prompt
    assert "remark: the intro could be shorter" in nxt and "remark: notes.md:3: a link is long" in nxt


def test_und_ac4_a_remark_beside_a_failed_grade_reaches_the_retry(repo: Path) -> None:
    text = answer([row("UNMET", evidence="no version", fix="add the version")], remarks=["optionally add a date"])
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(text), judge(), judge()])
    out = go(repo, ex, spec_of(undecided_finding))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert kinds(ex)[:3] == ["step", "judge", "retry"]
    assert "remark: optionally add a date" in ex.calls[2].request.prompt
    assert len(of_kind(repo, "budget")) == 1  # the UNMET grade spent the retry, the remark nothing


def test_und_ac4_remarks_are_scrubbed_one_line_and_bounded(repo: Path) -> None:
    token = "sk-ant-api03-" + "A" * 40
    text = answer([row()], remarks=[f"line one\nline two {token}", 7, "x" * 400] + ["r"] * 20)
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(text), judge()])
    assert go(repo, ex, spec_of(undecided_finding)).exit_code is ExitCode.FINISHED
    kept = of_kind(repo, "judgement")[0]["remarks"]
    assert len(kept) == 10 and "\n" not in kept[0] and token not in kept[0] and len(kept[1]) <= 300


# --- UND-AC5: the place and the owner of a block ------------------------------------------------------------------


def test_und_ac5_a_block_in_the_step_output_retries_and_names_its_owner(repo: Path) -> None:
    text = answer([row("UNMET", evidence="no version", fix="add it", owner="step")])
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(text), judge(), judge()])
    assert go(repo, ex, spec_of(undecided_finding)).exit_code is ExitCode.FINISHED
    assert kinds(ex)[:3] == ["step", "judge", "retry"]


@pytest.mark.parametrize("owner, reason", [("criterion", "criterion_defect"), ("unknown", "unplaced")])
def test_und_ac5_a_block_with_no_place_in_the_step_output_asks_a_person(repo: Path, owner: str, reason: str) -> None:
    text = answer([row("PARTIAL", evidence="cannot tell", owner=owner)])
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(text), judge()])
    out = go(repo, ex, spec_of(undecided_finding))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == reason
    assert kinds(ex) == ["step", "judge"] and not of_kind(repo, "budget")
    assert [b["owner"] for b in out.payload["blockers"]] == [owner]
    done = resume(spec_of(undecided_finding), "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message


def test_und_ac5_an_earlier_output_named_as_owner_goes_back(repo: Path) -> None:
    spec = two_step()
    text = answer([{"n": 1, "status": "UNMET", "evidence": "notes.md lacks it", "place": "notes.md",
                    "defect_in": "notes", "owner": "earlier"}])
    ex = standin("claude", steps=[DRAFT, REVIEW, DRAFT, REVIEW], judges=[judge(), judge(text), judge(), judge()])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert kinds(ex)[:5] == ["step", "judge", "step", "judge", "step"]  # back to the earlier unit, no retry


# --- UND-AC6: what stays as it was -------------------------------------------------------------------------------


@pytest.mark.parametrize("text, reason", [
    (answer([row("UNVERIFIABLE", evidence="out of reach")], remarks=["a remark"], gap=True), "unresolved_gap"),
    ("no block at all", "unparsed"),
])
def test_und_ac6_unverifiable_and_unparsed_judgements_pause_as_before(repo: Path, text: str, reason: str) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(text), judge(text), judge()])
    out = go(repo, ex, spec_of(undecided_finding))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == reason
    assert "retry" not in kinds(ex)


def test_und_ac6_the_gap_flag_with_every_criterion_met_goes_on(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(answer([row()], remarks=["r"], gap=True)), judge()])
    assert go(repo, ex, spec_of(undecided_finding)).exit_code is ExitCode.FINISHED
    assert kinds(ex) == ["step", "judge", "step", "judge"]


def test_und_ac6_a_clean_check_and_a_met_judge_are_unchanged(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(MET), judge()])
    assert go(repo, ex).exit_code is ExitCode.FINISHED
    assert "undecided" not in of_kind(repo, "check")[0] and "remarks" not in of_kind(repo, "judgement")[0]


def test_und_ac3_which_runs_prove_nothing() -> None:
    started = {"argv": ["a"], "cwd": None, "exit_code": 1, "at_base": False}
    assert proved_nothing([{"argv": ["a"], "not_started": True}])  # could not start
    assert not proved_nothing([{"argv": ["a"], "not_started": True, "turn_spent": True}])  # a route of its own
    assert proved_nothing([started, {**started, "at_base": True}])  # fails the same at the base
    assert not proved_nothing([started, {**started, "at_base": True, "exit_code": 0}])  # the change made it fail
    assert not proved_nothing([{**started, "exit_code": 0}, {**started, "exit_code": 0, "at_base": True}])
