"""Fixture runs of the code gate: a proving test file whose base run ended at an import error, or ran no test, is
`not verified`, draws no finding of any kind and leaves its proof to the landing review; a pass or a failed test at
the base is judged as before (PTB-B4, PTB-B8, PTB-B13, PTB-B14, PTB-B19, PTB-B21). The file builds its own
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
SENTENCE = "The proof that each of them fails without the change is made at the landing review."
IMPORT_TAIL = "E   ModuleNotFoundError: No module named 'added'\n1 error"


def _gate(tmp_path: Path, runs: dict[str, Any], declared: dict[str, Any] | None = None) -> Any:
    files = [f"tests/test_{name}.py" for name in runs]
    # the code row's file is one the change adds: a marked row whose file did not change fails `ts-code-changed`, and no
    # base run starts while a criterion that needs no command fails (VCG-B6)
    root, base = build(tmp_path, base={"src/util.py": "VALUE = 1\n"},
                       head={**{f: PASSING for f in files}, "src/added.py": "X = 1\n"},
                       rows=[(f"1.{n}", "test", f, "AC 1", "") for n, f in enumerate(files, 1)]
                       + [("9.9", "code", "src/added.py", "", "")],
                       proof=[("AC 1", f, f"pytest {f}") for f in files],
                       declared={"python_path": ["src"]} if declared is None else declared)
    res, _ = gate(root, base, script={f"pytest tests/test_{n}.py": run for n, run in runs.items()})
    return res


def _line(res: Any, name: str) -> str:
    return next(ln for ln in res.evidence.splitlines() if f"tests/test_{name}.py" in ln and "at the base" in ln)


def _proof(res: Any) -> str:
    return next(ln for ln in res.evidence.splitlines() if ln.startswith("Base proof:"))


def test_ptb_ac4_a_file_that_ends_at_an_import_error_draws_no_finding_and_is_left_to_the_landing_review(
        tmp_path: Path) -> None:
    # PTB-AC4, PTB-AC6, AC 1
    res = _gate(tmp_path, {"added": scripted(2, tail=IMPORT_TAIL)})
    assert [f for f in without(res) if f.status in ("fail", "maybe")] == [], res.evidence
    assert [f for f in res.findings if f.status == "maybe" and "not verified at the base" in f.message] == []
    assert "not verified: it ended at an import error" in _line(res, "added")
    proof = _proof(res)
    assert proof.startswith("Base proof: 0 fail without the change, 0 pass, 1 not verified")
    assert proof.endswith(SENTENCE) and proof.count("; ") == 0


def test_ptb_ac4_a_file_that_ran_no_test_is_counted_not_verified_and_never_proven(tmp_path: Path) -> None:
    # PTB-AC4, AC 2
    res = _gate(tmp_path, {"empty": scripted(5, tail="no tests ran in 0.01s")})
    assert [f for f in without(res) if f.status in ("fail", "maybe")] == []
    assert "not verified: it ran no test" in _line(res, "empty")
    assert "1 not verified" in _proof(res) and "1 fail" not in _proof(res)


def test_ptb_ac4_a_pass_at_the_base_still_fails_and_a_failed_test_still_proves(tmp_path: Path) -> None:
    # PTB-AC4, AC 2
    res = _gate(tmp_path, {"passes": scripted(0, tail="1 passed"), "fails": scripted(1, tail="1 failed, 1 passed")})
    bad = [f for f in without(res) if f.status == "fail"]
    assert len(bad) == 1 and "tests/test_passes.py" in bad[0].message and "passes without the change" in bad[0].message
    assert "fails without the change" in _line(res, "fails")
    assert [f for f in without(res) if f.status == "maybe"] == []
    assert _proof(res).startswith("Base proof: 1 fail without the change, 1 pass, 0 not verified")
    assert SENTENCE not in _proof(res)


def test_ptb_ac4_a_pass_without_a_declared_python_path_is_not_verified_and_draws_no_finding(tmp_path: Path) -> None:
    # PTB-AC4, AC 2
    res = _gate(tmp_path, {"a": scripted(0, tail="1 passed")}, declared={})
    assert [f for f in without(res) if f.status in ("fail", "maybe")] == []
    assert "not verified" in _line(res, "a") and _proof(res).endswith(SENTENCE)


def test_ptb_ac4_a_line_that_names_no_file_not_verified_holds_no_such_sentence(tmp_path: Path) -> None:
    # PTB-AC4, AC 1
    res = _gate(tmp_path, {"fails": scripted(1, tail="1 failed")})
    assert _proof(res) == "Base proof: 1 fail without the change, 0 pass, 0 not verified"
