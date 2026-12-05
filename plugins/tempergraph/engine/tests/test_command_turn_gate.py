"""A wait for the machine's turn that was spent pauses the gate with reason `machine_busy` (TRN-B9 to TRN-B14)."""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding
from tempergraph.durability.lock import RunLock
from tempergraph.executors.standins import standin
from tempergraph.run import command_turn
from tempergraph.run.runner import resume, start
from tempergraph.store.layout import home_path, run_dir, state_root_path

from .fixtures.turn_checks import _plan
from .fixtures.workflows import crit, named
from .test_command_killed import _room, limit, rows_of  # noqa: F401  (the calibrated room of the time tests)
from .test_command_turn_runs import _commit_naps, _seed, _setup
from .test_gate_back import A_DONE
from .test_run import NO_SLEEP, judge, records, registry

BOUND = {"run.command_turn_wait_s": 1}


def _runs(ctx: Any) -> list[Any]:
    return [ctx.run(c["cmd"], timeout_s=c.get("limit", 20)) for c in _plan(ctx)]


def passing_check(ctx: Any) -> CheckResult:
    """Runs the commands of the plan and says PASS whatever they did."""
    runs = _runs(ctx)
    return CheckResult(result="PASS", evidence=f"{len(runs)} commands",
                       findings=[CheckFinding(status="pass", criterion="c-b")])


def failing_check(ctx: Any) -> CheckResult:
    """Runs the commands of the plan and says FAIL with a finding, the same on every attempt."""
    runs = _runs(ctx)
    return CheckResult(result="FAIL", evidence=f"{len(runs)} commands",
                       findings=[CheckFinding(status="fail", criterion="c-b", message="same problem")])


