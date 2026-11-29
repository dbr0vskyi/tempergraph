"""An environmental check FAIL pauses with its failing findings as blockers, and every pause payload bounds its
blockers (HUM-B21, HUM-B22, HUM-AC16, HUM-AC17; task AC 1, AC 2). Fixtures reuse the gate-back script unit."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.run.gate import pause_payload

from .fixtures.workflows import crit, named
from .test_gate_back import A_DONE, _state_file, fail, finding, fixture, plan, planned_check, ran  # noqa: F401
from .test_run import go, judge, records

SECRET = "sk-ant-api03-" + "A" * 40


def step_fixture() -> Any:
    units = {"a": Step(prompt="Do {request}", tools=["read"],
                       gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")], check=planned_check))}
    return named(Workflow(order=["a"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose gate has a check")))


def test_hum_ac16_environmental_fail_at_a_script_unit_lists_failing_findings(repo: Path) -> None:  # HUM-AC16, AC 1
    plan(fail(finding("c-a", "first", "p.md", "fix it"), finding("c-ok", "fine", status="pass"),
              finding("", "second"), environmental=True))
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, fixture())
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"
    b = out.payload["blockers"]
    assert [(x["criterion"], x["place"], x["problem"], x["fix"]) for x in b] == [
        ("c-a", "p.md", "first", "fix it"), ("check", "", "second", "")]  # an absent place or fix reads empty
    assert ran() == ["s"]  # no retry spent


def test_hum_ac16_environmental_fail_at_a_step_gate_lists_failing_findings(repo: Path) -> None:  # HUM-AC16, AC 1
    plan(fail(finding("c-a", "no git", "x", "install git"), environmental=True))
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, step_fixture())
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"
    assert [x["problem"] for x in out.payload["blockers"]] == ["no git"]
    assert [c.kind for c in ex.calls] == ["step"]  # no judge
    chk = [r for r in records(repo) if r["kind"] == "check"]
    assert len(chk) == 1


def test_hum_ac16_a_fail_with_no_failing_finding_names_the_check(repo: Path) -> None:  # HUM-AC16, AC 1
    plan(fail(finding("c-ok", "fine", status="pass"), environmental=True))
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, fixture())
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"
    assert out.payload["blockers"] == [{"criterion": "check", "problem": "check FAIL"}]  # as a plain check FAIL


def test_hum_ac17_a_payload_holds_at_most_20_blockers_and_counts_the_rest(repo: Path) -> None:  # HUM-AC17, AC 2
    plan(fail(*[finding("c-a", f"problem {i}") for i in range(25)], environmental=True))
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, fixture())
    assert len(out.payload["blockers"]) == 20 and out.payload["blockers_left_out"] == 5
    assert out.payload["blockers"][0]["problem"] == "problem 0"


def test_hum_ac17_each_text_field_is_scrubbed_and_cut_to_1000(repo: Path) -> None:  # HUM-AC17, AC 2
    from tempergraph.run.nodes import Verdict  # noqa: F401  (import check only)
    spec = fixture()
    long = f"{SECRET} " + "x" * 1500
    blocker = {"criterion": long, "place": long, "problem": long, "fix": long, "no_change": True, "defect_in": "a"}
    p = pause_payload(spec, "s", "escalation", "blockers", {}, "T-1", [blocker])
    got = p["blockers"][0]
    for k in ("criterion", "place", "problem", "fix"):
        assert len(got[k]) == 1000 and got[k].endswith("…") and SECRET not in got[k]
    assert got["no_change"] is True and got["defect_in"] == "a"
    assert p["blockers_left_out"] == 0


def test_hum_ac17_a_text_field_keeps_its_lines() -> None:  # HUM-AC17, AC 2
    fix = "run this:\n  make spec\nthen commit"
    p = pause_payload(fixture(), "s", "escalation", "blockers", {}, "T-1", [{"criterion": "c", "problem": "p", "fix": fix}])
    assert p["blockers"][0]["fix"] == fix


def test_hum_ac17_three_blockers_leave_none_out_and_every_kind_holds_the_keys() -> None:  # HUM-AC17, AC 2
    spec = fixture()
    bl = [{"criterion": "c", "problem": str(i)} for i in range(3)]
    for kind in ("escalation", "approval"):
        p = pause_payload(spec, "s", kind, "r", {}, "T-1", bl)
        assert len(p["blockers"]) == 3 and p["blockers_left_out"] == 0
    p = pause_payload(spec, "s", "escalation", "r", {}, "T-1", None)
    assert p["blockers"] == [] and p["blockers_left_out"] == 0
    assert len(bl) == 3  # the caller's list is not cut
