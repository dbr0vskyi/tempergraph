"""Two runs started together on one machine take turns for their long commands (TRN-B1, TRN-B3, TRN-B4)."""
from __future__ import annotations

import dataclasses
import json
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.durability.lock import RunLock
from tempergraph.executors.standins import standin
from tempergraph.run import command_turn
from tempergraph.run.checks import _store
from tempergraph.run.commands import CommandRun
from tempergraph.run.runner import resume, start
from tempergraph.store.layout import home_path, run_dir, state_root_path

from .fixtures.killing_checks import NAP, NAPLOG_ENV
from .fixtures.turn_checks import PLAN_ENV, one_long_command
from .fixtures.workflows import crit, named
from .test_command_killed import _room, limit  # noqa: F401  (the calibrated room of the time tests)
from .test_gate_back import A_DONE
from .test_run import NO_SLEEP, judge, records, registry


def _second_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo2"
    root.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "test@example.invalid"),
                 ("config", "user.name", "Test")):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    (root / "README.md").write_text("scratch\n")
    return root


def _commit_naps(root: Path, naps: dict[str, str], declared: bool = True) -> None:
    """Commit `nap.py` and its nap files; `declared` also commits the repository's declaration that `python nap.py` is long
    (TRN-B27), as a command with no record needs to wait for the turn at its first start."""
    (root / "nap.py").write_text(NAP)
    if declared:
        (root / "tempergraph.commands.json").write_text(
            json.dumps({"schema_version": 1, "long_commands": ["python nap.py"]}), encoding="utf-8")
    for name, text in naps.items():
        (root / f"nap-{name}.txt").write_text(text)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "naps"], cwd=root, check=True, capture_output=True)


def _flow(lim: int) -> Any:
    units = {"a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
             "b": Step(prompt="Then {request}", tools=["read"],
                       gate=Gate(check=one_long_command, judge=Judge(stance="V."), criteria=[crit("c-b")],
                                 back_targets=["a"], check_timeout_s=lim))}
    return named(Workflow(order=["a", "b"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose check runs one napping command"),
                          allow_commands=["python"]))


def _seed(root: Path, task: str, name: str, seconds: float = 90.0) -> None:
    """A finished row of `python nap.py <name>` longer than the share of any limit here: the command is long."""
    store = run_dir(state_root_path(root), "demo", task) / "command_runs.jsonl"
    run = CommandRun(argv=("python", "nap.py", name), exit_code=0, finished=True, outcome="finished", limit_s=100,
                     duration_s=seconds, prefix="python")
    _store(store, "seed", run)


def _setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, repos: dict[str, Path], plans: dict[str, list[dict[str, Any]]]
           ) -> Path:
    log = tmp_path / "naplog.txt"
    monkeypatch.setenv(NAPLOG_ENV, str(log))
    plan = tmp_path / "turn-plan.json"
    plan.write_text(json.dumps(plans))
    monkeypatch.setenv(PLAN_ENV, str(plan))
    return log


def _drive(call: Any) -> tuple[threading.Thread, list[Any]]:
    box: list[Any] = []
    th = threading.Thread(target=lambda: box.append(call()), daemon=True)
    return th, box


def _intervals(log: Path) -> dict[str, tuple[int, int]]:
    lines = log.read_text().splitlines()
    return {n: (lines.index(f"{n} start"), lines.index(f"{n} end")) for n in {ln.split()[0] for ln in lines}}


def _no_overlap(log: Path, *names: str) -> None:
    spans = _intervals(log)
    assert set(spans) == set(names), spans
    (s1, e1), (s2, e2) = sorted(spans.values())
    assert e1 < s2, log.read_text()  # one command ended before the other started


def _two_runs(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, lim: int, shared_root: bool) -> tuple[Path, Any, Any]:
    other = repo if shared_root else _second_repo(tmp_path)
    for root in {repo, other}:
        _commit_naps(root, {"r1": "2", "r2": "2"})
    _seed(repo, "T-1", "r1")
    _seed(other, "T-2", "r2")
    plans = {"r1": [{"cmd": "python nap.py r1", "limit": 20}], "r2": [{"cmd": "python nap.py r2", "limit": 20}]}
    log = _setup(tmp_path, monkeypatch, {}, plans)
    ex1 = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    ex2 = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    t1, b1 = _drive(lambda: start(_flow(lim), "T-1", {"request": "r1"}, repo, registry(ex1), NO_SLEEP))
    t2, b2 = _drive(lambda: start(_flow(lim), "T-2", {"request": "r2"}, other, registry(ex2), NO_SLEEP))
    t1.start()
    t2.start()
    t1.join(timeout=240)
    t2.join(timeout=240)
    assert b1 and b2, "a run did not end"
    return log, b1[0], b2[0]


@pytest.mark.parametrize("shared_root", [True, False], ids=["one-state-root", "two-state-roots"])
def test_two_runs_started_together_take_turns_and_neither_is_killed(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, shared_root: bool) -> None:
    # TRN-AC1 (TRN-B1, TRN-B2), AC 1: no overlap, no kill, no operator action between
    log, o1, o2 = _two_runs(repo, tmp_path, monkeypatch, limit(8), shared_root)
    assert o1.exit_code is ExitCode.FINISHED, (o1.message, "; ".join(str(r.get("evidence")) + str(r.get("findings")) for r in records(repo)
                                                           if r["kind"] == "check" and r["unit"] == "b"))
    assert o2.exit_code is ExitCode.FINISHED, o2.message
    _no_overlap(log, "r1", "r2")
    assert not [r for r in records(repo) if r["kind"] == "check" and r.get("reason")]
    assert not (home_path() / "locks" / "command-turn" / "turn.json").exists()


