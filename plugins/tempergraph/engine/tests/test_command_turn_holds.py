"""A hold lasts as long as a live command stands behind it (command-turn-holds spec: TRH-B1 to TRH-B3)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from tempergraph.durability.lock import RunLock
from tempergraph.run import command_turn
from tempergraph.run.commands import ResolvedCommand, run_command


@pytest.fixture(autouse=True)
def _fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(command_turn, "POLL_S", 0.05)


def _turn_json(home: Path) -> Path:
    return home / "locks" / "command-turn" / "turn.json"


def _dead_pid() -> int:
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait(30)
    return p.pid


def _set_procs(home: Path, procs: dict[str, object] | None) -> None:
    path = _turn_json(home)
    doc = json.loads(path.read_text(encoding="utf-8"))
    if procs is None:
        doc.pop("procs", None)
    else:
        doc["procs"] = procs
    path.write_text(json.dumps(doc), encoding="utf-8")


def _hold(tmp_path: Path, home: Path, name: str = "a") -> tuple[RunLock, str]:
    lock = RunLock(tmp_path / "locks" / f"{name}.lock").acquire()
    turn = command_turn.try_acquire(home, f"wf/{name}", lock.path, "make test")
    assert turn is not None and turn.token
    return lock, turn.token


def _tree(home: Path) -> dict[str, str]:
    return {str(p.relative_to(home)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(home.rglob("*")) if p.is_file()}


def test_a_hold_with_no_live_process_is_free_for_the_first_waiter_at_once(tmp_path: Path) -> None:  # TRH-AC1
    home = tmp_path / "home"
    a, token = _hold(tmp_path, home)
    b_run = RunLock(tmp_path / "locks" / "b.lock").acquire()  # waiting runs are alive (TRQ-B6)
    c_run = RunLock(tmp_path / "locks" / "c.lock").acquire()
    b_lock, c_lock = b_run.path, c_run.path
    try:
        # two waiters of different runs look while the holder's command lives: B is first of the queue
        got_b, find_b = command_turn._step(home, "wf/b", b_lock, "make test", "tb", wait=True)
        got_c, find_c = command_turn._step(home, "wf/c", c_lock, "make test", "tc", wait=True)
        assert got_b is None and got_c is None
        assert find_b is not None and find_b.holder == "wf/a" and find_c is not None and find_c.place == 2
        _set_procs(home, {token: {"pid": _dead_pid(), "start": None}})
        assert not command_turn.held_by_other(home, "wf/b", b_lock)
        got_c, find_c = command_turn._step(home, "wf/c", c_lock, "make test", "tc", wait=True)
        assert got_c is None and find_c is not None and find_c.holder is None and find_c.place == 2
        got_b, _ = command_turn._step(home, "wf/b", b_lock, "make test", "tb", wait=True)
        assert got_b is not None and got_b.state == "taken"
        state = json.loads(_turn_json(home).read_text(encoding="utf-8"))
        assert state["thread"] == "wf/b"
    finally:
        a.release()
        b_run.release()
        c_run.release()


def test_a_waiter_takes_a_hold_that_ended_in_its_first_look_and_the_queue_file_goes(tmp_path: Path) -> None:  # TRH-AC1
    home = tmp_path / "home"
    a, token = _hold(tmp_path, home)
    try:
        _set_procs(home, {token: {"pid": _dead_pid(), "start": None}})
        t0 = time.monotonic()
        t = command_turn.acquire(home, "wf/b", tmp_path / "locks" / "b.lock", "make test", 60)
        assert t.state == "taken" and t.token and time.monotonic() - t0 < 5 and t.waited_s == 0
        assert not (home / "locks" / "command-turn" / "queue.json").exists()
    finally:
        a.release()


def test_one_live_item_keeps_the_turn_and_the_last_end_frees_it(tmp_path: Path) -> None:  # TRH-AC1 (TRN-B18)
    home = tmp_path / "home"
    a_lock = RunLock(tmp_path / "locks" / "a.lock").acquire()
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        t1 = command_turn.try_acquire(home, "wf/a", a_lock.path, "make test", token="t1")
        t2 = command_turn.try_acquire(home, "wf/a", a_lock.path, "make test", token="t2")
        assert t1 is not None and t2 is not None  # the second item joins
        b_run = RunLock(tmp_path / "locks" / "b.lock").acquire()
        b_lock = b_run.path
        _set_procs(home, {"t1": {"pid": _dead_pid(), "start": None}, "t2": {"pid": child.pid, "start": None}})
        assert command_turn.try_acquire(home, "wf/b", b_lock, "make test") is None
        # a write by the release of the live token drops the dead one: the file goes with the last token
        got, _ = command_turn._step(home, "wf/b", b_lock, "make test", "tb", wait=True)
        assert got is None
        command_turn.release(home, "t2")
        assert not _turn_json(home).exists()
        # the holder's next long command queues behind the waiter
        assert command_turn.try_acquire(home, "wf/a", a_lock.path, "make test") is None
        got, _ = command_turn._step(home, "wf/b", b_lock, "make test", "tb", wait=True)
        assert got is not None and got.state == "taken"
    finally:
        b_run.release()
        child.kill()
        child.wait(30)
        a_lock.release()


def test_the_turn_is_taken_only_after_the_last_live_process_ended(tmp_path: Path) -> None:  # TRH-AC1
    home = tmp_path / "home"
    a_lock = RunLock(tmp_path / "locks" / "a.lock").acquire()
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        command_turn.try_acquire(home, "wf/a", a_lock.path, "make test", token="t1")
        command_turn.try_acquire(home, "wf/a", a_lock.path, "make test", token="t2")
        _set_procs(home, {"t1": {"pid": _dead_pid(), "start": None}, "t2": {"pid": child.pid, "start": None}})
        b_lock = tmp_path / "locks" / "b.lock"
        assert command_turn.try_acquire(home, "wf/b", b_lock, "make test") is None
        child.kill()
        child.wait(30)
        assert command_turn.try_acquire(home, "wf/b", b_lock, "make test") is not None
    finally:
        child.kill()
        a_lock.release()


def test_an_older_turn_file_with_no_procs_holds_while_its_run_lives(tmp_path: Path) -> None:  # TRH-AC1 (TRN-B4)
    home = tmp_path / "home"
    a, _ = _hold(tmp_path, home)
    _set_procs(home, None)
    other = tmp_path / "locks" / "b.lock"
    assert command_turn.held_by_other(home, "wf/b", other)
    a.release()
    assert not command_turn.held_by_other(home, "wf/b", other)


def test_a_reused_process_id_or_a_zombie_is_no_live_command(tmp_path: Path) -> None:  # TRH-AC1
    if not Path("/proc/self/stat").exists():
        return  # no process table to read: the start time is not recorded on this platform
    home = tmp_path / "home"
    a, token = _hold(tmp_path, home)
    other = tmp_path / "locks" / "b.lock"
    zombie = subprocess.Popen([sys.executable, "-c", "pass"])
    try:
        # the process now at this id started at another time than the one recorded
        _set_procs(home, {token: {"pid": os.getpid(), "start": 1}})
        assert not command_turn.held_by_other(home, "wf/b", other)
        # a child that ended and is not waited for
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            stat = Path(f"/proc/{zombie.pid}/stat").read_text(encoding="utf-8")
            if stat.rsplit(")", 1)[1].split()[0] == "Z":
                break
            time.sleep(0.05)
        _set_procs(home, {token: {"pid": zombie.pid, "start": None}})
        assert not command_turn.held_by_other(home, "wf/b", other)
    finally:
        zombie.wait(30)
        a.release()


def test_a_process_that_cannot_be_tested_keeps_the_hold(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # TRH-AC1
    home = tmp_path / "home"
    a, token = _hold(tmp_path, home)
    try:
        _set_procs(home, {token: {"pid": _dead_pid(), "start": None}})
        monkeypatch.setattr(command_turn, "_pid_alive", lambda pid: True)  # as on Windows
        assert command_turn.held_by_other(home, "wf/b", tmp_path / "locks" / "b.lock")
    finally:
        a.release()


def test_a_missing_or_unreadable_turn_file_is_a_free_turn(tmp_path: Path) -> None:  # TRH-AC1 (TRN-B4)
    home = tmp_path / "home"
    other = tmp_path / "locks" / "b.lock"
    assert not command_turn.held_by_other(home, "wf/b", other)
    _turn_json(home).parent.mkdir(parents=True)
    _turn_json(home).write_text("{not json", encoding="utf-8")
    assert not command_turn.held_by_other(home, "wf/b", other)
    assert command_turn.try_acquire(home, "wf/b", other, "make test") is not None


def test_a_look_at_a_dead_hold_writes_nothing_and_a_live_hold_stays(tmp_path: Path) -> None:  # AC 4 (TRN-B16, TRN-B18)
    home = tmp_path / "home"
    a, token = _hold(tmp_path, home)
    other = tmp_path / "locks" / "b.lock"
    try:
        assert command_turn.held_by_other(home, "wf/b", other)  # live token: held by another run
        assert command_turn.try_acquire(home, "wf/b", other, "make test") is None
        _set_procs(home, {token: {"pid": _dead_pid(), "start": None}})
        before = _tree(home)
        assert not command_turn.held_by_other(home, "wf/b", other)
        assert _tree(home) == before  # no file written or made by the look
        # the second item of the holding run still joins with its own token while the first is dead
        again = command_turn.try_acquire(home, "wf/a", a.path, "make test", token="t2")
        assert again is not None and again.token == "t2"
    finally:
        a.release()


_HOLD_LOCK = """
import sys, time
from pathlib import Path
from tempergraph.durability import lock

