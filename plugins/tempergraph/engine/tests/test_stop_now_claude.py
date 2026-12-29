"""A `now` stop ends a real Claude session over the stand-in CLI; the run exits 4 and a resume runs the attempt
again under its number (RCT-B2, RCT-B11, RCT-B12, RCT-AC15). No scripted executor fakes the partial result."""

from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import WorkflowSpec
from tempergraph.durability.control import NotLive, request_stop
from tempergraph.executors.binding import BindingTable
from tempergraph.executors.claude import ClaudeExecutor
from tempergraph.executors.registry import Registry
from tempergraph.run.runner import RunSettings, resume, start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures import streams as S
from .fixtures.workflows import crit, draft_check, named

NO_SLEEP = RunSettings(sleep=lambda s: None)
BOUND_S = 15.0


@pytest.fixture(autouse=True)
def _judge_reach_recorded(monkeypatch: pytest.MonkeyPatch) -> None:
    """The run is in place and gated by a judge on the real Claude executor, so the engine's table must list a
    version the live judge-reach check passed on (SSN-B18, GRD-B17); the shipped table lists none until the owner's run."""
    monkeypatch.setattr("tempergraph.executor_compat.judge_reach_recorded", lambda executor: ["standin"])


def one_step() -> WorkflowSpec:
    units = {"draft": Step(prompt="Write the notes for {request}", tools=["read"],
                           gate=Gate(check=draft_check, judge=Judge(stance="Verify."), criteria=[crit("c-file")]))}
    return named(Workflow(order=["draft"], units=units, issue_repository="acme/notes",
                          routing=Routing(description="Draft notes")))


def registry() -> Registry:
    r = Registry()
    r.register(ClaudeExecutor(bindings=BindingTable(), grace_s=1.0))
    return r


def log_records(repo: Path) -> list[dict[str, Any]]:
    path = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_rct_ac15_now_ends_a_real_claude_session_and_resume_reuses_the_attempt(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # RCT-AC15 (AC 3 of the task b253)
    pid_file = tmp_path / "cli.pid"
    scenario = S.fake_claude(tmp_path, monkeypatch, {"lines": [S.init()], "hang": 60, "grandchild": str(pid_file)})
    seen: dict[str, float] = {}

    def stopper() -> None:
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            if any(r["kind"] == "attempt_start" for r in log_records(repo)) and pid_file.exists():
                time.sleep(0.5)  # the session is open and has printed its init line
                try:
                    seen["at"] = time.monotonic()
                    request_stop(state_root_path(repo), "demo", "T-1", "now")
                except NotLive:
                    time.sleep(0.05)
                    continue
                return
            time.sleep(0.05)

    t = threading.Thread(target=stopper, daemon=True)
    t.start()
    out = start(one_step(), "T-1", {"request": "x"}, repo, registry(), NO_SLEEP)
    t.join(5)
    assert "at" in seen, ("the session never opened", out.message, out.reason)
    assert out.exit_code is ExitCode.STOPPED, out.message
    assert out.reason == "stopped_by_request"
    assert time.monotonic() - seen["at"] < BOUND_S
    recs = log_records(repo)
    assert not [r for r in recs if r["kind"] == "gate"]
    assert not [r for r in recs if r["kind"] == "check"]
    starts = [r["session_key"] for r in recs if r["kind"] == "attempt_start"]
    assert starts == ["draft.1.step"]  # no retry session
    deadline = time.monotonic() + BOUND_S
    child = int(pid_file.read_text())
    while alive(child) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert not alive(child), "the CLI's process tree is still alive"

    S.set_scenario(scenario, {"lines": [S.init(), S.text("done"), S.result("done")]})
    resume(one_step(), "T-1", repo, registry(), settings=NO_SLEEP)
    recs = log_records(repo)
    starts = [r["session_key"] for r in recs if r["kind"] == "attempt_start"]
    assert starts[:2] == ["draft.1.step", "draft.1.step"], starts  # the attempt runs again under its number
    assert not [k for k in starts if k.endswith(".retry")]
    runs = [r for r in recs if r["kind"] == "agent_run" and r["session_key"] == "draft.1.step"]
    assert runs[-1]["ok"], runs[-1]  # the resumed session finished
