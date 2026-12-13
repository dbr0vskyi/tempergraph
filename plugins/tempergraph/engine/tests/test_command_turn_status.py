"""A wait for the machine's turn on the status row, `wait` and `why` (DUR-B21, STD-B24; DUR-AC21, STD-AC16)."""

from __future__ import annotations

import contextlib
import hashlib
import json
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.durability import status as st
from tempergraph.durability.lock import RunLock
from tempergraph.executors.standins import standin
from tempergraph.observe import detail, stop_document
from tempergraph.store.layout import lock_path, run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_run import DRAFT, REVIEW, go, judge

T1, T2, T3 = "2026-12-01T10:00:00Z", "2026-12-01T10:00:05Z", "2026-12-01T10:00:09Z"


def finished(repo: Path) -> Path:
    assert go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])).exit_code == 0
    return run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"


def append(log: Path, *recs: dict[str, Any]) -> None:
    last = max(json.loads(ln).get("seq", 0) for ln in log.read_text().splitlines() if ln.strip())
    with log.open("a", encoding="utf-8") as f:
        for i, r in enumerate(recs, 1):
            f.write(json.dumps({"seq": last + i, "thread_id": "demo/T-1", "segment": 1, **r}) + "\n")
    return None


def waiting(seq_ts: str, prefix: str, cwd: str | None = "sub") -> dict[str, Any]:
    return {"kind": "turn_wait", "ts": seq_ts, "state": "waiting", "prefix": prefix, "cwd": cwd, "at_base": False}


@contextlib.contextmanager
def alive(repo: Path) -> Iterator[None]:
    lock = RunLock(lock_path(state_root_path(repo), "demo", "T-1"))
    lock.acquire()
    try:
        yield
    finally:
        lock.release()


def row(repo: Path) -> dict[str, Any]:
    return st.row(state_root_path(repo), two_step(), "demo/T-1")


def hashes(root: Path) -> dict[str, str]:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


def last_seq(log: Path) -> int:
    return max(json.loads(ln).get("seq", 0) for ln in log.read_text().splitlines() if ln.strip())


def test_dur_ac21_status_row_of_a_running_thread_holds_its_open_wait(repo: Path) -> None:  # DUR-AC21
    log = finished(repo)
    append(log, waiting(T1, "make test"))
    with alive(repo):
        r = row(repo)
    assert r["state"] == "running"
    assert r["turn_wait"] == {"prefix": "make test", "cwd": "sub", "since": T1}


def test_dur_ac21_the_oldest_open_wait_is_shown_when_two_are_open(repo: Path) -> None:  # DUR-AC21
    log = finished(repo)
    append(log, waiting(T1, "make test"), waiting(T2, "pytest", None))
    with alive(repo):
        assert row(repo)["turn_wait"]["since"] == T1 and row(repo)["turn_wait"]["prefix"] == "make test"


def test_dur_ac21_an_ended_wait_is_not_shown_and_the_next_open_one_is(repo: Path) -> None:  # DUR-AC21
    log = finished(repo)
    base = last_seq(log)
    append(log, waiting(T1, "make test"), waiting(T2, "pytest", None),
           {"kind": "turn_wait", "ts": T3, "state": "taken", "waited_s": 8.0, "waiting_seq": base + 1})
    with alive(repo):
        assert row(repo)["turn_wait"] == {"prefix": "pytest", "cwd": None, "since": T2}
    append(log, {"kind": "turn_wait", "ts": T3, "state": "spent", "waited_s": 4.0, "waiting_seq": base + 2})
    with alive(repo):
        assert "turn_wait" not in row(repo)


def test_dur_ac21_a_thread_that_never_waited_and_a_lost_runner_hold_none(repo: Path) -> None:  # DUR-AC21
    log = finished(repo)
    with alive(repo):
        assert "turn_wait" not in row(repo)
    append(log, waiting(T1, "make test"))  # the runner is lost during the wait: its lock is free
    r = row(repo)
    assert r["state"] != "running" and "turn_wait" not in r


def test_dur_ac21_a_resumed_thread_with_an_old_open_wait_shows_none(repo: Path) -> None:  # DUR-AC21, STD-AC16
    log = finished(repo)
    append(log, waiting(T1, "make test"))  # the runner was lost during the wait, then the thread was resumed
    append(log, {"kind": "run_started", "ts": T2})
    root = state_root_path(repo)
    with alive(repo):
        r = row(repo)
        model = stop_document.fit(stop_document.build(root, two_step(), "demo/T-1"))
        out = st.wait(root, two_step(), "demo/T-1", 5, clock=iter(float(i) for i in range(100)).__next__,
                      sleep=lambda _s: None)
    assert r["state"] == "running" and "turn_wait" not in r
    assert "turn_wait" not in model and "waits" not in stop_document.to_text(model)
    assert out.exit_code == 124 and "turn_wait" not in out.row
    append(log, waiting(T3, "pytest", None))  # a wait of the resumed runner is shown again
    with alive(repo):
        assert row(repo)["turn_wait"] == {"prefix": "pytest", "cwd": None, "since": T3}


