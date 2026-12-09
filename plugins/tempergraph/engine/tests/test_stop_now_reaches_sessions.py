"""A `now` stop reaches every launch the run makes: step, judge and the gate's check worker (RCT-B2, RCT-AC13)."""

from __future__ import annotations

import json
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.durability.control import NotLive, request_stop
from tempergraph.executors.standins import DECLARED
from tempergraph.run.runner import RunSettings, start
from tempergraph.store.layout import run_dir, state_root_path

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


def kinds(repo: Path) -> list[dict[str, Any]]:
    path = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    out: list[dict[str, Any]] = []
    for line in path.read_text().splitlines() if path.exists() else []:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def stop_when(repo: Path, pid_file: Callable[[], Path | None], mode: Literal["now", "drain"] = "now",
              watch: bool = False) -> tuple[threading.Thread, dict[str, Any]]:
    """A thread that writes a request once the pid file holds the process and group of the open launch. With `watch`
    it then reads the log: when a `stop_requested` record shows (`recorded_after`), and what the log and the process
    group held 2 s after the request (`at_2s`)."""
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
                    request_stop(state_root_path(repo), "demo", "T-1", mode)
                except NotLive:
                    time.sleep(0.05)
                    continue
                while watch and time.monotonic() - seen["requested"] < 2.0:
                    if "recorded_after" not in seen and any(r["kind"] == "stop_requested" for r in kinds(repo)):
                        seen["recorded_after"] = time.monotonic() - seen["requested"]
                    time.sleep(0.05)
                if watch:
                    seen["at_2s"] = {"records": [r["kind"] for r in kinds(repo)], "alive": alive(seen["pgid"])}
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
    # RCT-AC13
    ex = executor(tmp_path / "pids", hang_step=True, steps=[writes_notes], judges=[judge()])
    t, seen = stop_when(repo, lambda: tmp_path / "pids" / "draft.1.step.pid.json")
    start(two_step(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    t.join(5)
    assert_group_ended(seen)
    assert time.monotonic() - seen["requested"] < BOUND_S


def test_rct_ac13_now_ends_the_open_judge_session(repo: Path, tmp_path: Path) -> None:
    # RCT-AC13
    ex = executor(tmp_path / "pids", hang_judge=True, steps=[writes_notes], judges=[judge()])
    t, seen = stop_when(repo, lambda: next((tmp_path / "pids").glob("draft.1.judge*.pid.json"), None)
                        if (tmp_path / "pids").exists() else None)
    start(two_step(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    t.join(5)
    assert_group_ended(seen)
    assert time.monotonic() - seen["requested"] < BOUND_S


def test_rct_ac13_now_ends_the_check_worker(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # RCT-AC13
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


def test_rct_ac16_now_in_a_judge_session_leaves_no_judgement(repo: Path, tmp_path: Path) -> None:
    # RCT-AC16
    ex = executor(tmp_path / "pids", hang_judge=True, steps=[writes_notes], judges=[judge()])
    t, seen = stop_when(repo, lambda: next((tmp_path / "pids").glob("draft.1.judge*.pid.json"), None)
                        if (tmp_path / "pids").exists() else None)
    out = start(two_step(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    t.join(5)
    assert "pgid" in seen, "no judge session opened"
    assert out.exit_code is ExitCode.STOPPED, out.message
    assert out.reason == "stopped_by_request"
    recs = kinds(repo)
    assert not [r for r in recs if r["kind"] in ("judgement", "gate", "judge_reask")], [r["kind"] for r in recs]
    judge_starts = [r["session_key"] for r in recs if r["kind"] == "attempt_start" and ".judge" in r["session_key"]]
    assert len(judge_starts) == 1, judge_starts  # no re-ask session starts


def test_rct_ac16_now_in_the_check_worker_leaves_no_check_record(repo: Path, tmp_path: Path,
                                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    # RCT-AC16
    pid_file = tmp_path / "check.pid"
    monkeypatch.setenv(CHECK_PID_VAR, str(pid_file))
    ex = executor(repo / "unused", steps=[writes_notes], judges=[judge()])
    t, seen = stop_when(repo, lambda: pid_file)
    out = start(hanging_check_workflow(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    t.join(5)
    assert "pgid" in seen, "the check worker never opened"
    assert out.exit_code is ExitCode.STOPPED, out.message
    assert out.reason == "stopped_by_request"
    recs = kinds(repo)
    assert not [r for r in recs if r["kind"] in ("check", "gate")], [r["kind"] for r in recs]


def test_rct_ac14_a_now_request_is_recorded_when_taken(repo: Path, tmp_path: Path) -> None:
    # RCT-AC14
    ex = executor(tmp_path / "pids", hang_step=True, steps=[writes_notes], judges=[judge()])
    t, seen = stop_when(repo, lambda: tmp_path / "pids" / "draft.1.step.pid.json", watch=True)
    start(two_step(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    t.join(10)
    assert "recorded_after" in seen, "no stop_requested record"
    assert seen["recorded_after"] < 2.0  # RCT-B7: when the engine takes the file, not at the next boundary
    taken = [r for r in kinds(repo) if r["kind"] == "stop_requested"]
    assert len(taken) == 1 and taken[0]["mode"] == "now"


def test_rct_ac14_a_drain_request_is_recorded_as_the_run_stops(repo: Path, tmp_path: Path) -> None:
    # RCT-AC14
    ex = executor(tmp_path / "pids", hang_step=True, sleep_s=4.0, steps=[writes_notes], judges=[judge()])
    t, seen = stop_when(repo, lambda: tmp_path / "pids" / "draft.1.step.pid.json", mode="drain", watch=True)
    out = start(two_step(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    t.join(10)
    assert "at_2s" in seen
    assert "stop_requested" not in seen["at_2s"]["records"]  # a drain keeps its record for the boundary
    assert out.exit_code is ExitCode.STOPPED and out.reason == "stopped_by_request"
    recs = kinds(repo)
    taken = [i for i, r in enumerate(recs) if r["kind"] == "stop_requested"]
    assert len(taken) == 1 and recs[taken[0]]["mode"] == "drain"
    ended = max(i for i, r in enumerate(recs) if r["kind"] == "agent_run")
    assert taken[0] > ended  # written as the run stops, after the open session ended
    assert not [r for r in recs[taken[0]:] if r["kind"] == "attempt_start"]


def test_rct_ac1_a_drain_request_ends_no_session(repo: Path, tmp_path: Path) -> None:
    # RCT-AC1
    ex = executor(tmp_path / "pids", hang_step=True, sleep_s=4.0, steps=[writes_notes], judges=[judge()])
    t, seen = stop_when(repo, lambda: tmp_path / "pids" / "draft.1.step.pid.json", mode="drain", watch=True)
    out = start(two_step(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    t.join(10)
    assert seen["at_2s"]["alive"], "a drain request ended the open session"
    runs = [r for r in kinds(repo) if r["kind"] == "agent_run"]
    assert runs and not runs[0].get("timed_out") and runs[0]["ok"]  # the session ran to its own end
    assert out.exit_code is ExitCode.STOPPED
