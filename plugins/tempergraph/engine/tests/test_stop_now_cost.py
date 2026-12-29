"""The cost of a session a `now` stop ended stays in the thread, the `run_exit` record and the ledger row, and a
resume counts it once beside the session that replaces it (OBS-B20, OBS-B10, OBS-AC7). Real Claude executor over the
stand-in CLI."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import WorkflowSpec
from tempergraph.durability.control import NotLive, request_stop
from tempergraph.durability.status import _read as read_thread
from tempergraph.executors.binding import BindingTable
from tempergraph.executors.claude import ClaudeExecutor
from tempergraph.executors.registry import Registry
from tempergraph.run.runner import RunSettings, ledger_rows, resume, start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures import streams as S
from .fixtures.workflows import crit, draft_check, named

NO_SLEEP = RunSettings(sleep=lambda s: None)
BOUND_S = 30.0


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


def stop_when_open(repo: Path, pid_file: Path) -> tuple[threading.Thread, dict[str, float]]:
    seen: dict[str, float] = {}

    def stopper() -> None:
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            if any(r["kind"] == "attempt_start" for r in log_records(repo)) and pid_file.exists():
                time.sleep(0.7)  # the session has printed its lines
                try:
                    request_stop(state_root_path(repo), "demo", "T-1", "now")
                except NotLive:
                    time.sleep(0.05)
                    continue
                seen["at"] = time.monotonic()
                return
            time.sleep(0.05)

    t = threading.Thread(target=stopper, daemon=True)
    t.start()
    return t, seen


def thread_cost(repo: Path) -> dict[str, Any]:
    snap, _ = read_thread(state_root_path(repo), one_step(), "demo/T-1")
    return dict((snap.values.get("run") or {}).get("cost") or {})


def exit_cost(repo: Path) -> dict[str, Any]:
    return [r for r in log_records(repo) if r["kind"] == "run_exit"][-1]["cost"]


def segment_cost(repo: Path) -> dict[str, Any]:
    rows = [r for r in ledger_rows(state_root_path(repo)) if r.get("kind") == "run_segment"]
    return dict(rows[-1]["cost"])


def stopped_run(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, scenario: dict[str, Any]) -> Path:
    pid_file = tmp_path / "cli.pid"
    path = S.fake_claude(tmp_path, monkeypatch, {**scenario, "grandchild": str(pid_file)})
    t, seen = stop_when_open(repo, pid_file)
    out = start(one_step(), "T-1", {"request": "x"}, repo, registry(), NO_SLEEP)
    t.join(5)
    assert "at" in seen, ("the session never opened", out.message, out.reason)
    assert out.exit_code is ExitCode.STOPPED, out.message
    assert out.reason == "stopped_by_request"
    assert time.monotonic() - seen["at"] < BOUND_S
    return path


def test_obs_ac7_an_ended_session_with_usage_is_in_the_thread_cost(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # OBS-AC7
    stopped_run(repo, tmp_path, monkeypatch,
                {"lines": [S.init()], "stuck_result": S.result("partial", cost=0.30), "hang": 60})
    for cost in (thread_cost(repo), exit_cost(repo), segment_cost(repo)):
        assert cost["reported"] == pytest.approx(0.30), cost
        assert cost["counters"]["sessions"] == 1, cost
        assert not cost["incomplete"], cost


def test_obs_ac7_an_ended_session_with_no_usage_reads_incomplete(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # OBS-AC7
    stopped_run(repo, tmp_path, monkeypatch, {"lines": [S.init()], "hang": 60})
    for cost in (thread_cost(repo), exit_cost(repo), segment_cost(repo)):
        assert cost["incomplete"] is True, cost  # unmeasured, never 0
        assert cost["counters"]["sessions"] == 1, cost
        assert cost["counters"]["unmeasured"] == 1, cost


def test_obs_ac7_after_a_resume_the_cost_holds_both_sessions_once(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # OBS-AC7
    scenario = stopped_run(repo, tmp_path, monkeypatch,
                           {"lines": [S.init()], "stuck_result": S.result("partial", cost=0.30), "hang": 60})
    S.set_scenario(scenario, {"lines": [S.init(), S.text("done"), S.result("done", cost=0.12)]})
    resume(one_step(), "T-1", repo, registry(), settings=NO_SLEEP)
    cost = thread_cost(repo)
    later = cost["counters"]["sessions"] - 1  # the sessions that ran after the stop
    assert later >= 1, cost
    assert cost["reported"] == pytest.approx(0.30 + 0.12 * later), cost  # the ended session is counted once
    assert exit_cost(repo)["reported"] == pytest.approx(cost["reported"])