with lock.exclusive(Path(sys.argv[1])):
    print("locked", flush=True)
    time.sleep(float(sys.argv[2]))
"""


def test_a_command_ending_under_a_locked_turn_file_frees_the_turn_at_the_next_look(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # AC 3, TRH-AC3 (TRH-B3)
    home = tmp_path / "home"
    monkeypatch.setattr(command_turn, "LOCK_WAIT_S", 0.3)
    a, token = _hold(tmp_path, home)
    other = tmp_path / "locks" / "b.lock"
    _set_procs(home, {token: {"pid": _dead_pid(), "start": None}})
    lock_file = home / "locks" / "command-turn" / "turn.lock"
    holder = subprocess.Popen([sys.executable, "-c", _HOLD_LOCK, str(lock_file), "2.0"],
                              stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout is not None and holder.stdout.readline().strip() == "locked"
        command_turn.release(home, token)  # gives up after the wait, raises nothing
        assert _turn_json(home).exists()
        assert not command_turn.held_by_other(home, "wf/b", other)  # the dead token is ignored already
        holder.wait(30)
        t = command_turn.acquire(home, "wf/b", other, "make test", 60)
        assert t.state == "taken" and t.waited_s == 0
        assert not (home / "locks" / "command-turn" / "queue.json").exists()
    finally:
        holder.kill()
        holder.wait(30)
        a.release()


def test_a_waiting_run_takes_the_turn_within_five_seconds_after_the_lock_on_the_turn_file_is_freed(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # AC 3, TRH-AC3 (TRH-B3)
    home = tmp_path / "home"
    monkeypatch.setattr(command_turn, "LOCK_WAIT_S", 0.3)
    a, token = _hold(tmp_path, home)
    b_run = RunLock(tmp_path / "locks" / "b.lock").acquire()  # a waiting run is alive (TRQ-B6)
    _set_procs(home, {token: {"pid": _dead_pid(), "start": None}})  # the holder's command has ended
    lock_file = home / "locks" / "command-turn" / "turn.lock"
    holder = subprocess.Popen([sys.executable, "-c", _HOLD_LOCK, str(lock_file), "2.0"],
                              stdout=subprocess.PIPE, text=True)
    taken: list[tuple[command_turn.Turn, float]] = []

    def wait_for_the_turn() -> None:
        got = command_turn.acquire(home, "wf/b", b_run.path, "make test", 60)
        taken.append((got, time.monotonic()))

    waiter = threading.Thread(target=wait_for_the_turn)
    try:
        assert holder.stdout is not None and holder.stdout.readline().strip() == "locked"
        command_turn.release(home, token)  # the command's own give-up finds the file locked and gives up
        assert _turn_json(home).exists()
        waiter.start()
        time.sleep(0.8)  # the waiter looks again and again, and the lock still stands
        assert holder.poll() is None and not taken
        holder.wait(30)
        freed = time.monotonic()
        waiter.join(30)
        assert not waiter.is_alive() and len(taken) == 1
        got, at = taken[0]
        assert got.state == "taken" and got.token and at - freed < 5
        state = json.loads(_turn_json(home).read_text(encoding="utf-8"))
        assert state["thread"] == "wf/b" and got.token in state["procs"]
        assert not (home / "locks" / "command-turn" / "queue.json").exists()
    finally:
        holder.kill()
        holder.wait(30)
        waiter.join(30)
        a.release()
        b_run.release()


def _sleeper(new_session: bool = True) -> subprocess.Popen[bytes]:
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=new_session)


def _gone(pid: int, within_s: float = 10) -> bool:
    deadline = time.monotonic() + within_s
    while time.monotonic() < deadline:
        if not command_turn._proc_live({"pid": pid, "start": None}):
            return True
        time.sleep(0.05)
    return False


def test_run_command_names_its_process_when_it_starts_and_attach_replaces_the_taker(tmp_path: Path) -> None:  # TRH-AC2
    seen: list[tuple[int, bool, bool]] = []

    def on_start(pid: int) -> None:
        seen.append((pid, os.getpgid(pid) == pid, command_turn._proc_live({"pid": pid, "start": None})))

    cmd = ResolvedCommand(argv=("sleep", "0.5"), prefix="sleep")
    run = run_command(cmd, tmp_path, tmp_path / "out" / "1.out", 20, on_start=on_start)
    assert run.finished and len(seen) == 1 and seen[0][1] and seen[0][2]  # live, leading its own group, before its end
    plain = run_command(cmd, tmp_path, tmp_path / "out" / "2.out", 20)  # no callback: as before
    assert plain.finished

    home = tmp_path / "home"
    a, token = _hold(tmp_path, home)
    child = _sleeper()
    other = tmp_path / "locks" / "b.lock"
    try:
        _set_procs(home, {token: {"pid": _dead_pid(), "start": None}})  # the taker ended
        assert not command_turn.held_by_other(home, "wf/b", other)
        command_turn.attach(home, token, child.pid)  # the command's process stands for the token
        assert command_turn.held_by_other(home, "wf/b", other)
        child.kill()
        child.wait(30)
        assert not command_turn.held_by_other(home, "wf/b", other)  # free as soon as the command's process ends
        command_turn.attach(home, "no-such-token", child.pid)  # a missing token changes nothing
        assert "no-such-token" not in json.loads(_turn_json(home).read_text(encoding="utf-8"))["procs"]
    finally:
        child.kill()
        a.release()


_TAKER = """
import sys
from pathlib import Path
from tempergraph.run import command_turn