def _holder(tmp_path: Path) -> RunLock:
    lock = RunLock(tmp_path / "holder.lock").acquire()  # another run holds the turn until the lock is released
    got = command_turn.try_acquire(home_path(), "wf/other", lock.path, "other")
    assert got is not None
    return lock


def test_trn_ac1_a_run_with_no_record_of_its_command_waits_for_the_turn(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC1 (TRN-B2, TRN-B27), TRN-AC14, AC 1: a first start of a declared command has no record and waits
    _commit_naps(repo, {"r1": "1"})
    log = _setup(tmp_path, monkeypatch, {}, {"r1": [{"cmd": "python nap.py r1", "limit": 20}]})
    lock = _holder(tmp_path)
    ended = time.monotonic()
    timer = threading.Timer(4.0, lock.release)  # held past the run's start-up, so the check finds the turn held
    timer.start()
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = start(_flow(limit(8)), "T-1", {"request": "r1"}, repo, registry(ex), NO_SLEEP)
    timer.join()
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert time.monotonic() - ended >= 1.0
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]
    waits = [r["state"] for r in records(repo) if r["kind"] == "turn_wait"]
    assert waits == ["waiting", "taken"]
    assert not [r for r in records(repo) if r["kind"] == "check" and r.get("reason")]


def test_trn_ac1_a_short_command_starts_while_another_run_holds_the_turn(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC1 (TRN-B2, TRN-B25), AC 5: recorded at 1 s of a limit of about 20 s, the command is short (not declared)
    _commit_naps(repo, {"r1": "1"}, declared=False)
    _seed(repo, "T-1", "r1", 0.3)
    log = _setup(tmp_path, monkeypatch, {}, {"r1": [{"cmd": "python nap.py r1", "limit": 20}]})
    lock = _holder(tmp_path)
    ex =standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = start(_flow(limit(8)), "T-1", {"request": "r1"}, repo, registry(ex), NO_SLEEP)
    lock.release()
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]
    assert not [r for r in records(repo) if r["kind"] == "turn_wait"]


def test_trn_ac4_the_short_share_setting_reaches_the_run(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC4 (TRN-B26): the same seed as above is long under a share of 0.01 (not declared)
    _commit_naps(repo, {"r1": "1"}, declared=False)
    _seed(repo, "T-1", "r1", 0.3)
    log = _setup(tmp_path, monkeypatch, {}, {"r1": [{"cmd": "python nap.py r1", "limit": 20}]})
    lock = _holder(tmp_path)
    timer = threading.Timer(4.0, lock.release)  # held past the run's start-up
    timer.start()
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    settings = dataclasses.replace(NO_SLEEP, flags={"run.command_turn_short_share": 0.01})
    out = start(_flow(limit(8)), "T-1", {"request": "r1"}, repo, registry(ex), settings)
    timer.join()
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]
    assert [r["state"] for r in records(repo) if r["kind"] == "turn_wait"] == ["waiting", "taken"]


def test_a_run_whose_runner_was_lost_does_not_keep_another_waiting(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC2 (TRN-B3, TRN-B4), AC 3: the turn file of a holder whose run lock is not held is left behind
    _commit_naps(repo, {"r2": "1"})
    _seed(repo, "T-1", "r2")
    log = _setup(tmp_path, monkeypatch, {}, {"r2": [{"cmd": "python nap.py r2", "limit": 20}]})
    gone = RunLock(tmp_path / "gone.lock").acquire()
    got = command_turn.try_acquire(home_path(), "wf/gone", gone.path, "make test")
    assert got is not None
    gone.release()  # the holder's runner is lost: its lock is free, its turn file stays
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    t0 = time.monotonic()
    out = start(_flow(limit(8)), "T-1", {"request": "r2"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert log.read_text().splitlines() == ["r2 start", "r2 end"]
    assert [r for r in records(repo) if r["kind"] == "turn_wait"] == []  # it found the turn free: no wait
    assert time.monotonic() - t0 < 120


def test_a_run_alone_after_a_retry_takes_turns_with_another_runs_command(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC1 (TRN-B1), TRN-AC2 (TRN-B3), AC 1: the first run's command is killed once, then runs alone after `retry`
    other = _second_repo(tmp_path)
    _commit_naps(repo, {"r1": "3"})
    _commit_naps(other, {"r2": "2"})
    _seed(other, "T-2", "r2")
    plans = {"r1": [{"cmd": "python nap.py r1", "limit": 1}], "r2": [{"cmd": "python nap.py r2", "limit": 20}]}
    log = _setup(tmp_path, monkeypatch, {}, plans)
    lim = limit(8)
    ex1 = standin("claude", steps=[A_DONE] * 12, judges=[judge()] * 12)
    ex2 = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    spec = _flow(lim)
    paused = start(spec, "T-1", {"request": "r1"}, repo, registry(ex1), NO_SLEEP)
    assert paused.exit_code is ExitCode.PAUSED and paused.payload["reason"] == "command_killed", paused.message
    log.unlink(missing_ok=True)
    t1, b1 = _drive(lambda: resume(spec, "T-1", repo, registry(ex1), decision="retry", settings=NO_SLEEP))
    t2, b2 = _drive(lambda: start(spec, "T-2", {"request": "r2"}, other, registry(ex2), NO_SLEEP))
    t1.start()
    t2.start()
    t1.join(timeout=240)
    t2.join(timeout=240)
    assert b1 and b2, "a run did not end"
    assert b1[0].exit_code is ExitCode.FINISHED, b1[0].message
    assert b2[0].exit_code is ExitCode.FINISHED, b2[0].message
    _no_overlap(log, "r1", "r2")
