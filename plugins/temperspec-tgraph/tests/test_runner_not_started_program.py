"""Task p6, on the code check's comparison with the base (called by both gates): a command whose program is not on the
machine at the gate and at the base is environmental with no fact; a program that runs at the base, a run with no base
commit and a command not started for another reason fail plainly (RNS-AC1, RNS-AC3). The file builds its own
stand-ins, so it passes alone."""

from __future__ import annotations

import importlib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from tempergraph.package.loader import load_package

load_package(Path(__file__).resolve().parents[1])  # registers the package's modules
checks = importlib.import_module("tgwf_temperspec.checks")
PROGRAM = "no_such_program_for_p6"
CMD = f"cd some/folder && {PROGRAM} --run --with-a-very-long-argument-list-that-goes-on-and-on-and-on-and-on-and-on"


def _run(exit_code: int | None, tail: str = "", *, not_started: bool = False, reason: str = "") -> Any:
    return SimpleNamespace(exit_code=exit_code, tail=tail, not_started=not_started, timed_out=False,
                           finished=not not_started, reused=True, duration_s=0.0, at_base=False, reason=reason)


def _missing() -> Any:
    return _run(None, not_started=True, reason="runner missing")


def _compare(gate: Any, base: Any, *, base_commit: str | None = "abc", cmd: str = CMD) -> tuple[Any, list[Any]]:
    asked: list[Any] = []

    def run(command: str, **kw: Any) -> Any:
        asked.append(kw)
        return base

    ctx = SimpleNamespace(unit="code", settings={}, facts={}, workdir=".", request={},
                          git=SimpleNamespace(base=base_commit, changed_paths=[]), run=run)
    return checks._compared(ctx, cmd, gate, "ts-code-verify"), asked


def test_a_program_missing_at_the_gate_and_the_base_is_environmental_with_no_fact() -> None:
    # RNS-AC1, AC 1
    found, asked = _compare(_missing(), _missing())
    assert found.status == "fail" and isinstance(found, checks._Environmental)
    assert found.record == ""
    assert len(asked) == 1 and asked[0].get("at_base") is True and asked[0].get("reuse") is True


@pytest.mark.parametrize("base", [_run(0, ""), _run(1, "boom"), _run(127, "not found")])
def test_a_program_that_runs_at_the_base_fails_plainly_and_is_retried(base: Any) -> None:
    # RNS-AC1, AC 1
    found, _ = _compare(_missing(), base)
    assert found.status == "fail" and not isinstance(found, checks._Environmental)
    assert found.fix != checks.FIX_MISSING


def test_a_run_with_no_base_commit_fails_as_not_compared() -> None:
    # RNS-AC1, AC 1
    found, asked = _compare(_missing(), _missing(), base_commit=None)
    assert found.status == "fail" and not isinstance(found, checks._Environmental)
    assert "not compared" in found.message and asked == []


@pytest.mark.parametrize("reason", ["no turn", "no time left", "command refused"])
def test_a_command_not_started_for_another_reason_fails_plainly_with_no_base_run(reason: str) -> None:
    # RNS-AC1, AC 1
    found, asked = _compare(_run(None, not_started=True, reason=reason), _missing())
    assert found.status == "fail" and not isinstance(found, checks._Environmental)
    assert asked == []


def test_the_finding_of_a_missing_program_names_what_is_missing_and_what_to_repair() -> None:
    # RNS-AC3, AC 1
    found, _ = _compare(_missing(), _missing())
    assert len(found.message) <= 200
    assert CMD[:60] in found.message and PROGRAM in found.message
    assert "runner did not start" in found.message
    assert "only exit codes were compared" not in found.message + found.detail
    assert CMD in found.detail and PROGRAM in found.detail and "install" in found.detail
    assert "code step cannot" in found.fix and "retry" not in found.fix
    assert "only exit codes were compared" not in found.fix
