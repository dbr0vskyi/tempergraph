"""Task n4, on the code check's comparison with the base (called by both gates): a command whose interpreter names a
module it cannot find, at the same exit code as the base, verified nothing (ts-code-empty); every other judgement is as
before (ts-code-base, ts-code-touch). The file builds its own stand-ins, so it passes alone."""

from __future__ import annotations

import importlib
from types import SimpleNamespace
from typing import Any

from pathlib import Path

import pytest
from tempergraph.package.loader import load_package

load_package(Path(__file__).resolve().parents[1])  # registers the package's modules
checks = importlib.import_module("tgwf_temperspec.checks")
CMD = "python -m nothing_here_at_all"


def _run(exit_code: int, tail: str) -> Any:
    return SimpleNamespace(exit_code=exit_code, tail=tail, not_started=False, timed_out=False, finished=True,
                           reused=True, duration_s=0.0, at_base=False)


def _compare(gate: Any, base: Any, changed: tuple[str, ...] = ()) -> Any:
    ctx = SimpleNamespace(
        unit="code", settings={}, facts={}, workdir=".", request={},
        git=SimpleNamespace(base="abc", changed_paths=list(changed)),
        run=lambda cmd, **kw: base)
    return checks._compared(ctx, CMD, gate, "ts-code-verify")


def _stood(found: Any) -> bool:
    return "environmental: it fails the same" in found.message


@pytest.mark.parametrize("program", ["python", "python3", "/usr/bin/python3.11", "<workdir>/.venv/bin/python"])
# ts-code-empty, AC 1
def test_ts_code_empty_ac1_an_interpreter_that_cannot_find_a_module_verified_nothing(program: str) -> None:
    tail = f"{program}: No module named nothing_here_at_all"
    found = _compare(_run(1, tail), _run(1, tail))
    assert found.status == "fail" and not _stood(found)
    assert "verified nothing" in found.message and "nor at the base commit" in found.message
    assert found.fix == checks.FIX_EMPTY and "module" in found.fix
    assert not hasattr(found, "record")  # no fact stands for a command that verified nothing


# ts-code-empty, AC 1
def test_ts_code_empty_ac1_a_count_of_tests_that_ran_keeps_it_environmental() -> None:
    tail = "python: No module named nothing_here_at_all\n2 failed, 1 passed in 0.3s"
    found = _compare(_run(1, tail), _run(1, tail))
    assert _stood(found) and hasattr(found, "record")


# ts-code-base, AC 3
def test_ts_code_base_ac3_a_traceback_line_of_a_test_that_ran_stays_environmental_and_recorded() -> None:
    tail = "E   ModuleNotFoundError: No module named 'nothing_here_at_all'\nFAILED t.py::test_a - Error"
    found = _compare(_run(1, tail), _run(1, tail))
    assert _stood(found) and found.record.split(" ", 3)[1] == "1"


# ts-code-touch, AC 3
def test_ts_code_touch_ac3_another_exit_code_is_judged_by_the_files_its_output_names() -> None:
    tail = "python: No module named nothing_here_at_all"
    other = _compare(_run(1, tail), _run(2, tail))
    assert "environmental: its output names no file the run changed" in other.message
    named = _compare(_run(1, tail + "\nsrc/changed.py"), _run(2, tail), changed=("src/changed.py",))
    assert named.status == "fail" and "caused by the change" in named.message


# ts-code-base, AC 3
def test_ts_code_base_ac3_a_command_that_exits_0_at_the_base_fails_the_check() -> None:
    tail = "python: No module named nothing_here_at_all"
    found = _compare(_run(1, tail), _run(0, ""))
    assert found.status == "fail" and "exits 0 at the base commit" in found.message
    assert found.fix == checks.FIX_COMMAND
