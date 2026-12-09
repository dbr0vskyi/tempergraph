"""Fixtures that start their processes through the launcher, so a `now` stop has a process group to end (RCT-AC13).

`LaunchingExecutor` is a scripted executor whose step or judge session starts a long-sleeping child through
`launch` with the request's stop object; `hanging_check` is a gate check that sleeps in its worker. Each writes the
process id and process group it runs in to a file the test reads.
"""

from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.contracts import EventSink, SessionRequest, SessionResult, ViewSet, WorkflowSpec
from tempergraph.executors.launcher import LaunchSpec, launch
from tempergraph.executors.standins import ScriptedExecutor

from .workflows import crit, named

SLEEP_S = 45.0
GRACE_S = 1.0  # the launcher's grace in these tests, so a graceful end and a kill both fit the 15 s bound
CHECK_PID_VAR = "LAUNCHING_FIXTURE_CHECK_PID"  # where the hanging check writes its process and group
CHILD = (
    "import json, os, sys, time\n"
    "open(sys.argv[1], 'w').write(json.dumps({'pid': os.getpid(), 'pgid': os.getpgid(0)}))\n"
    "time.sleep(float(sys.argv[2]))\n"
)


@dataclass
class LaunchingExecutor(ScriptedExecutor):
    """A scripted executor whose hanging sessions are real processes started through the launcher."""

    out_dir: Path | None = None
    hang_step: bool = False
    hang_judge: bool = False
    sleep_s: float = SLEEP_S

    def run_step(self, req: SessionRequest, sink: EventSink) -> SessionResult:
        if self.hang_step:
            cut = self._launch(req, sink)
            if cut is not None:
                return cut
        return super().run_step(req, sink)

    def run_judge(self, req: SessionRequest, views: ViewSet, sink: EventSink) -> SessionResult:
        if self.hang_judge:
            cut = self._launch(req, sink)
            if cut is not None:
                return cut
        return super().run_judge(req, views, sink)

    def _launch(self, req: SessionRequest, sink: EventSink) -> SessionResult | None:
        assert self.out_dir is not None
        self.out_dir.mkdir(parents=True, exist_ok=True)
        pid_file = self.out_dir / f"{req.session_key}.pid.json"
        spec = LaunchSpec(argv=[sys.executable, "-c", CHILD, str(pid_file), str(self.sleep_s)], stdin_payload=b"",
                          workdir=req.workdir, timeout_s=int(self.sleep_s) + 60, session_key=req.session_key,
                          grace_s=GRACE_S)
        raw = launch(spec, lambda line: [], sink, stop=getattr(req, "stop", None))
        if raw.stop_reason is not None or raw.killed:
            return SessionResult(ok=False, partial=True)
        assert raw.spawn_error is None and raw.exit_code == 0, (raw.spawn_error, raw.exit_code)
        return None  # the child ended by itself: the scripted reply answers


def hanging_check(ctx: Any) -> CheckResult:
    """Record the worker's process and group, then hang."""
    Path(os.environ.get(CHECK_PID_VAR) or Path(ctx.workdir, "check.pid")).write_text(json.dumps({"pid": os.getpid(), "pgid": os.getpgid(0)}))
    time.sleep(SLEEP_S)
    return CheckResult(result="PASS", evidence="woke")


def hanging_check_workflow() -> WorkflowSpec:
    """One step whose gate's check hangs (a model step's gate also needs a judge; it is never reached)."""
    units = {
        "draft": Step(
            prompt="Write the notes for {request} into notes.md", tools=["read", "write"],
            produces={"notes": "file"}, gate=Gate(check=hanging_check, judge=Judge(stance="Verify.", brief="Read notes.md"),
                      criteria=[crit("c-file")])),
    }
    return named(Workflow(order=["draft"], units=units, issue_repository="acme/notes",
                          routing=Routing(description="Draft notes behind a hanging check")))
