"""The queue of runs that wait for the machine's turn (command-turn-queue spec, TRQ-B1 to TRQ-B6)."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tempergraph.durability.lock import RunLock
from tempergraph.executors import launcher
from tempergraph.run import command_turn
from tempergraph.run.check_worker import run_in_worker

from .test_check_at_base import make
from .test_command_killed import limit
from .test_command_turn_checks import Fake, _long_store
from .test_command_turn_worker import Seen, _gate, _setup
from .test_commands_left_to_the_gate import base_repo  # noqa: F401


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def clock(self) -> float:
        return self.now

    def sleep(self, s: float) -> None:
        self.now += s


def _queue_path(home: Path) -> Path:
    return home / "locks" / "command-turn" / "queue.json"


def _queue(home: Path) -> dict[str, object]:
    data = json.loads(_queue_path(home).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _waiters(home: Path) -> int:
    if not _queue_path(home).exists():
        return 0
    return sum(len(r["waiters"]) for r in _queue(home)["runs"])  # type: ignore[attr-defined]


def _order(home: Path) -> list[str]:
    runs = _queue(home)["runs"]
    return [r["thread"] for r in sorted(runs, key=lambda r: min(w["seq"] for w in r["waiters"]))]  # type: ignore[attr-defined]


def _until(cond: object, timeout: float = 8.0) -> bool:
    assert callable(cond)
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


@pytest.fixture
def locks() -> Iterator[list[RunLock]]:
    held: list[RunLock] = []
    yield held
    for lk in held:
        lk.release()


def _lock(tmp_path: Path, locks: list[RunLock], name: str) -> RunLock:
    lk = RunLock(tmp_path / "locks" / f"{name}.lock").acquire()
    locks.append(lk)
    return lk


def _holder(tmp_path: Path, locks: list[RunLock], home: Path, name: str = "holder") -> str:
    lk = _lock(tmp_path, locks, name)
    turn = command_turn.try_acquire(home, f"wf/{name}", lk.path, "make test")
    assert turn is not None and turn.token
    return turn.token


class Waiter:
    """A run that asks for the turn in a thread and polls only when the test lets it (`step`)."""

    def __init__(self, home: Path, tmp_path: Path, locks: list[RunLock], name: str, wait_s: float = 60.0,
                 token: str | None = None, lock: RunLock | None = None) -> None:
        self.name = name
        self.lock = lock or _lock(tmp_path, locks, name)
        self.places: list[tuple[object, ...]] = []
        self.result: command_turn.Turn | None = None
        self.error: Exception | None = None
        self.sem = threading.Semaphore(0)
        self.sleeps = 0
        self.stop = False
        self.asked = threading.Event()

        def sleep(_s: float) -> None:
            self.sleeps += 1
            self.sem.acquire(timeout=10)
            if self.stop:
                raise RuntimeError("stop")

        def run() -> None:
            try:
                self.result = command_turn.acquire(
                    home, f"wf/{name}", self.lock.path, "make test", wait_s, on_wait=lambda _s: self.asked.set(),
                    on_place=lambda *a: self.places.append(a), sleep=sleep, token=token)
            except RuntimeError as e:
                self.error = e

        self.thread = threading.Thread(target=run, daemon=True)

    def start(self) -> Waiter:
        self.thread.start()
        assert self.asked.wait(5)
        assert _until(lambda: self.sleeps >= 1)
        return self

    def step(self) -> None:
        n = self.sleeps
        self.sem.release()
        assert _until(lambda: self.sleeps > n or not self.thread.is_alive())

    def end(self) -> None:
        self.stop = True
        self.sem.release()
        self.thread.join(5)


def _real_asker(home: Path, lock: RunLock, name: str, order: list[str]) -> threading.Thread:
    def run() -> None:
        turn = command_turn.acquire(home, f"wf/{name}", lock.path, "make test", 60)
        order.append(name)
        command_turn.release(home, turn.token)

    return threading.Thread(target=run, daemon=True)


# Proves TRQ-AC1.
def test_trq_ac1_three_runs_take_the_free_turn_in_the_order_they_asked(tmp_path: Path, locks: list[RunLock]) -> None:
    home, order = tmp_path / "home", []
    token = _holder(tmp_path, locks, home)
    threads = []
    for i, name in enumerate(("a", "b", "c")):
        t = _real_asker(home, _lock(tmp_path, locks, name), name, order)
        t.start()
        threads.append(t)
        assert _until(lambda i=i: _waiters(home) == i + 1)  # type: ignore[misc]
    command_turn.release(home, token)
    for t in threads:
        t.join(15)
    assert order == ["a", "b", "c"]
    assert not _queue_path(home).exists()


# Proves TRQ-AC1.
def test_trq_ac1_a_free_turn_with_no_waiting_run_is_taken_with_no_wait_and_no_queue_file(tmp_path: Path) -> None:
    home, fake, calls = tmp_path / "home", FakeClock(), []
    t = command_turn.acquire(home, "wf/me", tmp_path / "me.lock", "make test", 60, on_wait=calls.append,
                             clock=fake.clock, sleep=fake.sleep)
    assert t.state == "taken" and t.token and t.waited_s == 0 and calls == []
    assert not _queue_path(home).exists()
    command_turn.release(home, t.token)


def test_trq_b1_two_asks_in_one_instant_take_the_order_the_lock_gives(tmp_path: Path, locks: list[RunLock]) -> None:
    home, order = tmp_path / "home", []
    token = _holder(tmp_path, locks, home)
    threads = [_real_asker(home, _lock(tmp_path, locks, n), n, order) for n in ("x", "y")]
    for t in threads:
        t.start()
    assert _until(lambda: _waiters(home) == 2)
    expected = [s.removeprefix("wf/") for s in _order(home)]
    command_turn.release(home, token)
    for t in threads:
        t.join(15)
    assert order == expected


# Proves TRQ-AC2.
def test_trq_ac2_a_run_with_two_waiting_commands_counts_once_and_keeps_its_later_place(
        tmp_path: Path, locks: list[RunLock]) -> None:
    home = tmp_path / "home"
    token = _holder(tmp_path, locks, home)
    a_lock = _lock(tmp_path, locks, "a")
    a1 = Waiter(home, tmp_path, locks, "a", token="a1", lock=a_lock).start()
    b = Waiter(home, tmp_path, locks, "b").start()
    assert b.places[0][:2] == (2, 1)  # a run with one waiting command is one run ahead
    a2 = Waiter(home, tmp_path, locks, "a", token="a2", lock=a_lock).start()
    assert a2.places[0][:2] == (1, 0)  # a's place is that of its earliest wait
    a1.end()
    assert a1.error is not None
    # b asked between a's two asks, so once a's first wait ended b is ahead of a
    assert _order(home) == ["wf/b", "wf/a"]
    command_turn.release(home, token)
    b.step()
    assert b.result is not None and b.result.state == "taken"
    a2.step()
    assert a2.result is None  # the turn is held by b
    command_turn.release(home, b.result.token)
    a2.step()
    assert a2.result is not None and a2.result.state == "taken"
    command_turn.release(home, a2.result.token)


def test_trn_ac10_the_preview_takes_a_free_turn_only_when_no_run_waits(tmp_path: Path, locks: list[RunLock]) -> None:
    home = tmp_path / "home"
    token = _holder(tmp_path, locks, home)
    w = Waiter(home, tmp_path, locks, "w").start()
    command_turn.release(home, token)  # the turn is free and w waits
    other = _lock(tmp_path, locks, "other")
    assert command_turn.try_acquire(home, "wf/other", other.path, "x") is None
    w.step()
    assert w.result is not None and w.result.state == "taken"
    command_turn.release(home, w.result.token)
    got = command_turn.try_acquire(home, "wf/other", other.path, "x")  # nobody waits now
    assert got is not None and got.token
    command_turn.release(home, got.token)


# Proves TRQ-AC5.
def test_trq_ac5_a_spent_wait_and_release_wait_leave_no_entry_and_the_file_goes_with_the_last(
        tmp_path: Path, locks: list[RunLock]) -> None:
    home, fake = tmp_path / "home", FakeClock()
    _holder(tmp_path, locks, home)
    t = command_turn.acquire(home, "wf/s", _lock(tmp_path, locks, "s").path, "make test", 2,
                             clock=fake.clock, sleep=fake.sleep)
    assert t.state == "spent" and not _queue_path(home).exists()
    w = Waiter(home, tmp_path, locks, "w", token="tok").start()
    assert _waiters(home) == 1
    command_turn.release_wait(home, "tok")
    assert not _queue_path(home).exists()
    w.end()
    assert w.error is not None and not _queue_path(home).exists()


# Proves TRQ-AC5.
def test_trq_ac5_a_retried_run_asks_behind_the_runs_that_waited_meanwhile(tmp_path: Path, locks: list[RunLock]) -> None:
    home, fake = tmp_path / "home", FakeClock()
    _holder(tmp_path, locks, home)
    a_lock = _lock(tmp_path, locks, "a")
    first = command_turn.acquire(home, "wf/a", a_lock.path, "make test", 1, clock=fake.clock, sleep=fake.sleep)
    assert first.state == "spent"
    b = Waiter(home, tmp_path, locks, "b").start()
    c = Waiter(home, tmp_path, locks, "c").start()
    a = Waiter(home, tmp_path, locks, "a", lock=a_lock).start()
    assert a.places[0][:2] == (3, 2) and b.places[0][:2] == (1, 0) and c.places[0][:2] == (2, 1)
    for w in (a, b, c):
        w.end()


# Proves TRQ-AC6.
def test_trq_ac6_a_waiter_whose_run_lock_is_not_held_leaves_and_the_next_takes_the_free_turn(
        tmp_path: Path, locks: list[RunLock]) -> None:
    home = tmp_path / "home"
    token = _holder(tmp_path, locks, home)
    a = Waiter(home, tmp_path, locks, "a").start()
    b = Waiter(home, tmp_path, locks, "b").start()
    assert b.places[0][:2] == (2, 1)
    a.lock.release()  # a's runner is gone
    command_turn.release(home, token)
    b.step()
    assert b.result is not None and b.result.state == "taken"
    command_turn.release(home, b.result.token)
    a.end()


# Proves TRQ-AC6.
def test_trq_ac6_a_waiter_whose_process_is_gone_leaves_within_one_poll(tmp_path: Path, locks: list[RunLock]) -> None:
    home = tmp_path / "home"
    token = _holder(tmp_path, locks, home)
    gone = subprocess.run([sys.executable, "-c", "pass"], check=True, timeout=60)
    assert gone.returncode == 0
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait(60)
    a = Waiter(home, tmp_path, locks, "a").start()
    doc = _queue(home)
    for run in doc["runs"]:  # type: ignore[attr-defined]
        for w in run["waiters"]:
            w["pid"] = dead.pid
    _queue_path(home).write_text(json.dumps(doc), encoding="utf-8")
    b = Waiter(home, tmp_path, locks, "b").start()
    assert b.places[0][:2] == (1, 0)  # a's waiter is dropped by b's first poll
    command_turn.release(home, token)
    b.step()
    assert b.result is not None and b.result.state == "taken"
    command_turn.release(home, b.result.token)
    a.end()


def test_trq_b3_the_place_callback_tells_place_ahead_holder_and_changes(tmp_path: Path, locks: list[RunLock]) -> None:
    home = tmp_path / "home"
    token = _holder(tmp_path, locks, home)
    a = Waiter(home, tmp_path, locks, "a", token="ta").start()
    b = Waiter(home, tmp_path, locks, "b").start()
    assert a.places == [(1, 0, "wf/holder", "make test")]
    assert b.places == [(2, 1, "wf/holder", "make test")]
    b.step()
    assert len(b.places) == 1  # a place that does not change is not told again
    command_turn.release_wait(home, "ta")
    b.step()
    assert b.places[-1] == (1, 0, "wf/holder", "make test")
    command_turn.release(home, token)
    a.end()
    b.end()


def test_trn_ac5_a_wait_ends_after_wait_s_seconds_in_which_the_turn_passed_to_no_other_run(
        tmp_path: Path, locks: list[RunLock]) -> None:
    # Proves TRN-AC5, AC 4: a run that moves up the queue is not paused by the clock alone.
    home, fake = tmp_path / "home", FakeClock()
    _holder(tmp_path, locks, home)
    bumped: list[bool] = []

    def sleep(s: float) -> None:
        fake.sleep(s)
        if fake.now >= 6 and not bumped:  # the turn passed to another run
            bumped.append(True)
            doc = _queue(home)
            doc["passes"] = int(doc.get("passes", 0)) + 1  # type: ignore[call-overload]
            _queue_path(home).write_text(json.dumps(doc), encoding="utf-8")

    t = command_turn.acquire(home, "wf/w", _lock(tmp_path, locks, "w").path, "make test", 10,
                             clock=fake.clock, sleep=sleep)
    assert t.state == "spent" and 16 <= t.waited_s <= 17


def test_a_queue_file_that_is_not_json_reads_as_an_empty_queue(tmp_path: Path) -> None:
    home = tmp_path / "home"
    _queue_path(home).parent.mkdir(parents=True)
    _queue_path(home).write_text("not json", encoding="utf-8")
    t = command_turn.acquire(home, "wf/me", tmp_path / "me.lock", "make test", 60, sleep=lambda s: None)
    assert t.state == "taken" and t.token and t.waited_s == 0
    command_turn.release(home, t.token)


def test_trn_ac11_an_unwritable_home_gives_a_taken_turn_with_no_token_and_no_queue(tmp_path: Path) -> None:
    home = tmp_path / "home-is-a-file"
    home.write_text("x")
    t = command_turn.acquire(home, "wf/me", tmp_path / "me.lock", "make test", 60, sleep=lambda s: None)
    assert t.state == "taken" and t.token is None and t.waited_s == 0
    assert home.is_file() and home.read_text() == "x"


# --- Phase 2: the records of a wait tell its place (TRQ-B3, TRQ-B4, TRN-B15, TRN-B16, TRN-B24) ---

def _asker_ctx(repo: Path, tmp_path: Path, base: str, name: str, lock: RunLock, store: Path, wait_s: float = 60
               ) -> tuple[Any, list[dict[str, Any]]]:
    ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / f"bases-{name}", tag=name)
    ctx.allow = (*ctx.allow, "sleep")
    calls: list[dict[str, Any]] = []
    ctx.turn_wait_s, ctx.turn_thread, ctx.turn_home = wait_s, f"wf/{name}", tmp_path / "home"
    ctx.turn_lock = lock.path
    ctx.turn_record = calls.append
    return ctx, calls


def test_trq_ac3_the_waiting_records_hold_place_ahead_and_holder_and_a_move_writes_moved(
        base_repo: tuple[Path, str], tmp_path: Path, locks: list[RunLock]) -> None:  # noqa: F811
    # TRQ-AC3, TRQ-AC4 (TRQ-B3, TRQ-B4, TRN-B15)
    repo, base = base_repo
    home = tmp_path / "home"
    token = _holder(tmp_path, locks, home)
    store = _long_store(tmp_path, ("sleep", "2"))
    ctxs = {n: _asker_ctx(repo, tmp_path, base, n, _lock(tmp_path, locks, n), store) for n in ("a", "b", "c")}
    threads = []
    for i, n in enumerate(("a", "b", "c")):
        t = threading.Thread(target=lambda c=ctxs[n][0]: c.run("sleep 2", timeout_s=100), daemon=True)
        t.start()
        threads.append(t)
        # each asker first makes its base checkout: on a loaded machine that takes longer than the default 8 seconds
        assert _until(lambda i=i: _waiters(home) == i + 1, timeout=60.0)  # type: ignore[misc]
    command_turn.release(home, token)
    for t in threads:
        t.join(90)
    for i, n in enumerate(("a", "b", "c")):
        first = ctxs[n][1][0]
        assert first["state"] == "waiting" and (first["place"], first["ahead"]) == (i + 1, i)
        assert first["holder"] == "wf/holder" and first["holder_prefix"] == "make test"
        assert "sleep 2" not in json.dumps(ctxs[n][1])
    moved_c = [r for r in ctxs["c"][1] if r["state"] == "moved"]
    assert moved_c and moved_c[0]["place"] == 2 and moved_c[0]["ahead"] == 1 and moved_c[0]["holder"] == "wf/a"
    moved_b = [r for r in ctxs["b"][1] if r["state"] == "moved"]
    assert moved_b and moved_b[0]["place"] == 1
    for n in ("a", "b", "c"):  # a place that does not change writes none
        places = [(r["place"], r["ahead"], r.get("holder")) for r in ctxs[n][1] if r["state"] in ("waiting", "moved")]
        assert len(places) == len(set(places))


def test_trq_ac3_a_free_turn_that_a_waiting_run_takes_first_has_no_holder_in_the_record(
        base_repo: tuple[Path, str], tmp_path: Path, locks: list[RunLock]) -> None:  # noqa: F811
    repo, base = base_repo
    home = tmp_path / "home"
    token = _holder(tmp_path, locks, home)
    first = Waiter(home, tmp_path, locks, "first").start()
    command_turn.release(home, token)  # free, and `first` waits for it
    store = _long_store(tmp_path, ("sleep", "0.2"))
    ctx, calls = _asker_ctx(repo, tmp_path, base, "b", _lock(tmp_path, locks, "b"), store)
    t = threading.Thread(target=lambda: ctx.run("sleep 0.2", timeout_s=100), daemon=True)
    t.start()
    assert _until(lambda: bool(calls), timeout=60.0)
    assert calls[0]["state"] == "waiting" and (calls[0]["place"], calls[0]["ahead"]) == (2, 1)
    assert "holder" not in calls[0] and "holder_prefix" not in calls[0]
    first.step()
    assert first.result is not None and first.result.token
    command_turn.release(home, first.result.token)
    t.join(30)


def test_trn_ac10_the_preview_leaves_a_long_command_to_the_gate_while_a_run_waits(
        base_repo: tuple[Path, str], tmp_path: Path, locks: list[RunLock]) -> None:  # noqa: F811
    repo, base = base_repo
    home = tmp_path / "home"
    token = _holder(tmp_path, locks, home)
    waiter = Waiter(home, tmp_path, locks, "w").start()
    command_turn.release(home, token)  # free, and `w` waits for it
    store = _long_store(tmp_path, ("sleep", "0.2"))
    ctx, calls = _asker_ctx(repo, tmp_path, base, "p", _lock(tmp_path, locks, "p"), store)
    ctx.preview = True
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.left_to_gate and r.not_started and calls == []
    waiter.step()
    assert waiter.result is not None and waiter.result.token
    command_turn.release(home, waiter.result.token)
    ctx.cleanup()


def test_trn_ac9_a_wait_that_reaches_its_bound_ends_with_spent_and_no_cut_short(
        base_repo: tuple[Path, str], tmp_path: Path, locks: list[RunLock]) -> None:  # noqa: F811
    # Proves TRN-AC9, AC 4: a hung holder still ends the wait at its bound.
    repo, base = base_repo
    _holder(tmp_path, locks, tmp_path / "home")
    fake = Fake()
    ctx, calls = _asker_ctx(repo, tmp_path, base, "s", _lock(tmp_path, locks, "s"),
                            _long_store(tmp_path, ("sleep", "2")), wait_s=2)
    ctx.turn_clock, ctx.turn_sleep = fake.clock, fake.sleep
    r = ctx.run("sleep 2", timeout_s=100)
    assert r.turn_spent
    assert [c["state"] for c in calls] == ["waiting", "spent"]
    assert calls[0]["place"] == 1 and "place" not in calls[1] and not calls[1].get("cut_short")
    assert calls[1]["waited_s"] >= 2
    ctx.cleanup()


def test_trn_ac9_a_wait_cut_short_by_the_end_of_the_worker_says_cut_short_and_leaves_the_queue(
        base_repo: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch,  # noqa: F811
        locks: list[RunLock]) -> None:
    ctx, home, _ = _setup(base_repo, tmp_path, monkeypatch, "sleep 1", 90.0, wait_s=3600, holder=False)
    _holder(tmp_path, locks, home)
    seen = Seen()
    real = launcher.launch

    def clock() -> float:
        return time.monotonic() + (100_000.0 if seen.records else 0.0)

    def launch(spec: Any, parse_line: Any, sink: Any, **kw: Any) -> Any:
        return real(spec, parse_line, sink, clock=clock, **kw)

    monkeypatch.setattr(launcher, "launch", launch)
    res, notes = run_in_worker(_gate(limit(3)), ctx, on_turn=seen)
    assert notes == ["check_worker_limit"] and res.environmental
    first, last = seen.records
    assert first["place"] == 1 and first["ahead"] == 0 and first["holder"] == "wf/holder"
    assert last["state"] == "spent" and last["cut_short"] is True and last["waiting_seq"] == 101
    for k in ("place", "ahead", "holder", "holder_prefix"):
        assert k not in last
    assert _waiters(home) == 0  # the worker's waiter left the queue by its token


def test_trq_ac4_a_moved_record_names_its_wait_and_never_ends_it(
        base_repo: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch,  # noqa: F811
        locks: list[RunLock]) -> None:
    ctx, home, _ = _setup(base_repo, tmp_path, monkeypatch, "sleep 1", 90.0, wait_s=3600, holder=False)
    token = _holder(tmp_path, locks, home)
    ahead = Waiter(home, tmp_path, locks, "ahead", token="tok").start()
    seen = Seen()

    def on_turn(rec: dict[str, Any]) -> int:
        n = seen(rec)
        if rec["state"] == "waiting":
            threading.Timer(1.0, command_turn.release_wait, args=(home, "tok")).start()
        if rec["state"] == "moved":
            threading.Timer(0.5, command_turn.release, args=(home, token)).start()
        return n

    res, _ = run_in_worker(_gate(limit(3)), ctx, on_turn=on_turn)
    assert res.result == "PASS"
    assert [r["state"] for r in seen.records] == ["waiting", "moved", "taken"], seen.records
    waiting, moved, taken = seen.records
    assert (waiting["place"], waiting["ahead"]) == (2, 1)
    assert moved["waiting_seq"] == 101 and (moved["place"], moved["ahead"]) == (1, 0)
    assert moved["holder"] == "wf/holder" and "cut_short" not in moved
    assert taken["waiting_seq"] == 101 and taken["waited_s"] >= 1
    ahead.end()
