"""The records carry three facts a reader needs after the thread moved on: the reason word of a decision, the seconds
a check took and the failed criterion ids of a preview call (CLI-AC26, LTG-AC9, EVT-B12), each read from `run.jsonl`
that a real run of a fixture workflow wrote."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding
from tempergraph.executors.standins import standin
from tempergraph.run.runner import resume, start
from tempergraph.store.layout import run_dir, state_root_path

from . import test_ask_wait as ask
from .fixtures.workflows import crit, named
from .test_agent_reason import PERSON, decide, on_gap
from .test_fallback_breakpoint import go as breakpoint_go
from .test_fallback_breakpoint import wf as breakpoint_wf
from .test_map_concurrent import go as map_go
from .test_map_concurrent_writers import TWO, Writes, lists, writing
from .test_run import DRAFT, NO_SLEEP, judge, registry
from .test_self_check import Previewing


def _records(repo: Path, kind: str, workflow: str = "demo", task: str = "T-1") -> list[dict[str, Any]]:
    p = run_dir(state_root_path(repo), workflow, task) / "run.jsonl"
    return [r for r in map(json.loads, p.read_text().splitlines()) if r["kind"] == kind]


# --- CLI-AC26: the human record holds the word --reason gave -----------------------------------------------------------


def test_cli_ac26_a_decision_with_a_reason_writes_it_on_the_human_record(repo: Path) -> None:  # CLI-AC26, AC 2
    ex = on_gap(repo)
    done = decide(repo, ex, "proceed", PERSON, operator_reason="plan")
    assert done.exit_code is ExitCode.FINISHED, done.message
    (human,) = _records(repo, "human")
    assert human["decision"] == "proceed" and human["operator_reason"] == "plan"


def test_cli_ac26_a_decision_without_a_reason_writes_none(repo: Path) -> None:  # CLI-AC26, AC 2
    ex = on_gap(repo)
    done = decide(repo, ex, "proceed", PERSON)
    assert done.exit_code is ExitCode.FINISHED, done.message
    (human,) = _records(repo, "human")
    assert "operator_reason" in human and human["operator_reason"] is None


def test_cli_ac26_an_applied_deadline_writes_none(repo: Path) -> None:  # CLI-AC26, AC 2
    spec = ask.waiting_wf(deadline_s=60, on_deadline="stop")
    ask.begin(repo, spec)
    ask._expire(repo)
    out = ask.again(repo, spec, apply_deadline=True)
    assert out.exit_code is ExitCode.STOPPED and out.reason == "deadline", out.message
    humans = ask.recs(repo, "human")
    assert humans and all("operator_reason" in h and h["operator_reason"] is None for h in humans)
    assert humans[-1]["decision"] == "deadline"


def test_cli_ac26_a_stop_at_a_breakpoint_writes_none(repo: Path) -> None:  # CLI-AC26, AC 2
    spec = breakpoint_wf()
    ex = standin("claude", steps=[DRAFT] * 3, judges=[judge()] * 3)
    out = breakpoint_go(repo, spec, ex, pause_before=("build",))
    assert out.exit_code is ExitCode.PAUSED and out.reason == "breakpoint", out.message
    stopped = resume(spec, "F-1", repo, registry(ex), decision="stop", settings=NO_SLEEP)
    assert stopped.exit_code is ExitCode.STOPPED, stopped.message
    (human,) = _records(repo, "human", task="F-1")
    assert human["decision"] == "stop" and "operator_reason" in human and human["operator_reason"] is None


# --- LTG-AC9: the self_check record holds the failed ids ---------------------------------------------------------------


def preview_check(ctx: Any) -> CheckResult:
    """Fails `b` then `a` while plan.md is not done, `c` on a later preview, and passes at the gate."""
    done = (ctx.workdir / "plan.md").exists() and "done" in (ctx.workdir / "plan.md").read_text()
    if not done:
        fails = [CheckFinding(status="fail", criterion=c, place="plan.md", message=f"{c} secret message", fix="fix it")
                 for c in ("b", "a")]
        return CheckResult(result="FAIL", evidence="e", findings=fails)
    if ctx.preview:
        return CheckResult(result="FAIL", evidence="e", findings=[
            CheckFinding(status="fail", criterion="c", place="plan.md", message="later message", fix="again")])
    return CheckResult(result="PASS", evidence="e", findings=[CheckFinding(status="pass", criterion="c1")])


def _previewing(repo: Path, calls: int) -> Any:
    units = {"expand": Step(prompt="Expand {request}", tools=["read", "write"], self_check=True,
                            gate=Gate(check=preview_check, judge=Judge(stance="V."), criteria=[crit("c1")]))}
    spec = named(Workflow(order=["expand"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Expand a plan")))
    ex = Previewing(repo, calls)
    (repo / ".gitignore").write_text("plan.md\n")
    out = start(spec, "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    return ex


def test_ltg_ac9_each_preview_record_holds_its_failed_ids_and_no_text(repo: Path) -> None:  # LTG-AC9, AC 3
    _previewing(repo, 2)
    first, second = _records(repo, "self_check")
    assert first["failed"] == ["b", "a"] and second["failed"] == ["c"]
    text = json.dumps([first, second])
    for word in ("secret message", "later message", "fix it", "again", "plan.md"):
        assert word not in text
    assert not ({"message", "place", "fix"} & (set(first) | set(second)))


# --- EVT-B12: both check writers hold the seconds ----------------------------------------------------------------------


def test_evt_b12_the_per_attempt_check_record_holds_its_seconds(repo: Path) -> None:  # EVT-B12, RDD-AC15, AC 3
    _previewing(repo, 1)
    checks = _records(repo, "check")
    assert checks
    for c in checks:
        assert isinstance(c["duration_s"], (int, float)) and not isinstance(c["duration_s"], bool)
        assert c["duration_s"] >= 0


def test_evt_b12_the_joined_check_record_holds_its_seconds(repo: Path) -> None:  # EVT-B12, RDD-AC15, AC 3
    ex = Writes(TWO, {"p1": {"one.txt": "1\n"}, "p2": {"two.txt": "2\n"}})
    out = map_go(repo, writing(check=lists), ex)
    assert out.exit_code is ExitCode.FINISHED, out.message
    checks = [r for r in _records(repo, "check", task="M-1") if r["unit"] == "phase"]
    joined = [r for r in checks if r["item"] is None]
    assert len(joined) == 1
    for c in checks:
        assert isinstance(c["duration_s"], (int, float)) and not isinstance(c["duration_s"], bool)
        assert c["duration_s"] >= 0