def _flow(check: Any, lim: int) -> Any:
    units = {"a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
             "b": Step(prompt="Then {request}", tools=["read"],
                       gate=Gate(check=check, judge=Judge(stance="V."), criteria=[crit("c-b")],
                                 back_targets=["a"], check_timeout_s=lim))}
    return named(Workflow(order=["a", "b"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose check runs long commands"),
                          allow_commands=["python"]))


def _held(tmp_path: Path) -> RunLock:
    """Another run holds the machine's turn until the test releases its run lock."""
    lock = RunLock(tmp_path / "holder.lock").acquire()
    assert command_turn.try_acquire(home_path(), "wf/other", lock.path, "other") is not None
    return lock


def _busy(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, check: Any, names: dict[str, str],
          cmds: list[str], seed: bool = True, **kw: Any) -> tuple[Any, Any, Any, Path, RunLock]:
    _commit_naps(repo, names, declared=not seed)  # a seeded row decides; with none, the declaration makes the command long
    if seed:
        for n in names:  # `k` is recorded short (0.1 s): it starts while another run holds the turn and is killed at its limit
            _seed(repo, "T-1", n, 0.1 if n == "k" else 5000.0)
    log = _setup(tmp_path, monkeypatch, {}, {"r1": [{"cmd": c, "limit": kw.get("cmd_limit", 20)} for c in cmds]})
    lock = _held(tmp_path)
    spec = _flow(check, limit(20))
    ex = standin("claude", steps=[A_DONE] * 8, judges=[judge()] * 8)
    out = start(spec, "T-1", {"request": "r1"}, repo, registry(ex), dataclasses.replace(NO_SLEEP, flags=BOUND))
    return out, ex, spec, log, lock


def _again(repo: Path, spec: Any, ex: Any, word: str) -> Any:
    return resume(spec, "T-1", repo, registry(ex), decision=word, settings=dataclasses.replace(NO_SLEEP, flags=BOUND))


@pytest.mark.parametrize("check", [passing_check, failing_check], ids=["pass", "fail"])
def test_trn_ac6_a_spent_wait_pauses_with_machine_busy_whatever_the_result_says(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, check: Any) -> None:
    # TRN-AC6 (TRN-B9, TRN-B10, TRN-B11, TRN-B12): no retry, no infra try, no kill counter, no judge session
    out, ex, _, log, lock = _busy(repo, tmp_path, monkeypatch, check, {"r1": "1"}, ["python nap.py r1"])
    lock.release()
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "machine_busy"
    assert [c.kind for c in ex.calls] == ["step", "judge", "step"]  # no judge session for the check
    recs = records(repo)
    assert not [r for r in recs if r["kind"] == "budget"]  # no retry, no infra try, nothing of the kill counter
    (chk,) = [r for r in recs if r["kind"] == "check" and r["unit"] == "b"]
    assert chk["result"] == "FAIL" and chk["environmental"] is True and chk["reason"] == "machine_busy"
    blockers = out.payload["blockers"]
    last = blockers[-1]
    assert last["criterion"] == "check" and last["place"] == "python" and "1" in last["problem"]
    assert "nap.py" not in json.dumps(out.payload["blockers"]) and "nap.py" not in json.dumps(out.payload["turn_spent"])
    assert not log.exists()  # nothing was started


def test_trn_ac6_a_check_with_no_finding_lists_check_fail_before_each_unstarted_command(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC6 (TRN-B11): two commands give two entries, in order, after the `check FAIL` entry
    out, _, _, _, lock = _busy(repo, tmp_path, monkeypatch, passing_check, {"r1": "1", "r2": "1"},
                               ["python nap.py r1", "python nap.py r2"])
    lock.release()
    assert out.payload["reason"] == "machine_busy"
    assert [b["problem"] for b in out.payload["blockers"]][0] == "check FAIL"
    assert [b["criterion"] for b in out.payload["blockers"]] == ["check", "check", "check"]
    assert len(out.payload["turn_spent"]) == 2
    assert all(e["at_base"] is False and e["prefix"] == "python" for e in out.payload["turn_spent"])
    (rec,) = [r for r in records(repo) if r["kind"] == "pause"]
    assert rec["reason"] == "machine_busy"


def test_trn_ac6_a_killed_command_wins_over_a_spent_wait(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC6 (TRN-B9, KIL-B4): a result that also holds a killed command pauses with command_killed
    # TRN-AC1 (TRN-B25): `k` is recorded short, so it starts while another run holds the turn; the long `r1` waits
    out, _, _, _, lock = _busy(repo, tmp_path, monkeypatch, passing_check, {"k": "hold", "r1": "1"},
                               ["python nap.py k", "python nap.py r1"], cmd_limit=1)
    lock.release()
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message


def test_trn_ac7_the_pause_offers_proceed_retry_back_and_stop(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC7 (TRN-B13)
    out, ex, spec, _, lock = _busy(repo, tmp_path, monkeypatch, passing_check, {"r1": "1"}, ["python nap.py r1"])
    assert out.payload["decisions"] == ["proceed", "retry", "back:a", "stop"]
    stopped = _again(repo, spec, ex, "stop")
    lock.release()
    assert stopped.exit_code is ExitCode.STOPPED, stopped.message


def test_trn_ac7_proceed_goes_on(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC7 (TRN-B13)
    out, ex, spec, _, lock = _busy(repo, tmp_path, monkeypatch, passing_check, {"r1": "1"}, ["python nap.py r1"])
    done = _again(repo, spec, ex, "proceed")
    lock.release()
    assert done.exit_code is ExitCode.FINISHED, done.message


def test_trn_ac7_back_runs_the_target_again_with_the_same_pause_while_the_turn_stays_held(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC7 (TRN-B13), TRN-AC6 (TRN-B9): a repeated outcome after `back` is still a busy machine, not `check_repeat`
    out, ex, spec, _, lock = _busy(repo, tmp_path, monkeypatch, failing_check, {"r1": "1"}, ["python nap.py r1"])
    again = _again(repo, spec, ex, "back:a")
    lock.release()
    assert again.exit_code is ExitCode.PAUSED and again.payload["reason"] == "machine_busy", again.message


def command_rows(repo: Path) -> list[dict[str, Any]]:
    """The rows of the thread's `command_runs.jsonl`, in order."""
    return rows_of(run_dir(state_root_path(repo), "demo", "T-1") / "command_runs.jsonl")


def _counters(repo: Path, spec: Any) -> dict[str, Any]:
    from .test_command_killed import counters_of

    return counters_of(repo, spec)


def test_trn_ac8_retry_runs_the_listed_command_alone_in_its_turn_then_the_check_answers_from_it(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC8 (TRN-B14): no step session, nothing charged, no budget record
    out, ex, spec, log, lock = _busy(repo, tmp_path, monkeypatch, passing_check, {"r1": "1"}, ["python nap.py r1"])
    assert out.payload["reason"] == "machine_busy"
    before_calls = [c.kind for c in ex.calls]
    before = _counters(repo, spec)
    lock.release()  # the other run's command ended
    done = _again(repo, spec, ex, "retry")
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert [c.kind for c in ex.calls] == [*before_calls, "judge"]  # no step session for the retry
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]  # started once, by the run alone; the check reused it
    assert not [r for r in records(repo) if r["kind"] == "budget"]
    after = _counters(repo, spec)
    assert {k: after.get(k, 0) for k in ("retries", "infra", "command_killed")} == \
        {k: before.get(k, 0) for k in ("retries", "infra", "command_killed")}
    last = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"][-1]
    assert last["result"] == "PASS" and last.get("reason") is None


def test_trn_ac8_retry_pauses_again_when_the_turn_stays_held_for_the_bound(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC8 (TRN-B14): a run alone whose wait is spent writes no check record and starts nothing
    out, ex, spec, log, lock = _busy(repo, tmp_path, monkeypatch, passing_check, {"r1": "1"}, ["python nap.py r1"])
    checks = len([r for r in records(repo) if r["kind"] == "check"])
    calls = len(ex.calls)
    again = _again(repo, spec, ex, "retry")
    lock.release()
    assert again.exit_code is ExitCode.PAUSED and again.payload["reason"] == "machine_busy", again.message
    assert len(again.payload["turn_spent"]) == 1
    assert len([r for r in records(repo) if r["kind"] == "check"]) == checks  # no check record for that retry
    assert len(ex.calls) == calls and not log.exists()
    assert not [r for r in records(repo) if r["kind"] == "budget"]


def test_trn_ac6_a_run_alone_whose_wait_is_spent_keeps_the_row_of_the_run_alone_that_finished(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC6 (TRN-B10): two commands are asked for in turn; the first finishes and the second's wait is spent
    out, ex, spec, log, lock = _busy(repo, tmp_path, monkeypatch, passing_check, {"r1": "1", "r2": "1"},
                                     ["python nap.py r1", "python nap.py r2"])
    assert out.payload["reason"] == "machine_busy" and len(out.payload["turn_spent"]) == 2
    checks = len([r for r in records(repo) if r["kind"] == "check"])
    lock.release()  # the turn is free for the first command
    real = command_turn.acquire
    taken: list[str] = []

    def second_is_spent(*args: Any, **kw: Any) -> command_turn.Turn:
        taken.append(str(args[3]))
        if len(taken) == 1:
            return real(*args, **kw)
        return command_turn.Turn("spent", None, float(BOUND["run.command_turn_wait_s"]))  # another run took it again

    monkeypatch.setattr(command_turn, "acquire", second_is_spent)
    again = _again(repo, spec, ex, "retry")
    assert again.exit_code is ExitCode.PAUSED and again.payload["reason"] == "machine_busy", again.message
    assert len(taken) == 2
    assert len(again.payload["turn_spent"]) == 1  # only the second command is listed
    rows = [r for r in command_rows(repo) if r["key"] != "seed"]  # the seeds hold the long commands' history
    assert [(r["run"]["argv"][-1], r["run"]["outcome"]) for r in rows] == [("r1", "finished")]
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]  # the second command was never started
    assert len([r for r in records(repo) if r["kind"] == "check"]) == checks  # no check record
    assert not [r for r in records(repo) if r["kind"] == "budget"]
