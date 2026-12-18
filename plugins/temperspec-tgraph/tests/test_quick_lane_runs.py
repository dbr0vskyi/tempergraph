"""Fixture runs of the quick lane through the real route, with the stand-in executor (i83).

AC 12: the order of units of a quick run with a small spec edit. AC 13: a blocking finding of the first review sends
the run back to the code step. AC 14: a quick run that edits three spec files is sent to triage by the code gate and
takes the plan lane. IRV-AC1 (IRV-B1): the review follows the code step in the quick lane. IRV-AC27 (IRV-B27): every
blocking finding of a quick run goes back to the code step.
"""
from __future__ import annotations

import dataclasses
import importlib
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from tempergraph.constants import ExitCode

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
tir = importlib.import_module("test_independent_review")
checks = importlib.import_module("tgwf_temperspec.checks")

SPECS = 3


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A repository whose base commit holds the specs the quick task edits."""
    root = tmp_path / "repo"
    root.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    (root / "README.md").write_text("scratch\n", encoding="utf-8")
    for i in range(1, SPECS + 1):
        path = root / tir.spec_path(i)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# Quick {i}\n\n## Behaviours\n\n### QK{i}-B0 Base\nWHEN a thing, THE app SHALL act\n",
                        encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, check=True, capture_output=True)
    return root


def lane_gate(ctx: Any) -> Any:
    """The code gate's real measure of the quick lane, with every other check of the gate left out."""
    return checks._result(ctx, checks._lane(ctx, "ts-code-lane"))


def _real_measure_spec() -> Any:
    from tempergraph.contracts import CallableRef

    spec = tir._spec()
    code = spec.units["code"]
    gate = dataclasses.replace(code.gate, check=CallableRef(module=__name__, qualname="lane_gate", func=lane_gate))
    return dataclasses.replace(spec, units={**spec.units, "code": dataclasses.replace(code, gate=gate)})


def _go_with(repo: Path, stand: Any, spec: Any) -> Any:
    from tempergraph.executors.registry import Registry
    from tempergraph.run.runner import RunSettings, start

    registry = Registry()
    registry.register(stand)
    return start(spec, tir.TASK, {"request": "x"}, repo, registry,
                 RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))


def _committed(repo: Path) -> list[str]:
    work = repo.parent / "repo.worktrees" / f"temperspec--{tir.TASK}"  # the run's own worktree
    return tir._git_out(work, "log", "--name-only", "--format=").split()


def _gate_units(repo: Path) -> list[str]:
    return [r["unit"] for r in tir._records(repo, "gate")]


# AC 12, IRV-AC1 (IRV-B1), RBV-AC6: the verdict unit follows the review and precedes the outcome gate
def test_ac12_a_quick_task_with_a_small_spec_edit_takes_triage_code_regeneration_review_and_the_outcome_gate(
        repo: Path) -> None:
    stand = tir.Stand(route="quick", quick_spec_files=1)
    out = _go_with(repo, stand, tir._spec())
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.units() == ["triage", "code", "independent_review"]
    assert not {"discovery", "plan", "expand", "phase"} & set(stand.units())
    gates = _gate_units(repo)
    order = [gates.index(u) for u in ("triage", "code", "regeneration", "independent_review", "review_verdict",
                                                  "outcome")]
    assert order == sorted(order)
    assert not {"discovery", "plan", "expand", "phase"} & set(gates)
    assert f"docs/tasks/{tir.TASK}.review.md" in _committed(repo)
    assert tir.spec_path(1) in _committed(repo) and "tests/test_app.py" in _committed(repo)


# AC 13, IRV-AC27 (IRV-B27, IRV-B11)
def test_ac13_a_blocking_finding_of_the_first_review_sends_the_quick_run_back_to_the_code_step(repo: Path) -> None:
    stand = tir.Stand(route="quick", reviews=[["1. `README.md:1` blocking: criterion 2 is not met"], ["None"]])
    out = _go_with(repo, stand, tir._spec())
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.units() == ["triage", "code", "independent_review", "code", "independent_review"]
    code_prompts = [s["prompt"] for s in stand.sessions if s["kind"] == "step" and s["unit"] == "code"]
    assert "criterion 2 is not met" in code_prompts[1] and "criterion 2 is not met" not in code_prompts[0]
    assert len(stand.readers) == 2 and tir._outcome_gates(repo)
    assert not tir._records(repo, "pause")


# AC 14, IRV-AC1 (IRV-B10)
def test_ac14_a_quick_run_that_edits_three_spec_files_is_sent_to_triage_and_takes_the_plan_lane(repo: Path) -> None:
    stand = tir.Stand(route="plan", back_to_triage=True, quick_spec_files=SPECS)
    out = _go_with(repo, stand, _real_measure_spec())
    assert out.exit_code is ExitCode.FINISHED, out.message
    units = stand.units()
    # the gate's finding reaches the code step, which answers `UPSTREAM triage`; the second triage says `plan`
    assert units[:4] == ["triage", "code", "code", "triage"] and units.count("triage") == 2
    assert units[4:] == ["discovery", "plan", "code", "independent_review"] or units[4:6] == ["plan", "code"]
    assert units[-2:] == ["code", "independent_review"] and "plan" in units
    assert stand.readers and all(r["scope.md"] == "" for r in stand.readers)
