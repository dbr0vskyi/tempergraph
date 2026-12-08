"""Real runs take the machine's turn in the order they asked (TRQ-AC1, TRQ-AC3 to TRQ-AC6; AC 1 to AC 5 of g5).

Runs are started through `start` in a known order, each after the one before has written its `waiting` record, behind a
holder whose run lock the test releases. A run that is killed is a child process that holds its own run lock.
"""
from __future__ import annotations

import dataclasses
import json
import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.durability.lock import RunLock
from tempergraph.executors.standins import standin
from tempergraph.run import command_turn
from tempergraph.run.runner import resume, start
from tempergraph.store.layout import home_path, run_dir, state_root_path

from .test_command_killed import limit
from .test_command_turn_runs import _commit_naps, _drive, _flow, _seed, _setup
from .test_gate_back import A_DONE
from .test_run import NO_SLEEP, judge, registry

_SRC = str(Path(command_turn.__file__).resolve().parents[2])
REPETITIONS = 5 # U8: a queue that does not hold passes five orderings of three runs with probability 1/7776

ASKER = """
import sys
from pathlib import Path

home, thread, lock_path, own, src = sys.argv[1:6]
sys.path.insert(0, src)  # the source this suite tests, not an installed copy of another checkout
from tempergraph.durability.lock import RunLock
from tempergraph.run import command_turn

if own == "1":
    keep = RunLock(Path(lock_path)).acquire()  # held until the process ends
print("ready", flush=True)
command_turn.acquire(Path(home), thread, Path(lock_path), "ghost", 600)
"""


def _until(pred: Callable[[], Any], seconds: float, what: str) -> Any:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        got = pred()
        if got:
            return got
        time.sleep(0.05)
    raise AssertionError(f"not within {seconds} s: {what}")


def _task(name: str) -> str:
    return f"T-{name}"


def _wait_records(repo: Path, name: str) -> list[dict[str, Any]]:
    p = run_dir(state_root_path(repo), "demo", _task(name)) / "run.jsonl"
    try:
        rows = [json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()]
    except (OSError, ValueError):
        return []
    return [r for r in rows if r.get("kind") == "turn_wait"]


def _waiting(repo: Path, name: str) -> list[dict[str, Any]]:
    return [r for r in _wait_records(repo, name) if r.get("state") == "waiting"]


def _place(repo: Path, name: str) -> int | None:
    """The place of the latest `waiting` or `moved` record of the run's wait."""
    held = [r for r in _wait_records(repo, name) if r.get("state") in ("waiting", "moved") and "place" in r]
    return held[-1]["place"] if held else None


def _holder(tmp_path: Path, tag: str = "holder") -> RunLock:
    lock = RunLock(tmp_path / f"{tag}.lock").acquire()
    assert command_turn.try_acquire(home_path(), "wf/other", lock.path, "other") is not None
    return lock


def _prepare(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, names: list[str], nap: str = "0.3") -> Path:
    _commit_naps(repo, {n: nap for n in names})
    return _setup(tmp_path, monkeypatch, {}, {n: [{"cmd": f"python nap.py {n}", "limit": 20}] for n in names})


def _begin(repo: Path, name: str, settings: Any = NO_SLEEP) -> tuple[Any, list[Any], Any]:
    ex = standin("claude", steps=[A_DONE] * 6, judges=[judge()] * 6)
    spec = _flow(limit(8))
    th, box = _drive(lambda: start(spec, _task(name), {"request": name}, repo, registry(ex), settings))
    th.start()
    return th, box, spec


def _asks_in_order(repo: Path, names: list[str]) -> list[tuple[Any, list[Any]]]:
    """Start the runs one by one, each after the one before wrote its `waiting` record."""
    runs = []
    for n in names:
        th, box, _ = _begin(repo, n)
        _until(lambda n=n: _waiting(repo, n), 90, f"{n} asks")
        runs.append((th, box))
    return runs


def _finish(runs: list[tuple[Any, list[Any]]]) -> None:
    for th, box in runs:
        th.join(timeout=240)
        assert box, "a run did not end"
        assert box[0].exit_code is ExitCode.FINISHED, box[0].message


def _started(log: Path) -> list[str]:
    return [ln.split()[0] for ln in log.read_text().splitlines() if ln.endswith(" start")] if log.exists() else []


