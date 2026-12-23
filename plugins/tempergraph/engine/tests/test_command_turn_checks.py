"""A check's long command and a run alone take the machine's turn (TRN-B1, TRN-B2, TRN-B7, TRN-B8, TRN-B16)."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from tempergraph.durability.lock import RunLock
from tempergraph.run import command_turn
from tempergraph.run.checks import CheckContext, command_counts, command_run_from, run_alone

from .test_check_at_base import make
from .test_commands_left_to_the_gate import _record, base_repo  # noqa: F401


class Fake:
    """A fake clock whose sleep can free the holder at a chosen instant."""

    def __init__(self, release_at: float | None = None, on_release: Any = None) -> None:
        self.now, self.release_at, self.on_release = 0.0, release_at, on_release
        self.ctx: CheckContext | None = None

    def clock(self) -> float:
        return self.now

    def sleep(self, s: float) -> None:
        self.now += s
        if self.ctx is not None:  # the real clock would have run on: the check's deadline comes nearer
            self.ctx.deadline_at -= s
        if self.release_at is not None and self.now >= self.release_at and self.on_release is not None:
            self.on_release()
            self.on_release = None


def _ctx(repo: Path, tmp_path: Path, base: str | None, *, store: Path | None, holder: bool = False,
         wait_s: float = 60, fake: Fake | None = None, tag: str = "a") -> tuple[CheckContext, list[dict[str, Any]],
                                                                               tuple[RunLock, str] | None]:
    home = tmp_path / "home"
    held = None
    if holder:
        lock = RunLock(tmp_path / "holder.lock").acquire()
        t = command_turn.try_acquire(home, "wf/holder", lock.path, "make test")
        assert t is not None and t.token
        held = (lock, t.token)
    ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / f"bases-{tag}", tag=tag)
    ctx.allow = (*ctx.allow, "sleep")
    calls: list[dict[str, Any]] = []
    ctx.turn_wait_s, ctx.turn_thread, ctx.turn_home = wait_s, "wf/me", home
    ctx.turn_lock = tmp_path / "me.lock"
    ctx.turn_record = calls.append
    if fake is not None:
        ctx.turn_clock, ctx.turn_sleep = fake.clock, fake.sleep
    return ctx, calls, held


def _long_store(tmp_path: Path, argv: tuple[str, ...] = ("sleep", "0.2"), seconds: float = 90.0) -> Path:
    store = tmp_path / "runs.jsonl"
    _record(store, argv, seconds)
    return store


def _declare(repo: Path, prefix: str = "sleep") -> None:
    """The repository declares `prefix` long (TRN-B27)."""
    (repo / "tempergraph.commands.json").write_text(
        json.dumps({"schema_version": 1, "long_commands": [prefix]}), encoding="utf-8")


def _turn_free(home: Path) -> bool:
    return not (home / "locks" / "command-turn" / "turn.json").exists()


def test_a_lone_run_starts_a_long_command_at_once(base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC1 (TRN-B2), TRN-AC11 (TRN-B15), AC 4
    repo, base = base_repo
    ctx, calls, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path))
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.turn_spent and calls == []
    assert "turn_spent" not in r.to_json()  # a run that had its turn keeps the record shape it had (TRN-AC11)
    assert _turn_free(tmp_path / "home")
    ctx.cleanup()


def test_a_command_that_is_not_long_starts_while_another_run_holds_the_turn(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC1 (TRN-B2), AC 4
    repo, base = base_repo
    ctx, calls, held = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, seconds=5), holder=True)
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and calls == []
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_the_wait_is_left_out_of_the_commands_limit(base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC3 (TRN-B5), AC 2
    repo, base = base_repo
    fake = Fake(release_at=30)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=_long_store(tmp_path), holder=True, fake=fake)
    assert held is not None
    fake.on_release = lambda: command_turn.release(tmp_path / "home", held[1])
    ctx.deadline_at = time.monotonic() + 70  # 30 s of the check's 100 s are used before the command
    fake.ctx = ctx
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.turn_spent
    assert r.limit_s is not None and 65 < r.limit_s <= 70
    assert r.duration_s < 5  # counted from the process start, not from the wait
    assert [c["state"] for c in calls] == ["waiting", "taken"] and calls[1]["waited_s"] >= 30
    assert ctx.waited_s >= 30
    assert 65 < ctx.deadline_s <= 70  # the check's seconds left leave the wait out
    held[0].release()
    ctx.cleanup()


def test_a_spent_wait_marks_the_run_and_later_long_commands_wait_no_more(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC5 (TRN-B7, TRN-B8), AC 3
    repo, base = base_repo
    store = _long_store(tmp_path)
    _record(store, ("sleep", "0.3"), 90.0)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, wait_s=2, fake=Fake())
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.turn_spent and r.not_started and not r.finished and r.exit_code is None
    assert r.prefix == "sleep" and r.at_base is False and r.limit_s is not None
    assert [c["state"] for c in calls] == ["waiting", "spent"]
    again = ctx.run("sleep 0.3", timeout_s=100)
    assert again.turn_spent and again.not_started
    assert [c["state"] for c in calls] == ["waiting", "spent"]  # no wait, no record
    _record(store, ("sleep", "0.1"), 1.0)
    short = ctx.run("sleep 0.1", timeout_s=100)  # recorded short: starts
    assert short.finished and not short.turn_spent
    assert ctx.runs[:2] == [r, again]
    assert command_run_from(r.to_json()).turn_spent
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_trn_ac1_a_command_with_no_record_waits_while_another_run_holds_the_turn(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC1 (TRN-B2, TRN-B25), AC 2
    repo, base = base_repo
    _declare(repo)
    fake = Fake(release_at=1)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=tmp_path / "none.jsonl", holder=True, fake=fake)
    assert held is not None
    fake.on_release = lambda: command_turn.release(tmp_path / "home", held[1])
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.turn_spent
    assert [c["state"] for c in calls] == ["waiting", "taken"]
    held[0].release()
    ctx.cleanup()


def test_trn_ac1_a_context_with_no_record_store_takes_the_turn(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC1 (TRN-B25), AC 2
    repo, base = base_repo
    _declare(repo)
    fake = Fake(release_at=1)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=None, holder=True, fake=fake)
    assert held is not None
    fake.on_release = lambda: command_turn.release(tmp_path / "home", held[1])
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and [c["state"] for c in calls] == ["waiting", "taken"]
    held[0].release()
    ctx.cleanup()


def test_trn_ac1_a_command_recorded_at_half_and_four_fifths_of_its_limit_takes_the_turn(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC1 (TRN-B1, TRN-B25), AC 1
    repo, base = base_repo
    store = _long_store(tmp_path, seconds=50.0)
    _record(store, ("sleep", "0.2"), 80.0)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, wait_s=2, fake=Fake())
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.turn_spent and [c["state"] for c in calls] == ["waiting", "spent"]
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_trn_ac1_a_command_recorded_short_starts_with_no_turn_record(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC1 (TRN-B25), AC 5
    repo, base = base_repo
    ctx, calls, held = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, seconds=5), holder=True)
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.turn_spent and calls == []
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_trn_ac1_a_lone_run_starts_a_command_with_no_record_at_once(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC1 (TRN-B1, TRN-B25), AC 4: a run alone waits for nobody and leaves the turn free
    repo, base = base_repo
    ctx, calls, _ = _ctx(repo, tmp_path, base, store=tmp_path / "none.jsonl")
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.turn_spent and calls == []
    assert _turn_free(tmp_path / "home")
    ctx.cleanup()


def test_trn_ac10_a_preview_leaves_a_workspace_command_with_no_record_while_the_turn_is_held(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC10 (TRN-B16), AC 3
    repo, base = base_repo
    _declare(repo)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=tmp_path / "none.jsonl", holder=True)
    ctx.preview = True
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.left_to_gate and r.not_started and calls == []
    assert command_counts([r.to_json()])["left_to_gate"] == 1
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_trn_ac10_a_preview_starts_a_workspace_command_when_the_turn_is_free_and_frees_it(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC10 (TRN-B16), AC 3
    repo, base = base_repo
    ctx, calls, _ = _ctx(repo, tmp_path, base, store=tmp_path / "none.jsonl")
    ctx.preview = True
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.left_to_gate and calls == []
    assert _turn_free(tmp_path / "home")
    ctx.cleanup()


def test_trn_ac10_a_preview_starts_a_command_recorded_short_while_the_turn_is_held(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC10 (TRN-B16, TRN-B25), AC 5
    repo, base = base_repo
    ctx, calls, held = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, seconds=1), holder=True)
    ctx.preview = True
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.left_to_gate and calls == []
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_a_holder_that_ends_lets_the_command_start_unmarked(base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC2 (TRN-B4), TRN-AC5, AC 1
    repo, base = base_repo
    fake = Fake(release_at=1)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=_long_store(tmp_path), holder=True, fake=fake)
    assert held is not None
    fake.on_release = held[0].release  # the holder's run lock is released, the turn file is left
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.turn_spent
    assert [c["state"] for c in calls] == ["waiting", "taken"]
    ctx.cleanup()


def test_a_preview_never_waits_and_holds_a_free_turn_until_the_command_ends(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC10 (TRN-B16), LTG-AC8, AC 1
    repo, base = base_repo
    ctx, calls, held = _ctx(repo, tmp_path, base, store=_long_store(tmp_path), holder=True)
    ctx.preview = True  # at the base LTG-B3 leaves nothing: the turn decides (TRN-B16)
    r = ctx.run("sleep 0.2", timeout_s=100, at_base=True)
    assert r.left_to_gate and r.not_started and r.at_base and calls == []
    assert command_counts([r.to_json()])["left_to_gate"] == 1
    assert held is not None
    held[0].release()
    free, calls2, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path), tag="b")
    free.preview = True
    r2 = free.run("sleep 0.2", timeout_s=100, at_base=True)
    assert r2.finished and not r2.left_to_gate and calls2 == []
    assert _turn_free(tmp_path / "home")  # held only while the command ran
    ctx.cleanup()
    free.cleanup()


def _own_run_holds(tmp_path: Path) -> tuple[RunLock, str]:
    """The context's own run (thread `wf/me`, run lock `me.lock`) already holds the turn with a command of its own."""
    me = RunLock(tmp_path / "me.lock").acquire()
    first = command_turn.try_acquire(tmp_path / "home", "wf/me", me.path, "make test")
    assert first is not None and first.token
    return me, first.token


