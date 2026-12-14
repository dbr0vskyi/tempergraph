"""The `wait` verb prints why each named thread stopped, which threads still run, and refuses bad names (WTV-AC1 to WTV-AC7).

Every test starts at `main(["wait", ...])` through the `cli(...)` harness. A run whose lock the test keeps held reads as
`running`; the test frees the lock as a runner does, with no write, to make a thread stop during a wait. The wait's
own clock and sleep are replaced so that no real time passes.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.durability import status as st
from tempergraph.durability.lock import RunLock
from tempergraph.store.layout import state_root_path

from .conftest import hash_tree
from .test_cli import cli, happy
from .test_wait_runner_frees_lock import Polls, pausing


@pytest.fixture
def kept(monkeypatch: pytest.MonkeyPatch) -> list[Callable[[], None]]:
    """Thread run locks the runner asked to free and still holds; call an entry to free that lock."""
    locks: list[Callable[[], None]] = []
    free = RunLock.release

    def release(self: RunLock) -> None:
        if self.path.parent.name == "demo":
            locks.append(lambda: free(self))
        else:
            free(self)

    monkeypatch.setattr(RunLock, "release", release)
    return locks


REAL_WAIT, REAL_ANY = st.wait, st.wait_any


def clocked(monkeypatch: pytest.MonkeyPatch, polls: Polls) -> None:
    """The CLI's waits poll on `polls`' clock and sleep."""
    real_wait, real_any = REAL_WAIT, REAL_ANY

    def w(*a: Any, **k: Any) -> Any:
        return real_wait(*a, clock=polls.clock, sleep=polls.sleep, **k)

    def wa(*a: Any, **k: Any) -> Any:
        return real_any(*a, clock=polls.clock, sleep=polls.sleep, **k)

    monkeypatch.setattr(st, "wait", w)
    monkeypatch.setattr(st, "wait_any", wa)


def fixture_threads(repo: Path, kept: list[Callable[[], None]], prefix: str) -> list[str]:
    """A running thread (lock held), a paused one and a finished one, in that order; the last two have stopped."""
    ids = [f"demo/{prefix}-1", f"demo/{prefix}-2", f"demo/{prefix}-3"]
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", f"{prefix}-1")[0] == ExitCode.PAUSED
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", f"{prefix}-2")[0] == ExitCode.PAUSED
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", f"{prefix}-3")[0] == 0
    kept[1]()
    kept[2]()
    return ids


def test_wait_any_prints_stops_and_writes_nothing_wtv_ac1(repo: Path, kept: list[Callable[[], None]]) -> None:
    # WTV-AC1 (WTV-B1 to WTV-B4), AC 1, AC 5, DUR-AC3: the hash and size of every file are the same before and after
    ids = fixture_threads(repo, kept, "A")
    whys = [cli(repo, None, "why", t, "--json")[1] for t in ids[1:]]
    assert all(isinstance(d, dict) for d in whys)
    root, home = state_root_path(repo), Path.home()
    before = (hash_tree(root), hash_tree(home))
    code, doc, err = cli(repo, None, "wait", "--any", *ids, "--timeout", "5")
    after_any = (hash_tree(root), hash_tree(home))
    assert code == ExitCode.PAUSED, err
    assert (doc["schema_version"], doc["reason"], doc["state"], doc["thread_id"]) == (1, "state", "paused", ids[1])
    assert doc["exit_code"] == ExitCode.PAUSED
    assert doc["stops"] == whys
    assert doc["threads"] == [
        {"thread_id": ids[0], "state": "running"},
        {"thread_id": ids[1], "state": "paused", "stopped_before_wait": True},
        {"thread_id": ids[2], "state": "finished", "stopped_before_wait": True}]
    code, one, err = cli(repo, None, "wait", ids[2], "--timeout", "5")
    after_one = (hash_tree(root), hash_tree(home))
    assert code == 0 and one["reason"] == "state", err
    assert one["stops"] == [whys[1]]
    assert one["threads"] == [{"thread_id": ids[2], "state": "finished", "stopped_before_wait": True}]
    assert after_any == before and after_one == before
    kept[0]()


def test_wait_any_first_named_pauses_during_the_wait_wtv_ac2(
        repo: Path, kept: list[Callable[[], None]], monkeypatch: pytest.MonkeyPatch) -> None:
    # WTV-AC2 (WTV-B3, WTV-B4): the first of two running threads pauses after the wait began; a name given twice counts once
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "B-1")[0] == ExitCode.PAUSED
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "B-2")[0] == ExitCode.PAUSED
    first, other = kept
    clocked(monkeypatch, Polls(first))
    code, doc, err = cli(repo, None, "wait", "--any", "demo/B-1", "demo/B-2", "demo/B-1", "--timeout", "5")
    assert code == ExitCode.PAUSED and doc["thread_id"] == "demo/B-1", err
    assert doc["threads"] == [{"thread_id": "demo/B-1", "state": "paused", "stopped_before_wait": False},
                              {"thread_id": "demo/B-2", "state": "running"}]
    assert doc["stops"] == [cli(repo, None, "why", "demo/B-1", "--json")[1]]
    other()


def test_wait_timeout_names_the_running_threads_and_prints_no_stop_wtv_ac3(
        repo: Path, kept: list[Callable[[], None]], monkeypatch: pytest.MonkeyPatch) -> None:
    # WTV-AC3 (WTV-B1, WTV-B2, WTV-B3), AC 1: a timeout, in both forms of wait
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "C-1")[0] == ExitCode.PAUSED
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "C-2")[0] == ExitCode.PAUSED
    clocked(monkeypatch, Polls())
    code, doc, err = cli(repo, None, "wait", "demo/C-1", "--timeout", "5")
    assert code == ExitCode.WAIT_TIMEOUT == 124, err
    assert (doc["reason"], doc["state"], doc["exit_code"], doc["stops"]) == ("timeout", "running", 124, [])
    assert doc["threads"] == [{"thread_id": "demo/C-1", "state": "running"}]
    clocked(monkeypatch, Polls())
    code, doc, err = cli(repo, None, "wait", "--any", "demo/C-1", "demo/C-2", "--timeout", "5")
    assert code == ExitCode.WAIT_TIMEOUT, err
    assert (doc["reason"], doc["state"], doc["stops"], doc["thread_id"]) == ("timeout", "running", [], None)
    assert doc["threads"] == [{"thread_id": "demo/C-1", "state": "running"},
                              {"thread_id": "demo/C-2", "state": "running"}]
    for free in kept:
        free()


def test_wait_ends_on_a_new_gate_verdict_with_no_stop_document_wtv_ac3(
        repo: Path, kept: list[Callable[[], None]], monkeypatch: pytest.MonkeyPatch) -> None:
    # WTV-AC3 (WTV-B1, WTV-B2): a new gate verdict on a running thread ends `wait` of one thread with exit 0 and no stop document
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "C-1")[0] == ExitCode.PAUSED
    rows = iter({"thread_id": "demo/C-1", "state": "running", "last_verdict": v} for v in ("UNMET", "MET", "MET"))
    sigs = iter(range(100))
    monkeypatch.setattr(st, "row", lambda *a, **k: next(rows))
    monkeypatch.setattr(st, "_signature", lambda paths: (next(sigs),))
    code, doc, err = cli(repo, None, "wait", "demo/C-1", "--timeout", "5")
    assert code == 0, err
    assert (doc["reason"], doc["exit_code"], doc["stops"]) == ("verdict", 0, [])
    for free in kept:
        free()


def test_wait_does_not_end_on_the_pause_a_resume_is_answering_wtv_ac4(
        repo: Path, kept: list[Callable[[], None]], monkeypatch: pytest.MonkeyPatch) -> None:
    # WTV-AC4 (WTV-B5), AC 4: the lock of a paused thread is held, as while a resume answers its pause
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "D-1")[0] == ExitCode.PAUSED
    clocked(monkeypatch, Polls())
    code, doc, err = cli(repo, None, "wait", "demo/D-1", "--timeout", "5")
    assert code == ExitCode.WAIT_TIMEOUT, err  # the lock is held: still exit 124
    assert (doc["state"], doc["reason"], doc["stops"]) == ("running", "timeout", [])
    clocked(monkeypatch, Polls(kept[0]))  # the resumed run pauses at a later gate and frees its lock
    code, doc, err = cli(repo, None, "wait", "demo/D-1", "--timeout", "5")
    assert code == ExitCode.PAUSED, err
    assert doc["stops"] == [cli(repo, None, "why", "demo/D-1", "--json")[1]]
    assert doc["threads"] == [{"thread_id": "demo/D-1", "state": "paused", "stopped_before_wait": False}]


def test_wait_text_form_wtv_ac5(repo: Path, kept: list[Callable[[], None]], monkeypatch: pytest.MonkeyPatch) -> None:
    # WTV-AC5 (WTV-B6, WTV-B7, WTV-B8)
    ids = fixture_threads(repo, kept, "E")
    paused_text = cli(repo, None, "why", ids[1])[1]
    finished_text = cli(repo, None, "why", ids[2])[1]
    code, out, err = cli(repo, None, "wait", "--text", "--any", *ids, "--timeout", "5")
    assert code == ExitCode.PAUSED and isinstance(out, str), err
    lines = out.splitlines()
    assert lines[0].startswith("state:") and lines[1] == f"running: {ids[0]}"
    block = [f"stopped_before_wait: true\n{paused_text.rstrip()}", f"stopped_before_wait: true\n{finished_text.rstrip()}"]
    assert block[0] in out and block[1] in out and out.index(block[0]) < out.index(block[1])
    assert out.index(block[0]) > out.index(lines[1]) and f"{block[0]}\n\n{block[1]}" in out
    code, done, err = cli(repo, None, "wait", "--text", ids[2], "--timeout", "5")
    assert code == 0 and isinstance(done, str), err
    assert not any(ln.startswith("running:") for ln in done.splitlines())
    # a timeout over two running threads
    clocked(monkeypatch, Polls())
    code, out, err = cli(repo, None, "wait", "--text", "--any", ids[0], ids[0].replace("-1", "-9"), "--timeout", "5")
    assert code == ExitCode.USAGE  # no such thread: refused before any wait (WTV-B11)
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "E-4")[0] == ExitCode.PAUSED
    code, out, err = cli(repo, None, "wait", "--text", "--any", ids[0], "demo/E-4", "--timeout", "5")
    assert code == ExitCode.WAIT_TIMEOUT and isinstance(out, str), err
    lines = out.splitlines()
    assert lines[0].startswith("timeout:") and "5" in lines[0]
    assert lines[1] == f"running: {ids[0]} demo/E-4" and "stopped_before_wait" not in out
    # a verdict end
    rows = iter({"thread_id": ids[0], "state": "running", "last_verdict": v} for v in ("UNMET", "MET", "MET"))
    sigs = iter(range(100))
    monkeypatch.setattr(st, "row", lambda *a, **k: next(rows))
    monkeypatch.setattr(st, "_signature", lambda paths: (next(sigs),))
    code, out, err = cli(repo, None, "wait", "--text", ids[0], "--timeout", "5")
    assert code == 0 and isinstance(out, str) and out.startswith("verdict:"), err
    for free in kept:
        free()


def test_wait_default_timeout_and_refused_timeouts_wtv_ac6(
        repo: Path, kept: list[Callable[[], None]], monkeypatch: pytest.MonkeyPatch) -> None:
    # WTV-AC6 (WTV-B9, WTV-B10)
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "F-1")[0] == ExitCode.PAUSED
    asked: list[float] = []
    real_wait = st.wait

    def recorder(root: Path, spec: Any, tid: str, timeout: float, **k: Any) -> Any:
        asked.append(timeout)
        return real_wait(root, spec, tid, timeout, **k)

    polls = Polls()
    monkeypatch.setattr(st, "wait", lambda root, spec, tid, timeout, **k: recorder(
        root, spec, tid, timeout, clock=polls.clock, sleep=polls.sleep))
    code, doc, err = cli(repo, None, "wait", "demo/F-1")
    assert asked == [3600.0] and code == ExitCode.WAIT_TIMEOUT, err
    assert doc["reason"] == "timeout" and polls.n == 3600  # still waiting at 3,599 s, over at 3,600 s
    # a negative timeout is refused before any thread is read (0 means no limit, WTV-AC8)
    calls: list[str] = []

    def spy(name: str) -> Callable[..., Any]:
        def f(*a: Any, **k: Any) -> Any:
            calls.append(name)
            raise AssertionError(name)
        return f

    for name in ("wait", "wait_any", "row"):
        monkeypatch.setattr(st, name, spy(name))
    for bad in ("-5",):
        code, doc, err = cli(repo, None, "wait", "demo/F-1", "--timeout", bad)
        assert code == ExitCode.USAGE and doc is None and "must not be negative" in err
    assert calls == []
    monkeypatch.undo()
    kept[0]()
    code, doc, err = cli(repo, None, "wait", "demo/F-1", "--timeout", "5")
    assert code == ExitCode.PAUSED, err


def test_wait_timeout_zero_waits_with_no_limit_wtv_ac8(
        repo: Path, kept: list[Callable[[], None]], monkeypatch: pytest.MonkeyPatch) -> None:
    # WTV-AC8 (WTV-B9, WTV-B12), AC 2: 0 is no time limit; a bound on the polls keeps an unbounded wait from hanging the suite
    for i in range(1, 5):
        assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", f"H-{i}")[0] == ExitCode.PAUSED

    class Bounded(Polls):
        def sleep(self, _s: float) -> None:
            self.n += 1
            if self.n == 3700 and self.free is not None:  # past 3,601 s with no limit: the thread pauses
                self.free()
            assert self.n < 4000, "an unbounded wait kept polling"

    for argv, free in ((("demo/H-1",), kept[0]), (("--any", "demo/H-3", "demo/H-4"), kept[2])):
        polls = Bounded(free)
        clocked(monkeypatch, polls)
        code, doc, err = cli(repo, None, "wait", *argv, "--timeout", "0")
        assert code == ExitCode.PAUSED, err
        assert doc["reason"] == "state" and polls.n >= 3700
    # a paused thread ends a wait with no limit at its first poll
    kept[1]()
    polls = Polls()
    clocked(monkeypatch, polls)
    code, doc, err = cli(repo, None, "wait", "demo/H-2", "--timeout", "0")
    assert code == ExitCode.PAUSED and polls.n == 0, err
    kept[3]()


def test_wait_that_times_out_writes_nothing_wtv_ac1(
        repo: Path, kept: list[Callable[[], None]], monkeypatch: pytest.MonkeyPatch) -> None:
    # WTV-AC1, DUR-AC3, AC 5: a plain wait that ends at 124 leaves every file hash unchanged
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "I-1")[0] == ExitCode.PAUSED
    clocked(monkeypatch, Polls())
    root, home = state_root_path(repo), Path.home()
    before = (hash_tree(root), hash_tree(home))
    code, doc, err = cli(repo, None, "wait", "demo/I-1", "--timeout", "5")
    assert code == ExitCode.WAIT_TIMEOUT, err
    assert (hash_tree(root), hash_tree(home)) == before
    kept[0]()


def test_wait_any_skip_stopped_wtv_ac9(
        repo: Path, kept: list[Callable[[], None]], monkeypatch: pytest.MonkeyPatch) -> None:
    # WTV-AC9 (WTV-B13), DUR-AC3, AC 4: --skip-stopped leaves out threads not running at the first poll
    def start(run_id: str, executor: Callable[[], Any]) -> None:
        assert cli(repo, executor(), "run", "demo", "notes", "--task-id", run_id)[0] in (0, ExitCode.PAUSED)

    start("S-1", happy)
    start("S-2", pausing)
    start("S-3", happy)
    start("S-4", pausing)
    start("S-5", happy)
    start("S-6", happy)
    for i in (0, 2, 4, 5):  # free the finished threads' locks; S-2 (1) and S-4 (3) stay running
        kept[i]()
    for t in range(1, 7):  # as WTV-AC1: the first read of each thread is done before the hashes
        cli(repo, None, "why", f"demo/S-{t}", "--json")
    root, home = state_root_path(repo), Path.home()
    before = (hash_tree(root), hash_tree(home))
    # without the option the finished first thread ends the wait at once
    polls = Polls()
    clocked(monkeypatch, polls)
    code, doc, err = cli(repo, None, "wait", "--any", "demo/S-1", "demo/S-2", "--timeout", "5")
    assert code == 0 and doc["thread_id"] == "demo/S-1" and polls.n == 0, err
    # the running thread pauses: the wait ends on it, both stops are listed
    def pause_s2() -> None:  # the runner frees its lock (that is the runner's write, not the wait's)
        kept[1]()
        nonlocal before
        before = (hash_tree(root), hash_tree(home))

    polls = Polls(pause_s2)
    clocked(monkeypatch, polls)
    code, doc, err = cli(repo, None, "wait", "--any", "--skip-stopped", "demo/S-1", "demo/S-2", "--timeout", "5")
    assert code == ExitCode.PAUSED and doc["thread_id"] == "demo/S-2" and doc["reason"] == "state", err
    assert (hash_tree(root), hash_tree(home)) == before
    assert len(doc["stops"]) == 2
    assert doc["threads"][0] == {"thread_id": "demo/S-1", "state": "finished", "stopped_before_wait": True}
    assert doc["threads"][1]["thread_id"] == "demo/S-2" and doc["threads"][1]["state"] == "paused"
    # the other stays running: the timeout ends the wait
    clocked(monkeypatch, Polls())
    code, doc, err = cli(repo, None, "wait", "--any", "--skip-stopped", "demo/S-3", "demo/S-4", "--timeout", "5")
    assert code == ExitCode.WAIT_TIMEOUT and doc["reason"] == "timeout" and doc["state"] == "running", err
    # none was running: every named thread counts, the first poll ends the wait with the first thread's code
    polls = Polls()
    clocked(monkeypatch, polls)
    code, doc, err = cli(repo, None, "wait", "--any", "--skip-stopped", "demo/S-5", "demo/S-6", "--timeout", "5")
    assert code == 0 and doc["thread_id"] == "demo/S-5" and polls.n == 0, err
    assert [t.get("stopped_before_wait") for t in doc["threads"]] == [True, True]
    after = (hash_tree(root), hash_tree(home))
    assert after == before
    kept[3]()


def test_wait_refuses_names_that_select_no_thread_wtv_ac7(
        repo: Path, kept: list[Callable[[], None]], monkeypatch: pytest.MonkeyPatch) -> None:
    # WTV-AC7 (WTV-B11, WTV-B4)
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "G-1")[0] == ExitCode.PAUSED
    assert cli(repo, pausing(), "run", "demo", "notes", "--task-id", "G-2")[0] == ExitCode.PAUSED
    calls: list[str] = []
    for name in ("wait", "wait_any"):
        def f(*a: Any, _n: str = name, **k: Any) -> Any:
            calls.append(_n)
            raise AssertionError(_n)
        monkeypatch.setattr(st, name, f)
    for argv in (("wait", "demo/nope", "--timeout", "5"), ("wait", "--any", "demo/G-1", "demo/nope", "--timeout", "5"),
                 ("wait", "demo", "--timeout", "5")):
        code, doc, err = cli(repo, None, *argv)
        assert code == ExitCode.USAGE and doc is None and err, argv
    assert calls == []
    monkeypatch.undo()
    # threads that all ended end the wait at its first poll with the first named exit code and every document
    kept[0]()
    kept[1]()
    code, doc, err = cli(repo, None, "wait", "--any", "demo/G-2", "demo/G-1", "--timeout", "5")
    assert code == ExitCode.PAUSED and doc["thread_id"] == "demo/G-2", err
    assert [t["stopped_before_wait"] for t in doc["threads"]] == [True, True]
    assert [s["thread_id"] for s in doc["stops"]] == ["demo/G-2", "demo/G-1"]
