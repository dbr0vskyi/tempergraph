"""Fixture runs of the code gate with scripted base runs: the evidence line of each proving test file holds its
declared command, the files laid, its exit code, whether tests ran and its verdict, and no argument or output text;
a repository with no `python_path` is told once about the source a base run sees (PTB-B16, PTB-B17). The file builds
its own repository, so it passes alone."""

from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path
from typing import Any

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
base_files = importlib.import_module("test_proving_base_files")
build, gate, scripted = base_files.build, base_files.gate, base_files.scripted
TEXT = "def test_it():  # AC 1\n    assert True\n"
SENTENCE = "A base run sees whatever source its command's environment gives it."
PYTEST = "python -m pytest"
A, B = "tests/test_a.py", "tests/test_b.py"


def _run(tmp_path: Path, files: list[str], runs: dict[str, Any], declared: dict[str, Any], prefix: str,
         head: dict[str, str] | None = None) -> Any:
    # the code row's file is one the change adds: a marked row whose file did not change fails `ts-code-changed`, and no
    # base run starts while a criterion that needs no command fails (VCG-B6)
    root, base = build(tmp_path, base={"src/util.py": "VALUE = 1\n"},
                       head={**{f: TEXT for f in files}, "src/added.py": "X = 1\n", **(head or {})},
                       rows=[(f"1.{n}", "test", f, "AC 1", "") for n, f in enumerate(files, 1)]
                       + [("9.9", "code", "src/added.py", "", "")],
                       proof=[("AC 1", f, f"{prefix} {f}") for f in files], declared=declared)
    res, _ = gate(root, base, script={f"{prefix} {f}": run for f, run in runs.items()})
    return res


def _line(res: Any, file: str) -> str:
    return next(ln for ln in res.evidence.splitlines() if ln.startswith(f"`{file}` at the base"))


def test_ptb_ac13_a_base_run_line_holds_the_command_the_files_laid_the_exit_code_and_the_verdict(tmp_path: Path) -> None:
    # PTB-AC13, AC 1
    declared = {"commands": [PYTEST, "git --version"], "test_file_commands": [PYTEST], "test_helpers": ["fixtures"],
                "python_path": ["src"]}
    secret = "SECRET-OUTPUT-LINE"
    run = scripted(1, tail=f"{secret}\n1 failed, 2 passed in 0.1s")
    res = _run(tmp_path, [A], {A: run}, declared, PYTEST, head={"fixtures/data.json": "{}\n"})
    line = _line(res, A)
    assert line.startswith(f"`{A}` at the base: run"), line
    body = line.split("at the base: run", 1)[1]
    assert PYTEST in body and re.search(r"\b3 files\b", body) and "exit 1" in body, line
    assert "tests ran yes" in body and "fails without the change" in body, line
    assert A not in body, line  # no argument beyond the declared command
    assert secret not in res.evidence


def test_ptb_ac13_a_proof_table_command_is_shown_up_to_its_runner_and_a_run_that_ran_no_test_says_so(tmp_path: Path) -> None:
    # PTB-AC13, AC 1
    run = scripted(5, tail="no tests ran in 0.01s")
    res = _run(tmp_path, [A], {A: run}, {"python_path": ["src"]}, "pytest")
    body = _line(res, A).split("at the base: run", 1)[1]
    assert "pytest" in body and A not in body and "exit 5" in body and "tests ran no" in body, body
    assert "not verified" in body and "ran no test" in body, body


def test_ptb_ac13_a_run_that_did_not_start_has_the_exit_code_none(tmp_path: Path) -> None:
    # PTB-AC13, AC 1
    refused = scripted(None, not_started=True, extra={"refused": "overlay path names no file"})
    res = _run(tmp_path, [A], {A: refused}, {"python_path": ["src"]}, "pytest")
    line = _line(res, A)
    assert line.startswith(f"`{A}` at the base: not run") and "exit none" in line and "not verified" in line, line


def test_ptb_ac13_the_source_sentence_is_in_the_evidence_once_when_no_python_path_is_declared(tmp_path: Path) -> None:
    # PTB-AC13, AC 1
    runs = {A: scripted(1, tail="1 failed in 0.1s"), B: scripted(1, tail="1 failed in 0.1s")}
    none = _run(tmp_path / "none", [A, B], runs, {}, "pytest")
    assert none.evidence.count(SENTENCE) == 1, none.evidence
    empty = _run(tmp_path / "empty", [A, B], runs, {"python_path": []}, "pytest")
    assert SENTENCE not in empty.evidence
    listed = _run(tmp_path / "listed", [A, B], runs, {"python_path": ["src"]}, "pytest")
    assert SENTENCE not in listed.evidence
