"""Fixture runs of the code gate: the command of a proving test file taken from the plan's proof table is used only
when its words after the runner are the file's path (PTB-B15), and a declared command runs whatever the proof table
holds. The file builds its own repository, so it passes alone."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
base_files = importlib.import_module("test_proving_base_files")
build, gate, without, scripted, VERIFY = (base_files.build, base_files.gate, base_files.without, base_files.scripted,
                                          base_files.VERIFY)
TEST_A, JS = "tests/test_a.py", "web/src/a.test.js"
REASON = "the plan's command carries an argument that is not the file"


def _run(tmp_path: Path, file: str, proof_command: str, declared: dict[str, Any]) -> tuple[Any, list[str]]:
    declared = {"python_path": ["src"], **declared}
    root, base = build(tmp_path, base={"src/util.py": "U = 0\n"}, head={file: "// AC 1\n", "src/util.py": "U = 1\n"},
                       rows=[("1.1", "test", file, "AC 1", ""), ("1.2", "code", "src/util.py", "", "")],
                       proof=[("AC 1", file, proof_command), ("AC 2", file, proof_command)], declared=declared)
    script = {proof_command: scripted(1, tail="1 failed"), f"pytest -q {file}": scripted(1, tail="1 failed")}
    res, ctx = gate(root, base, script=script)
    return res, [c for c, _ in ctx.base_calls if c != VERIFY]


def _line(res: Any, file: str) -> str:
    return next(ln for ln in res.evidence.splitlines() if f"`{file}` at the base" in ln)


def test_ptb_ac12_a_proof_table_command_with_an_argument_that_is_not_the_file_starts_no_base_run(tmp_path: Path) -> None:
    # PTB-AC12, AC 2
    for n, command in enumerate((f"pytest -k session {TEST_A}", f"pytest {TEST_A} tests/test_b.py")):
        res, calls = _run(tmp_path / str(n), TEST_A, command, {})
        assert calls == [], command
        assert "not verified" in _line(res, TEST_A) and REASON in _line(res, TEST_A), res.evidence
        assert [f for f in without(res) if f.status == "fail"] == [], res.evidence


def test_ptb_ac12_a_lone_double_dash_before_the_file_and_a_folder_prefix_start_the_base_run(tmp_path: Path) -> None:
    # PTB-AC12, AC 2
    _, calls = _run(tmp_path / "a", TEST_A, f"pytest -- {TEST_A}", {})
    assert calls == [f"pytest -- {TEST_A}"]
    npm = "cd web && npm test -- src/a.test.js"
    _, calls = _run(tmp_path / "b", JS, npm, {"commands": ["pytest", "npm test", VERIFY]})
    assert calls == [npm]


def test_ptb_ac12_a_declared_command_runs_whatever_the_proof_table_holds(tmp_path: Path) -> None:
    # PTB-AC12, AC 2
    res, calls = _run(tmp_path, TEST_A, f"pytest -k session {TEST_A}", {"test_file_commands": ["pytest -q"]})
    assert calls == [f"pytest -q {TEST_A}"], res.evidence
    assert "not verified" not in _line(res, TEST_A)


def test_ptb_ac12_a_command_that_runs_in_a_folder_that_does_not_hold_the_file_starts_no_base_run(tmp_path: Path) -> None:
    # PTB-AC12, AC 2: `other/tests/test_a.py` fails at the base, so a run there would pass for the file's own proof
    failing, vacuous = "def test_it():\n    assert False\n", "def test_it():  # AC 1\n    assert True\n"
    for n, (command, started) in enumerate(((f"cd other && pytest {TEST_A}", False), (f"cd . && pytest {TEST_A}", True))):
        root, base = build(tmp_path / str(n), base={"src/util.py": "U = 0\n", f"other/{TEST_A}": failing},
                           head={TEST_A: vacuous, "src/util.py": "U = 1\n"},
                           rows=[("1.1", "test", TEST_A, "AC 1", ""), ("1.2", "code", "src/util.py", "", "")],
                           proof=[("AC 1", TEST_A, command)], declared={"python_path": ["src"]})
        res, ctx = gate(root, base)
        assert bool([c for c, _ in ctx.base_calls if c != VERIFY]) is started, res.evidence
        line = _line(res, TEST_A)
        if started:
            assert "passes without the change" in line, line
        else:
            assert "not verified" in line and REASON in line and "fails without the change" not in line, line
