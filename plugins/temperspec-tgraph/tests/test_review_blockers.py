"""Task v1b: the review's check decides `ts-rev-blockers`, the step a blocking finding goes back to and the statement
of a finding marked `cannot be met` (RBV-B1 to RBV-B5, JRD-B15).

Each test runs `review_check` on a findings document, through the engine's own `run_check` on a gate with no judge,
two back targets and `on_fail: back`, so that the engine's refusals of a result with no target are in the way."""

from __future__ import annotations

import dataclasses
import importlib
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")

CRITERION = "ts-rev-blockers"
GATE = dataclasses.replace(SPEC.units["independent_review"].gate, judge=None, on_fail="back",
                           back_targets=("plan", "code"))
CHANGED = ("src/a.py",)


@pytest.fixture(autouse=True)
def _valid_inputs(monkeypatch: pytest.MonkeyPatch) -> None:
    """The reader's inputs, the session record and the commit state are fine: only the document is under test."""
    monkeypatch.setattr(checks, "_review_inputs", lambda ctx, changed: [])
    monkeypatch.setattr(checks, "_review_session", lambda ctx, criterion: [checks._ok(criterion)])
    monkeypatch.setattr(checks, "_committed", lambda ctx, criterion: checks._ok(criterion))
    monkeypatch.setattr(checks, "_first_trip", lambda ctx: "plan")


def _run(tmp_path: Path, document: str | None, *, quick: bool = False, changed: tuple[str, ...] = CHANGED) -> Any:
    (tmp_path / "src").mkdir(parents=True, exist_ok=True)
    (tmp_path / "src" / "a.py").write_text("".join(f"line {i}\n" for i in range(1, 51)))
    (tmp_path / "src" / "b.py").write_text("".join(f"line {i}\n" for i in range(1, 51)))
    (tmp_path / "docs" / "tasks").mkdir(parents=True, exist_ok=True)
    if document is not None:
        (tmp_path / "docs" / "tasks" / "v1.review.md").write_text(document)
    ctx = CheckContext(unit="independent_review", workdir=tmp_path, request={"task_id": "v1"},
                       values={"triage": {"route": "quick"}} if quick else {}, git=GitFacts(changed_paths=changed),
                       artifacts={"independent_review": {"findings": "docs/tasks/v1.review.md"}},
                       allow=SPEC.allow_commands, out_dir=tmp_path.parent / f"{tmp_path.name}.out",
                       deadline_at=time.monotonic() + 60)
    return run_check(GATE, ctx)[0]


def _doc(*items: str, earlier: tuple[str, ...] = ()) -> str:
    text = "# Review: v1\n\n## Findings\n\n" + "\n".join(items or ("None",)) + "\n"
    if earlier:
        text += "\n## Earlier review\n\n" + "\n".join(earlier) + "\n"
    return text


def _blockers(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == CRITERION]


def _failed(res: Any) -> bool:
    """The criterion is not met: a finding of it that is not a pass."""
    return res.result != "PASS" and any(f.status != "pass" for f in _blockers(res))


MIXED = _doc("1. `src/a.py:3` blocking: first", "2. `src/a.py:4` not blocking: second",
             "3. `src/b.py:5` blocking: third")


def test_rbv_ac1_each_blocking_finding_fails_the_criterion_by_number_in_order(tmp_path: Path) -> None:
    # RBV-AC1, AC 1
    res = _run(tmp_path, MIXED)
    failing = [f for f in _blockers(res) if f.status == "fail"]
    assert [(f.place, f.message) for f in failing] == [("src/a.py:3", "finding 1: first"),
                                                       ("src/b.py:5", "finding 3: third")]
    assert res.result == "FAIL"


@pytest.mark.parametrize("document", [_doc("1. `src/a.py:3` not blocking: fine"), _doc("None")],
                         ids=["not-blocking", "none"])
def test_rbv_ac1_no_blocking_finding_passes_the_criterion(tmp_path: Path, document: str) -> None:
    # RBV-AC1, AC 1
    res = _run(tmp_path, document)
    assert res.result == "PASS" and res.back_to is None
    assert [f.status for f in _blockers(res)] == ["pass"]