def test_items_of_one_run_share_the_turn_and_another_run_waits_for_the_last(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC12 (TRN-B18, TRN-B3), AC 1, AC 4
    repo, base = base_repo
    me, first = _own_run_holds(tmp_path)
    ctx, calls, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path))
    r = ctx.run("sleep 0.2", timeout_s=100)  # a second item of the same run: no wait, no record
    assert r.finished and not r.turn_spent and calls == []
    home = tmp_path / "home"
    assert not _turn_free(home)  # the first item still holds it
    other = RunLock(tmp_path / "other.lock").acquire()
    assert command_turn.try_acquire(home, "wf/other", other.path, "make test") is None
    command_turn.release(home, first)
    assert _turn_free(home)
    other.release()
    me.release()
    ctx.cleanup()


def test_a_preview_starts_a_long_command_when_its_own_run_holds_the_turn(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC10 (TRN-B16, third scenario), LTG-AC8, AC 1
    repo, base = base_repo
    me, first = _own_run_holds(tmp_path)
    ctx, calls, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path))
    ctx.preview = True
    r = ctx.run("sleep 0.2", timeout_s=100, at_base=True)
    assert r.finished and not r.left_to_gate and calls == []
    command_turn.release(tmp_path / "home", first)
    me.release()
    ctx.cleanup()


