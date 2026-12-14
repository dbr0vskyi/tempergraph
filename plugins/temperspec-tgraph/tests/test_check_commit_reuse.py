"""A later attempt of the plan gate or the expand gate that changed only the plan reuses the reads of a file at a fixed
commit (spec check-commit-reads, CMR-B3, CMR-AC4). The fixtures are real git repositories; each attempt's record of the
commands it asked for is read for the state of every command (`command_entries`)."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import test_check_commit_reads as reads
import test_decision_accepted as acc
from tempergraph.run.checks import CheckContext, command_entries, git_facts, run_check

PLAN = reads.PLAN
TRIAGE = reads.TRIAGE
OWNERS = 8


def _attempt(root: Path, base: str, store: Path, tag: str, unit: str = "plan") -> list[dict[str, Any]]:
    """One attempt of a gate over the same reuse store; the entries of its record, in order."""
    key = {"plan": {"plan": PLAN}, "expand": {"phases": PLAN}}[unit]
    ctx = CheckContext(unit=unit, workdir=root, request={}, artifacts={unit: key, "triage": {"triage_note": TRIAGE}},
                       values={}, git=git_facts(root, base), allow=reads.SPEC.allow_commands,
                       out_dir=root.parent / f"{root.name}.{tag}.out", deadline_at=time.monotonic() + 120,
                       reuse_store=store)
    res = run_check(reads.SPEC.units[unit].gate, ctx)[0]
    return command_entries(res.runs)[0]


def _commit_plan(root: Path, text: str, message: str) -> None:
    acc._write(root, PLAN, text)
    acc._git(root, "add", "-A")
    acc._git(root, "commit", "-q", "-m", message)


def _states(entries: list[dict[str, Any]]) -> list[str]:
    return [e["state"] for e in entries]


def test_cmr_ac4_a_retry_that_changed_only_the_plan_reuses_the_reads_of_a_file_at_the_base(tmp_path: Path) -> None:
    # CMR-AC4, AC 2
    root = tmp_path / "r"
    base = reads._plan_repo(root, 1)
    store = tmp_path / "runs.jsonl"
    first = _attempt(root, base, store, "a")
    assert "reused" not in _states(first)

    _commit_plan(root, reads._plan_text(OWNERS), "docs(temperspec): plan for t")
    second = _attempt(root, base, store, "b")
    # every command asked is still listed, and the reads of the base are answered from the first attempt
    assert len(second) >= 1
    assert _states(second).count("reused") >= 1
    plain_run = _states(second).count("run")

    # a retry whose new plan names a base file the first plan did not name: that read starts a process
    _commit_plan(root, reads._plan_text(OWNERS).replace(
        "\n\n## 3. Verification", "\n| 1.99 | remove | R1 | `src/tool/__init__.py` | | Remove it | |\n\n## 3. Verification"),
        "docs(temperspec): plan for t")
    third = _attempt(root, base, store, "c")
    assert len(third) == len(second) + 1
    assert _states(third).count("run") == plain_run + 1
    assert _states(third).count("reused") == _states(second).count("reused")


def test_cmr_ac4_a_read_of_a_commit_is_answered_whatever_else_the_workspace_holds(tmp_path: Path) -> None:
    # CMR-AC4, AC 2: a file of a commit is the same bytes in every attempt, so the answer does not rest on the files
    # of the workspace (the engine would read each of them to know otherwise)
    root = tmp_path / "r"
    base = reads._plan_repo(root, 1)
    store = tmp_path / "runs.jsonl"
    _attempt(root, base, store, "a")
    _commit_plan(root, reads._plan_text(OWNERS), "docs(temperspec): plan for t")
    plan_only = _attempt(root, base, store, "b")
    acc._write(root, "notes/unrelated.md", "A file no read of a commit depends on.\n")
    acc._write(root, "src/tool/m0.py", "VALUE = 42\n")
    other_files = _attempt(root, base, store, "c")
    assert _states(plan_only).count("reused") >= 1
    assert _states(other_files) == _states(plan_only)


def test_cmr_ac4_the_expand_check_reuses_the_read_of_the_plan_at_an_earlier_commit(tmp_path: Path) -> None:
    # CMR-AC4, AC 2
    root = tmp_path / "r"
    base = reads._plan_repo(root, 1)
    marked = reads._plan_text(OWNERS).replace("| Change it | |", "| Change it | ✓ 2026-12-14 |", 1)
    _commit_plan(root, marked, "feat(temperspec): phase for t")
    store = tmp_path / "runs.jsonl"
    first = _attempt(root, base, store, "a", unit="expand")
    assert "reused" not in _states(first)

    _commit_plan(root, marked + "\nA later note.\n", "docs(temperspec): expand for t")
    second = _attempt(root, base, store, "b", unit="expand")
    assert len(second) == len(first)
    assert _states(second).count("reused") >= 1
