"""A check result not decided at the gate (HUM-B27, HUM-B28), a judge's remarks (JDG-B29) and the place and owner of
a judge's block (JDG-B30, JDG-B31); task q2 AC 1 to AC 5.

The fixtures name no workflow package: the engine's two-step fixture (`draft` then `review`) and a step `a` followed
by a script unit `s` whose gate has a check and no judge. Every run goes through `start`, and a pause through
`resume`, with a scripted check and a scripted judge.
"""

from __future__ import annotations

import dataclasses
import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Script, Step, Workflow, callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, Criterion, GateSpec, Verdict, WorkflowSpec
from tempergraph.executors.standins import ScriptedExecutor, answer, standin
from tempergraph.run.checks import normalise
from tempergraph.run.judging import ANSWER_FORMAT, JudgeInputs, derive, parse_judgement, render_judge
from tempergraph.run.runner import resume

from .fixtures.workflows import crit, named
from .test_judge_reread import CLEAN, request_kinds, two_blockers
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, records, registry

# -- fixtures ---------------------------------------------------------------------------------------------------------

STATE_ENV = "NOT_DECIDED_STATE"
ABSENT = "git show HEAD:absent.txt"  # ends before it runs anything, with the same exit in the workspace and at the base


def _state() -> Path:
    return Path(os.environ[STATE_ENV])


@pytest.fixture(autouse=True)
def _state_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(STATE_ENV, str(tmp_path / "not-decided-state.json"))
    _state().write_text(json.dumps({"ran": [], "checked": 0}))


def _bump(key: str, value: Any = None) -> None:
    state = json.loads(_state().read_text())
    if value is None:
        state[key] += 1
    else:
        state[key].append(value)
    _state().write_text(json.dumps(state))


def _load() -> dict[str, Any]:
    return json.loads(_state().read_text())  # type: ignore[no-any-return]


def todays_maybe(ctx: Any) -> CheckResult:
    """A check written before "not decided" had a meaning: `MAYBE` with no reason and no finding."""
    _bump("checked")
    return CheckResult(result="MAYBE", evidence="could not tell")


def maybe_finding(ctx: Any) -> CheckResult:
    _bump("checked")
    return CheckResult(result="PASS", evidence="read notes.md", findings=[
        CheckFinding(status="maybe", criterion="c-file", place="notes.md", message="the version line is ambiguous")])


def maybe_marked_environmental(ctx: Any) -> CheckResult:
    """The command fails the same way in the workspace and at the base before it runs anything: it proves nothing."""
    here = ctx.run(ABSENT)
    there = ctx.run(ABSENT, reuse=True, at_base=True)
    return CheckResult(result="MAYBE", environmental=True, reason="the command ended before it ran anything",
                       evidence=f"exit {here.exit_code} at the gate and {there.exit_code} at the base")


def maybe_not_started(ctx: Any) -> CheckResult:
    """A command with no time left to start does not start; the check cannot tell and says so, marking nothing."""
    ctx.run("git status", min_start_s=10**9)
    return CheckResult(result="MAYBE", reason="the verification command did not start")


def script_call(ctx: Any) -> dict[str, str]:
    _bump("ran", ctx.unit)
    return {}


def with_check(check: Any, **gate: Any) -> WorkflowSpec:
    """The engine's two-step fixture whose `draft` gate has the check `check` beside its judge."""
    spec = two_blockers()
    units = dict(spec.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(
        units["draft"].gate, check=callable_ref(check), **gate))
    return dataclasses.replace(spec, units=units, allow_commands=("pytest", "git show", "git status"))


