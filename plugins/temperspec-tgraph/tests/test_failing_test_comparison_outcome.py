"""Issue 591: the outcome gate judges a failing verification command by the sets of failing test names as the code gate
does (OGT-B16, OGT-AC31). A real run: the code gate pauses on a failure that is the base's, a `proceed` answer with
`base_failures` at `each_gate` makes the outcome check judge the command itself, and a test that the review session
makes fail beside the base's is a name new at the outcome gate. It fails at the base commit of this change: the
comparison there reads no name, so the same exit code at the base makes the command environmental."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import test_failing_test_comparison_run as ftc
import test_outcome_pause_run as opr
from tempergraph.constants import ExitCode
from tempergraph.run.runner import RunSettings, resume, start

repo = opr.repo


def _to_the_outcome(root: Path, later: dict[str, str]) -> list[dict[str, Any]]:
    ftc.base_commit(root, ftc.files(["a"], 1), ftc.NAMES)
    stand = ftc.Stand(root, ftc.COMMAND, ftc.files(["a"], 1), later)
    registry = opr._registry(stand)
    first = start(ftc._spec(), opr.TASK, {"request": "x"}, root, registry, opr._settings())
    assert first.exit_code is ExitCode.PAUSED and (first.payload or {}).get("unit") == "code", first.message
    settings = RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single", "settings.base_failures": "each_gate"})
    resume(ftc._spec(), opr.TASK, root, registry, decision="proceed", settings=settings)
    return opr._rows(root, "check")


def test_ogt_ac31_a_name_new_at_the_outcome_gate_is_not_environmental(repo: Path) -> None:
    # OGT-AC31
    checks = _to_the_outcome(repo, ftc.files(["a", "fresh_test"], 1))
    assert checks and checks[0]["environmental"] is False, checks
    assert "fresh_test" in str(checks[0]["evidence"]) or "fresh_test" in json.dumps(checks[0]), checks[0]


def test_ogt_ac31_the_base_names_at_the_outcome_gate_are_environmental(repo: Path) -> None:
    # OGT-AC31: the same set at the outcome gate pauses the run again, as the code gate does
    checks = _to_the_outcome(repo, ftc.files(["a"], 1))
    assert checks and checks[0]["environmental"] is True, checks
