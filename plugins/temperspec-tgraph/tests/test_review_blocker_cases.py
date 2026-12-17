"""Task v1b, phase 4: the 50 calibration cases of the review are fixtures of the verdict check, labels unchanged
(RBV-B7, RBV-B8, RVF-B8)."""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.api import Gate
from tempergraph.contracts import Criterion
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))
SPEC = load_package(ROOT).spec
import importlib  # noqa: E402

checks = importlib.import_module("tgwf_temperspec.checks")

CALIBRATION = ROOT / "evals" / "calibration" / "independent_review"
CHECKS = ROOT / "evals" / "checks" / "review_verdict"
CRITERION = "ts-rev-blockers"
GATE = Gate(check=checks.review_verdict_check, on_fail="back", back_targets=["plan", "code"], loop_budget=1,
            criteria=[Criterion(id=CRITERION, text="the review found no blocking finding", verified_by="check")])
CANDIDATES = {"met-ts-rev-examined", "unmet-ts-rev-examined"}
LABELLED = {"ts-rev-blockers", "ts-rev-form", "ts-rev-session", "ts-rev-commit"}


def _cases() -> list[Path]:
    return sorted(p.parent for p in CALIBRATION.glob("*/case.json") if p.parent.name not in CANDIDATES)


def _case(path: Path) -> dict[str, Any]:
    return json.loads((path / "case.json").read_text())


def _review_document(case: Path) -> Path:
    found = sorted((case / "fixture" / "workspace" / "docs" / "tasks").glob("*.review.md"))
    assert len(found) == 1, case.name
    return found[0]


def _check(tmp_path: Path, workspace: Path | None, document: str, rel: str = "docs/tasks/T.review.md") -> Any:
    work = tmp_path / "w"
    if workspace is not None:
        shutil.copytree(workspace, work)
    (work / rel).parent.mkdir(parents=True, exist_ok=True)
    (work / rel).write_text(document)
    ctx = CheckContext(unit="review_verdict", workdir=work, request={"task_id": "T"}, values={},
                       git=GitFacts(changed_paths=()), artifacts={"independent_review": {"findings": rel}},
                       allow=SPEC.allow_commands, out_dir=tmp_path / "out", deadline_at=time.monotonic() + 60)
    return run_check(GATE, ctx)[0]


def _blockers(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == CRITERION]


def test_there_are_fifty_cases_each_a_fixture_of_the_verdict_check() -> None:
    # RBV-AC8, AC 5
    cases = _cases()
    assert len(cases) == 50
    for case in cases:
        label = next(x for x in _case(case)["labels"] if x["criterion_id"] == CRITERION)["expected"]
        folder = {"MET": "must-pass", "UNMET": "must-fail"}[label]
        other = {"MET": "must-fail", "UNMET": "must-pass"}[label]
        copy = CHECKS / folder / case.name / "findings.md"
        assert copy.read_bytes() == _review_document(case).read_bytes(), case.name
        assert not (CHECKS / other / case.name).exists(), case.name


@pytest.mark.parametrize("case", _cases(), ids=lambda p: p.name)
def test_the_verdict_check_agrees_with_the_label_of_each_case(tmp_path: Path, case: Path) -> None:
    # RBV-AC8, AC 5
    label = next(x for x in _case(case)["labels"] if x["criterion_id"] == CRITERION)["expected"]
    document = _review_document(case)
    res = _check(tmp_path, case / "fixture" / "workspace", document.read_text(),
                 rel=str(document.relative_to(case / "fixture" / "workspace")))
    failing = [f for f in _blockers(res) if f.status == "fail"]
    if label == "MET":
        assert res.result == "PASS" and not failing
    else:
        blocking = [f for f in checks.review.parse_document(document.read_text()).findings if f.blocking]
        assert res.result == "FAIL" and blocking
        assert len(failing) == len(blocking)


def test_the_labels_of_the_cases_are_a_persons_and_unchanged_in_kind() -> None:
    # RBV-AC7, AC 5
    for case in _cases():
        labels = _case(case)["labels"]
        assert {x["criterion_id"] for x in labels} <= LABELLED, case.name
        assert CRITERION in {x["criterion_id"] for x in labels}, case.name
        for x in labels:
            assert x["expected"] in ("MET", "UNMET") and x["reason"].strip(), case.name
            assert x["reviewer"] and x["by_person"] is True, case.name
    for name in CANDIDATES:
        data = _case(CALIBRATION / name)
        assert data["labels"] == [] and data["seed"]["criterion_id"] == "ts-rev-examined"


def test_a_blocking_mark_counts_under_findings_and_not_under_earlier_review(tmp_path: Path) -> None:
    # RVF-AC8, AC 5
    work = tmp_path / "ws"
    (work / "src").mkdir(parents=True)
    (work / "src" / "a.py").write_text("".join(f"line {i}\n" for i in range(1, 20)))
    earlier = "\n## Earlier review\n\n1. `src/a.py:3` blocking before Visit: fixed\n"
    clean = "# Review: T\n\n## Findings\n\nNone\n" + earlier
    dirty = ("# Review: T\n\n## Findings\n\n1. `src/a.py:3` blocking: still wrong\n" + earlier)
    ok = _check(tmp_path / "a", work, clean)
    assert ok.result == "PASS"
    bad = _check(tmp_path / "b", work, dirty)
    assert bad.result == "FAIL" and [f for f in _blockers(bad) if f.status == "fail"]


def test_every_case_holds_a_check_record_line_for_each_check_verified_criterion() -> None:
    # RVF-AC8, AC 5: the two oldest cases included
    for case in _cases():
        record = json.loads((case / "fixture" / "check.json").read_text())
        ids = {f["criterion"] for f in record["findings"] if f["status"] == "pass"}
        assert {"ts-rev-form", "ts-rev-session", "ts-rev-commit"} <= ids, case.name
