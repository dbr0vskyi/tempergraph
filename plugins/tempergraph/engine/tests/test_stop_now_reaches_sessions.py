"""A `now` stop reaches every launch the run makes: step, judge and the gate's check worker (RCT-B2, RCT-AC13)."""

from __future__ import annotations

import json
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.durability.control import NotLive, request_stop
from tempergraph.executors.standins import DECLARED
from tempergraph.run.runner import RunSettings, start
from tempergraph.store.layout import state_root_path

from .fixtures.launching import CHECK_PID_VAR, LaunchingExecutor, hanging_check_workflow
from .fixtures.workflows import two_step
from .test_run import DRAFT, judge, registry

NO_SLEEP = RunSettings(sleep=lambda s: None)
BOUND_S = 15.0


def executor(out: Path, **kw: Any) -> LaunchingExecutor:
    return LaunchingExecutor(caps=DECLARED["claude"], out_dir=out, **kw)


def writes_notes(req: SessionRequest) -> SessionResult:
    (req.workdir / "notes.md").write_text("notes")
    return DRAFT


def alive(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def stop_when(repo: Path, pid_file: Callable[[], Path | None]) -> tuple[threading.Thread, dict[str, Any]]:
    """A thread that writes a `now` request once the pid file holds the process and group of the open launch."""
    seen: dict[str, Any] = {}

    def run() -> None:
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            p = pid_file()
            if p is not None and p.exists():
                try:
                    seen.update(json.loads(p.read_text()))
                except ValueError:
                    time.sleep(0.05)
                    continue
                try:
                    seen["requested"] = time.monotonic()
                    request_stop(state_root_path(repo), "demo", "T-1", "now")
                except NotLive:
                    time.sleep(0.05)
                    continue
                return
            time.sleep(0.05)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t, seen


def assert_group_ended(seen: dict[str, Any]) -> None:
    assert "pgid" in seen, "no launch opened"
    while alive(seen["pgid"]) and time.monotonic() - seen["requested"] < BOUND_S:
        time.sleep(0.1)
    assert not alive(seen["pgid"]), f"process group {seen['pgid']} still alive {BOUND_S} s after the request"


def test_rct_ac13_now_ends_the_open_step_session(repo: Path, tmp_path: Path) -> None:
    ex = executor(tmp_path / "pids", hang_step=True, steps=[writes_notes], judges=[judge()])
    t, seen = stop_when(repo, lambda: tmp_path / "pids" / "draft.1.step.pid.json")
    start(two_step(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    t.join(5)
    assert_group_ended(seen)
    assert time.monotonic() - seen["requested"] < BOUND_S


def test_rct_ac13_now_ends_the_open_judge_session(repo: Path, tmp_path: Path) -> None:
    ex = executor(tmp_path / "pids", hang_judge=True, steps=[writes_notes], judges=[judge()])
    t, seen = stop_when(repo, lambda: next((tmp_path / "pids").glob("draft.1.judge*.pid.json"), None)
                        if (tmp_path / "pids").exists() else None)
    start(two_step(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    t.join(5)
    assert_group_ended(seen)
    assert time.monotonic() - seen["requested"] < BOUND_S


def test_rct_ac13_now_ends_the_check_worker(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pid_file = tmp_path / "check.pid"
    monkeypatch.setenv(CHECK_PID_VAR, str(pid_file))
    def step(req: SessionRequest) -> SessionResult:
        (req.workdir / "notes.md").write_text("notes")
        return DRAFT

    ex = executor(repo / "unused", steps=[step], judges=[judge()])
    t, seen = stop_when(repo, lambda: pid_file)
    start(hanging_check_workflow(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    t.join(5)
    assert_group_ended(seen)
    assert time.monotonic() - seen["requested"] < BOUND_S
