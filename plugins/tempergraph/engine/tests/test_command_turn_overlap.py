"""Two runs started together never run their long commands at once, whatever the commands' records say (TRN-B1, TRN-B25)."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Routing, Script, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.run.runner import start
from tempergraph.store.layout import home_path

from .fixtures.workflows import crit, named
from .test_command_killed import limit  # noqa: F401  (the calibrated room of the time tests)
from .test_command_turn_runs import (
    _commit_naps,
    _drive,
    _flow,
    _holder,
    _no_overlap,
    _second_repo,
    _seed,
    _setup,
)
from .test_gate_back import A_DONE
from .test_run import NO_SLEEP, judge, records, registry

NAP_SHARE = 0.7  # each command takes this share of its limit when it runs alone


def _pair(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, repo: Path, shared_root: bool, seeds: tuple[float, ...],
          second: Any = None) -> tuple[Path, Any, Any, Path]:
    """Two runs started together; each command's limit is `lim` and takes `NAP_SHARE` of it alone."""
    lim = limit(8)
    other = repo if shared_root else _second_repo(tmp_path)
    nap = str(NAP_SHARE * lim)
    for root in {repo, other}:
        _commit_naps(root, {"r1": nap, "r2": nap}, declared=not seeds)  # no row to learn from: the repository declares
    for share in seeds:
        _seed(repo, "T-1", "r1", share * lim)
        _seed(other, "T-2", "r2", share * lim)
    plans = {"r1": [{"cmd": "python nap.py r1", "limit": lim}], "r2": [{"cmd": "python nap.py r2", "limit": lim}]}
    log = _setup(tmp_path, monkeypatch, {}, plans)
    ex1 = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    ex2 = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    spec2 = second or _flow(lim)
    t1, b1 = _drive(lambda: start(_flow(lim), "T-1", {"request": "r1"}, repo, registry(ex1), NO_SLEEP))
    t2, b2 = _drive(lambda: start(spec2, "T-2", {"request": "r2"}, other, registry(ex2), NO_SLEEP))
    t1.start()
    t2.start()
    t1.join(timeout=240)
    t2.join(timeout=240)
    assert b1 and b2, "a run did not end"
    return log, b1[0], b2[0], other


def _no_kill(repo: Path, other: Path) -> None:
    for root, task in ((repo, "T-1"), (other, "T-2")):
        assert not [r for r in records(root, task) if r["kind"] == "check" and r.get("reason")]


@pytest.mark.parametrize("shared_root", [True, False], ids=["one-state-root", "two-state-roots"])
def test_trn_ac1_two_runs_with_commands_recorded_at_half_and_four_fifths_of_their_limit_take_turns(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, shared_root: bool) -> None:
    # TRN-AC1 (TRN-B1, TRN-B25), AC 1: rows at 0.5 and 0.8 of the limit (none over it) make each command long
    log, o1, o2, other = _pair(tmp_path, monkeypatch, repo, shared_root, (0.5, 0.8))
    assert o1.exit_code is ExitCode.FINISHED, o1.message
    assert o2.exit_code is ExitCode.FINISHED, o2.message
    _no_overlap(log, "r1", "r2")
    _no_kill(repo, other)
    assert not (home_path() / "locks" / "command-turn" / "turn.json").exists()


@pytest.mark.parametrize("shared_root", [True, False], ids=["one-state-root", "two-state-roots"])
def test_trn_ac1_two_runs_with_no_record_of_their_commands_take_turns(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, shared_root: bool) -> None:
    # TRN-AC1 (TRN-B2, TRN-B27), TRN-AC3, TRN-AC14, AC 1: no record in either thread, both declared long; the wait counts
    # against neither limit
    log, o1, o2, other = _pair(tmp_path, monkeypatch, repo, shared_root, ())
    assert o1.exit_code is ExitCode.FINISHED, o1.message
    assert o2.exit_code is ExitCode.FINISHED, o2.message
    _no_overlap(log, "r1", "r2")
    _no_kill(repo, other)
    waits = [r["state"] for root, task in ((repo, "T-1"), (other, "T-2")) for r in records(root, task)
             if r["kind"] == "turn_wait"]
    assert sorted(waits) == ["taken", "waiting"]  # one run found the turn free, the other waited once


def test_trn_ac1_a_lone_run_and_a_short_command_start_without_a_wait(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC1 (TRN-B2, TRN-B26), AC 4 and AC 5: a lone run with no record, then a short command beside a holder
    lim = limit(8)
    _commit_naps(repo, {"r1": "0.5"}, declared=False)  # no record and no declaration
    log = _setup(tmp_path, monkeypatch, {}, {"r1": [{"cmd": "python nap.py r1", "limit": lim}]})
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = start(_flow(lim), "T-1", {"request": "r1"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]
    assert not [r for r in records(repo) if r["kind"] == "turn_wait"]
    assert not [r for r in records(repo) if r["kind"] == "check" and r.get("reason")]

    log.unlink()
    _seed(repo, "T-2", "r1", 0.1)
    lock = _holder(tmp_path)  # another run holds the turn
    t0 = time.monotonic()
    out = start(_flow(lim), "T-2", {"request": "r1"}, repo, registry(standin("claude", steps=[A_DONE] * 4,
                                                                           judges=[judge()] * 4)), NO_SLEEP)
    lock.release()
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert time.monotonic() - t0 < lim
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]
    assert not [r for r in records(repo, "T-2") if r["kind"] == "turn_wait"]


def test_trn_ac1_a_script_and_a_run_alone_take_their_turn_beside_a_check(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC1 (TRN-B1, TRN-B8), AC 3: one run's script unit command and another run's check command, no records
    lim = limit(8)
    script = named(Workflow(
        order=["a", "s"], issue_repository="acme/x", allow_commands=["python"],
        routing=Routing(description="A step and a script whose command takes the turn"),
        units={"a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=_judge_gate(), criteria=[crit("c-a")])),
               "s": Script(run=["python", "nap.py", "r2"], gate=Gate())}))
    log, o1, o2, other = _pair(tmp_path, monkeypatch, repo, False, (), second=script)
    assert o1.exit_code is ExitCode.FINISHED, o1.message
    assert o2.exit_code is ExitCode.FINISHED, o2.message
    _no_overlap(log, "r1", "r2")
    _no_kill(repo, other)
    assert lim > 0


def test_trn_ac1_a_run_alone_after_a_retry_takes_its_turn_beside_a_check(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC1 (TRN-B1, TRN-B3), AC 3: one run's command is killed once, then runs alone after `retry` beside a check
    from tempergraph.run.runner import resume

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


def _judge_gate() -> Any:
    from tempergraph.api import Judge

    return Judge(stance="V.")
