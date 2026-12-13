"""Issue 576, in stand-in runs of the loaded package: a command whose test fails the same at the base pauses the run at
the code gate; a `proceed` answer stands, so the outcome gate does not pause for the same failure (one pause), while a
failure that changed before the outcome gate pauses it again (two pauses), and so does the setting `base_failures` at
`each_gate` given on the resume (ts-code-signature, ts-code-answered, ts-code-eachgate).

The sessions are the stand-ins of `test_outcome_pause_run.py`. The code gate's check is the package's own comparison of
the verification commands with the run's base and its facts, without the rest of the code check; the outcome check is
the package's own."""

from __future__ import annotations

import dataclasses
import importlib
import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
import test_outcome_pause_run as opr
from tempergraph.api import CheckResult
from tempergraph.constants import ExitCode
from tempergraph.contracts import CallableRef, SessionRequest, SessionResult
from tempergraph.run.runner import RunSettings, resume, start
from tempergraph.store.layout import run_dir, state_root_path

checks = importlib.import_module("tgwf_temperspec.checks")
repo = opr.repo  # the scratch repository fixture of the outcome pause runs
COMMAND = "pytest known"
KNOWN = "def test_known_bug():\n    assert 1 == 2\n"
OTHER = KNOWN + "\n\ndef test_new_bug():\n    assert 3 == 4\n"


@pytest.fixture(autouse=True)
def _pytest_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}")


def compares(ctx: Any) -> CheckResult:
    """The code gate's comparison of the verification commands with the run's base, and the facts it records."""
    plan, _ = checks._plan(ctx)
    found, lines = checks._run_commands(ctx, plan, "ts-code-verify", compare=True)
    res = checks._result(ctx, found, plan, commands=lines)
    res.facts = checks._base_facts(ctx, res, found)
    return res


class Stand(opr.Stand):
    """The outcome-pause stand-in; with `change`, the review session adds a second failing test before the outcome."""

    def __init__(self, main: Path, *, change: bool) -> None:
        super().__init__(main, COMMAND, moved=False)
        self.change = change

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        if req.session_key.split(".")[0] == "independent_review" and self.change:
            (Path(req.workdir) / "known" / "test_known.py").write_text(OTHER, encoding="utf-8")
        return super().run_step(req, sink)


def _spec() -> Any:
    spec = opr._spec()
    code = spec.units["code"]
    gate = dataclasses.replace(code.gate, check=CallableRef(module=__name__, qualname="compares", func=compares))
    return dataclasses.replace(spec, units={**spec.units, "code": dataclasses.replace(code, gate=gate)})


def _base(repo: Path) -> None:
    (repo / "known").mkdir()
    (repo / "known" / "test_known.py").write_text(KNOWN, encoding="utf-8")
    (repo / "tempergraph.commands.json").write_text(json.dumps({"schema_version": 1, "commands": ["pytest"]}),
                                                    encoding="utf-8")
    opr._git(repo, "add", "-A")
    opr._git(repo, "commit", "-q", "-m", "a known failing test")


def _pauses(repo: Path) -> list[dict[str, Any]]:
    path = run_dir(state_root_path(repo), opr.SPEC.name, opr.TASK) / "run.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return [r for r in rows if r["kind"] == "gate" and r.get("token") == "ESCALATE"]


def _run(repo: Path, stand: Stand, **flags: str) -> Any:
    _base(repo)
    registry = opr._registry(stand)
    first = start(_spec(), opr.TASK, {"request": "x"}, repo, registry, opr._settings())
    assert first.exit_code is ExitCode.PAUSED and (first.payload or {}).get("unit") == "code", first.message
    settings = RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single", **flags})
    return resume(_spec(), opr.TASK, repo, registry, decision="proceed", settings=settings)


# ts-code-answered
def test_ts_code_answered_one_failing_command_at_two_gates_pauses_once(repo: Path) -> None:
    out = _run(repo, Stand(repo, change=False))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [p["unit"] for p in _pauses(repo)] == ["code"]
    outcome = [r for r in opr._rows(repo, "check")]
    assert outcome and "`base-failure-1`" in str(outcome[-1]["evidence"]), outcome


# ts-code-answered
def test_ts_code_answered_a_changed_failure_pauses_twice(repo: Path) -> None:
    out = _run(repo, Stand(repo, change=True))
    assert out.exit_code is ExitCode.PAUSED and (out.payload or {}).get("unit") == "outcome", out.message
    assert [p["unit"] for p in _pauses(repo)] == ["code", "outcome"]


# ts-code-eachgate
def test_ts_code_eachgate_the_setting_on_the_resume_pauses_the_later_gate(repo: Path) -> None:
    out = _run(repo, Stand(repo, change=False), **{"settings.base_failures": "each_gate"})
    assert out.exit_code is ExitCode.PAUSED and (out.payload or {}).get("unit") == "outcome", out.message
    assert [p["unit"] for p in _pauses(repo)] == ["code", "outcome"]
