"""Issues 416 and 576, on the gates' checks with real commands in a scratch repository: a command that ran no test is
not environmental (ts-code-empty); one whose test fails the same at the base is, and the code gate records it
(ts-code-signature); a later gate passes the same failure (ts-code-answered) unless `base_failures` is `each_gate`
(ts-code-eachgate). The file builds its own scratch repository, so it passes alone."""

from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, git_facts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
DONE = ROOT / "evals" / "checks" / "code" / "must-pass" / "1-done"
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
COLLECTS_NOTHING = "pytest broken"  # a test file that does not compile: pytest ends at collection, exit 2
FAILS = "pytest known"  # one test that fails at the base and at the head: exit 1
BROKEN = "import nothing_here_at_all\n\ndef test_never():\n    assert True\n"
KNOWN = "def test_known_bug():\n    assert 1 == 2\n"


@pytest.fixture(autouse=True)
def _pytest_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


def _repo(root: Path, command: str, *, head_known: str = KNOWN) -> tuple[Path, str]:
    """A base commit with the folders `broken` and `known`, and as its head the finished plan of the `1-done` fixture
    whose verification command is `command`, with `known/test_known.py` as `head_known`."""
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    (root / "broken").mkdir()
    (root / "broken" / "test_broken.py").write_text(BROKEN)
    (root / "known").mkdir()
    (root / "known" / "test_known.py").write_text(KNOWN)
    (root / "tempergraph.commands.json").write_text(json.dumps({"schema_version": 1, "commands": ["pytest"]}))
    # what a verification command leaves behind is no uncommitted change: the outcome check's `ts-committed` would
    # otherwise fail after the code gate's run, and no command starts while a criterion that needs none fails (VCG-B7)
    (root / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n.tempergraph/\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    base = _git(root, "rev-parse", "HEAD").strip()
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        target = root / f.relative_to(DONE)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f.read_text().replace("`git --version`", f"`{command}`"))
    (root / "known" / "test_known.py").write_text(head_known)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "the code step")
    return root, base


def _ctx(root: Path, base: str, *, unit: str = "code", facts: dict[str, Any] | None = None,
         settings: dict[str, Any] | None = None) -> CheckContext:
    artifacts: dict[str, dict[str, str]] = {}
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        if f.stem in OWNER:
            artifacts.setdefault(OWNER[f.stem], {})[f.stem] = f.relative_to(DONE).as_posix()
    return CheckContext(unit=unit, workdir=root, request={}, artifacts=artifacts, git=git_facts(root, base),
                        allow=SPEC.allow_commands, values={"triage": {"route": "plan"}}, facts=facts or {},
                        settings=settings or {}, out_dir=root.parent / f"{root.name}.{unit}.out",
                        deadline_at=time.monotonic() + 300)


def _verify(res: Any, criterion: str) -> list[Any]:
    return [f for f in res.findings if f.criterion == criterion]


# ts-code-empty
def test_ts_code_empty_a_command_that_ends_at_collection_at_the_gate_and_the_base_is_not_environmental(
        tmp_path: Path) -> None:
    root, base = _repo(tmp_path / "repo", COLLECTS_NOTHING)
    res, _ = run_check(SPEC.units["code"].gate, _ctx(root, base))
    found = _verify(res, "ts-code-verify")
    assert not res.environmental, res.evidence
    assert [f.status for f in found] == ["fail"]
    assert "exit 2 at the gate, 2 at the base" in found[0].message
    assert "verified nothing" in found[0].message and "nor at the base commit" in found[0].message
    assert found[0].fix == checks.FIX_EMPTY
    assert not res.facts  # ts-code-signature: nothing stands for a command that verified nothing


