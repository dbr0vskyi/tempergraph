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


def test_rns_ac2_a_module_the_interpreter_lacks_pauses_the_code_gate_on_the_first_attempt(repo: Path) -> None:
    # RNS-AC2, AC 1
    _base(repo)
    stand = Stand(repo, {("code", 1): [MISSING], ("code", 2): [OK]})
    out = start(_spec(), opr.TASK, {"request": "x"}, repo, opr._registry(stand), opr._settings())
    assert out.exit_code is ExitCode.PAUSED and (out.payload or {}).get("unit") == "code", (out.message, out.payload)
    assert out.reason == "escalation" and stand.seen["code"] == 1
    first = _rows(repo, "check", "code")[0]
    assert first["environmental"] is True, first
    assert "no_such_module_for_n4" in str(first["evidence"]) and "runner did not start" in str(first["evidence"])
    assert _pauses(repo) == ["code"]


def test_rns_ac2_a_command_that_starts_and_collects_no_test_goes_back_with_verified_nothing(repo: Path) -> None:
    # RNS-AC2, AC 1
    _base(repo)
    stand = Stand(repo, {("code", 1): ["pytest no_such_dir_for_n4"], ("code", 2): [OK]})
    out = start(_spec(), opr.TASK, {"request": "x"}, repo, opr._registry(stand), opr._settings())
    assert out.exit_code is ExitCode.FINISHED, (out.message, out.payload)
    first = _rows(repo, "check", "code")[0]
    assert "verified nothing" in str(first["evidence"]) and first["environmental"] is False, first
    assert _rows(repo, "gate", "code")[0]["token"] == "RETRY"
    assert _pauses(repo) == [] and stand.seen["code"] == 2


@pytest.mark.parametrize("base_failures", ["answer_once", "each_gate"])
def test_rns_ac5_the_answer_to_another_command_does_not_pass_the_missing_module(
        repo: Path, base_failures: str) -> None:
    # RNS-AC5, AC 1
    _base(repo)
    lists = {("code", 1): [KNOWN, MISSING], ("review", 1): [KNOWN, MISSING]}
    stand = Stand(repo, lists)
    registry = opr._registry(stand)
    flags = {"code_mode.arm": "single", "settings.base_failures": base_failures}
    first = start(_spec(), opr.TASK, {"request": "x"}, repo, registry,
                  RunSettings(sleep=lambda s: None, flags=flags))
    assert first.exit_code is ExitCode.PAUSED and (first.payload or {}).get("unit") == "code", first.message
    assert stand.seen["code"] == 1 and _rows(repo, "check", "code")[-1]["environmental"] is True
    out = resume(_spec(), opr.TASK, repo, registry, decision="proceed",
                 settings=RunSettings(sleep=lambda s: None, flags=flags))
    assert out.exit_code is ExitCode.PAUSED and (out.payload or {}).get("unit") == "outcome", (out.message,
                                                                                               out.payload)
    checked = _rows(repo, "check", "outcome")
    assert checked and checked[0]["environmental"] is True, checked
    evidence = str(checked[0]["evidence"])
    # the test that fails the same at the base passes by its answer under `answer_once` and is asked again under
    # `each_gate`; the module has no answer, so the pause is for it alone under `answer_once`
    if base_failures == "answer_once":
        assert "no_such_module_for_n4" in evidence and "runner did not start" in evidence, evidence
        assert "fails the same at the base" not in evidence, evidence
    # no line of the pause says an answer stands for the module
    assert not [ln for ln in evidence.splitlines()
                if "no_such_module_for_n4" in ln and "answer stands" in ln], evidence
    if base_failures != "answer_once":
        assert "fails the same at the base" in evidence, evidence
