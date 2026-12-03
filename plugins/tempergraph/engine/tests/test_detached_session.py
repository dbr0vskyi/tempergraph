"""A real detached process outlives the command that started it and the command's session (DTR-AC1, DTR-B1, DTR-B2).

One real process, no stand-in executor, offline: the workflow is a package of script units that need no model, entered
in the registry of the test home like any installed package. Its slow unit gives the command time to return first.
"""

from __future__ import annotations

import contextlib
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

from tempergraph.package import registry
from tempergraph.store.layout import state_root_path

from .fixtures.packages import package_parts, write
from .fixtures.subworkflows import home_dir

NAME = "slowflow"
MARK_VAR = "TG_TEST_SLOW_MARK"
DECLARATION = '''
import os
import time
from pathlib import Path

from tempergraph.api import Gate, Routing, Script, Wait, Workflow


def slow(ctx):
    time.sleep(4)
    Path(os.environ["TG_TEST_SLOW_MARK"]).write_text("done")
    return {}


def signed(value):
    return value in ("yes", "no")


def workflow():
    units = {}
    order = []
    if os.environ.get("TG_TEST_SLOW_GATED") == "1":
        units["signoff"] = Wait(event="approved", check=signed)
        order.append("signoff")
    units["work"] = Script(call=slow, gate=Gate(), summary="A slow script unit")
    order.append("work")
    return Workflow(order=order, units=units, routing=Routing(description="A slow script workflow"),
                    issue_repository="acme/fixture")
'''


def install(parent: Path) -> None:
    root = parent / NAME
    write(root, ".claude-plugin/plugin.json", {"name": f"{NAME}-tgraph", "version": "0.1.0", "description": "Slow",
                                               "author": {"name": "Example Owner"}, "license": "MIT",
                                               "dependencies": ["tempergraph"]})
    write(root, "tempergraph.json", {"schema_version": 1, "name": NAME, "entry": f"{NAME}:workflow",
                                     "workflow_api": 1, "docs": "provisional"})
    write(root, f"workflow/{NAME}/__init__.py", DECLARATION)
    package_parts(root, NAME, outcome={"schema_version": 1, "revision": 1, "statement": "Done.", "deliverables": [],
                                       "intermediate": {"work": {"statement": "work done", "criteria": []}},
                                       "final": [{"id": "done", "text": "The script ran", "verified_by": "none",
                                                  "verifier": {"reason": "a script unit, no model"}}]})
    registry.write_entries([{"name": NAME, "kind": "local", "path": str(root), "version": "0.1.0"}], home_dir())


def tg(repo: Path, env: dict[str, str], *argv: str, session: bool = False, timeout: float = 120) -> tuple[int, str, subprocess.Popen[str]]:
    child = subprocess.Popen([sys.executable, "-m", "tempergraph", *argv], cwd=repo, env=env, text=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             start_new_session=session)
    out, err = child.communicate(timeout=timeout)
    return child.returncode, out + err, child


def end_session(child: subprocess.Popen[str]) -> None:
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(child.pid, signal.SIGKILL)


def status_state(repo: Path, env: dict[str, str]) -> str:
    code, text, _ = tg(repo, env, "status", f"{NAME}/T-1")
    assert code == 0, text
    return str(json.loads(text[text.index("{"):text.rindex("}") + 1])["threads"][0]["state"])


def test_a_detached_run_finishes_after_its_caller_is_killed_DTR_AC1(repo: Path, tmp_path: Path) -> None:  # DTR-AC1
    install(tmp_path / "pkgs")
    mark = tmp_path / "mark"
    env = {**os.environ, MARK_VAR: str(mark)}
    code, text, child = tg(repo, env, "run", NAME, "go", "--task-id", "T-1", "--detach", session=True)
    end_session(child)  # the command's session and process group end
    assert code == 0, text
    assert not mark.exists()  # the first unit was still in progress when the command returned
    code, text, _ = tg(repo, env, "wait", f"{NAME}/T-1", "--timeout", "90")
    assert code == 0, text
    assert mark.read_text() == "done"
    assert status_state(repo, env) == "finished"


def test_two_detached_starts_of_one_new_thread_race_for_it_DTR_AC4(repo: Path, tmp_path: Path) -> None:  # DTR-AC4, DTR-B5
    """Two real commands started together: one reports the run, the other is refused with exit 2, and what the loser's
    process printed reaches only its own command, never the winner's `process.log`."""
    install(tmp_path / "pkgs")
    mark = tmp_path / "mark"
    env = {**os.environ, MARK_VAR: str(mark)}
    argv = [sys.executable, "-m", "tempergraph", "run", NAME, "go", "--task-id", "T-1", "--detach"]
    kids = [subprocess.Popen(argv, cwd=repo, env=env, text=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, start_new_session=True) for _ in range(2)]
    outs = [kid.communicate(timeout=120) for kid in kids]
    codes = [kid.returncode for kid in kids]
    assert sorted(codes) == [0, 2], outs
    loser = outs[codes.index(2)]
    code, text, _ = tg(repo, env, "wait", f"{NAME}/T-1", "--timeout", "90")
    assert code == 0, text
    state = state_root_path(repo)
    log = (state / "runs" / NAME / "T-1" / "process.log").read_text()
    refusal = (loser[0] + loser[1]).strip()
    assert refusal and refusal not in log
    assert not list((state / "tickets").glob("*"))  # each process removed its ticket and its result


def test_a_detached_resume_finishes_after_its_caller_is_killed_DTR_AC1(repo: Path, tmp_path: Path) -> None:  # DTR-AC1
    install(tmp_path / "pkgs")
    mark = tmp_path / "mark"
    env = {**os.environ, MARK_VAR: str(mark), "TG_TEST_SLOW_GATED": "1"}
    code, text, child = tg(repo, env, "run", NAME, "go", "--task-id", "T-1", "--detach", session=True)
    end_session(child)
    assert code == 0, text
    code, text, _ = tg(repo, env, "wait", f"{NAME}/T-1", "--timeout", "90")
    assert code == 3, text  # paused at the sign-off
    code, text, child = tg(repo, env, "resume", NAME, "T-1", "--decision", "event:approved=yes", "--reason", "request",
                           "--detach", session=True)
    end_session(child)
    assert code == 0, text
    assert not mark.exists()
    code, text, _ = tg(repo, env, "wait", f"{NAME}/T-1", "--timeout", "90")
    assert code == 0, text
    assert mark.read_text() == "done"
    assert status_state(repo, env) == "finished"
