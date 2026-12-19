"""Fixture runs of the code gate that make no base run: on the quick lane, with no test row and with no command for a
proving test file the criterion is not applicable; with a command for some files it is not (PTB-B12). The file builds
its own repository, so it passes alone."""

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
commands_run = importlib.import_module("test_verification_commands_run")
A, B = "tests/test_a.py", "web/src/b.test.js"
TEXT = "def test_a():  # AC 1\n    assert True\n"


def _other_failures(res: Any) -> list[str]:
    return [f.criterion for f in res.findings if f.criterion != base_files.CRITERION and f.status == "fail"]


def _na(res: Any, reason: str, others: list[str] | None = None) -> None:
    """`others`: the criteria the fixture's own plan fails whatever the base run does (the quick fixture's report)."""
    (found,) = without(res)
    assert found.status == "n_a" and reason in found.message, found
    assert _other_failures(res) == (others or []), res.evidence


def test_ptb_ac9_the_quick_lane_has_no_base_run(tmp_path: Path) -> None:
    # PTB-AC9, AC 5
    env = commands_run._repo(tmp_path, quick=True)
    res = commands_run._code(env)
    _na(res, "quick lane")  # every criterion that needs no command passes, so the criteria after the commands are decided
    assert not any(r["at_base"] for r in res.runs)


def test_ptb_ac9_a_plan_with_no_test_row_has_no_base_run(tmp_path: Path) -> None:
    # PTB-AC9, AC 5
    root, base = build(tmp_path, base={"src/util.py": "VALUE = 1\n"}, head={"src/other.py": "X = 1\n"},
                       rows=[("1.1", "code", "src/other.py", "", "")], proof=[])
    res, ctx = gate(root, base)
    _na(res, "no row of kind `test`")
    assert ctx.base_calls == []


def test_ptb_ac9_a_repository_with_no_command_for_any_proving_file_has_no_base_run(tmp_path: Path) -> None:
    # PTB-AC9, AC 5
    root, base = build(tmp_path, base={"src/util.py": "VALUE = 1\n"}, head={A: TEXT, "src/other.py": "X = 1\n"},
                       rows=[("1.1", "test", A, "AC 1", ""), ("1.2", "code", "src/other.py", "", "")],
                       proof=[("AC 1", A, "pytest")])
    res, ctx = gate(root, base)
    _na(res, "no command that runs one test file")
    assert ctx.base_calls == []


def test_ptb_ac9_a_plan_where_only_some_files_have_a_command_is_applicable_and_names_the_others_not_run(
        tmp_path: Path) -> None:
    # PTB-AC9, AC 5
    root, base = build(tmp_path, base={"src/util.py": "VALUE = 1\n"},
                       head={A: TEXT, B: "// AC 2\n", "src/other.py": "X = 1\n"},
                       rows=[("1.1", "test", A, "AC 1", ""), ("1.2", "test", B, "AC 2", ""),
                             ("1.3", "code", "src/other.py", "", "")],
                       proof=[("AC 1", A, f"pytest {A}"), ("AC 2", B, "git --version")], declared={"python_path": ["src"]})
    res, ctx = gate(root, base, script={f"pytest {A}": scripted(1)})
    assert [c for c, _ in ctx.base_calls] == [f"pytest {A}"]
    assert all(f.status != "n_a" for f in without(res))
    line = next(ln for ln in res.evidence.splitlines() if B in ln and "at the base" in ln)
    assert "not run" in line and "no command" in line
