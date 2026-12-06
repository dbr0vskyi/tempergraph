"""A wait for the machine's turn crosses the check worker (TRN-B3, TRN-B5, TRN-B15)."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import callable_ref
from tempergraph.contracts import Criterion, GateSpec
from tempergraph.durability.lock import RunLock
from tempergraph.executors import launcher
from tempergraph.run import check_worker, command_turn
from tempergraph.run.check_worker import run_in_worker

from .fixtures.turn_checks import PLAN_ENV, no_command, one_long_command
from .test_check_at_base import make
from .test_command_killed import _room, limit  # noqa: F401  (the calibrated room of the time tests)
from .test_commands_left_to_the_gate import _record, base_repo  # noqa: F401


def _gate(lim: int) -> GateSpec:
    return GateSpec(check=callable_ref(one_long_command), check_timeout_s=lim,
                    criteria=(Criterion(text="x", id="c-b"),))


class Seen:
    """The `on_turn` callback of a test: keeps each record and answers with its seq."""

    def __init__(self) -> None:
        self.records: list[dict[str, Any]] = []

    def __call__(self, rec: dict[str, Any]) -> int:
        self.records.append(dict(rec))
        return 100 + len(self.records)


def _setup(based: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cmd: str, seconds: float,
           *, wait_s: float, holder: bool) -> tuple[Any, Path, tuple[RunLock, str] | None]:
    repo, base = based
    home = tmp_path / "home"
    held = None
    if holder:
        lock = RunLock(tmp_path / "holder.lock").acquire()
        got = command_turn.try_acquire(home, "wf/holder", lock.path, "other")
        assert got is not None and got.token
        held = (lock, got.token)
    store = tmp_path / "runs.jsonl"
    _record(store, tuple(cmd.split()), seconds)
    plan = tmp_path / "turn-plan.json"
    plan.write_text(json.dumps([{"cmd": cmd, "limit": 20}]))
    monkeypatch.setenv(PLAN_ENV, str(plan))
    monkeypatch.setattr(check_worker, "WORKER_GRACE_S", 0)  # the worker's limit is the check's limit
    ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "bases")
    ctx.allow = (*ctx.allow, "sleep")
    ctx.turn_wait_s, ctx.turn_thread, ctx.turn_home = wait_s, "wf/me", home
    ctx.turn_lock = tmp_path / "me.lock"
    return ctx, home, held


def _turn_free(home: Path) -> bool:
    return not (home / "locks" / "command-turn" / "turn.json").exists()


def test_a_wait_longer_than_the_check_limit_is_not_counted_and_is_recorded(
        base_repo: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    # TRN-AC3 (TRN-B5), TRN-AC9 (TRN-B15), TRN-AC2 (TRN-B3), AC 2
    lim = limit(3)
    ctx, home, held = _setup(base_repo, tmp_path, monkeypatch, "sleep 1", 90.0, wait_s=3600, holder=True)
    assert held is not None
    seen = Seen()
    started = time.monotonic()

    def on_turn(rec: dict[str, Any]) -> int:
        seq = seen(rec)
        if rec["state"] == "waiting":  # the holder lets go after more seconds than the check and the worker may take
            threading.Timer(lim + 2, command_turn.release, args=(home, held[1])).start()
        return seq

    res, notes = run_in_worker(_gate(lim), ctx, on_turn=on_turn)
    assert time.monotonic() - started > lim  # the wait outlasted the check's limit and the worker's
    assert "check_worker_limit" not in notes and res.result == "PASS", (res.evidence, notes)
    run = res.runs[0]
    assert run["finished"] is True and not run.get("turn_spent")
    states = [r["state"] for r in seen.records]
    assert states == ["waiting", "taken"], seen.records
    first, last = seen.records
    assert first["prefix"] == "sleep" and "cwd" in first and first["at_base"] is False
    assert last["waited_s"] >= lim and last["waiting_seq"] == 101
    assert _turn_free(home)  # the worker returned: the turn is free (TRN-B3)
    held[0].release()


def test_a_spent_wait_ends_with_a_spent_record_and_starts_nothing(
        base_repo: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    # TRN-AC9 (TRN-B15), TRN-AC5 (TRN-B7), AC 2
    ctx, home, held = _setup(base_repo, tmp_path, monkeypatch, "sleep 1", 90.0, wait_s=1, holder=True)
    assert held is not None
    seen = Seen()
    res, notes = run_in_worker(_gate(limit(3)), ctx, on_turn=seen)
    assert "check_worker_limit" not in notes
    assert [r["state"] for r in seen.records] == ["waiting", "spent"]
    assert seen.records[1]["waiting_seq"] == 101
    assert seen.records[1]["waited_s"] >= 1  # TRN-B15: a wait that reaches its bound ends with at least the bound
    assert res.runs[0]["turn_spent"] is True and res.runs[0]["not_started"] is True
    held[0].release()


def test_trn_ac4_the_short_share_crosses_the_worker(
        base_repo: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    # TRN-AC4 (TRN-B26): the share the context holds decides in the worker whether the command takes the turn
    ctx, home, held = _setup(base_repo, tmp_path, monkeypatch, "sleep 1", 0.3, wait_s=1, holder=True)
    assert held is not None
    ctx.short_share = 0.25  # 0.3 s of the check's seconds: short, starts with no wait
    seen = Seen()
    res, _ = run_in_worker(_gate(limit(3)), ctx, on_turn=seen)
    assert res.result == "PASS" and seen.records == []
    ctx.short_share = 0.01  # the same record is long: the worker waits and the wait is spent
    seen = Seen()
    res, _ = run_in_worker(_gate(limit(3)), ctx, on_turn=seen)
    assert [r["state"] for r in seen.records] == ["waiting", "spent"]
    assert res.runs[0]["turn_spent"] is True
    held[0].release()


def test_a_command_that_finds_the_turn_free_gives_no_record(
        base_repo: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    # TRN-AC11 (TRN-B15), AC 4
    ctx, home, _ = _setup(base_repo, tmp_path, monkeypatch, "sleep 1", 90.0, wait_s=3600, holder=False)
    seen = Seen()
    res, _ = run_in_worker(_gate(limit(3)), ctx, on_turn=seen)
    assert res.result == "PASS" and seen.records == [] and _turn_free(home)


def test_a_worker_that_returns_leaves_the_turn_another_item_of_its_thread_took(
        base_repo: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    # TRN-AC12 (TRN-B18), TRN-AC1 (TRN-B1), TRN-AC2 (TRN-B3): items of a map and contest slots run checks in one thread; a worker hands
    # back its own token only, so it never frees the turn another item of the thread took
    ctx, home, _ = _setup(base_repo, tmp_path, monkeypatch, "sleep 1", 90.0, wait_s=3600, holder=False)
    assert ctx.turn_lock is not None
    lock = RunLock(ctx.turn_lock).acquire()
    try:
        other = command_turn.try_acquire(home, "wf/me", lock.path, "make test")  # the same thread, another item
        assert other is not None and other.token
        gate = GateSpec(check=callable_ref(no_command), check_timeout_s=limit(3),
                        criteria=(Criterion(text="x", id="c-b"),))
        res, _ = run_in_worker(gate, ctx, on_turn=Seen())
        assert res.result == "PASS"
        state = json.loads((home / "locks" / "command-turn" / "turn.json").read_text())
        assert state["token"] == other.token
    finally:
        lock.release()


def test_a_wait_cut_short_by_the_end_of_the_worker_leaves_no_open_wait_record(
        base_repo: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    # TRN-AC9 (TRN-B15), DUR-AC21 (DUR-B21): a worker ended while it waits writes no end record itself, so the engine
    # closes the wait, and the run log shows no wait that began and never ended
    ctx, home, held = _setup(base_repo, tmp_path, monkeypatch, "sleep 1", 90.0, wait_s=3600, holder=True)
    assert held is not None
    seen = Seen()
    real = launcher.launch

    def clock() -> float:  # the worker's limit passes once its wait has begun
        return time.monotonic() + (100_000.0 if seen.records else 0.0)

    def launch(spec: Any, parse_line: Any, sink: Any, **kw: Any) -> Any:
        return real(spec, parse_line, sink, clock=clock, **kw)

    monkeypatch.setattr(launcher, "launch", launch)
    res, notes = run_in_worker(_gate(limit(3)), ctx, on_turn=seen)
    assert res.environmental and notes == ["check_worker_limit"]
    first, last = seen.records
    assert first["state"] == "waiting" and last["state"] == "spent" and last["waiting_seq"] == 101
    assert last["prefix"] == first["prefix"]
    # TRN-B24: the seconds waited so far, below the bound, and no run marked `turn_spent`
    assert 0 <= last["waited_s"] < ctx.turn_wait_s
    assert not any(r.get("turn_spent") for r in res.runs)
    held[0].release()


def test_a_worker_ended_at_its_limit_while_holding_the_turn_frees_it_at_once(
        base_repo: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    # TRN-AC2 (TRN-B3), AC 3: a scripted clock passes the worker's limit once the worker holds the turn
    ctx, home, _ = _setup(base_repo, tmp_path, monkeypatch, "sleep 30", 90.0, wait_s=3600, holder=False)
    real = launcher.launch

    def clock() -> float:
        held = (home / "locks" / "command-turn" / "turn.json").exists()
        return time.monotonic() + (100_000.0 if held else 0.0)

    def launch(spec: Any, parse_line: Any, sink: Any, **kw: Any) -> Any:
        return real(spec, parse_line, sink, clock=clock, **kw)

    monkeypatch.setattr(launcher, "launch", launch)
    res, notes = run_in_worker(_gate(limit(3)), ctx, on_turn=Seen())
    assert res.environmental and notes == ["check_worker_limit"]
    assert _turn_free(home)