home, run_lock = Path(sys.argv[1]), Path(sys.argv[2])
turn = command_turn.try_acquire(home, "wf/a", run_lock, "make test", token="t1")  # no command named yet
assert turn is not None
command_turn.end_commands(home, "t1")  # its entry is this very process, which leads its own session
print("alive", flush=True)
"""


def test_end_commands_never_signals_the_process_that_took_the_turn(tmp_path: Path) -> None:  # TRH-AC2
    home = tmp_path / "home"
    a_lock = RunLock(tmp_path / "locks" / "a.lock").acquire()
    try:
        taker = subprocess.run([sys.executable, "-c", _TAKER, str(home), str(a_lock.path)], capture_output=True,
                               text=True, timeout=60, start_new_session=True)
        assert taker.returncode == 0 and taker.stdout.strip() == "alive", taker.stderr
        assert not _turn_json(home).exists()  # the token was given up
    finally:
        a_lock.release()


def test_release_ended_and_end_commands_give_up_only_what_no_live_command_stands_behind(tmp_path: Path) -> None:  # TRH-AC2
    home = tmp_path / "home"
    a, token = _hold(tmp_path, home)
    child, member = _sleeper(), _sleeper(new_session=False)
    try:
        command_turn.attach(home, token, child.pid)
        command_turn.release_ended(home, token)  # a live command keeps its token
        assert _turn_json(home).exists()
        child.kill()
        child.wait(30)
        command_turn.release_ended(home, token)  # an ended one frees it, and the file goes with the last token
        assert not _turn_json(home).exists()

        # a live command that leads its own session is ended with its group and its token goes at once
        t2 = command_turn.try_acquire(home, "wf/a", a.path, "make test", token="t2")
        assert t2 is not None
        leader = _sleeper()
        command_turn.attach(home, "t2", leader.pid)
        command_turn.end_commands(home, "t2")
        assert leader.wait(30) != 0 and not _turn_json(home).exists()

        # a process that is not a group leader is left alone and its token stays
        assert command_turn.try_acquire(home, "wf/a", a.path, "make test", token="t3") is not None
        command_turn.attach(home, "t3", member.pid)
        command_turn.end_commands(home, "t3")
        assert member.poll() is None and _turn_json(home).exists()
        member.kill()
        member.wait(30)

        # a token with no `procs` entry is given up by release_ended
        _set_procs(home, None)
        command_turn.release_ended(home, "t3")
        assert not _turn_json(home).exists()
    finally:
        child.kill()
        member.kill()
        a.release()