# ts-code-base, ts-code-signature
def test_ts_code_base_and_ts_code_signature_a_test_that_fails_at_the_gate_and_the_base_is_environmental_and_recorded(
        tmp_path: Path) -> None:
    root, base = _repo(tmp_path / "repo", FAILS)
    res, _ = run_check(SPEC.units["code"].gate, _ctx(root, base))
    found = _verify(res, "ts-code-verify")
    assert res.environmental and [f.status for f in found] == ["fail"], res.evidence
    assert "exit 1 at the gate, 1 at the base: environmental" in found[0].message
    assert found[0].fix == checks.FIX_STANDS
    assert list(res.facts) == ["base-failure-1"]
    digest, exit_code, signature, command = res.facts["base-failure-1"].split(" ", 3)
    assert (exit_code, command) == ("1", FAILS) and len(digest) == len(signature) == 12
    assert "test_known_bug" not in res.facts["base-failure-1"]  # a digest of the failing test, never its text


def _outcome(root: Path, base: str, facts: dict[str, Any], settings: dict[str, Any] | None = None) -> Any:
    return checks.outcome_check(_ctx(root, base, unit="outcome", facts={"code": facts}, settings=settings))


# ts-code-answered
def test_ts_code_answered_the_outcome_gate_passes_the_failure_the_code_gate_recorded(tmp_path: Path) -> None:
    root, base = _repo(tmp_path / "repo", FAILS)
    code, _ = run_check(SPEC.units["code"].gate, _ctx(root, base))
    res = _outcome(root, base, dict(code.facts))
    found = _verify(res, "ts-verify")
    assert not res.environmental, res.evidence
    assert [f.status for f in found] == ["pass"] and "`base-failure-1`" in found[0].message
    assert "exit 1 at the gate and the base" in found[0].message


# ts-code-answered
def test_ts_code_answered_a_changed_failure_pauses_the_outcome_gate(tmp_path: Path) -> None:
    root, base = _repo(tmp_path / "repo", FAILS, head_known=KNOWN + "\ndef test_new_bug():\n    assert 3 == 4\n")
    recorded = {"base-failure-1": checks._base_record(FAILS, 1, checks._signature(
        "FAILED known/test_known.py::test_known_bug - assert 1 == 2"))}
    res = _outcome(root, base, recorded)
    assert res.environmental and [f.status for f in _verify(res, "ts-verify")] == ["fail"], res.evidence


# ts-code-eachgate
def test_ts_code_eachgate_the_setting_makes_the_outcome_gate_pause_for_a_recorded_failure(tmp_path: Path) -> None:
    root, base = _repo(tmp_path / "repo", FAILS)
    code, _ = run_check(SPEC.units["code"].gate, _ctx(root, base))
    res = _outcome(root, base, dict(code.facts), {"base_failures": "each_gate"})
    assert res.environmental and [f.status for f in _verify(res, "ts-verify")] == ["fail"], res.evidence


@pytest.mark.parametrize(("tail", "nothing"), [
    ("!!!!!!! Interrupted: 32 errors during collection !!!!!!!\n32 errors in 1.2s", True),
    ("collected 0 items\n\nno tests ran in 0.01s", True),
    ("usage: pytest [options] [file_or_dir]\npytest: error: unrecognized arguments: --nope", True),
    ("FAILED tests/test_a.py::test_x - assert 1 == 2\nERROR tests/test_b.py - ImportError\n1 failed, 3 passed, 1 error",
     False),
    ("FAILED tests/test_a.py::test_x\n1 failed in 0.20s", False),
])
# ts-code-empty
def test_ts_code_empty_the_last_lines_tell_a_run_that_tested_nothing(tail: str, nothing: bool) -> None:
    assert checks._ran_nothing(tail) is nothing


# ts-code-signature
def test_ts_code_signature_is_the_failing_ids_else_the_first_error_line_without_its_numbers() -> None:
    a = checks._signature("FAILED t.py::test_b - x\nFAILED t.py::test_a - y\n2 failed in 0.31s")
    assert a == checks._signature("FAILED t.py::test_a - other\nFAILED t.py::test_b\n2 failed in 9.02s")
    assert a != checks._signature("FAILED t.py::test_a\n1 failed in 0.31s")
    assert checks._signature("Error: port 8080 in use\n") == checks._signature("Error: port 9090 in use\n")
    assert checks._signature("Error: port 8080 in use\n") != checks._signature("Error: disk full\n")
