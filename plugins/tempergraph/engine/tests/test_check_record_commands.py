"""The `check` record states what each command a check asked for did (CRR-B5 to CRR-B7, CRR-AC4).

Real runs: a gate whose check asks for commands listed in the environment variable `CRC_PLAN` (the check may run in a
worker process, so the list travels through the environment). The record in `run.jsonl` lists each command with its
state, a count and a digest, and holds no argument text. Nothing here names a workflow.
"""

from __future__ import annotations

import dataclasses
import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckFinding, CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.executors.standins import answer, standin

from .fixtures.workflows import crit, named
from .test_run import go, judge, records

PLAN_ENV = "CRC_PLAN"
CANARY = "canaryarg7731"
LOG = f"git log --oneline --grep={CANARY}"  # finishes with no output; its argument text must never be recorded
SLOW = "python -m timeit -n 1000000000 pass"  # runs far past its limit of one second
STATUS = "git status"
KEYS = ("commands", "command_count", "command_digest")


def call(cmd: str, **kw: Any) -> dict[str, Any]:
    return {"cmd": cmd, "kw": kw}


def asking(ctx: Any) -> CheckResult:
    """Runs the calls of the plan the environment holds, for the joined check or the gate's check, never for an item."""
    if getattr(ctx, "item", None) is not None:
        return CheckResult(result="PASS", evidence="item", findings=[CheckFinding(status="pass", criterion="c-item")])
    for c in json.loads(os.environ[PLAN_ENV]):
        ctx.run(c["cmd"], **c["kw"])
    return CheckResult(result="PASS", evidence="done",
                       findings=[CheckFinding(status="pass", criterion="c1", place="notes.md", message="ok")])


def four(first: str = LOG, last: str = STATUS, *, reuse: bool = True, finish: bool = False) -> list[dict[str, Any]]:
    """Four commands: one that runs, one answered from it (`reuse`), one killed at its limit, one with no time to start."""
    return [call(first, reuse=True, leave_out=["notes.md"]),
            call(first, reuse=reuse, leave_out=["notes.md"]),
            call(SLOW, timeout_s=1),
            call(last, **({} if finish else {"min_start_s": 10**9}))]


def flow() -> Any:
    units = {"build": Step(prompt="Build {request}", tools=["read"],
                           gate=Gate(check=asking, check_timeout_s=60, judge=Judge(stance="V."),
                                     criteria=[crit("c1")]))}
    return named(Workflow(order=["build"], units=units, issue_repository="acme/x", allow_commands=("git", "python"),
                          routing=Routing(description="A gate whose check asks for commands")))


def checks_of(repo: Path, plan: list[dict[str, Any]], task: str, monkeypatch: pytest.MonkeyPatch,
              spec: Any = None) -> dict[str, Any]:
    monkeypatch.setenv(PLAN_ENV, json.dumps(plan))
    ex = standin("claude", steps=[answer("Built.", session_id="s")] * 3, judges=[judge()] * 3)
    go(repo, ex, spec or flow(), task=task)
    found = [r for r in records(repo, task) if r["kind"] == "check" and r["unit"] == "build"]
    assert found, "no check record"
    return found[-1]


