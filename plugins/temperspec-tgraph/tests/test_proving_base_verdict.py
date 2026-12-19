"""Fixture runs of the code gate with scripted and real base runs: the verdict of a proving test file's base run is
`fails without the change` only when a test ran and failed, and `not verified` with a fixed reason when it ran no
test, ended at an import error or showed no failed test (PTB-B13, PTB-B14, PTB-B19, PTB-B20). The file builds its own
repository, so it passes alone."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
base_files = importlib.import_module("test_proving_base_files")
build, gate, without, scripted = base_files.build, base_files.gate, base_files.without, base_files.scripted
PASSING = "def test_it():  # AC 1\n    assert True\n"
FAILING = "def test_it():  # AC 1\n    assert False\n"
PYTEST = "python -m pytest"


def _gate(tmp_path: Path, runs: dict[str, Any], declared: dict[str, Any], prefix: str = "pytest") -> Any:
    files = [f"tests/test_{name}.py" for name in runs]
    # the code row's file is one the change adds: a marked row whose file did not change fails `ts-code-changed`, and no
    # base run starts while a criterion that needs no command fails (VCG-B6)
    root, base = build(tmp_path, base={"src/util.py": "VALUE = 1\n"},
                       head={**{f: PASSING for f in files}, "src/added.py": "X = 1\n"},
                       rows=[(f"1.{n}", "test", f, "AC 1", "") for n, f in enumerate(files, 1)]
                       + [("9.9", "code", "src/added.py", "", "")],
                       proof=[("AC 1", f, f"{prefix} {f}") for f in files], declared=declared)
    res, _ = gate(root, base, script={f"{prefix} tests/test_{n}.py": run for n, run in runs.items()})
    return res


def _line(res: Any, name: str) -> str:
    return next(ln for ln in res.evidence.splitlines() if f"tests/test_{name}.py" in ln and "at the base" in ln)


def _unproven(res: Any) -> list[Any]:
    return [f for f in without(res) if f.status == "fail"]


DECLARED = {"python_path": ["src"]}


def test_ptb_ac10_a_base_run_that_ran_no_test_is_not_verified_whatever_its_exit_code(tmp_path: Path) -> None:
    # PTB-AC10, AC 1
    runs = {
        "five": scripted(5, tail="no tests ran in 0.01s"),
        "four": scripted(4, tail="usage: pytest [options] [file_or_dir]\npytest: error: unrecognized arguments: -z"),
        "zero": scripted(0, tail="no tests ran in 0.01s"),
    }
    res = _gate(tmp_path, runs, DECLARED)
    assert _unproven(res) == [], res.evidence
    for name in runs:
        line = _line(res, name)
        assert "not verified" in line and "ran no test" in line, line
        assert "passes without the change" not in line and "fails without the change" not in line, line


def test_ptb_ac10_a_base_run_that_ended_at_an_import_error_is_not_verified_even_when_a_test_failed(tmp_path: Path) -> None:
    # PTB-AC10, AC 1
    runs = {
        "module": scripted(1, tail="E   ModuleNotFoundError: No module named 'added'\n1 failed in 0.1s"),
        "import": scripted(1, tail="E   ImportError: cannot import name 'x'\n1 failed in 0.1s"),
    }
    res = _gate(tmp_path, runs, DECLARED)
    assert _unproven(res) == [], res.evidence
    for name in runs:
        line = _line(res, name)
        assert "not verified" in line and "ended at an import error" in line, line
        assert "fails without the change" not in line, line


def test_ptb_ac11_a_base_run_that_showed_a_test_fail_fails_without_the_change_and_draws_no_finding(tmp_path: Path) -> None:
    # PTB-AC11, AC 1
    res = _gate(tmp_path, {"a": scripted(1, tail="1 failed, 2 passed in 0.1s")}, DECLARED)
    assert [f for f in without(res) if f.status in ("fail", "maybe")] == [], res.evidence
    line = _line(res, "a")
    assert "fails without the change" in line and "not verified" not in line, line


def test_ptb_ac11_a_failing_run_that_shows_no_failed_test_is_not_verified(tmp_path: Path) -> None:
    # PTB-AC11, AC 1
    res = _gate(tmp_path, {"a": scripted(1, tail="1 error in 0.1s")}, DECLARED)
    assert _unproven(res) == [], res.evidence
    line = _line(res, "a")
    assert "not verified" in line and "nothing shows a test ran" in line, line


def test_ptb_ac11_a_declared_reading_of_the_runner_decides_the_verdict(tmp_path: Path) -> None:
    # PTB-AC11, AC 1
    declared = {**DECLARED, "commands": [PYTEST, "git --version"], "test_file_commands": [PYTEST],
                "test_file_failures": {PYTEST: {"exit_codes": [1]}}}
    runs = {"code": scripted(1), "other": scripted(3, tail="1 failed in 0.1s")}
    res = _gate(tmp_path, runs, declared, PYTEST)
    assert "fails without the change" in _line(res, "code") and "not verified" not in _line(res, "code")
    assert "not verified" in _line(res, "other") and "nothing shows a test ran" in _line(res, "other")
    assert _unproven(res) == [], res.evidence


def test_ptb_ac11_a_declared_pattern_and_exit_codes_must_both_hold(tmp_path: Path) -> None:
    # PTB-AC11, AC 1
    pattern = "Tests: +[1-9][0-9]* failed"
    declared = {**DECLARED, "commands": [PYTEST, "git --version"], "test_file_commands": [PYTEST],
                "test_file_failures": {PYTEST: {"exit_codes": [1], "pattern": pattern}}}
    runs = {"both": scripted(1, tail="Tests: 2 failed, 5 passed"), "nopattern": scripted(1, tail="something else"),
            "nocode": scripted(2, tail="Tests: 2 failed, 5 passed")}
    res = _gate(tmp_path, runs, declared, PYTEST)
    assert "fails without the change" in _line(res, "both")
    for name in ("nopattern", "nocode"):
        assert "not verified" in _line(res, name) and "nothing shows a test ran" in _line(res, name), name
    assert _unproven(res) == [], res.evidence


def test_ptb_ac11_a_real_failing_test_file_fails_without_the_change(tmp_path: Path) -> None:
    # PTB-AC11, AC 1
    f = "tests/test_real.py"
    root, base = build(tmp_path, base={"src/util.py": "VALUE = 1\n"}, head={f: FAILING, "src/added.py": "X = 1\n"},
                       rows=[("1.1", "test", f, "AC 1", ""), ("9.9", "code", "src/added.py", "", "")],
                       proof=[("AC 1", f, f"pytest {f}")], declared=DECLARED)
    res, _ = gate(root, base)
    assert [x for x in without(res) if x.status in ("fail", "maybe")] == [], res.evidence
    assert "fails without the change" in _line(res, "real"), res.evidence