def test_a_home_folder_that_cannot_be_written_starts_the_command_with_no_wait(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC11 (TRN-B17), AC 4
    repo, base = base_repo
    ro = tmp_path / "ro"
    ro.mkdir()
    ro.chmod(0o500)
    try:
        ctx, calls, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path))
        ctx.turn_home = ro / "home"
        r = ctx.run("sleep 0.2", timeout_s=100)
        assert r.finished and not r.turn_spent and calls == []
        ctx.cleanup()
    finally:
        ro.chmod(0o700)
    assert os.access(ro, os.W_OK)


def test_trn_ac1_a_command_with_no_record_and_no_declaration_starts_at_once(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC1 (TRN-B2, TRN-B25), AC 1
    repo, base = base_repo
    for store in (tmp_path / "none.jsonl", None):
        ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=store is not None, tag=str(store))
        r = ctx.run("sleep 0.2", timeout_s=100)
        assert r.finished and not r.turn_spent and calls == []
        if held is not None:
            held[0].release()
        ctx.cleanup()


def test_trn_ac14_a_declared_command_that_is_the_prefix_alone_with_a_one_second_row_still_waits(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC14 (TRN-B27), AC 1; a command with words after the prefix is short by a one-second row (TRS-B1)
    repo, base = base_repo
    _declare(repo)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, argv=("sleep",), seconds=1), holder=True,
                            wait_s=2, fake=Fake())
    r = ctx.run("sleep", timeout_s=100)
    assert r.turn_spent and [c["state"] for c in calls] == ["waiting", "spent"]
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_trn_ac14_a_declared_command_at_the_base_and_alone_takes_the_turn(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC14 (TRN-B27), AC 1
    repo, base = base_repo
    _declare(repo)
    store = tmp_path / "none.jsonl"
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, wait_s=2, fake=Fake())
    r = ctx.run("sleep 0.2", timeout_s=100, at_base=True)
    assert r.turn_spent and r.at_base and [c["state"] for c in calls] == ["waiting", "spent"]
    alone_ctx, alone_calls, _ = _ctx(repo, tmp_path, base, store=store, wait_s=2, fake=Fake(), tag="c")
    killed = {"argv": ["sleep", "0.2"], "cwd": None, "at_base": False, "python_path": []}
    got = run_alone(alone_ctx, killed, tmp_path / "alone.out", 100)
    assert got is not None and got.turn_spent and [c["state"] for c in alone_calls] == ["waiting", "spent"]
    assert held is not None
    held[0].release()
    ctx.cleanup()
    alone_ctx.cleanup()


