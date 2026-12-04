"""The checks of `tests/test_command_turn_worker.py` and `tests/test_command_turn_runs.py` that a check worker imports.

Like `killing_checks.py` this module imports the engine's public parts and the standard library only, so the import a
worker does after the check's deadline has started costs the check next to nothing. A check runs the commands of the
file `TURN_PLAN` names (a JSON list of `{"cmd": ..., "limit": ...}`), so a test chooses them without a new module.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult
from tempergraph.contracts import CheckFinding

PLAN_ENV = "TURN_PLAN"


def _plan(ctx: Any) -> list[dict[str, Any]]:
    """The plan file is a list, or a dict of lists keyed by the run's `request` text (two runs of one test)."""
    doc = json.loads(Path(os.environ[PLAN_ENV]).read_text())
    if isinstance(doc, dict):
        doc = doc[str(((ctx.request or {}).get("inputs") or {}).get("request", ""))]
    return list(doc)


def _verdict(runs: list[Any]) -> CheckResult:
    note = ",".join(f"{r.exit_code}{'s' if r.turn_spent else ''}{'k' if r.timed_out else ''}" for r in runs)
    bad = [r for r in runs if r.timed_out or r.turn_spent or (r.finished and r.exit_code)]
    findings = [CheckFinding(status="fail", criterion="c-b", message="runs " + note)] if bad else []
    return CheckResult(result="FAIL" if bad else "PASS", evidence=note, findings=findings)


# TRN-AC3: a wait counts against no limit; these checks run long commands so the tests show a wait leaves the limits whole.
# TRN-AC9: the same runs make the worker's wait records (`turn_wait` waiting, then taken or spent) reach the run log.
def test_verdict_names_a_spent_turn_or_a_timeout() -> None:
    """TRN-AC3 and TRN-AC9: the verdict of a check fails when a run spent its turn or timed out, and passes otherwise."""

    class _Run:
        def __init__(self, code: int, spent: bool = False, timed_out: bool = False) -> None:
            self.exit_code, self.turn_spent, self.timed_out, self.finished = code, spent, timed_out, True

    assert _verdict([_Run(0), _Run(0)]).result == "PASS"
    assert _verdict([_Run(0, spent=True)]).result == "FAIL"
    assert _verdict([_Run(0, timed_out=True)]).result == "FAIL"


def no_command(ctx: Any) -> CheckResult:
    """TRN-AC1: a check that starts no command, so the turn it returns with is not its own."""
    return CheckResult(result="PASS", evidence="no command")


def one_long_command(ctx: Any) -> CheckResult:
    """Runs the first command of the plan through `ctx.run` and answers with its run."""
    call = _plan(ctx)[0]
    return _verdict([ctx.run(call["cmd"], timeout_s=call.get("limit", 20), at_base=call.get("at_base", False))])


def two_long_commands(ctx: Any) -> CheckResult:
    """Runs the first two commands of the plan, one after the other."""
    runs = [ctx.run(c["cmd"], timeout_s=c.get("limit", 20), at_base=c.get("at_base", False)) for c in _plan(ctx)[:2]]
    return _verdict(runs)
