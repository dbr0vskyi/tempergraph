"""A waiting `wait` ends when its thread's run lock is released, with no later write (DUR-B18, DUR-B5, DUR-B16)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.durability.lock import RunLock, is_held
from tempergraph.durability.status import status, wait, wait_any
from tempergraph.store.layout import lock_path, run_dir

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_durability import drive, root  # noqa: F401 - `root` is a fixture

SLEEPS_AFTER_THE_RELEASE = 0  # the wait ends at the poll that follows the release, with no further sleep


class Clock:
    """A fake clock that advances 0.5 per sleep and runs `on_first_sleep` once, at the first sleep."""

    def __init__(self, on_first_sleep: Any = None) -> None:
        self.now = 0.0
        self.sleeps = 0
        self.on_first_sleep = on_first_sleep
        self.after_release = 0
        self.hash_at_release: dict[str, str] | None = None
        self.released = False

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps += 1
        self.now += seconds
        if not self.released:
            self.released = True
            if self.on_first_sleep is not None:
                self.on_first_sleep()
        else:
            self.after_release += 1


SCRIPTS = [
    pytest.param({"draft": ["ESCALATE"]}, 3, "paused", id="paused"),
    pytest.param({}, 0, "finished", id="finished"),
    pytest.param({"draft": ["STOP"]}, 4, "stopped", id="stopped"),
]


@pytest.mark.parametrize(("script", "code", "state"), SCRIPTS)
def test_wait_ends_when_the_lock_is_released(root: Path, script: dict[str, list[str]], code: int,  # noqa: F811
                                            state: str) -> None:
    # DUR-AC16, AC 1: the release writes no watched file; the wait still ends at its next poll, and writes nothing
    spec = two_step()
    drive(root, "t", script)
    lock = RunLock(lock_path(root, spec.name, "t")).acquire()
    taken: dict[str, dict[str, str]] = {}

    def release() -> None:
        lock.release()
        taken["hash"] = hash_tree(root)

    fake = Clock(release)
    try:
        out = wait(root, spec, "demo/t", 10, clock=fake.clock, sleep=fake.sleep)
    finally:
        lock.release()
    assert out.reason == "state"
    assert out.state == state
    assert out.exit_code == ExitCode(code)
    assert fake.after_release == SLEEPS_AFTER_THE_RELEASE
    assert hash_tree(root) == taken["hash"]


def test_wait_any_names_the_first_thread_whose_lock_is_released(root: Path) -> None:  # noqa: F811
    # DUR-AC17, AC 2: the other thread keeps its lock and nothing is written
    spec = two_step()
    drive(root, "pause", {"draft": ["ESCALATE"]})
    drive(root, "fin", {})
    lock_pause = RunLock(lock_path(root, spec.name, "pause")).acquire()
    lock_fin = RunLock(lock_path(root, spec.name, "fin")).acquire()
    taken: dict[str, dict[str, str]] = {}

    def release() -> None:
        lock_pause.release()
        taken["hash"] = hash_tree(root)

    fake = Clock(release)
    try:
        out = wait_any(root, [(spec, "demo/pause"), (spec, "demo/fin")], 10, clock=fake.clock, sleep=fake.sleep)
        still_held = is_held(lock_path(root, spec.name, "fin"))
        after = hash_tree(root)
    finally:
        lock_pause.release()
        lock_fin.release()
    assert out.reason == "state"
    assert out.state == "paused"
    assert out.row["thread_id"] == "demo/pause"
    assert out.exit_code == ExitCode.PAUSED
    assert still_held
    assert fake.after_release == SLEEPS_AFTER_THE_RELEASE
    assert after == taken["hash"]


def test_wait_times_out_on_a_held_lock_and_writes_nothing(root: Path) -> None:  # noqa: F811
    # DUR-AC18, DUR-AC3, AC 2: a thread that keeps its lock stays running to the timeout; wait and status write no file
    spec = two_step()
    drive(root, "t", {"draft": ["ESCALATE"]})
    with RunLock(lock_path(root, spec.name, "t")):
        before = hash_tree(root)
        fake = Clock()
        out = wait(root, spec, "demo/t", 5, clock=fake.clock, sleep=fake.sleep)
        status(root, {spec.name: spec})
        after = hash_tree(root)
    assert out.exit_code == ExitCode.WAIT_TIMEOUT == 124
    assert out.state == "running"
    assert out.reason == "timeout"
    assert after == before


@pytest.mark.parametrize("script", [{"draft": ["ESCALATE"]}, {}, {"draft": ["STOP"]}])
def test_a_recorded_124_is_not_a_threads_exit_con_ac10(root: Path, script: dict[str, list[str]]) -> None:  # noqa: F811
    # CON-AC10 (CON-B13): an `exit.json` that says 124 never reads as a thread's own exit code
    spec = two_step()
    drive(root, "t", script)
    folder = run_dir(root, spec.name, "t")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "exit.json").write_text(json.dumps({"exit_code": 124}), encoding="utf-8")
    expected = wait(root, spec, "demo/t", 5, clock=Clock().clock, sleep=Clock().sleep)
    assert expected.reason == "state" and expected.exit_code != 124 and expected.exit_code in set(ExitCode)
    any_out = wait_any(root, [(spec, "demo/t")], 5, clock=Clock().clock, sleep=Clock().sleep)
    assert any_out.reason == "state" and any_out.exit_code == expected.exit_code
