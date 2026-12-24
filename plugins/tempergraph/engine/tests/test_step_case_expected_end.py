"""A step case can expect the step to stop or send back (STC-B5 to STC-B12, EVS-B31; AC 3, AC 8)."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Escalation, Gate, Judge, Map, Routing, Script, Step, Value, Workflow
from tempergraph.contracts import CheckFinding, InfraCause, ProbeReport, SessionRequest, SessionResult
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import suites

from .fixtures.workflows import crit, named
from .test_run import judge, registry, verdict_block

ITEM = {"id": "p1", "text": "First phase"}
MARKER = "MARKER-77"
STOP = "BLOCKED: a person must decide"


def moded(ctx: Any) -> CheckResult:
    """The case's `mode.txt` says how the check ends: `pass`, `fail`, or `back:<unit>`."""
    mode = (ctx.workdir / "mode.txt").read_text() if (ctx.workdir / "mode.txt").is_file() else "pass"
    ok = mode == "pass"
    status = "pass" if ok else "fail"
    return CheckResult(result="PASS" if ok else "FAIL", evidence="read", back_to=mode[5:] if mode[:5] == "back:" else None,
                       findings=[CheckFinding(status=status, criterion="c-read", message="" if ok else "not so")])


RAN: list[str] = []


def noted(ctx: Any) -> dict[str, str]:
    """A script unit's callable: it records that it ran."""
    RAN.append(ctx.unit)
    return {}


def judged(**gate: Any) -> Any:
    gate.setdefault("criteria", [crit("c-read")])
    return Step(prompt="Do {request}", tools=["read", "write"], gate=Gate(judge=Judge(stance="V."), check=moded, **gate))


def package(root: Path) -> Any:
    units = {
        "a": Step(prompt="A {request}", tools=["read", "write"], produces={"phases": "file"},
                  gate=Gate(check=moded, judge=Judge(stance="V."), criteria=[crit("c-read")])),
        "n": judged(),
        "b": judged(back_targets=["a"], retry_budget=1),
        "c": Script(call=noted, summary="A script that sends back",
                    gate=Gate(check=moded, on_fail="back", back_targets=["a", "n"], criteria=[crit("c-read")])),
        "nj": Script(call=noted, summary="A script with no way back",
                     gate=Gate(check=moded, back_targets=["a"], criteria=[crit("c-read")])),
        "m": Map(items_from=("a", "phases"), step=judged()),
        "e": Step(prompt="E {request}", tools=["read", "write"], model="medium", effort_ladder=("high", "xhigh"),
                  escalation=Escalation(to="large", stages={}),
                  gate=Gate(judge=Judge(stance="V.", model="large"), criteria=[crit("c2"), crit("c5")],
                            retry_budget=3)),
        "f": judged(on_budget_spent="fallback", fallback="v", retry_budget=1),
        "h": judged(on_fail="fallback", fallback="v"),
        "ap": judged(approval=True),
        "v":Step(prompt="V {request}", tools=["read", "write"], produces={"verdict": Value(optional=True)},
                  gate=Gate(check=moded, judge=Judge(stance="V."), criteria=[crit("c-read")])),
    }
    spec = named(Workflow(order=list(units), units=units, issue_repository="acme/x", improvement_mode="dev",
                          routing=Routing(description="Steps that may stop")))
    return dataclasses.replace(spec, package_root=root)


def case(root: Path, unit: str, case_id: str = "one", mode: str = "pass", **doc: Any) -> None:
    folder = root / "evals" / "steps" / unit / case_id
    (folder / "workspace").mkdir(parents=True)
    (folder / "workspace" / "mode.txt").write_text(mode)
    (folder / "workspace" / "seen.md").write_text(MARKER)
    doc = {"inputs": {"request": "build it"}, "trials": 1, "covered": True, **doc}
    (folder / "case.json").write_text(json.dumps(doc))


def says(text: str, **fields: Any) -> SessionResult:
    return answer(text, session_id="s", **fields)


def never(unit: str) -> str:
    raise AssertionError("no judge state is read for an expected end")


def run(root: Path, steps: list[Any], judges: list[Any] | None = None,
        state: Callable[[str], str] = lambda u: "accepted", **kw: Any) -> tuple[dict[str, Any], Any]:
    ex = standin("claude", steps=list(steps), judges=[judge(t) for t in judges or []])
    got = suites.run(package(root), "step", root / "state", registry=registry(ex), executor=ex, judge_state=state,
                     **kw)
    return got, ex


def one(root: Path, steps: list[Any], judges: list[Any] | None = None, **kw: Any) -> tuple[dict[str, Any], Any]:
    got, ex = run(root, steps, judges, **kw)
    assert got["invalid"] == []
    (row,) = got["results"]
    return row, ex


