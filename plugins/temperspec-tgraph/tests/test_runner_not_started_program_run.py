"""Task p6, in real runs of the loaded package through the code gate and the outcome gate: a declared command whose
program is on no machine pauses the run at once at each gate, with no retry and no judge; a program that runs at the
base commit goes back to the code step (RNS-AC1, RNS-AC3, RNS-AC4). The harness is that of
`test_runner_not_started_run.py`."""

from __future__ import annotations

import dataclasses
import json
import os
import stat
from pathlib import Path
from typing import Any

import pytest
import test_outcome_pause_run as opr
import test_runner_not_started_run as nsr
from tempergraph.api import CheckResult
from tempergraph.constants import ExitCode
from tempergraph.contracts import CallableRef, SessionRequest, SessionResult
from tempergraph.run.runner import start

repo = opr.repo
PROGRAM = "no_such_program_for_p6"
TOOL = "p6tool"  # a program that only the base commit holds, found through a relative entry of PATH
OK = "git --version"
FACTS_FILE = "P6_FACTS_FILE"  # the check runs in a child process, so its facts are kept in a file


def facts_check(ctx: Any) -> CheckResult:
    res = nsr.compares(ctx)
    with open(os.environ[FACTS_FILE], "a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(res.facts or {})) + "\n")
    return res


def _spec(recording: bool = False) -> Any:
    spec = nsr._spec()
    if not recording:
        return spec
    code = spec.units["code"]
    gate = dataclasses.replace(code.gate, check=CallableRef(module=__name__, qualname="facts_check", func=facts_check))
    return dataclasses.replace(spec, units={**spec.units, "code": dataclasses.replace(code, gate=gate)})


def _commit(root: Path) -> None:
    declared = ["git", PROGRAM, TOOL]
    (root / "tempergraph.commands.json").write_text(json.dumps({"schema_version": 1, "commands": declared}),
                                                    encoding="utf-8")
    bin_dir = root / "bin"
    bin_dir.mkdir()
    tool = bin_dir / TOOL
    tool.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
    opr._git(root, "add", "-A")
    opr._git(root, "commit", "-q", "-m", "declared commands")


@pytest.fixture(autouse=True)
def _relative_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PATH", f"bin{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv(FACTS_FILE, str(tmp_path / "facts.jsonl"))


class Stand(nsr.Stand):
    """The first code session takes the program away from the workspace, as a change that broke it."""

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        if req.session_key.split(".")[0] == "code" and self.seen["code"] == 0:
            (Path(req.workdir) / "bin" / TOOL).unlink(missing_ok=True)
        return super().run_step(req, sink)


def test_a_program_that_is_on_no_machine_pauses_the_code_gate_on_the_first_attempt(repo: Path) -> None:
    # RNS-AC1, AC 1
    _commit(repo)
    stand = Stand(repo, {("code", 1): [PROGRAM + " --check"], ("code", 2): [OK]})
    out = start(_spec(True), opr.TASK, {"request": "x"}, repo, opr._registry(stand), opr._settings())
    assert out.exit_code is ExitCode.PAUSED and (out.payload or {}).get("unit") == "code", (out.message, out.payload)
    assert out.reason == "escalation"
    assert stand.seen["code"] == 1 and stand.judged() == 0
    first = nsr._rows(repo, "check", "code")[0]
    assert first["environmental"] is True and PROGRAM in str(first["evidence"]), first
    assert [g["token"] for g in nsr._rows(repo, "gate", "code")] == ["ESCALATE"]
    kept = [json.loads(ln) for ln in Path(os.environ[FACTS_FILE]).read_text(encoding="utf-8").splitlines()]
    assert kept and all(not k.startswith("base-failure-") for f in kept for k in f), kept


def test_a_program_that_runs_at_the_base_commit_goes_back_to_the_code_step(repo: Path) -> None:
    # RNS-AC1, AC 1
    _commit(repo)
    stand = Stand(repo, {("code", 1): [TOOL], ("code", 2): [OK]})
    out = start(_spec(), opr.TASK, {"request": "x"}, repo, opr._registry(stand), opr._settings())
    assert out.exit_code is ExitCode.FINISHED, (out.message, out.payload)
    first = nsr._rows(repo, "check", "code")[0]
    assert first["environmental"] is False, first
    assert nsr._rows(repo, "gate", "code")[0]["token"] == "RETRY"
    assert nsr._pauses(repo) == [] and stand.seen["code"] == 2


@pytest.mark.parametrize("base_failures", ["answer_once", "each_gate"])
def test_a_program_that_is_on_no_machine_pauses_the_outcome_gate_with_its_evidence_and_no_fact(
        repo: Path, base_failures: str) -> None:
    # RNS-AC4, AC 1
    _commit(repo)
    stand = opr.Stand(repo, PROGRAM + " --check", moved=False)
    settings = dataclasses.replace(opr._settings(), flags={"code_mode.arm": "single", "settings.base_failures":
                                                           base_failures})
    out = start(opr._spec(), opr.TASK, {"request": "x"}, repo, opr._registry(stand), settings)
    evidence = opr._paused_at_the_outcome(repo, stand, out)
    assert PROGRAM in evidence and "runner did not start" in evidence, evidence
    assert "only exit codes were compared" not in evidence
