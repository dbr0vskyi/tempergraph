"""The machine's turn for long commands (command-turns spec)."""

from __future__ import annotations

import subprocess
import sys
import threading
import time
from pathlib import Path

from tempergraph.durability.lock import RunLock
from tempergraph.run import command_turn


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.slept = 0.0

    def clock(self) -> float:
        return self.now

    def sleep(self, s: float) -> None:
        self.now += s
        self.slept += s


def _holder(tmp_path: Path, home: Path, name: str = "holder") -> tuple[RunLock, str]:
    lock = RunLock(tmp_path / "locks" / f"{name}.lock").acquire()
    turn = command_turn.try_acquire(home, f"wf/{name}", lock.path, "make test")
    assert turn is not None and turn.token
    return lock, turn.token


def _wait(home: Path, tmp_path: Path, wait_s: float = 60, calls: list[str] | None = None,
          fake: FakeClock | None = None) -> command_turn.Turn:
    fake = fake or FakeClock()
    return command_turn.acquire(home, "wf/waiter", tmp_path / "locks" / "waiter.lock", "make test", wait_s,
                                on_wait=(calls.append if calls is not None else None),
                                clock=fake.clock, sleep=fake.sleep)


def test_a_free_turn_is_taken_at_once_without_a_wait(tmp_path: Path) -> None:  # TRN-AC11
    home, calls = tmp_path / "home", []
    t = _wait(home, tmp_path, calls=calls)
    assert t.state == "taken" and t.token and t.waited_s == 0 and calls == []
    command_turn.release(home, t.token)
    assert not (home / "locks" / "command-turn" / "turn.json").exists()


def test_a_waiter_takes_the_turn_after_the_holder_released_it(tmp_path: Path) -> None:  # TRN-AC2 (TRN-B3)
    home, calls = tmp_path / "home", []
    lock, token = _holder(tmp_path, home)
    try:
        result: list[command_turn.Turn] = []
        th = threading.Thread(target=lambda: result.append(command_turn.acquire(
            home, "wf/waiter", tmp_path / "w.lock", "make test", 60, on_wait=calls.append)))
        th.start()
        time.sleep(0.7)
        assert not result
        command_turn.release(home, token)
        th.join(5)
        assert result and result[0].state == "taken" and result[0].waited_s > 0 and calls == ["waiting"]
    finally:
        lock.release()


def test_a_turn_whose_holders_run_lock_is_released_is_free(tmp_path: Path) -> None:  # TRN-AC2 (TRN-B4)
    home = tmp_path / "home"
    lock, _ = _holder(tmp_path, home)
    lock.release()  # the turn file stays
    t = _wait(home, tmp_path)
    assert t.state == "taken" and t.waited_s == 0


def test_a_missing_holder_lock_file_frees_the_turn(tmp_path: Path) -> None:  # TRN-AC2 (TRN-B4)
    home = tmp_path / "home"
    lock, _ = _holder(tmp_path, home)
    lock.release()
    lock.path.unlink()
    assert _wait(home, tmp_path).state == "taken"


_DIES_HOLDING = """
import sys
from pathlib import Path
from tempergraph.durability.lock import RunLock
from tempergraph.run import command_turn

lock = RunLock(Path(sys.argv[2])).acquire()
got = command_turn.try_acquire(Path(sys.argv[1]), "wf/me", lock.path, "make test")
assert got is not None and got.token
"""  # ends with the run lock and the turn file as a killed runner leaves them


def test_a_resumed_run_does_not_wait_for_the_turn_its_dead_runner_held(tmp_path: Path) -> None:
    # TRN-AC2 (TRN-B4), TRN-AC1, AC 4: the runner of a thread died while its command held the turn; the same thread is
    # resumed and holds the same run lock, but the runner that took the turn is not the one that holds the lock now
    home, calls, fake = tmp_path / "home", [], FakeClock()
    lock_path = tmp_path / "locks" / "me.lock"
    subprocess.run([sys.executable, "-c", _DIES_HOLDING, str(home), str(lock_path)], check=True, timeout=60)
    assert (home / "locks" / "command-turn" / "turn.json").exists()
    resumed = RunLock(lock_path).acquire()
    try:
        t = command_turn.acquire(home, "wf/me", lock_path, "make test", 60, on_wait=calls.append,
                                 clock=fake.clock, sleep=fake.sleep)
        assert t.state == "taken" and t.token and t.waited_s == 0 and calls == []
    finally:
        resumed.release()


