"""The machine's turn for long commands (command-turns spec)."""

from __future__ import annotations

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


def test_an_unwritable_home_starts_without_a_wait(tmp_path: Path) -> None:  # TRN-AC11 (TRN-B17)
    home, calls = tmp_path / "home-is-a-file", []
    home.write_text("x")
    t = _wait(home, tmp_path, calls=calls)
    assert t.state == "taken" and t.token is None and t.waited_s == 0 and calls == []
    command_turn.release(home, None)  # a release with no token is harmless