def test_dur_ac21_wait_that_times_out_returns_the_same_turn_wait(repo: Path) -> None:  # DUR-AC21
    log = finished(repo)
    append(log, waiting(T1, "make test"))
    ticks = iter(range(0, 100))
    with alive(repo):
        out = st.wait(state_root_path(repo), two_step(), "demo/T-1", 5, clock=lambda: float(next(ticks)),
                      sleep=lambda _s: None)
    assert out.exit_code == 124 and out.reason == "timeout"
    assert out.row["turn_wait"] == {"prefix": "make test", "cwd": "sub", "since": T1}


def test_std_ac16_why_of_a_running_thread_says_it_waits_and_json_adds_the_same_key(repo: Path) -> None:  # STD-AC16
    log = finished(repo)
    append(log, waiting(T1, "make test"))
    root = state_root_path(repo)
    before = hashes(root)
    with alive(repo):
        shown = row(repo)["turn_wait"]
        model = stop_document.fit(stop_document.build(root, two_step(), "demo/T-1"))
    text = stop_document.to_text(model)
    assert len(text.splitlines()) == 1 and "make test" in text and T1 in text and "waits" in text
    assert json.loads(stop_document.to_json(model))["turn_wait"] == shown
    assert hashes(root) == before


def test_std_ac16_a_running_thread_that_waits_for_no_turn_gets_neither(repo: Path) -> None:  # STD-AC16
    finished(repo)
    with alive(repo):
        model = stop_document.fit(stop_document.build(state_root_path(repo), two_step(), "demo/T-1"))
    assert "turn_wait" not in model and "waits" not in stop_document.to_text(model)
    assert "turn_wait" not in json.loads(stop_document.to_json(model))


def _turn_file(home: Path, repo: Path, pid: int | None) -> Path:
    """A turn file whose run lives (the lock of demo/T-1) and whose only token names `pid` (None: no `procs`)."""
    d = home / "locks" / "command-turn"
    d.mkdir(parents=True, exist_ok=True)
    doc: dict[str, Any] = {"thread": "demo/T-1", "run_lock": str(lock_path(state_root_path(repo), "demo", "T-1")),
                           "token": "t1", "tokens": ["t1"]}
    if pid is not None:
        doc["procs"] = {"t1": {"pid": pid, "start": None}}
    f = d / "turn.json"
    f.write_text(json.dumps(doc), encoding="utf-8")
    return f


def _ended_pid() -> int:
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def test_dur_ac22_status_row_says_the_holder_holds_the_turn_with_no_live_command(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DUR-AC22
    home = tmp_path / "home"
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(home))
    log = finished(repo)
    root = state_root_path(repo)
    append(log, waiting(T1, "make test"))
    wait_seq = last_seq(log)
    with alive(repo):
        assert "holder_no_live_command" not in row(repo)["turn_wait"]  # no turn file: nothing added
        f = _turn_file(home, repo, _ended_pid())
        before = hashes(home) | hashes(root)
        r = row(repo)
        shown = detail.detail(root, two_step(), "demo/T-1")
        assert hashes(home) | hashes(root) == before  # nothing is written
        assert r["turn_wait"] == {"prefix": "make test", "cwd": "sub", "since": T1, "holder_no_live_command": True}
        assert shown is not None and shown["run"]["turn_wait"]["holder_no_live_command"] is True
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            _turn_file(home, repo, child.pid)
            assert "holder_no_live_command" not in row(repo)["turn_wait"]
        finally:
            child.kill()
            child.wait()
        f.write_text("{not json", encoding="utf-8")
        assert "holder_no_live_command" not in row(repo)["turn_wait"]
    append(log, {"kind": "turn_wait", "ts": T3, "state": "spent", "waited_s": 1.0, "waiting_seq": wait_seq})
    _turn_file(home, repo, _ended_pid())
    with alive(repo):
        assert "turn_wait" not in row(repo)  # no open wait: no key


def test_std_ac16_why_json_holds_holder_no_live_command_and_its_text_line_is_unchanged() -> None:  # STD-AC16
    now = datetime(2026, 12, 1, 10, 1, tzinfo=UTC)
    wait = {"prefix": "make test", "cwd": "sub", "since": T1}
    plain = stop_document.assemble(Path("."), two_step(), "demo/T-1", {"state": "running", "turn_wait": wait},
                                   None, None, now)  # type: ignore[arg-type]
    flagged = stop_document.assemble(Path("."), two_step(), "demo/T-1",
                                     {"state": "running", "turn_wait": {**wait, "holder_no_live_command": True}},
                                     None, None, now)  # type: ignore[arg-type]
    assert "holder_no_live_command" not in plain["turn_wait"]
    assert flagged["turn_wait"]["holder_no_live_command"] is True
    assert json.loads(stop_document.to_json(flagged))["turn_wait"]["holder_no_live_command"] is True
    assert stop_document.to_text(flagged) == stop_document.to_text(plain)