def test_trn_ac10_a_preview_starts_an_undeclared_command_and_leaves_a_declared_one(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC10 (TRN-B16, TRN-B27), AC 3
    repo, base = base_repo
    ctx, calls, held = _ctx(repo, tmp_path, base, store=tmp_path / "none.jsonl", holder=True)
    ctx.preview = True
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.left_to_gate and calls == []
    _declare(repo)
    left = ctx.run("sleep 0.3", timeout_s=100)  # (`sleep 0.2` has a short row now, so it is short, TRS-B1)
    assert left.left_to_gate and left.not_started and calls == []
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_a_run_at_the_base_and_a_run_alone_take_the_turn(base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC1 (TRN-B1), AC 1
    repo, base = base_repo
    store = _long_store(tmp_path)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, wait_s=2, fake=Fake())
    r = ctx.run("sleep 0.2", timeout_s=100, at_base=True)
    assert r.turn_spent and r.at_base and [c["state"] for c in calls] == ["waiting", "spent"]
    alone_ctx, alone_calls, _ = _ctx(repo, tmp_path, base, store=store, wait_s=2, fake=Fake(), tag="c")
    alone_ctx.turn_home = tmp_path / "home"
    killed = {"argv": ["sleep", "0.2"], "cwd": None, "at_base": False, "python_path": []}
    got = run_alone(alone_ctx, killed, tmp_path / "alone.out", 100)
    assert got is not None and got.turn_spent and [c["state"] for c in alone_calls] == ["waiting", "spent"]
    assert held is not None
    held[0].release()
    ctx.cleanup()
    alone_ctx.cleanup()
