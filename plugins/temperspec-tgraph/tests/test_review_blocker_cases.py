"""Task v1b: the 50 calibration cases of the review are fixtures of the verdict check, with the labels unchanged.

Each labelled case of `evals/calibration/independent_review/` has a check case of the same name under
`evals/checks/review_verdict/` (`must-pass/` for a `MET` label of `ts-rev-blockers`, `must-fail/` for `UNMET`),
built from the case's review document; `review_verdict_check` agrees with every label."""

from __future__ import annotations

import importlib
import json
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")

CALIBRATION = ROOT / "evals" / "calibration" / "independent_review"
CHECK_CASES = ROOT / "evals" / "checks" / "review_verdict"
CRITERION = "ts-rev-blockers"
LABELLED = ("ts-rev-blockers", "ts-rev-form", "ts-rev-session", "ts-rev-commit")
BLOCKING = re.compile(r"^\d+\. `[^`]+` blocking:", re.MULTILINE)


def _cases() -> list[Path]:
    return sorted(p.parent for p in CALIBRATION.glob("*/case.json")
                  if json.loads(p.read_text(encoding="utf-8")).get("labels"))


def _case(path: Path) -> dict[str, Any]:
    return json.loads((path / "case.json").read_text(encoding="utf-8"))


def _label(path: Path, criterion: str = CRITERION) -> dict[str, Any]:
    return next(x for x in _case(path)["labels"] if x["criterion_id"] == criterion)


def _document(path: Path) -> Path:
    found = sorted((path / "fixture" / "workspace").rglob("*.review.md"))
    assert len(found) == 1, path
    return found[0]


def _check(work: Path, relative: str) -> Any:
    ctx = CheckContext(unit="review_verdict", workdir=work, request={"task_id": "v1"}, values={},
                       artifacts={"independent_review": {"findings": relative}}, git=GitFacts(),
                       allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    return checks.review_verdict_check(ctx)


def _blockers(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == CRITERION]


def test_fifty_cases_are_found() -> None:
    # RBV-AC8, AC 5
    assert len(_cases()) == 50


@pytest.mark.parametrize("case", _cases(), ids=lambda p: p.name)
def test_each_case_is_a_check_case_of_the_verdict_check_that_agrees_with_its_label(case: Path, tmp_path: Path) -> None:
    # RBV-AC8, AC 5
    expected = _label(case)["expected"]
    folder = {"MET": "must-pass", "UNMET": "must-fail"}[expected]
    other = {"must-pass": "must-fail", "must-fail": "must-pass"}[folder]
    fixture = CHECK_CASES / folder / case.name
    assert not (CHECK_CASES / other / case.name).exists()
    document = _document(case)
    assert (fixture / "findings.md").read_bytes() == document.read_bytes()

    work = tmp_path / "work"
    shutil.copytree(case / "fixture" / "workspace", work)
    shutil.copyfile(fixture / "findings.md", work / document.relative_to(case / "fixture" / "workspace"))
    res = _check(work, document.relative_to(case / "fixture" / "workspace").as_posix())
    found = _blockers(res)
    text = (fixture / "findings.md").read_text(encoding="utf-8")
    findings_part = text.split("## Earlier review")[0]
    if expected == "MET":
        assert res.result == "PASS", res.evidence
        assert [f.status for f in found] == ["pass"]
    else:
        assert res.result == "FAIL"
        failing = [f for f in found if f.status == "fail"]
        assert failing and len(failing) == len(BLOCKING.findall(findings_part))


def test_the_check_cases_are_exactly_the_calibration_cases() -> None:
    # RBV-AC8, AC 5: none deleted, none extra; the one folder `1-none` is the engine's stand-in run fixture (a document
    # whose `Findings` is `None`, byte-equal to the review unit's own), which no calibration case names
    names = {p.name for p in _cases()}
    held = {p.name for folder in ("must-pass", "must-fail") for p in (CHECK_CASES / folder).iterdir() if p.is_dir()}
    assert held - {"1-none"} == names
    assert (CHECK_CASES / "must-pass" / "1-none" / "findings.md").read_text(encoding="utf-8").splitlines()[-1] == "None"


def test_every_label_is_unchanged_in_form_and_the_examined_criterion_is_unlabelled() -> None:
    # RBV-AC7, AC 5
    for case in _cases():
        for label in _case(case)["labels"]:
            assert label["criterion_id"] in LABELLED, case.name
            assert label["expected"] in ("MET", "UNMET") and label["reason"].strip(), case.name
            assert label["reviewer"] and label["by_person"] is True, case.name
    for name, expected in (("met-ts-rev-examined", "MET"), ("unmet-ts-rev-examined", "UNMET")):
        data = _case(CALIBRATION / name)
        assert data["labels"] == []
        assert data["seed"]["criterion_id"] == "ts-rev-examined" and data["seed"]["expected"] == expected


def test_a_blocking_mark_under_earlier_review_is_no_blocker_and_under_findings_is(tmp_path: Path) -> None:
    # RVF-AC8, AC 5
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("".join(f"line {i}\n" for i in range(1, 51)))
    (tmp_path / "docs" / "tasks").mkdir(parents=True)
    item = "1. `src/a.py:3` blocking: first"
    earlier = tmp_path / "docs" / "tasks" / "v1.review.md"
    earlier.write_text(f"# Review: v1\n\n## Findings\n\nNone\n\n## Earlier review\n\n{item}\n")
    res = _check(tmp_path, "docs/tasks/v1.review.md")
    assert res.result == "PASS" and [f.status for f in _blockers(res)] == ["pass"]
    earlier.write_text(f"# Review: v1\n\n## Findings\n\n{item}\n")
    res = _check(tmp_path, "docs/tasks/v1.review.md")
    assert res.result == "FAIL" and [f.status for f in _blockers(res)] == ["fail"]


def test_every_calibration_check_record_holds_a_line_for_form_session_and_commit() -> None:
    # RVF-AC8, AC 5
    for case in _cases():
        data = json.loads((case / "fixture" / "check.json").read_text(encoding="utf-8"))
        named = {f["criterion"] for f in data["findings"]}
        assert {"ts-rev-form", "ts-rev-session", "ts-rev-commit"} <= named, case.name
