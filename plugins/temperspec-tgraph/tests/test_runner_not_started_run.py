"""Task n4, in one stand-in run of the loaded package through the code gate and the outcome gate: a declared command
whose interpreter lacks the module it runs verified nothing, at each gate, however another command's environmental
failure was answered (ts-code-empty, ts-code-base, ts-code-answered, OGT-AC28).

The sessions are those of `test_outcome_pause_run.py`; a session rewrites the triage note's `Verify:` line, which is the
quick lane's list of verification commands. The code gate's check is the package's own comparison of the commands with
the run's base (as in `test_base_failures_run.py`); the outcome check is the package's own."""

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
repo = opr.repo
MISSING = "python -m no_such_module_for_n4"  # no interpreter has it: exits 1 at the gate and at the base alike
KNOWN = "pytest known"  # a test that fails the same at the gate and at the base
OK = "git --version"
KNOWN_TEST = "def test_known_bug():\n    assert 1 == 2\n"


@pytest.fixture(autouse=True)
def _interpreter_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}")


def compares(ctx: Any) -> CheckResult:
    """The code gate's comparison of the verification commands with the run's base, and the facts it records."""
    plan, _ = checks._plan(ctx)
    found, lines = checks._run_commands(ctx, plan, "ts-code-verify", compare=True)
    res = checks._result(ctx, found, plan, commands=lines)
    res.facts = checks._base_facts(ctx, res, found)
    return res


class Stand(opr.Stand):
    """The code sessions and the review session set the note's list: `lists["code", n]` for the n-th code session,
    `lists["review", n]` for the n-th review session."""

    def __init__(self, main: Path, lists: dict[tuple[str, int], list[str]]) -> None:
        super().__init__(main, MISSING, moved=False)
        self.lists = lists
        self.seen = {"code": 0, "review": 0}

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        unit = req.session_key.split(".")[0]
        kind = {"code": "code", "independent_review": "review"}.get(unit)
        if kind is not None:
            self.seen[kind] += 1
            commands = self.lists.get((kind, self.seen[kind]))
            if commands is not None:
                note = opr.NOTE.replace("{command}", "`, `".join(commands))
                (Path(req.workdir) / "triage_note.md").write_text(note, encoding="utf-8")
        return super().run_step(req, sink)


def _spec() -> Any:
    spec = opr._spec()
    code = spec.units["code"]
    gate = dataclasses.replace(code.gate, check=CallableRef(module=__name__, qualname="compares", func=compares))
    return dataclasses.replace(spec, units={**spec.units, "code": dataclasses.replace(code, gate=gate)})


def _base(root: Path) -> None:
    (root / "known").mkdir()
    (root / "known" / "test_known.py").write_text(KNOWN_TEST, encoding="utf-8")
    declared = ["pytest", "git", "python -m no_such_module_for_n4"]
    (root / "tempergraph.commands.json").write_text(json.dumps({"schema_version": 1, "commands": declared}),
                                                    encoding="utf-8")
    opr._git(root, "add", "-A")
    opr._git(root, "commit", "-q", "-m", "a known failing test")


def _rows(root: Path, kind: str, unit: str) -> list[dict[str, Any]]:
    path = run_dir(state_root_path(root), opr.SPEC.name, opr.TASK) / "run.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return [r for r in rows if r["kind"] == kind and r.get("unit") == unit]


def _pauses(root: Path) -> list[str]:
    return [str(r["unit"]) for r in _rows(root, "gate", "code") + _rows(root, "gate", "outcome")
            if r.get("token") == "ESCALATE"]


# ts-code-empty, AC 1
def test_ts_code_empty_ac1_a_module_the_interpreter_lacks_goes_back_at_the_code_gate_with_no_pause(repo: Path) -> None:
    _base(repo)
    stand = Stand(repo, {("code", 1): [MISSING], ("code", 2): [OK]})
    out = start(_spec(), opr.TASK, {"request": "x"}, repo, opr._registry(stand), opr._settings())
    assert out.exit_code is ExitCode.FINISHED, (out.message, out.payload)
    first = _rows(repo, "check", "code")[0]
    assert "verified nothing" in str(first["evidence"]) and first["environmental"] is False, first
    assert _rows(repo, "gate", "code")[0]["token"] == "RETRY"
    assert _pauses(repo) == []
    assert stand.seen["code"] == 2  # sent back to the code step, which changed the command


# ts-code-base, ts-code-answered, ts-code-empty, OGT-AC28, AC 3, AC 2
def test_ts_code_answered_ac2_the_answer_to_another_command_does_not_pass_the_missing_module(repo: Path) -> None:
    _base(repo)
    lists = {("code", 1): [MISSING], ("code", 2): [KNOWN], ("review", 1): [KNOWN, MISSING], ("code", 3): [OK]}
    stand = Stand(repo, lists)
    registry = opr._registry(stand)
    first = start(_spec(), opr.TASK, {"request": "x"}, repo, registry, opr._settings())
    # AC 3: the test that fails the same at the base is environmental: the run pauses at the code gate
    assert first.exit_code is ExitCode.PAUSED and (first.payload or {}).get("unit") == "code", first.message
    assert stand.seen["code"] == 2 and _rows(repo, "check", "code")[-1]["environmental"] is True
    settings = RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"})
    out = resume(_spec(), opr.TASK, repo, registry, decision="proceed", settings=settings)
    assert out.exit_code is ExitCode.FINISHED, (out.message, out.payload)
    # AC 2: the outcome gate passed the answered command by the record, failed the other as a plain failure
    # and sent the run back; no pause for it
    checked = _rows(repo, "check", "outcome")
    assert checked and "verified nothing" in str(checked[0]["evidence"]), checked
    assert checked[0]["environmental"] is False
    assert [g["token"] for g in _rows(repo, "gate", "outcome")][0] == "BACK"
    assert _pauses(repo) == ["code"]
    assert stand.seen["code"] == 3