@pytest.mark.parametrize("document", [
    None, "", "# Review: v1\n\nno sections\n", "# Review: v1\n\n## Findings\n\n",
    "# Review: v1\n\n## Findings\n\nnothing wrong here.\n",
    _doc("1. `src/missing.py:3` blocking: a file that does not exist"),
    _doc("1. `src/a.py:3` maybe: a mark that is none of three"),
], ids=["missing", "empty", "no-section", "empty-section", "sentence", "no-file", "bad-mark"])
def test_rbv_ac2_a_document_that_cannot_be_read_never_means_no_blocker(tmp_path: Path, document: str | None) -> None:
    # RBV-AC2, RVF-AC4, AC 2, RBV-AC3: no judge is consulted, the reader is retried, no step is named
    res = _run(tmp_path, document)
    assert res.result == "FAIL" and _failed(res)
    assert res.back_to is None
    assert not [f for f in res.findings if f.status == "fail"]  # the engine retries, it does not refuse
    assert res.evidence.strip()


def test_rbv_ac4_the_step_is_code_for_changed_files_and_plan_for_untouched_ones(tmp_path: Path) -> None:
    # RBV-AC4, AC 3
    assert _run(tmp_path / "a", _doc("1. `src/a.py:3` blocking: x", "2. `src/a.py:9` blocking: y")).back_to == "code"
    assert _run(tmp_path / "b", _doc("1. `src/b.py:3` blocking: x")).back_to == "plan"
    assert _run(tmp_path / "c", _doc("1. `src/a.py:3` blocking: x", "2. `src/b.py:3` blocking: y")).back_to == "plan"


def test_rbv_ac4_the_quick_lane_goes_to_code_whichever_file(tmp_path: Path) -> None:
    # RBV-AC4 (IRV-B27), AC 3
    assert _run(tmp_path, _doc("1. `src/b.py:3` blocking: x"), quick=True).back_to == "code"


def test_rbv_ac4_a_second_review_is_held_to_the_step_of_the_first_trip(tmp_path: Path) -> None:
    # RBV-AC4 (IRV-B12), AC 3: the first trip went to `plan`, the finding is on a changed file
    second = _doc("1. `src/a.py:3` blocking: x", earlier=("1. `src/a.py:3` blocking: before Visit: fixed",))
    assert _run(tmp_path, second).back_to == "plan"


def test_rbv_ac4_the_reason_numbers_each_blocking_finding_and_a_clean_review_names_no_step(tmp_path: Path) -> None:
    # RBV-AC4 (IRV-B11), AC 3
    res = _run(tmp_path / "a", MIXED)
    assert "1. `src/a.py:3` first" in res.evidence and "3. `src/b.py:5` third" in res.evidence
    assert "second" not in res.evidence
    assert _run(tmp_path / "b", _doc("1. `src/a.py:3` not blocking: fine")).back_to is None


def test_jrd_ac17_a_finding_marked_cannot_be_met_is_stated_and_passes_the_criterion(tmp_path: Path) -> None:
    # JRD-AC17, IRV-B28, AC 4
    res = _run(tmp_path, _doc("1. `src/a.py:3` cannot be met: criterion 2 names a file no step can make"))
    assert res.cannot_be_met == {CRITERION: "1. `src/a.py:3` criterion 2 names a file no step can make"}
    assert res.result == "PASS" and res.back_to is None
    assert [f.status for f in _blockers(res)] == ["pass"]


def test_jrd_ac17_a_blocking_finding_beside_the_statement_is_listed_and_names_no_step(tmp_path: Path) -> None:
    # JRD-AC17, IRV-B28, AC 4
    res = _run(tmp_path, _doc("1. `src/a.py:3` cannot be met: the fact", "2. `src/a.py:4` blocking: a defect"))
    assert CRITERION in res.cannot_be_met and "the fact" in res.cannot_be_met[CRITERION]
    assert res.back_to is None
    assert "2. `src/a.py:4` a defect" in res.evidence
