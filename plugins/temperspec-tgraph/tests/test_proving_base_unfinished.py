"""Fixture runs of the code gate with scripted base runs: a run that did not run to its end is `not verified` and
fails nothing, and a pass at the base without a declared `python_path` is `not verified` (PTB-B7 to PTB-B9). The file
builds its own repository, so it passes alone."""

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


def _gate(tmp_path: Path, runs: dict[str, Any], declared: dict[str, Any]) -> Any:
    files = [f"tests/test_{name}.py" for name in runs]
    # the code row's file is one the change adds: a marked row whose file did not change fails `ts-code-changed`, and no
    # base run starts while a criterion that needs no command fails (VCG-B6)
    root, base = build(tmp_path, base={"src/util.py": "VALUE = 1\n"},
                       head={**{f: PASSING for f in files}, "src/added.py": "X = 1\n"},
                       rows=[(f"1.{n}", "test", f, "AC 1", "") for n, f in enumerate(files, 1)]
                       + [("9.9", "code", "src/added.py", "", "")],
                       proof=[("AC 1", f, f"pytest {f}") for f in files], declared=declared)
    res, _ = gate(root, base, script={f"pytest tests/test_{n}.py": run for n, run in runs.items()})
    return res


def _line(res: Any, name: str) -> str:
    return next(ln for ln in res.evidence.splitlines() if f"tests/test_{name}.py" in ln and "at the base" in ln)


def test_ptb_ac6_a_base_run_that_did_not_run_to_its_end_is_not_verified_and_fails_nothing(tmp_path: Path) -> None:
    # PTB-AC6, AC 3: each flag is read before an exit code that is 0
    runs = {
        "refused": scripted(None, not_started=True, extra={"refused": "overlay path names no file"}),
        "killed": scripted(0, timed_out=True, outcome="killed"),
        "signal": scripted(0, outcome="killed"),
        "missing": scripted(0, not_started=True),
        "noturn": scripted(0, not_started=True, turn_spent=True),
        "passes": scripted(0),
    }
    res = _gate(tmp_path, runs, {"python_path": ["src"]})
    bad = [f for f in without(res) if f.status == "fail"]
    assert len(bad) == 1 and "tests/test_passes.py" in bad[0].message and "passes without the change" in bad[0].message
    for name in ("refused", "killed", "signal", "missing", "noturn"):
        line = _line(res, name)
        assert "not verified: " in line and not line.rstrip().endswith("not verified: "), line
    assert "not verified" not in _line(res, "passes")


def test_ptb_ac6_a_plan_whose_only_file_is_not_verified_has_no_failing_finding(tmp_path: Path) -> None:
    # PTB-AC6, AC 3, AC 4: `ts-code-without` stays the one criterion that carries the findings, as on the base
    res = _gate(tmp_path, {"only": scripted(0, timed_out=True)}, {"python_path": ["src"]})
    assert [f for f in without(res) if f.status in ("fail", "maybe")] == [], res.evidence
    assert "not verified" in _line(res, "only")


def test_ptb_ac7_a_pass_at_the_base_without_a_declared_python_path_is_not_verified(tmp_path: Path) -> None:
    # PTB-AC7, AC 3
    res = _gate(tmp_path / "none", {"a": scripted(0)}, {})
    assert [f for f in without(res) if f.status == "fail"] == []
    assert "may have used the changed source" in _line(res, "a") and "not verified" in _line(res, "a")
    failing = _gate(tmp_path / "nonzero", {"a": scripted(1, tail="1 failed, 1 passed")}, {})  # a test showed a fail
    assert [f for f in without(failing) if f.status in ("fail", "maybe")] == []
    assert "not verified" not in _line(failing, "a") and "fails without the change" in _line(failing, "a")


def test_ptb_ac7_a_declared_python_path_even_an_empty_list_makes_a_pass_at_the_base_a_failure(tmp_path: Path) -> None:
    # PTB-AC7, AC 3
    for n, declared in enumerate(({"python_path": ["src"]}, {"python_path": []})):
        res = _gate(tmp_path / str(n), {"a": scripted(0)}, declared)
        assert [f for f in without(res) if f.status == "fail"], declared
        assert "not verified" not in _line(res, "a")