def test_crr_ac4_the_record_lists_each_command_with_its_state_in_order(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC4, AC 4, CRR-B5, CRR-B6: run, reused, killed and not started, in the order the check asked
    rec = checks_of(repo, four(), "S-1", monkeypatch)
    cmds = rec["commands"]
    assert [c["state"] for c in cmds] == ["run", "reused", "killed", "not_started"]
    assert rec["command_count"] == 4 and isinstance(rec["command_digest"], str) and rec["command_digest"]
    for c in cmds:
        assert {"state", "prefix", "cwd", "at_base"} <= set(c)
        assert c["at_base"] is False
    assert cmds[0]["prefix"] == cmds[1]["prefix"]
    assert cmds[0]["left_out"] == ["notes.md"] and cmds[1]["left_out"] == ["notes.md"]  # the calls that named paths
    assert "left_out" not in cmds[2] and "left_out" not in cmds[3]
    assert CANARY not in json.dumps({k: rec[k] for k in KEYS})


def test_crr_ac4_a_map_units_joined_check_lists_its_commands_too(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC4, CRR-B6: the joined check (`item` null); an item's check asked for none and holds none of the keys
    from .test_map_concurrent import concurrent
    from .test_map_concurrent import go as go_map
    from .test_map_concurrent_writers import TWO, Writes

    monkeypatch.setenv(PLAN_ENV, json.dumps(four()))
    spec = concurrent(tools=("read", "write"), check=asking, item_gate={"check_timeout_s": 60})
    spec = dataclasses.replace(spec, allow_commands=("git", "python"))
    go_map(repo, spec, Writes(TWO, {"p1": {"one.txt": "1\n"}, "p2": {"two.txt": "2\n"}}))
    recs = [r for r in records(repo, "M-1") if r["kind"] == "check" and r["unit"] == "phase"]
    none_item = [r for r in recs if r.get("item") is None]
    assert len(none_item) == 1, [(r["unit"], r.get("item"), r["result"]) for r in recs]
    (joined,) = none_item
    assert [c["state"] for c in joined["commands"]] == ["run", "reused", "killed", "not_started"]
    assert joined["command_count"] == 4 and joined["command_digest"]
    items = [r for r in recs if r.get("item") is not None]
    assert items and all(not any(k in r for k in KEYS) for r in items)


def test_crr_ac4_the_same_commands_give_the_same_digest_and_a_different_list_another(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC4, CRR-B6, CRR-B7: the digest follows the list of commands, not their states or their argument text
    base = checks_of(repo, four(), "S-1", monkeypatch)
    again = checks_of(repo, four(reuse=False, finish=True), "S-2", monkeypatch)  # run, run, killed, run
    assert [c["state"] for c in again["commands"]] == ["run", "run", "killed", "run"]
    assert (again["command_digest"], again["command_count"]) == (base["command_digest"], base["command_count"])
    other_argument = checks_of(repo, four(last=f"{STATUS} -s"), "S-3", monkeypatch)
    assert other_argument["command_digest"] != base["command_digest"]
    reordered = checks_of(repo, list(reversed(four())), "S-4", monkeypatch)
    assert reordered["command_digest"] != base["command_digest"] and reordered["command_count"] == 4
    shorter = checks_of(repo, four()[:3], "S-5", monkeypatch)
    assert shorter["command_digest"] != base["command_digest"] and shorter["command_count"] == 3
    for rec in (base, again, other_argument, reordered, shorter):
        assert CANARY not in json.dumps({k: rec[k] for k in KEYS})  # no argument text in what the record adds


def test_crr_ac4_a_command_with_a_folder_keeps_its_digest_and_entry_fields_when_it_does_not_start(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC4, CRR-B6, CRR-B7: a command run in a folder gives the same digest, prefix and folder whether it ran, did not
    # start for lack of time, or was asked at the base and did not start
    (repo / "sub").mkdir()
    in_sub = f"cd sub && {STATUS}"
    ran = checks_of(repo, [call(in_sub)], "S-7", monkeypatch)
    skipped = checks_of(repo, [call(in_sub, min_start_s=10**9)], "S-8", monkeypatch)
    at_base = checks_of(repo, [call(in_sub, min_start_s=10**9, at_base=True)], "S-9", monkeypatch)
    assert [c["state"] for c in ran["commands"]] == ["run"]
    assert [c["state"] for c in skipped["commands"]] == ["not_started"]
    assert [c["state"] for c in at_base["commands"]] == ["not_started"]
    for rec in (ran, skipped):
        assert (rec["commands"][0]["prefix"], rec["commands"][0]["cwd"]) == ("git", "sub")
    assert (at_base["commands"][0]["prefix"], at_base["commands"][0]["cwd"]) == ("git", "sub")
    assert skipped["command_digest"] == ran["command_digest"]
    assert at_base["command_digest"] != ran["command_digest"]  # the at_base flag is part of the list


def test_crr_ac4_a_check_that_asked_for_no_command_holds_none_of_the_keys(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC4, CRR-B7
    rec = checks_of(repo, [], "S-6", monkeypatch)
    assert rec["result"] == "PASS"
    assert not any(k in rec for k in KEYS)