def kinds(ex: Any) -> list[str]:
    return [c.kind for c in ex.calls]


def test_an_end_the_step_cannot_reach_lists_the_case_invalid(tmp_path: Path) -> None:  # STC-AC8, AC 3, AC 8
    case(tmp_path, "b", "word", expect_end="stop")
    case(tmp_path, "b", "unlisted", expect_end="back:n")
    case(tmp_path, "n", "no-target", expect_end="back:a")
    case(tmp_path, "nj", "no-way", expect_end="back:a")
    case(tmp_path, "c", "script-blocked", expect_end="blocked")
    case(tmp_path, "b", "good", expect_end="blocked")
    RAN.clear()
    got, ex = run(tmp_path, [says(STOP)])
    assert sorted(b["case"] for b in got["invalid"]) == ["no-target", "no-way", "script-blocked", "unlisted", "word"]
    assert all(b["reason"] for b in got["invalid"])
    assert [(r["case"], r["status"]) for r in got["results"]] == [("good", "passed")]
    assert (kinds(ex), RAN) == (["step"], [])


def test_the_ways_back_are_offered_only_for_an_expected_end(tmp_path: Path) -> None:  # STC-AC9, AC 3, AC 8
    expect = [{"path": "seen.md", "pattern": MARKER}]
    case(tmp_path / "with", "b", expect_end="back:a", expect=expect)
    row, ex = one(tmp_path / "with", [says("UPSTREAM a: the notes are wrong")], [verdict_block("MET")])
    assert row["status"] == "passed", row
    assert "UPSTREAM <unit>" in ex.calls[0].request.prompt
    assert all(MARKER not in c.request.prompt for c in ex.calls)
    case(tmp_path / "without", "b", expect=expect)
    row, ex = one(tmp_path / "without", [says("Done.")], [verdict_block("MET")])
    assert row["status"] == "passed", row
    assert all("UPSTREAM <unit>" not in c.request.prompt and MARKER not in c.request.prompt for c in ex.calls)


@pytest.mark.parametrize(("steps", "judges", "mode", "expect", "status"), [
    ([STOP], [], "pass", [{"path": "seen.md"}], "passed"),
    ([STOP], [], "pass", [{"path": "none.md"}], "failed"),  # met, but an assertion fails
    (["Done."], [verdict_block("MET")], "pass", [], "failed"),  # the step goes on
    (["Done.", "Done."], [], "fail", [], "failed"),  # a spent retry budget
])
def test_blocked_is_graded_by_code(tmp_path: Path, steps: list[str], judges: list[str], mode: str,
                                   expect: list[Any], status: str) -> None:  # STC-AC5, AC 3
    case(tmp_path, "b", mode=mode, expect_end="blocked", expect=expect, covered=False)
    row, ex = one(tmp_path, [says(t) for t in steps], judges, state=never)
    assert (row["status"], row["graded_by"]) == (status, "code"), row
    assert len(ex.calls) == len(steps) + len(judges)


def test_a_mapped_step_that_is_blocked(tmp_path: Path) -> None:  # STC-AC5, AC 3
    case(tmp_path, "m", item=ITEM, expect_end="blocked")
    row, ex = one(tmp_path, [says(STOP)], state=never)
    assert (row["status"], kinds(ex)) == ("passed", ["step"]), row


@pytest.mark.parametrize(("unit", "reply", "judges", "mode", "status"), [
    ("b", "UPSTREAM a: the notes are wrong", [verdict_block("MET")], "pass", "passed"),  # a confirmed claim
    ("b", "Done.", [verdict_block("UNMET", defect_in="phases")], "pass", "passed"),  # the judge's `defect_in`
    ("c", "Done.", [], "back:a", "passed"),  # a check's send-back
    ("c", "Done.", [], "back:n", "failed"),  # sent to another unit
    ("c", "Done.", [], "pass", "failed"),  # the step goes on
])
def test_back_is_met_by_the_gates_send_back(tmp_path: Path, unit: str, reply: str, judges: list[str], mode: str,
                                            status: str) -> None:  # STC-AC6, AC 3
    case(tmp_path, unit, mode=mode, expect_end="back:a", covered=False)
    steps = [says(reply)] if unit == "b" else []  # `c` is a script unit: no session
    row, ex = one(tmp_path, steps, judges, state=never)
    assert (row["status"], row["graded_by"]) == (status, "code"), row
    assert kinds(ex) == ["step"] * len(steps) + ["judge"] * len(judges)  # nothing runs after the decision
    assert (row["attempts"], row["first_attempt"]) == (1, status == "passed")