def unjudged(check: Any) -> WorkflowSpec:
    """A step `a`, then a script unit `s` whose gate has the check and no judge, and may go back to `a`."""
    units = {
        "a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
        "s": Script(call=script_call, summary="A script unit",
                    gate=Gate(check=check, on_fail="back", back_targets=["a"])),
    }
    return named(Workflow(order=["a", "s"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step and a script unit gated by its check")))


def block(rows: list[dict[str, Any]], **top: Any) -> str:
    """A judgement block: one row per criterion of the two-blocker fixture; evidence is given for every row."""
    crits = [{"n": i, "evidence": "notes.md:1 shows it", "place": "", "fix": "", **r} for i, r in enumerate(rows, 1)]
    return "Reviewed.\n```json\n" + json.dumps({"criteria": crits, "gap": False, "confidence": 0.8, **top}) + "\n```"


MET = {"status": "MET"}


def drive(repo: Path, judges: list[str], spec: WorkflowSpec | None = None, steps: int = 3,
          task: str = "T-1") -> tuple[Any, ScriptedExecutor]:
    ex = standin("claude", steps=[DRAFT] * steps + [REVIEW] * 2,
                 judges=[judge(t) for t in judges] + [judge(CLEAN)] * 4)
    return go(repo, ex, spec or two_blockers(), task=task), ex


def of_kind(repo: Path, kind: str, task: str = "T-1") -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == kind]


def proceed(repo: Path, ex: ScriptedExecutor, spec: WorkflowSpec, task: str = "T-1") -> Any:
    return resume(spec, task, repo, registry(ex), decision="proceed", settings=NO_SLEEP)


# -- HUM-B27, HUM-B28: a check result not decided ---------------------------------------------------------------------


def test_hum_ac20_todays_maybe_on_a_gate_with_no_judge_asks_a_person(repo: Path) -> None:  # HUM-AC20, AC 1, AC 2
    spec = unjudged(todays_maybe)
    ex = standin("claude", steps=[answer("Done", session_id="s-a")] * 2, judges=[judge()] * 2)
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "escalation"
    assert out.payload["reason"] == "not_decided"
    assert out.payload["not_decided"] == "the check returned MAYBE and gave no reason"
    assert [c.kind for c in ex.calls] == ["step", "judge"] and _load()["ran"] == ["s"]  # no retry, no trip back
    gates = [g for g in of_kind(repo, "gate") if g["unit"] == "s"]
    assert gates[-1]["not_decided"] == "the check returned MAYBE and gave no reason"
    assert gates[-1]["token"] == "ESCALATE"
    assert all(g.get("not_decided") is None for g in of_kind(repo, "gate") if g["unit"] == "a")  # a PASS has none
    assert proceed(repo, ex, spec).exit_code is ExitCode.FINISHED


def test_hum_ac20_a_maybe_finding_on_a_judged_gate_is_put_to_the_judge(repo: Path) -> None:  # HUM-AC20, AC 1, AC 2
    out, ex = drive(repo, [CLEAN], with_check(maybe_finding))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert request_kinds(ex)[:3] == ["step", "judge", "step"]  # one judge session, no retry
    prompt = ex.calls[1].request.prompt
    assert "What the check could not decide" in prompt and "the version line is ambiguous" in prompt
    assert "grade it yourself from what you read" in prompt
    gate = [g for g in of_kind(repo, "gate") if g["unit"] == "draft"][0]
    assert gate["not_decided"] == "the version line is ambiguous" and gate["token"] == "PROCEED"


def test_hum_ac20_the_judge_decides_what_the_check_did_not(repo: Path) -> None:  # HUM-AC20 (HUM-B28), AC 2
    partial = block([{"status": "PARTIAL", "owner": "step", "place": "notes.md:3", "fix": "name the version"}, MET])
    out, ex = drive(repo, [partial], with_check(maybe_finding))
    assert request_kinds(ex)[:3] == ["step", "judge", "retry"]  # the judge's grade, not the check's answer, retries
    assert out.exit_code is ExitCode.FINISHED, out.message


def test_hum_ac20_a_maybe_that_proved_nothing_takes_the_environmental_route(repo: Path) -> None:  # HUM-AC20, AC 2
    spec = with_check(maybe_marked_environmental)
    out, ex = drive(repo, [], spec, task="E-1")
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"
    assert request_kinds(ex) == ["step"]  # no judge session, no retry
    assert out.payload["not_decided"] == "the command ended before it ran anything"
    assert [b["criterion"] for b in out.payload["blockers"]] == ["check"]
    runs = of_kind(repo, "check", "E-1")[0]
    assert runs["result"] == "MAYBE"


def test_hum_ac20_a_maybe_whose_command_did_not_start_takes_the_environmental_route(repo: Path) -> None:  # HUM-AC20
    spec = with_check(maybe_not_started)
    out, ex = drive(repo, [], spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"
    assert request_kinds(ex) == ["step"]
    ex.steps, ex.judges = [REVIEW], [judge(CLEAN)]
    assert proceed(repo, ex, spec).exit_code is ExitCode.FINISHED


def test_chk_b14_the_reason_of_a_maybe_is_one_scrubbed_bounded_line() -> None:  # CHK-B14, HUM-B27
    res, _ = normalise(CheckResult(result="MAYBE", reason="first\nsecond sk-ant-CANARY0123456789abcdef " + "x" * 400))
    assert "\n" not in res.reason and len(res.reason) <= 300 and "CANARY" not in res.reason
    assert normalise(CheckResult(result="PASS"))[0].reason == ""


def test_hum_b28_a_maybe_finding_of_a_mechanical_criterion_is_not_shown_as_given() -> None:  # HUM-B28, CHK-B2
    gate = GateSpec(criteria=(Criterion(text="file written", id="c-file", mechanical=True),))
    check = CheckResult(result="MAYBE", findings=[CheckFinding(status="maybe", criterion="c-file", message="unclear")])
    prompt = render_judge(JudgeInputs(gate=gate, stance="", brief="", request="r", check=check))
    assert "take its evidence as given" not in prompt.split("## Criteria")[1]
    assert "The check could not decide this criterion (unclear)" in prompt


# -- JDG-B29: remarks never block -------------------------------------------------------------------------------------


def test_jdg_ac21_remarks_beside_every_criterion_met_go_on_and_reach_the_next_unit(repo: Path) -> None:  # AC 3
    text = block([MET, MET], remarks=["optionally name the date", "sk-ant-CANARY0123456789abcdef in a remark"])
    out, ex = drive(repo, [text])
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert request_kinds(ex)[:3] == ["step", "judge", "step"] and not of_kind(repo, "pause")
    held = of_kind(repo, "judgement")[0]["remarks"]
    assert held[0] == "optionally name the date" and "CANARY" not in held[1]
    assert "remark: optionally name the date" in ex.calls[2].request.prompt  # the next unit's first attempt


def test_jdg_ac21_a_remark_beside_a_blocker_spends_one_retry_and_reaches_the_retry(repo: Path) -> None:  # AC 3
    partial = {"status": "PARTIAL", "place": "notes.md:2", "fix": "name the version"}
    out, ex = drive(repo, [block([MET, partial], remarks=["optionally sort the list"])])
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert request_kinds(ex)[:3] == ["step", "judge", "retry"]
    assert "remark: optionally sort the list" in ex.calls[2].request.prompt
    budgets = [r for r in of_kind(repo, "budget") if r.get("unit") == "draft"]
    assert not budgets or budgets[0].get("retries", 1) == 1


@pytest.mark.parametrize("rows", [[MET, MET], [MET, {"status": "PARTIAL", "fix": "x"}],
                                  [MET, {"status": "UNVERIFIABLE"}], [MET, {"status": "UNMET", "owner": "unknown"}]])
def test_jdg_ac21_remarks_change_no_verdict(rows: list[dict[str, Any]]) -> None:  # JDG-AC21, AC 3
    gate = two_blockers().units["draft"].gate
    plain = derive(parse_judgement(block(rows), gate), gate, None)
    remarked = derive(parse_judgement(block(rows, remarks=["a", "b"]), gate), gate, None)
    assert (remarked.verdict, remarked.reason, remarked.blockers) == (plain.verdict, plain.reason, plain.blockers)
    assert remarked.remarks == ["a", "b"] and plain.remarks == []


# -- JDG-B30: a block names the place and the owner of its defect ------------------------------------------------------


def test_jdg_ac20_a_block_placed_in_the_steps_artifact_retries(repo: Path) -> None:  # JDG-AC20, AC 4
    placed = {"status": "PARTIAL", "owner": "step", "place": "notes.md:2", "fix": "name the version"}
    out, ex = drive(repo, [block([MET, placed])])
    assert request_kinds(ex)[:3] == ["step", "judge", "retry"] and out.exit_code is ExitCode.FINISHED
    assert of_kind(repo, "judgement")[0]["marks"] == {"c-two": {"owner": "step"}}


@pytest.mark.parametrize("row, reason", [
    ({"status": "UNMET", "owner": "unknown", "place": "notes.md"}, "defect_not_placed"),
    ({"status": "UNMET", "owner": "earlier", "defect_in": "plan"}, "defect_not_placed"),
    ({"status": "UNMET", "owner": "criterion"}, "criterion_defect"),
])
def test_jdg_ac20_a_block_placed_nowhere_in_the_step_asks_a_person(  # JDG-AC20, AC 4
        repo: Path, row: dict[str, Any], reason: str) -> None:
    spec = two_blockers()
    out, ex = drive(repo, [block([MET, row])], spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "escalation"
    assert out.payload["reason"] == reason
    assert request_kinds(ex) == ["step", "judge"]  # no retry of the step, no re-read
    assert [b.get("owner") for b in out.payload["blockers"]] == [row["owner"]]
    ex.steps, ex.judges = [REVIEW], [judge(CLEAN)]
    assert proceed(repo, ex, spec).exit_code is ExitCode.FINISHED


def test_jdg_ac20_a_block_left_unread_after_the_reread_asks_a_person(repo: Path) -> None:  # JDG-AC20, AC 4
    unread = block([MET, {"status": "PARTIAL", "unread": True, "fix": "open notes.md lines 1-9"}])
    out, ex = drive(repo, [unread, unread])
    assert request_kinds(ex) == ["step", "judge", "judge_reread"]
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "defect_not_placed"


def test_jdg_ac20_a_placed_block_beside_an_unplaced_one_retries_the_step(repo: Path) -> None:  # JDG-AC20, AC 4
    rows = [{"status": "UNMET", "owner": "step", "place": "notes.md:1"}, {"status": "UNMET", "owner": "unknown"}]
    _, ex = drive(repo, [block(rows)])
    assert request_kinds(ex)[:3] == ["step", "judge", "retry"]


@pytest.mark.parametrize("row, verdict, reason", [
    ({"status": "PARTIAL"}, Verdict.RETRY, "blockers"),  # JDG-B13: a PARTIAL blocker with evidence and no owner
    ({"status": "UNMET", "defect_in": "plan"}, Verdict.RETRY, "blockers"),  # no allowed back target, no owner
    ({"status": "UNVERIFIABLE", "owner": "unknown"}, Verdict.ESCALATE, "unresolved_gap"),
    ({"status": "UNVERIFIABLE", "owner": "step"}, Verdict.ESCALATE, "unresolved_gap"),
])
def test_jdg_ac20_blocks_with_no_owner_and_unverifiable_blocks_keep_their_verdict(  # JDG-AC20, AC 5
        row: dict[str, Any], verdict: Verdict, reason: str) -> None:
    gate = two_blockers().units["draft"].gate
    o = derive(parse_judgement(block([MET, row]), gate), gate, None)
    assert (o.verdict, o.reason) == (verdict, reason)


def test_ac5_unread_and_discarded_judgements_keep_their_verdict() -> None:  # AC 5 (JDG-B13, JDG-B26)
    gate = two_blockers().units["draft"].gate
    unparsed = derive(None, gate, None)
    assert (unparsed.verdict, unparsed.reason, unparsed.confidence) == (Verdict.ESCALATE, "unparsed", 0.0)
    flagged = derive(parse_judgement(block([MET, MET], gap=True), gate), gate, None)
    assert flagged.verdict is Verdict.PROCEED


def test_jdg_ac20_an_owner_out_of_the_four_words_names_none() -> None:  # JDG-AC20 (JDG-B30)
    gate = two_blockers().units["draft"].gate
    j = parse_judgement(block([MET, {"status": "PARTIAL", "owner": ["step"]}]), gate)
    assert j.criteria[1].owner is None
    assert parse_judgement(block([MET, {"status": "PARTIAL", "owner": " Earlier "}]), gate).criteria[1].owner == "earlier"


# -- JDG-B31: the answer format -------------------------------------------------------------------------------------


def test_jdg_ac22_the_answer_format_asks_for_the_owner_and_the_remarks(repo: Path) -> None:  # JDG-AC22, AC 3, AC 4
    _, ex = drive(repo, [CLEAN])
    prompt = ex.calls[1].request.prompt
    assert ANSWER_FORMAT in prompt
    for words in ('"owner": "step"', '"remarks": []', "`criterion`", "`unknown`", "remarks never block"):
        assert words in prompt, words
