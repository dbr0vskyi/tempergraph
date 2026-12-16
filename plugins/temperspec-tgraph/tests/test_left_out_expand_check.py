"""CTD-AC9 to CTD-AC11: the expand check demands no proof row for a criterion the thread's adjustment leaves out.
Real runs of the check on a scratch repository; the file builds its own."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, git_facts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
PLAN = "docs/plans/t.plan.md"
NOTE = "docs/tasks/t.triage.md"
THREE = "## Acceptance criteria\n\n1. first\n2. second\n3. third\n"


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


def _write(root: Path, path: str, text: str) -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text, encoding="utf-8")


def _plan_text(proofs: list[str]) -> str:
    proof_rows = "\n".join(f"| {c} | `tests/test_a.py` | `git --version` |" for c in proofs)
    return (
        "---\ntask: t\ncomplexity: complex\nstatus: planned\nspecs: []\n---\n\n# Plan: t\n\n"
        "## 0. Hand-off\n\n- Triage note: `docs/tasks/t.triage.md`\n\n"
        "## 1. Requirements\n\n| Req | Criteria | Statement | Spec ids |\n|---|---|---|---|\n| R1 | AC 1 | x | |\n\n"
        "## 2. Phases\n\n### Phase 1: part\n\nGoal: part is in place.\nWeight: light\n\n"
        "| Row | Kind | Req | File | Proves | Change | Completed |\n|---|---|---|---|---|---|---|\n"
        "| 1.1 | test | R1 | `tests/test_a.py` | AC 1 | Assert it | |\n\n"
        f"## 3. Verification\n\n- `git --version`\n\n| Criterion | Test | Command |\n|---|---|---|\n{proof_rows}\n\n"
        "## 4. Docs to update\n\n- None\n")


def _tests(root: Path, proofs: list[str], adjustment: dict[str, Any] | None) -> tuple[list[Any], str]:
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    _write(root, "tests/test_a.py", "base\n")
    _write(root, NOTE, "# Triage\n\n" + THREE)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    base = _git(root, "rev-parse", "HEAD").strip()
    _write(root, PLAN, _plan_text(proofs))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "docs(temperspec): expand for t")
    ctx = CheckContext(unit="expand", workdir=root, request={}, artifacts={"expand": {"phases": PLAN},
                                                                             "triage": {"triage_note": NOTE}},
                       values={}, git=git_facts(root, base), allow=SPEC.allow_commands, adjustment=adjustment,
                       out_dir=root.parent / f"{root.name}.out", deadline_at=time.monotonic() + 60)
    res, _ = run_check(SPEC.units["expand"].gate, ctx)
    return [f for f in res.findings if f.status == "fail" and f.criterion == "ts-exp-tests"], res.evidence or ""


def _left(label: str = "c3") -> dict[str, Any]:
    return {"left_out": [{"label": label, "reason": "not this time"}]}


def test_a_left_out_criterion_needs_no_proof_row_and_is_named(tmp_path: Path) -> None:
    # CTD-AC9, AC 2
    failing, evidence = _tests(tmp_path / "a", ["AC 1", "AC 2"], _left())
    assert not failing, [f.message for f in failing]
    assert "criterion 3 is left out by the thread's adjustment" in evidence
    failing, _ = _tests(tmp_path / "b", ["AC 1"], _left())
    assert any("criterion 2" in f.message for f in failing)
    failing, _ = _tests(tmp_path / "c", ["AC 1", "AC 2", "AC 3"], _left())
    assert not failing, [f.message for f in failing]


def test_a_label_naming_no_criterion_a_changed_entry_or_no_adjustment_skip_nothing(tmp_path: Path) -> None:
    # CTD-AC10, AC 2
    cases = {"docs": _left("docs"), "c4": _left("c4"),
             "changed": {"changed": [{"label": "c3", "reason": "reworded"}]}, "none": None}
    for name, adjustment in cases.items():
        failing, evidence = _tests(tmp_path / name, ["AC 1", "AC 2"], adjustment)
        assert any("criterion 3" in f.message for f in failing), name
        assert "left out by the thread's adjustment" not in evidence, name
