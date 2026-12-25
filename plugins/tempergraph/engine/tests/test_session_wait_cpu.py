"""Waiting on one session costs the engine's process little processor time (EXI-B31)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import SessionRequest
from tempergraph.executors.claude import parse_line
from tempergraph.executors.launcher import LaunchSpec, launch
from tempergraph.run.log import RunLog, session_sink

from .fixtures import streams as S

WAIT_S = 20
SILENT: list[Any] = [{"sleep": WAIT_S}]
CHATTY: list[Any] = [line for _ in range(WAIT_S * 10) for line in (S.text("still working"), {"sleep": 0.1})]


@pytest.mark.parametrize("middle", [SILENT, CHATTY], ids=["silent", "a-line-every-100ms"])
def test_waiting_on_a_session_costs_a_twentieth_of_the_wait_at_most(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, middle: list[Any]) -> None:  # EXI-AC18
    scenario = tmp_path / "scenario.json"
    scenario.write_text(json.dumps({"lines": [S.init(), *middle, S.result()]}))
    monkeypatch.setenv("STANDIN_SCENARIO", str(scenario))
    log = RunLog(tmp_path / "runs" / "demo" / "T-1" / "run.jsonl")
    log.write("run_started")
    session_dir = log.path.parent / "sessions" / "draft.1.step"
    req = SessionRequest(kind="step", prompt="p", workdir=tmp_path, alias="inherit", session_key="draft.1.step",
                         session_dir=session_dir)
    spec = LaunchSpec(argv=[sys.executable, str(S.STANDIN), "-p"], stdin_payload=b"p", workdir=tmp_path,
                      timeout_s=4 * WAIT_S, session_key=req.session_key, session_dir=session_dir)
    sink = session_sink(log, req, "claude")

    wall, cpu = time.monotonic(), time.process_time()
    out = launch(spec, parse_line, sink)
    sink.close()
    wall, cpu = time.monotonic() - wall, time.process_time() - cpu

    assert out.exit_code == 0 and wall >= WAIT_S
    assert cpu <= wall / 20
