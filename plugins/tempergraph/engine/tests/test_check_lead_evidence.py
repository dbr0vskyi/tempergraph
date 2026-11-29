"""The `check` record holds the first line of the evidence whole up to 1000 characters, then the evidence clipped to 200
(EVT-B28, EVT-AC12; task AC 3). Every record here is read back from the run log of a fixture run."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding
from tempergraph.executors.standins import standin

from . import test_map_concurrent_writers as writers
from .fixtures.workflows import crit, named
from .test_gate_back import A_DONE, _state_file, script_call  # noqa: F401  (the autouse state file)
from .test_run import go, judge, records

ENV = "LEAD_EVIDENCE_TEXT"
TAIL = "second line with more words"


def lead_check(ctx: Any) -> CheckResult:
    """A check that passes with the evidence the environment holds (it may run in a worker process)."""
    return CheckResult(result="PASS", evidence=os.environ[ENV],
                       findings=[CheckFinding(status="pass", criterion="c-a")])


def with_evidence(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    monkeypatch.setenv(ENV, text)


def step_wf() -> Any:
    units = {"a": Step(prompt="Do {request}", tools=["read"],
                       gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")], check=lead_check))}
    return named(Workflow(order=["a"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose gate has a check")))


def script_wf() -> Any:
    units = {"s": Script(call=script_call, summary="A script unit",
                         gate=Gate(check=lead_check, criteria=[crit("c-a")]))}
    return named(Workflow(order=["s"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A script unit with a check")))


def check_records(repo: Path, unit: str) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "check" and r["unit"] == unit]


def run_step(repo: Path) -> dict[str, Any]:
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, step_wf())
    assert out.exit_code is ExitCode.FINISHED, out.message
    (rec,) = check_records(repo, "a")
    return rec


def test_evt_ac12_a_600_character_first_line_is_held_whole(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # EVT-AC12, AC 3
    lead = "L" * 600
    with_evidence(monkeypatch, f"{lead}\n{TAIL}")
    rec = run_step(repo)
    first, _, rest = rec["evidence"].partition("\n")
    assert first == lead
    assert rest == "L" * 199 + "…"  # the whole evidence as one line, clipped to 200
    assert rec["failed"] == []


def test_evt_ac12_a_1500_character_first_line_is_cut_at_1000(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # EVT-AC12, AC 3
    with_evidence(monkeypatch, "M" * 1500 + f"\n{TAIL}")
    rec = run_step(repo)
    first = rec["evidence"].split("\n")[0]
    assert len(first) == 1000 and first.endswith("…") and first[:-1] == "M" * 999


def test_evt_ac12_the_lead_line_is_scrubbed(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # EVT-AC12, AC 3
    secret = "sk-ant-api03-" + "A" * 40
    with_evidence(monkeypatch, f"found {secret} here\n{TAIL}")
    rec = run_step(repo)
    assert secret not in rec["evidence"] and "[redacted]" in rec["evidence"].split("\n")[0]


def test_evt_ac12_blank_evidence_stays_blank(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # EVT-AC12, AC 3
    with_evidence(monkeypatch, "  \n ")
    assert run_step(repo)["evidence"] == ""


def test_evt_ac12_a_script_units_check_holds_the_lead_line(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # EVT-AC12, AC 3
    lead = "S" * 600
    with_evidence(monkeypatch, f"{lead}\n{TAIL}")
    out = go(repo, standin("claude", steps=[], judges=[]), script_wf())
    assert out.exit_code is ExitCode.FINISHED, out.message
    (rec,) = check_records(repo, "s")
    assert rec["evidence"].split("\n")[0] == lead


def test_evt_ac12_the_joined_check_of_a_map_holds_the_lead_line(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # EVT-AC12, AC 3
    lead = "J" * 600
    with_evidence(monkeypatch, f"{lead}\n{TAIL}")
    ex = writers.Writes(writers.TWO, {"p1": {"one.txt": "1\n"}, "p2": {"two.txt": "2\n"}})
    out = writers.go(repo, writers.writing(check=lead_check), ex)
    assert out.exit_code is ExitCode.FINISHED, out.message
    (joined,) = [r for r in writers.recs_of(repo, "check") if r["unit"] == "phase" and r["item"] is None]
    assert joined["evidence"].split("\n")[0] == lead
