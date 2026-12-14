"""`wait` and `wait --any` see a real runner free its lock when no file moves afterwards (DUR-B18, DUR-AC16 to DUR-AC18).

A runner writes its last records while it holds the run lock and frees the lock afterwards, which writes nothing.
Each test keeps the lock of a real run held past the run's last write, lets the wait read the thread once as
`running`, and then frees the lock from the wait's own `sleep`, so no real time passes.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import InfraCause, SessionResult, Usage
from tempergraph.durability.lock import RunLock
from tempergraph.durability.status import wait, wait_any
from tempergraph.executors.standins import ScriptedExecutor, standin
from tempergraph.store.layout import ensure_state_root, lock_path, state_root_path

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import cli, happy
from .test_durability import drive
from .test_run import DRAFT, judge, verdict_block


def pausing() -> ScriptedExecutor:
    return standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])


def failing() -> ScriptedExecutor:
    broken = SessionResult(ok=False, infra_cause=InfraCause.BROKEN_PIPE, usage=Usage())
    return standin("claude", steps=[broken] * 3)


@pytest.fixture
def kept(monkeypatch: pytest.MonkeyPatch) -> list[Callable[[], None]]:
    """Thread run locks the runner asked to free and still holds: call an entry to free that lock as the runner does."""
    locks: list[Callable[[], None]] = []
    free = RunLock.release

    def release(self: RunLock) -> None:
        if self.path.parent.name == "demo":  # a thread's run lock, not the repository's
            locks.append(lambda: free(self))
        else:
            free(self)

    monkeypatch.setattr(RunLock, "release", release)
    return locks


class Polls:
    """The wait's `sleep` and `clock`: one tick a poll, and the lock freed at the first sleep."""

    def __init__(self, free: Callable[[], None] | None = None) -> None:
        self.free, self.n = free, 0

    def sleep(self, _s: float) -> None:
        self.n += 1
        if self.n == 1 and self.free is not None:
            self.free()

    def clock(self) -> float:
        return float(self.n)


@pytest.mark.parametrize(("executor", "code", "state"), [
    (pausing, ExitCode.PAUSED, "paused"), (happy, ExitCode.FINISHED, "finished"),
    (failing, ExitCode.BUDGET_OR_INFRA, None)])
def test_wait_returns_when_the_runner_frees_its_lock(repo: Path, kept: list[Callable[[], None]],
                                                     executor: Callable[[], ScriptedExecutor], code: ExitCode,
                                                     state: str | None) -> None:
    # DUR-AC16 (DUR-B18, DUR-B5): the run wrote its last record, still holds its lock, and frees it with no write;
    # an infrastructure failure ends the wait with the run's own recorded exit 5
    assert cli(repo, executor(), "run", "demo", "notes", "--task-id", "L-1")[0] == code
    root, polls = state_root_path(repo), Polls(kept[0])
    out = wait(root, two_step(), "demo/L-1", 20, clock=polls.clock, sleep=polls.sleep)
    assert out.reason == "state" and out.exit_code == code, out
    assert polls.n <= 2  # the poll after the lock was freed, not the timeout
    assert out.row["thread_id"] == "demo/L-1" and (state is None or out.state == state)


def test_wait_returns_for_a_stopped_thread_with_no_recorded_exit(tmp_path: Path) -> None:
    # DUR-AC16 (DUR-B18, DUR-B5): no `exit.json`, so the state gives the code 4
    root, spec = ensure_state_root(tmp_path / ".tempergraph"), two_step()
    drive(root, "stop", {"draft": ["STOP"]})
    lock = RunLock(lock_path(root, spec.name, "stop")).acquire()
    polls = Polls(lock.release)
    out = wait(root, spec, "demo/stop", 20, clock=polls.clock, sleep=polls.sleep)
    assert (out.state, out.exit_code, out.reason) == ("stopped", ExitCode.STOPPED, "state") and polls.n <= 2


def test_wait_times_out_while_the_lock_stays_held_and_writes_nothing(repo: Path,
                                                                     kept: list[Callable[[], None]]) -> None:
    # DUR-AC18 (DUR-B18, DUR-B5), DUR-AC3: probing the lock at every poll writes no file and ends no wait
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "L-1")[0] == ExitCode.PAUSED
    root, polls = state_root_path(repo), Polls()
    before = hash_tree(root)
    out = wait(root, two_step(), "demo/L-1", 5, clock=polls.clock, sleep=polls.sleep)
    any_out = wait_any(root, [(two_step(), "demo/L-1")], 5, clock=polls.clock, sleep=polls.sleep)
    assert (out.state, out.exit_code, out.reason) == ("running", ExitCode.WAIT_TIMEOUT, "timeout")
    assert (any_out.state, any_out.exit_code, any_out.reason) == ("running", ExitCode.WAIT_TIMEOUT, "timeout")
    assert hash_tree(root) == before
    kept[0]()


@pytest.mark.parametrize(("executor", "code"), [
    (pausing, ExitCode.PAUSED), (happy, ExitCode.FINISHED), (failing, ExitCode.BUDGET_OR_INFRA)])