def test_a_live_holder_keeps_the_waiter_waiting(tmp_path: Path) -> None:  # TRN-AC2
    home, calls, fake = tmp_path / "home", [], FakeClock()
    lock, _ = _holder(tmp_path, home)
    try:
        t = _wait(home, tmp_path, wait_s=30, calls=calls, fake=fake)
        assert t.state == "spent" and t.token is None and calls == ["waiting"]
        assert fake.slept >= 30
    finally:
        lock.release()


def test_a_spent_wait_takes_no_turn_and_leaves_the_holders(tmp_path: Path) -> None:  # TRN-AC2
    home = tmp_path / "home"
    lock, token = _holder(tmp_path, home)
    try:
        t = _wait(home, tmp_path, wait_s=2)
        assert t.state == "spent" and t.waited_s >= 2
        assert command_turn.try_acquire(home, "wf/other", tmp_path / "o.lock", "x") is None
        command_turn.release(home, "wrong-token")
        assert (home / "locks" / "command-turn" / "turn.json").exists()
        command_turn.release(home, token)
        assert not (home / "locks" / "command-turn" / "turn.json").exists()
    finally:
        lock.release()


def test_items_of_one_run_do_not_wait_for_each_other(tmp_path: Path) -> None:
    # TRN-AC12 (TRN-B18), TRN-AC1 (TRN-B1), TRN-AC11, AC 4: parallel items of a map or slots of a contest are one run: with no other run on
    # the machine their long commands start at once, and the turn stays taken until the last of them has ended
    home, calls, fake = tmp_path / "home", [], FakeClock()
    lock, first = _holder(tmp_path, home, "me")
    try:
        second = command_turn.acquire(home, "wf/me", lock.path, "make test", 60, on_wait=calls.append,
                                      clock=fake.clock, sleep=fake.sleep)
        assert second.state == "taken" and second.token and second.token != first
        assert second.waited_s == 0 and calls == [] and fake.slept == 0
        assert command_turn.try_acquire(home, "wf/other", tmp_path / "o.lock", "x") is None
        command_turn.release(home, first)  # the first item ends: the second still holds the turn
        assert command_turn.try_acquire(home, "wf/other", tmp_path / "o.lock", "x") is None
        command_turn.release(home, second.token)
        assert not (home / "locks" / "command-turn" / "turn.json").exists()
    finally:
        lock.release()


def test_another_run_waits_until_the_last_item_of_a_run_has_released_the_turn(tmp_path: Path) -> None:
    # TRN-AC2 (TRN-B3), TRN-AC12 (TRN-B18), TRN-AC1 (TRN-B1): the second item releases first, the first still runs
    home = tmp_path / "home"
    lock, first = _holder(tmp_path, home, "me")
    try:
        second = command_turn.try_acquire(home, "wf/me", lock.path, "make test")
        assert second is not None and second.token
        command_turn.release(home, second.token)
        assert command_turn.try_acquire(home, "wf/other", tmp_path / "o.lock", "x") is None
        command_turn.release(home, first)
        got = command_turn.try_acquire(home, "wf/other", tmp_path / "o.lock", "x")
        assert got is not None and got.token
    finally:
        lock.release()


def test_a_run_of_another_thread_still_waits_for_a_live_holder(tmp_path: Path) -> None:  # TRN-AC1 (TRN-B1), TRN-AC2
    home = tmp_path / "home"
    lock, _ = _holder(tmp_path, home, "me")
    try:
        assert command_turn.try_acquire(home, "wf/not-me", lock.path, "make test") is None
    finally:
        lock.release()


def test_an_unwritable_home_starts_without_a_wait(tmp_path: Path) -> None:  # TRN-AC11 (TRN-B17)
    home, calls = tmp_path / "home-is-a-file", []
    home.write_text("x")
    t = _wait(home, tmp_path, calls=calls)
    assert t.state == "taken" and t.token is None and t.waited_s == 0 and calls == []
    command_turn.release(home, None)  # a release with no token is harmless


def test_a_release_with_no_turn_taken_writes_nothing_in_the_home_folder(tmp_path: Path) -> None:
    # TRN-AC11 (TRN-B2) and LOS-AC6: a worker that took no turn still releases by its token, and a home folder that
    # no turn was taken in gets no file from it
    home = tmp_path / "home"
    home.mkdir()
    command_turn.release(home, "a-token-that-took-nothing")
    assert list(home.rglob("*")) == []
