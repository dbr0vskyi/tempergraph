"""The checks of `tests/test_command_killed.py` that a check worker imports, and the script their commands run.

A check worker imports a check by its reference after the check's deadline has started, so the time of that import
is taken from the gate's `check_timeout_s`. This module imports the engine's public parts and the standard library
only: on a loaded machine the import stays far inside a limit of a few seconds. No outcome of these checks rests on
a command finishing inside a number of seconds: a command that must be killed holds until it is killed, and a command
that must finish holds until the test releases it and then ends at once.
"""

from __future__ import annotations

import dataclasses
import json
import os
import time
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult
from tempergraph.contracts import CheckFinding

STATE_ENV = "GATE_BACK_STATE"  # the planned results of `tests/test_gate_back.py`, a JSON file
NAPLOG_ENV = "NAPLOG"
NAPPLAN_ENV = "NAPPLAN"

SLOW = "python -m timeit -n 1000000000 pass"  # runs far past any limit of these tests

# `nap.py <name>` reads `nap-<name>.txt`: `hold [exit code]` waits until the test has released the name (a line of the
# file `<NAPLOG>.go`), `<seconds> [exit code]` sleeps. It logs its start and its end to the file NAPLOG names.
NAP = """import os, sys, time
name = sys.argv[1]
log = os.environ.get("NAPLOG")


def note(word):
    if log:
        with open(log, "a") as fh:
            fh.write(name + " " + word + "\\n")


def released():
    try:
        with open(log + ".go") as fh:
            return name in fh.read().split("\\n")
    except OSError:
        return False


note("start")
parts = open("nap-" + name + ".txt").read().split()
if parts[0] == "hold":
    while not released():
        time.sleep(0.02)
else:
    time.sleep(float(parts[0]))
note("end")
sys.exit(int(parts[1]) if len(parts) > 1 else 0)
"""


def release(log: Path, *names: str) -> None:
    """Let each held `nap.py <name>` end: a run of it that starts later ends at once."""
    with open(f"{log}.go", "a", encoding="utf-8") as fh:
        fh.write("".join(f"{n}\n" for n in names))


def kills_then_outlives(ctx: Any) -> CheckResult:
    ctx.run(SLOW, timeout_s=2, reuse=True)
    time.sleep(3600)
    return CheckResult(result="PASS")


def killing_check(ctx: Any) -> CheckResult:
    """The planned check of test_gate_back, which first runs the commands the plan lists under `kill`."""
    path = Path(os.environ[STATE_ENV])
    state = json.loads(path.read_text())
    state["checked"] += 1
    path.write_text(json.dumps(state))
    got = state["plan"][min(state["checked"], len(state["plan"])) - 1]
    if ctx.git is not None and not ctx.git.base:  # a run with no worktree has no base commit: take the head
        ctx.git = dataclasses.replace(ctx.git, base=ctx.git.head)
    for k in got.get("kill", []):
        if k.get("first"):  # a finished run of the same command, stored, for `last_finished_s`
            ctx.run(k["cmd"], timeout_s=20, reuse=True, at_base=k.get("first_at_base", k.get("at_base", False)))
        ctx.run(k["cmd"], timeout_s=1, at_base=k.get("at_base", False))
    return CheckResult(result=got["result"], evidence="evidence", environmental=got.get("environmental", False),
                       findings=[CheckFinding(**f) for f in got["findings"]])


REFUSE_ENV = "REFUSE_PLAN"  # the planned result of `tests/test_refused_check_commands.py`, a JSON file


def refusing_check(ctx: Any) -> CheckResult:  # CBT-AC4: a refused result keeps the records of the commands it ran
    """Runs the commands of the plan file (`cmds`: `{"cmd", "limit"}` each), then returns the planned result: `result`,
    `findings`, `back_to` and `statements` (the criteria the check says cannot be met)."""
    got = json.loads(Path(os.environ[REFUSE_ENV]).read_text())
    for c in got.get("cmds", []):
        ctx.run(c["cmd"], timeout_s=c.get("limit", 20))
    if got.get("raise"):
        raise RuntimeError("planned")
    return CheckResult(result=got["result"], evidence="evidence", back_to=got.get("back_to"),
                       cannot_be_met=got.get("statements") or {},
                       findings=[CheckFinding(**f) for f in got["findings"]])


def hanging_check(ctx: Any) -> CheckResult:
    ctx.run("sleep 30", timeout_s=1)
    time.sleep(3600)
    return CheckResult(result="PASS")


def scenario_check(ctx: Any) -> CheckResult:
    """Runs the calls of the plan file `NAPPLAN` (attempt 1 under a 1 s limit, or the call's own `limit`); fails on a
    finished run with a failing exit."""
    cfg = json.loads(Path(os.environ[NAPPLAN_ENV]).read_text())
    if ctx.git is not None and not ctx.git.base:
        ctx.git = dataclasses.replace(ctx.git, base=ctx.git.head)
    runs = [ctx.run(c["cmd"], timeout_s=c.get("limit", 1) if ctx.attempt == 1 else 20, at_base=c.get("at_base", False))
            for c in cfg["calls"]]
    bad = [r for r in runs if r.finished and r.exit_code]
    note = ",".join(f"{r.exit_code}{'r' if r.reused else ''}" for r in runs)
    findings = [CheckFinding(status="fail", criterion="c-b", message="exit " + note)] if bad else []
    return CheckResult(result="FAIL" if bad else "PASS", evidence=note, findings=findings)


def joined_nap(ctx: Any) -> CheckResult:
    """An item's check passes; the joined check (no item) runs `nap.py j` under a 1 s limit in the run's worktree."""
    ok = [CheckFinding(status="pass", criterion="c-item")]
    if ctx.item is not None:
        return CheckResult(result="PASS", evidence="item", findings=ok)
    r = ctx.run("python nap.py j", timeout_s=1)
    return CheckResult(result="PASS", evidence=f"joined {r.exit_code}{'r' if r.reused else ''}", findings=ok)


def item_nap(ctx: Any) -> CheckResult:
    """An item's check runs `nap.py <item>` in the item's own worktree (item `p1` under a 1 s limit); the joined check
    passes."""
    ok = [CheckFinding(status="pass", criterion="c-item")]
    if ctx.item is None:
        return CheckResult(result="PASS", evidence="joined", findings=ok)
    r = ctx.run(f"python nap.py {ctx.item}", timeout_s=1 if ctx.item == "p1" else 20)
    return CheckResult(result="PASS", evidence=f"item {r.exit_code}{'r' if r.reused else ''}", findings=ok)