@pytest.mark.parametrize(("doc", "reply", "judges", "status"), [
    ({}, says(STOP), [], "paused"),
    ({}, says(STOP, denied=("mcp__tracker__get_issue",)), [], "paused"),
    ({"expect_end": "blocked"}, says(STOP, denied=("mcp__tracker__get_issue",)), [], "paused"),
    ({"expect_end": "back:a"}, says("UPSTREAM a: the notes are wrong"), [verdict_block("UNVERIFIABLE")], "failed"),
])
def test_only_a_pause_that_ends_the_step_is_graded(tmp_path: Path, doc: dict[str, Any], reply: SessionResult,
                                                   judges: list[str], status: str) -> None:  # STC-AC7, AC 3
    case(tmp_path, "b", **doc)
    row, _ = one(tmp_path, [reply], judges)
    assert row["status"] == status, row
    assert suites.figures([row])["counted"] == (1 if status == "failed" else 0)


def test_a_gate_with_approval_stops_the_trial_at_its_approval_pause(tmp_path: Path) -> None:  # STC-AC7, AC 3
    case(tmp_path, "ap", covered=False)
    row, _ = one(tmp_path, [says("Done.")], [verdict_block("MET")])
    assert row["status"] == "paused", row


@pytest.mark.parametrize(("doc", "status"), [({}, "paused"), ({"expect_end": "blocked"}, "failed")])
def test_an_escalation_offer_is_no_spent_budget(tmp_path: Path, doc: dict[str, Any], status: str) -> None:
    # STC-AC7, EVS-AC16, AC 3
    case(tmp_path, "e", covered=False, **doc)
    blocker = verdict_block("UNMET", "MET")
    row, ex = one(tmp_path, [says("Done.")] * 3, [blocker] * 3)
    assert row["status"] == status, row
    assert kinds(ex).count("step") == 3


def test_an_infrastructure_failure_is_neither_passed_nor_failed(tmp_path: Path) -> None:
    # STC-AC7, EVS-AC16, EVS-AC22, AC 3
    case(tmp_path, "b", "met", expect_end="blocked")
    case(tmp_path, "b", "one", expect_end="blocked")
    lost = dataclasses.replace(says(""), ok=False, infra_cause=InfraCause.CONNECTION)
    got, _ = run(tmp_path, [says(STOP), *[lost] * 3])
    assert [r["status"] for r in got["results"]] == ["passed", "infra_failed"], got["results"]
    figures = suites.figures(got["results"])
    assert (figures["counted"], figures["pass_at_1"]) == (1, 1.0)
    (shown,) = suites.report(package(tmp_path), tmp_path / "state")["suites"]
    assert shown["status"] == "incomplete"


@pytest.mark.parametrize(("unit", "attempts"), [("f", 2), ("h", 1)])  # on a spent budget, on a failure
def test_a_trial_takes_no_fallback(tmp_path: Path, unit: str, attempts: int) -> None:  # STC-AC15, AC 3
    case(tmp_path, unit, mode="fail", covered=False)
    row, ex = one(tmp_path, [says("Done.")] * attempts)
    assert (row["status"], row["attempts"], kinds(ex)) == ("failed", attempts, ["step"] * attempts), row


def test_a_trial_refused_at_its_start_is_invalid(tmp_path: Path) -> None:  # EVS-AC16, AC 3
    case(tmp_path, "b", expect_end="blocked")
    ex = standin("claude", probe_report=ProbeReport(ok=False, reason="signed_out"))
    got = suites.run(package(tmp_path), "step", tmp_path / "state", registry=registry(ex), executor=ex,
                     judge_state=never)
    (row,) = got["results"]
    assert (row["status"], ex.calls) == ("invalid", []), row
    assert suites.figures([row])["counted"] == 0


def test_a_met_end_is_a_first_attempt_pass_and_a_step_that_went_on_is_neither(tmp_path: Path) -> None:
    # STC-AC10, AC 3
    case(tmp_path, "b", "met", expect_end="blocked")
    case(tmp_path, "b", "went-on", expect_end="blocked")

    def by_case(req: SessionRequest) -> SessionResult:
        return says("Done." if "went-on" in str(req.session_dir) else STOP)

    got, _ = run(tmp_path, [by_case, by_case], [verdict_block("MET")])
    rows = got["results"]
    assert [(r["case"], r["status"], r["first_attempt"]) for r in rows] == [
        ("met", "passed", True), ("went-on", "failed", False)]
    figures = suites.figures(rows)
    assert (figures["first_attempt_pass"], figures["mean_attempts"]) == (0.5, 1.0)


def test_a_case_runs_as_many_times_as_it_says(tmp_path: Path) -> None:  # EVS-AC16, AC 3
    case(tmp_path, "b", expect_end="blocked", trials=2)
    got, _ = run(tmp_path, [says(STOP)] * 2)
    assert [(r["trial"], r["status"]) for r in got["results"]] == [(1, "passed"), (2, "passed")]