def test_trq_ac1_three_real_runs_take_the_turn_in_the_order_they_asked(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRQ-AC1 (TRQ-B1), AC 1: five repetitions of three runs behind a held turn
    names = [[f"r{i}{c}" for c in "abc"] for i in range(REPETITIONS)]
    log = _prepare(repo, tmp_path, monkeypatch, [n for rep in names for n in rep])
    for i, rep in enumerate(names):
        holder = _holder(tmp_path, f"holder{i}")
        runs = _asks_in_order(repo, rep)
        holder.release()
        _until(lambda rep=rep: rep[0] in _started(log), 5, f"{rep[0]} takes the free turn")
        _finish(runs)
        assert [n for n in _started(log) if n in rep] == rep, log.read_text()
    assert not (home_path() / "locks" / "command-turn" / "queue.json").exists()


def test_trq_ac3_ac4_the_records_hold_place_holder_and_a_move(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRQ-AC3 (TRQ-B3), TRQ-AC4 (TRQ-B4), AC 3: place, ahead and holder as ids and numbers; a move within 5 s
    names = ["pa", "pb", "pc"]
    log = _prepare(repo, tmp_path, monkeypatch, names, nap="2")
    holder = _holder(tmp_path)
    runs = _asks_in_order(repo, names)
    for want, n in enumerate(names):
        w = _waiting(repo, n)[0]
        assert (w["place"], w["ahead"], w["holder"], w["holder_prefix"]) == (want + 1, want, "wf/other", "other"), w
        assert "python nap.py" not in json.dumps(w).replace(str(w.get("prefix")), "")
    holder.release()
    _until(lambda: "pa" in _started(log), 5, "pa takes the turn")
    moved = _until(lambda: [r for r in _wait_records(repo, "pc") if r.get("state") == "moved" and r.get("place") == 2],
                   5, "pc moved to place 2")
    assert (moved[0]["place"], moved[0]["ahead"], moved[0]["holder"]) == (2, 1, f"demo/{_task('pa')}"), moved
    assert moved[0]["waiting_seq"] == _waiting(repo, "pc")[0]["seq"]
    _finish(runs)


def _ghost(tmp_path: Path, thread: str, own: bool) -> tuple[subprocess.Popen[str], Path]:
    lock_path = tmp_path / f"{thread.split('/')[-1]}.lock"
    proc = subprocess.Popen([sys.executable, "-I", "-c", ASKER, str(home_path()), thread, str(lock_path),
                             "1" if own else "0", _SRC], stdout=subprocess.PIPE, text=True)
    assert proc.stdout is not None and proc.stdout.readline().strip() == "ready"
    return proc, lock_path


def _queued(thread: str) -> bool:
    try:
        doc = json.loads((home_path() / "locks" / "command-turn" / "queue.json").read_text())
    except (OSError, ValueError):
        return False
    return any(r.get("thread") == thread for r in doc.get("runs", []))


def test_trq_ac5_a_waiter_whose_worker_ended_gives_up_its_place(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRQ-AC5 (TRQ-B5), AC 2: the first waiter's process ends while its run lives (its run lock stays held)
    names = ["wb", "wc"]
    log = _prepare(repo, tmp_path, monkeypatch, names)
    holder = _holder(tmp_path)
    run_lock = RunLock(tmp_path / "first.lock").acquire()
    proc = subprocess.Popen([sys.executable, "-I", "-c", ASKER, str(home_path()), "demo/first", str(run_lock.path), "0", _SRC],
                            stdout=subprocess.PIPE, text=True)
    assert proc.stdout is not None and proc.stdout.readline().strip() == "ready"
    try:
        _until(lambda: _queued("demo/first") or proc.poll() is not None, 20, "the first waiter is queued")
        assert proc.poll() is None, "the helper process ended"
        runs = _asks_in_order(repo, names)
        assert (_place(repo, "wb"), _place(repo, "wc")) == (2, 3)
        proc.kill()
        proc.wait(timeout=10)
        _until(lambda: _place(repo, "wb") == 1 and _place(repo, "wc") == 2, 5, "the runs behind move up")
        holder.release()
        _until(lambda: "wb" in _started(log), 5, "wb takes the free turn")
        _finish(runs)
    finally:
        proc.kill()
        run_lock.release()
    assert _started(log) == names


def test_trq_ac5_a_spent_wait_retried_asks_behind_the_runs_that_waited_meanwhile(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRQ-AC5 (TRQ-B5, TRN-B14), AC 2: a retried run is a new asker
    names = ["sx", "sb", "sc"]
    log = _prepare(repo, tmp_path, monkeypatch, names)
    holder = _holder(tmp_path)
    short = dataclasses.replace(NO_SLEEP, flags={"run.command_turn_wait_s": 2})
    ex = standin("claude", steps=[A_DONE] * 8, judges=[judge()] * 8)
    spec = _flow(limit(8))
    paused = start(spec, _task("sx"), {"request": "sx"}, repo, registry(ex), short)
    assert paused.exit_code is ExitCode.PAUSED, paused.message
    runs = _asks_in_order(repo, ["sb", "sc"])
    th, box = _drive(lambda: resume(spec, _task("sx"), repo, registry(ex), decision="retry", settings=NO_SLEEP))
    th.start()
    _until(lambda: _place(repo, "sx") == 3, 30, "the retried run asks as the third")
    holder.release()
    _until(lambda: "sb" in _started(log), 5, "sb takes the free turn")
    _finish([*runs, (th, box)])
    assert _started(log) == ["sb", "sc", "sx"]


@pytest.mark.parametrize("how", [signal.SIGKILL, signal.SIGTERM], ids=["killed", "stopped"])
def test_trq_ac6_a_killed_or_stopped_run_does_not_block_the_runs_behind_it(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, how: signal.Signals) -> None:
    # TRQ-AC6 (TRQ-B6, TRN-B4), AC 2: the first waiter's runner is gone and its run lock is free; a stopped engine
    # process ends the same way (a stop request is not read while a check waits, so the process is ended by a signal)
    names = ["kb", "kc"]
    log = _prepare(repo, tmp_path, monkeypatch, names)
    holder = _holder(tmp_path)
    proc, _ = _ghost(tmp_path, "demo/killed", own=True)
    try:
        _until(lambda: _queued("demo/killed"), 20, "the first waiter is queued")
        runs = _asks_in_order(repo, names)
        assert _place(repo, "kb") == 2
        os.kill(proc.pid, how)
        proc.wait(timeout=10)
        _until(lambda: _place(repo, "kb") == 1 and _place(repo, "kc") == 2, 5, "the runs behind move up")
        holder.release()
        _until(lambda: "kb" in _started(log), 5, "kb starts after the holder's command ends")
        _finish(runs)
    finally:
        proc.kill()


def test_trn_ac5_ac4_a_run_that_keeps_moving_up_is_not_paused_machine_busy(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 4 (TRN-B7, TRN-AC5): the third run's bound is 6 s; the turn passes to another run every 4 s, so it waits
    # longer than 6 s in all and is still not paused `machine_busy`
    names = ["ma", "mb", "mc"]
    log = _prepare(repo, tmp_path, monkeypatch, names, nap="4")
    holder = _holder(tmp_path)
    runs = _asks_in_order(repo, names[:2])
    short = dataclasses.replace(NO_SLEEP, flags={"run.command_turn_wait_s": 6})
    ex = standin("claude", steps=[A_DONE] * 6, judges=[judge()] * 6)
    spec = _flow(limit(8))
    th, box = _drive(lambda: start(spec, _task("mc"), {"request": "mc"}, repo, registry(ex), short))
    th.start()
    _until(lambda: _waiting(repo, "mc"), 90, "mc asks")
    runs.append((th, box))
    holder.release()
    _finish(runs)
    assert _started(log) == names
    states = [r.get("state") for r in _wait_records(repo, "mc")]
    assert "spent" not in states and states[-1] == "taken", states
    taken = [r for r in _wait_records(repo, "mc") if r.get("state") == "taken"][0]
    assert taken["waited_s"] > 6, taken


def test_trn_ac1_ac2_a_run_alone_and_short_commands_take_no_turn_and_write_no_queue(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC1, TRN-AC2, AC 5: a long command with a free turn and no waiting run starts with no wait; short commands
    # do not wait for a holder
    log = _prepare(repo, tmp_path, monkeypatch, ["la", "lb"])
    out = start(_flow(limit(8)), _task("la"), {"request": "la"}, repo,
                registry(standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert _started(log) == ["la"] and _wait_records(repo, "la") == []
    queue = home_path() / "locks" / "command-turn" / "queue.json"
    assert not queue.exists()
    # two runs whose commands are short (recorded, not declared) while another run holds the turn
    (repo / "tempergraph.commands.json").unlink()
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "undeclare"], cwd=repo, check=True, capture_output=True)
    for n in ("la", "lb"):
        _seed(repo, _task(n + "2"), n, 0.3)
    holder = _holder(tmp_path)
    for n in ("la", "lb"):
        (repo / f"nap-{n}.txt").write_text("0.3")
        got = start(_flow(limit(8)), _task(n + "2"), {"request": n}, repo,
                    registry(standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)), NO_SLEEP)
        assert got.exit_code is ExitCode.FINISHED, got.message
        assert _wait_records(repo, n + "2") == []
    holder.release()
    assert not queue.exists()