def test_no_run_outcome_exits_124_con_ac10(repo: Path, kept: list[Callable[[], None]],
                                           executor: Callable[[], ScriptedExecutor], code: ExitCode) -> None:
    # CON-AC10 (CON-B13): 124 belongs to a wait alone; a run's own exit and the wait over it never read as 124
    got = cli(repo, executor(), "run", "demo", "notes", "--task-id", "N-1")[0]
    assert got == code and got != 124
    polls = Polls(kept[0])
    out = wait(state_root_path(repo), two_step(), "demo/N-1", 20, clock=polls.clock, sleep=polls.sleep)
    assert out.exit_code == code and out.exit_code != 124 and out.reason == "state"


def test_wait_any_returns_the_second_thread_when_its_runner_frees_its_lock(
        repo: Path, kept: list[Callable[[], None]]) -> None:
    # DUR-AC17 (DUR-B18, DUR-B16): the first named thread keeps running; the second paused and frees its lock
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "A-1")[0] == ExitCode.PAUSED
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "A-2")[0] == ExitCode.PAUSED
    still_running, second = kept
    root, spec, polls = state_root_path(repo), two_step(), Polls(second)
    out = wait_any(root, [(spec, "demo/A-1"), (spec, "demo/A-2")], 20, clock=polls.clock, sleep=polls.sleep)
    assert (out.state, out.exit_code, out.reason) == ("paused", ExitCode.PAUSED, "state"), out
    assert out.row["thread_id"] == "demo/A-2" and polls.n <= 2
    # WTV-AC2: the paused entry says it was not stopped when the wait began; the running entry holds no flag
    assert out.threads == [{"thread_id": "demo/A-1", "state": "running"},
                           {"thread_id": "demo/A-2", "state": "paused", "stopped_before_wait": False}]
    still_running()


def test_wait_any_first_named_pauses_after_the_first_poll_wtv_ac2(repo: Path,
                                                                  kept: list[Callable[[], None]]) -> None:
    # WTV-AC2: the first named thread pauses after the first poll; the other still runs and has no flag
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "F-1")[0] == ExitCode.PAUSED
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "F-2")[0] == ExitCode.PAUSED
    first, other = kept
    root, spec, polls = state_root_path(repo), two_step(), Polls(first)
    out = wait_any(root, [(spec, "demo/F-1"), (spec, "demo/F-2")], 20, clock=polls.clock, sleep=polls.sleep)
    assert (out.exit_code, out.reason, out.row["thread_id"]) == (ExitCode.PAUSED, "state", "demo/F-1"), out
    assert out.threads == [{"thread_id": "demo/F-1", "state": "paused", "stopped_before_wait": False},
                           {"thread_id": "demo/F-2", "state": "running"}]
    other()


def test_wait_any_over_threads_that_ended_before_the_call_wtv_ac1(repo: Path) -> None:
    # WTV-AC1 (WTV-B4): both ended before the call; the wait ends at the first poll with the first named exit code
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "G-1")[0] == ExitCode.PAUSED
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "G-2")[0] == 0
    root, spec, polls = state_root_path(repo), two_step(), Polls()
    out = wait_any(root, [(spec, "demo/G-1"), (spec, "demo/G-2")], 20, clock=polls.clock, sleep=polls.sleep)
    assert (out.exit_code, out.reason, out.row["thread_id"], polls.n) == (ExitCode.PAUSED, "state", "demo/G-1", 0)
    assert out.threads == [{"thread_id": "demo/G-1", "state": "paused", "stopped_before_wait": True},
                           {"thread_id": "demo/G-2", "state": "finished", "stopped_before_wait": True}]


def test_wait_of_one_thread_gives_one_threads_entry_wtv_ac1(repo: Path, kept: list[Callable[[], None]]) -> None:
    # WTV-AC1, WTV-AC2: one entry; the flag is False for a thread that stopped during the wait, True before it
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "H-1")[0] == ExitCode.PAUSED
    root, spec = state_root_path(repo), two_step()
    polls = Polls(kept[0])
    out = wait(root, spec, "demo/H-1", 20, clock=polls.clock, sleep=polls.sleep)
    assert out.threads == [{"thread_id": "demo/H-1", "state": "paused", "stopped_before_wait": False}]
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "H-2")[0] == 0
    kept[1]()  # the finished run's lock is freed before the wait begins
    done = wait(root, spec, "demo/H-2", 20, clock=Polls().clock, sleep=Polls().sleep)
    assert done.threads == [{"thread_id": "demo/H-2", "state": "finished", "stopped_before_wait": True}]


def test_wait_any_returns_a_thread_that_ends_when_its_runner_frees_its_lock(
        repo: Path, kept: list[Callable[[], None]]) -> None:
    # DUR-AC17 (DUR-B18, DUR-B16): an end, with the run's own exit code
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "E-1")[0] == ExitCode.PAUSED
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "E-2")[0] == 0
    still_running, ended = kept
    root, spec, polls = state_root_path(repo), two_step(), Polls(ended)
    out = wait_any(root, [(spec, "demo/E-1"), (spec, "demo/E-2")], 20, clock=polls.clock, sleep=polls.sleep)
    assert (out.state, out.exit_code, out.row["thread_id"]) == ("finished", ExitCode.FINISHED, "demo/E-2"), out
    still_running()
