"""A check result the engine refuses keeps the check's command records (CBT-B2, CBT-B4, CBT-B5, CBT-AC2, CBT-AC4, CBT-AC5).

The fixture names no workflow package: steps `a` and `b`, then a script unit `s` whose gate has a check that runs
commands and returns a planned result, no judge, `on_fail: back` and two back targets.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import WorkflowSpec
from tempergraph.executors.standins import answer, standin
from tempergraph.run.runner import start

from .fixtures.killing_checks import REFUSE_ENV, SLOW, refusing_check
from .fixtures.workflows import crit, named
from .test_command_turn_gate import BOUND, _held
from .test_command_turn_runs import _commit_naps, _seed
from .test_run import NO_SLEEP, go, judge, records, registry

DONE = answer("Done", session_id="s-x")
FINISH = "python --version"  # finishes at once
KILLED = {"cmd": SLOW, "limit": 1}
FINISHES = {"cmd": FINISH, "limit": 20}


def script_call(ctx: Any) -> dict[str, str]:
    return {}


def flow(check: Any = refusing_check) -> WorkflowSpec:
    units: dict[str, Any] = {
        n: Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit(f"c-{n}")]))
        for n in ("a", "b")}
    units["s"] = Script(call=script_call, summary="A script unit", gate=Gate(
        check=check, on_fail="back", back_targets=["a", "b"], check_timeout_s=30,
        criteria=[crit(c) for c in ("c-a", "c-b")]))
    return named(Workflow(order=["a", "b", "s"], units=units, issue_repository="acme/x", allow_commands=["python"],
                          routing=Routing(description="Two steps and a script unit that goes back")))


def plan(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **got: Any) -> None:
    got.setdefault("result", "FAIL")
    got.setdefault("findings", [{"status": "fail", "criterion": "c-b", "message": "problem"}])
    path = tmp_path / "refuse-plan.json"
    path.write_text(json.dumps(got))
    monkeypatch.setenv(REFUSE_ENV, str(path))


def run(repo: Path) -> Any:
    ex = standin("claude", steps=[DONE] * 8, judges=[judge()] * 8)
    return go(repo, ex, flow())


def checks(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "check" and r.get("unit") == "s"]


def retries(repo: Path) -> list[tuple[str, int]]:
    return [(r["counter"], r["used"]) for r in records(repo) if r["kind"] == "budget" and r.get("unit") == "s"
            and r["counter"] == "retries"]


def entered(repo: Path, unit: str) -> int:
    return len([r for r in records(repo) if r["kind"] == "unit_entered" and r["unit"] == unit])


REFUSALS = {
    "unlisted": ({"back_to": "nowhere"}, "check_back_target_invalid"),
    "none_named": ({"back_to": None}, "check_back_target_invalid"),
    "undeclared_statement": ({"back_to": "a", "statements": {"c-nope": "cannot be met"}}, "check_statement_invalid"),
}


@pytest.mark.parametrize("name", list(REFUSALS))
def test_cbt_ac4_a_killed_command_pauses_a_refused_result_and_spends_no_retry(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    # task AC 1, AC 4; CBT-B4, CBT-B5, CBT-AC4, CBT-AC5, KIL-B4
    got, word = REFUSALS[name]
    plan(tmp_path, monkeypatch, cmds=[FINISHES, KILLED], **got)
    out = run(repo)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    assert retries(repo) == []
    assert entered(repo, "a") == 1 and entered(repo, "b") == 1  # the run goes to no unit
    (rec,) = checks(repo)
    assert rec["result"] == "FAIL" and rec["environmental"] is True and rec["reason"] == "command_killed"
    assert any(n.startswith(word) for n in rec["notes"])
    assert [c["state"] for c in rec["commands"]] == ["run", "killed"]
    assert rec["command_count"] == 2 and isinstance(rec["command_digest"], str) and rec["command_digest"]


@pytest.mark.parametrize("name", list(REFUSALS))
def test_cbt_ac2_a_refused_result_with_only_finished_commands_spends_one_retry(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    # task AC 2, AC 4; CBT-AC2, CBT-AC5: the refusal still takes the retry and goes to no unit
    got, word = REFUSALS[name]
    plan(tmp_path, monkeypatch, cmds=[FINISHES], **got)
    out = run(repo)
    assert out.exit_code is not ExitCode.PAUSED or out.payload["reason"] not in ("command_killed", "machine_busy")
    assert entered(repo, "a") == 1 and entered(repo, "b") == 1
    first = checks(repo)[0]
    assert first["result"] == "FAIL" and first["environmental"] is False
    assert any(n.startswith(word) for n in first["notes"])
    assert [c["state"] for c in first["commands"]] == ["run"] and first["command_count"] == 1
    assert retries(repo)[0] == ("retries", 1)


def test_chk_b15_a_raising_check_is_a_fail_with_the_exception_type_and_spends_a_retry(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # task AC 8 (the part CHK-B15 holds): a raising check keeps no command records
    plan(tmp_path, monkeypatch, cmds=[FINISHES], **{"raise": True})
    run(repo)
    first = checks(repo)[0]
    assert first["result"] == "FAIL" and any("RuntimeError" in n for n in first["notes"])
    assert "planned" not in json.dumps(first)
    assert retries(repo)[0] == ("retries", 1)


def test_chk_b15_a_check_that_raises_after_a_killed_command_is_still_the_fail_chk_b15_states(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # task AC 8, the part left out: the task asks such a check to pause with `command_killed`, but CHK-B15 says a
    # check that raises is a FAIL with `environmental: false` that spends a retry, and KIL-B5 says a record that holds
    # a killed command reads `environmental` true. Both cannot hold for one raise, so CHK-B15 (the higher source than
    # the task's optional criterion) stands and this test pins it. Changing it needs an exception clause in CHK-B15.
    plan(tmp_path, monkeypatch, cmds=[FINISHES, KILLED], **{"raise": True})
    run(repo)
    first = checks(repo)[0]
    assert first["result"] == "FAIL" and first["environmental"] is False
    assert any("RuntimeError" in n for n in first["notes"])
    assert retries(repo)[0] == ("retries", 1)
    assert not [r for r in records(repo) if r["kind"] == "pause" and r.get("command_killed")]  # KIL-B6's entries


@pytest.mark.parametrize("killed", [False, True], ids=["spent_wait", "spent_wait_and_killed"])
def test_trn_b9_a_refused_result_after_a_spent_wait_pauses(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, killed: bool) -> None:
    # task AC 3, AC 4; CBT-B4, CBT-AC4, TRN-B9: another run holds the machine's turn
    names = {"k": "hold", "r1": "1"} if killed else {"r1": "1"}
    _commit_naps(repo, names, declared=False)
    for n in names:  # `k` is recorded short: it starts while the turn is held and is killed at its limit
        _seed(repo, "T-1", n, 0.1 if n == "k" else 5000.0)
    cmds = ([{"cmd": "python nap.py k", "limit": 1}] if killed else []) + [{"cmd": "python nap.py r1", "limit": 20}]
    plan(tmp_path, monkeypatch, cmds=cmds, back_to="nowhere")
    monkeypatch.setenv("NAPLOG", str(tmp_path / "naplog.txt"))
    lock = _held(tmp_path)
    ex = standin("claude", steps=[DONE] * 8, judges=[judge()] * 8)
    try:
        out = start(flow(), "T-1", {"request": "r1"}, repo, registry(ex), dataclasses.replace(NO_SLEEP, flags=BOUND))
    finally:
        lock.release()
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == ("command_killed" if killed else "machine_busy")
    assert retries(repo) == []
    (rec,) = checks(repo)
    assert rec["result"] == "FAIL" and rec["environmental"] is True and rec["reason"] == out.payload["reason"]
    assert any(n.startswith("check_back_target_invalid") for n in rec["notes"])
    assert rec["command_count"] == len(cmds) and rec["commands"]
