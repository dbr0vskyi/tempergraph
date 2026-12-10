"""Task q6b, TRM-B1 to TRM-B5, TRM-B10, TRM-B12, TRM-B13: the matrix built from a collection and the criteria a check
asks, its document and the record of the seconds. Every test builds its own scratch workspace."""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest
from tempergraph.package.loader import load_package

ROOT = Path(__file__).resolve().parents[1]
load_package(ROOT)
traceability = importlib.import_module("tgwf_temperspec.traceability")
checks = importlib.import_module("tgwf_temperspec.checks")
Collected = traceability.Collected


@pytest.fixture
def work(tmp_path: Path) -> Path:
    path = tmp_path / "scratch"
    path.mkdir()
    return path


def _put(work: Path, path: str, text: str) -> None:
    (work / path).parent.mkdir(parents=True, exist_ok=True)
    (work / path).write_text(text, encoding="utf-8")


def _read(work: Path):  # type: ignore[no-untyped-def]
    def read(path: str) -> str | None:
        try:
            return (work / path).read_text(encoding="utf-8")
        except OSError:
            return None
    return read


def _build(work: Path, asked, tests, leads=None, where=None):  # type: ignore[no-untyped-def]
    return traceability.build_matrix(asked, tests, _read(work), checks._test_spans, leads or {}, where)


def test_trm_ac1_two_collected_tests_give_two_rows_and_an_uncollected_function_none(work: Path) -> None:
    """TRM-AC1 (TRM-B1)."""
    _put(work, "tests/test_a.py",
         "def test_crt_ac1_first():\n    pass\n\n\ndef test_crt_ac1_second():\n    pass\n\n\n"
         "def test_crt_ac1_not_collected():\n    pass\n")
    tests = [Collected("tests/test_a.py", "test_crt_ac1_first"), Collected("tests/test_a.py", "test_crt_ac1_second")]
    got = _build(work, {"CRT-AC1": ["CRT-B1"]}, tests)
    assert [(r.criterion, r.behaviours, r.file, r.test) for r in got.rows] == [
        ("CRT-AC1", ["CRT-B1"], "tests/test_a.py", "test_crt_ac1_first"),
        ("CRT-AC1", ["CRT-B1"], "tests/test_a.py", "test_crt_ac1_second")]
    assert all(r.entry for r in got.rows)
    assert not any(r.test == "test_crt_ac1_not_collected" for r in got.rows)
    assert got.proved("CRT-AC1")
    assert not _build(work, {"CRT-AC9": []}, tests).rows  # a criterion no collected test carries has no row


def test_trm_ac2_skip_and_expected_failure_marks_mark_the_row(work: Path) -> None:
    """TRM-AC2 (TRM-B2)."""
    _put(work, "tests/test_a.py",
         "import pytest\n\n\n@pytest.mark.skip(reason='x')\ndef test_crt_ac1_skipped():\n    pass\n\n\n"
         "@pytest.mark.xfail\ndef test_crt_ac1_xfail():\n    pass\n\n\ndef test_crt_ac1_runs():\n    pass\n")
    names = ["test_crt_ac1_skipped", "test_crt_ac1_xfail", "test_crt_ac1_runs"]
    got = _build(work, {"CRT-AC1": []}, [Collected("tests/test_a.py", n) for n in names])
    assert {r.test: r.skipped for r in got.rows} == {
        "test_crt_ac1_skipped": True, "test_crt_ac1_xfail": True, "test_crt_ac1_runs": False}
    only_skipped = _build(work, {"CRT-AC1": []}, [Collected("tests/test_a.py", names[0])])
    assert not only_skipped.proved("CRT-AC1")  # TRM-B6: a skipped row proves nothing
    assert got.proved("CRT-AC1")


def test_trm_ac3_behaviours_of_a_spec_criterion_and_none_for_a_task_criterion(work: Path) -> None:
    """TRM-AC3 (TRM-B3)."""
    spec = "## Acceptance criteria\n\n- CRT-AC15 (CRT-B5, CRT-B6): a lead\n- CRT-AC2 (CRT-B2): other\n"
    assert traceability.behaviours_of(spec, "CRT-AC15") == ["CRT-B5", "CRT-B6"]
    assert traceability.behaviours_of(spec, "AC 2") == []
    _put(work, "tests/test_a.py", "def test_ac_2_thing():\n    pass\n")
    got = _build(work, {"AC 2": traceability.behaviours_of(spec, "AC 2")}, [Collected("tests/test_a.py", "test_ac_2_thing")])
    assert [r.behaviours for r in got.rows] == [[]]


def test_trm_ac4_a_lead_enters_around_the_entry_and_names_what_it_replaces(work: Path) -> None:
    """TRM-AC4 (TRM-B4)."""
    _put(work, "tests/test_a.py", "def test_crt_ac1_patch():\n    pass\n\n\ndef test_crt_ac1_file():\n    pass\n")
    tests = [Collected("tests/test_a.py", "test_crt_ac1_patch"), Collected("tests/test_a.py", "test_crt_ac1_file")]
    leads = {("tests/test_a.py", "test_crt_ac1_patch"): ("function", "parse"),
             ("tests/test_a.py", "test_crt_ac1_file"): ("file", "log.jsonl")}
    entries = {r.test: r.entry for r in _build(work, {"CRT-AC1": []}, tests, leads).rows}
    assert entries["test_crt_ac1_patch"].startswith("around the entry") and "parse" in entries["test_crt_ac1_patch"]
    assert entries["test_crt_ac1_file"].startswith("around the entry") and "log.jsonl" in entries["test_crt_ac1_file"]


def test_trm_ac5_a_test_that_is_no_lead_has_no_lead_found_and_none_says_public_entry(work: Path) -> None:
    """TRM-AC5 (TRM-B5)."""
    _put(work, "tests/test_a.py", "def test_crt_ac1_clock():\n    pass\n\n\ndef test_crt_ac1_lead():\n    pass\n")
    tests = [Collected("tests/test_a.py", "test_crt_ac1_clock"), Collected("tests/test_a.py", "test_crt_ac1_lead")]
    got = _build(work, {"CRT-AC1": []}, tests, {("tests/test_a.py", "test_crt_ac1_lead"): ("function", "parse")})
    entries = {r.test: r.entry for r in got.rows}
    assert entries["test_crt_ac1_clock"] == "no lead found"
    assert not any("public entry" in r.entry for r in got.rows)
    assert "public entry" not in traceability.render(got)


def test_trm_ac10_the_document_is_a_table_rewritten_by_each_build(work: Path) -> None:
    """TRM-AC10 (TRM-B10), AC 5."""
    _put(work, "tests/test_a.py", "def test_crt_ac1_one():\n    pass\n\n\ndef test_crt_ac1_two():\n    pass\n")
    both = [Collected("tests/test_a.py", "test_crt_ac1_one"), Collected("tests/test_a.py", "test_crt_ac1_two")]
    path = traceability.write_document(work, "code", _build(work, {"CRT-AC1": ["CRT-B1"]}, both))
    assert path == ".tempergraph/traceability/code.md"
    lines = [x for x in (work / path).read_text(encoding="utf-8").splitlines() if x.startswith("|")]
    assert [c.strip() for c in lines[0].strip("|").split("|")] == ["Criterion", "Behaviours", "Test", "Entry"]
    assert len(lines) == 2 + 2 and sum("CRT-AC1" in x for x in lines) == 2
    traceability.write_document(work, "code", _build(work, {"CRT-AC1": ["CRT-B1"]}, both[:1]))
    again = [x for x in (work / path).read_text(encoding="utf-8").splitlines() if x.startswith("|")]
    assert len(again) == 2 + 1 and "test_crt_ac1_two" not in "\n".join(again)


def test_trm_ac12_a_document_a_step_wrote_is_never_read(work: Path) -> None:
    """TRM-AC12 (TRM-B12)."""
    _put(work, ".tempergraph/traceability/code.md",
         "| Criterion | Behaviours | Test | Entry |\n|---|---|---|---|\n"
         "| CRT-AC1 | CRT-B1 | tests/test_a.py::test_crt_ac1_x | no lead found |\n")
    _put(work, "tests/test_a.py", "def test_other():\n    pass\n")
    got = _build(work, {"CRT-AC1": ["CRT-B1"]}, [Collected("tests/test_a.py", "test_other")])
    assert not got.rows and not got.proved("CRT-AC1")
    traceability.write_document(work, "code", got)
    assert "test_crt_ac1_x" not in (work / ".tempergraph/traceability/code.md").read_text(encoding="utf-8")


def test_trm_ac13_the_seconds_of_each_check_and_a_failed_collection_are_recorded(work: Path) -> None:
    """TRM-AC13 (TRM-B13)."""
    traceability.record_time(work, "phase", 2.0)
    traceability.record_time(work, "code", 3.0)
    doc = json.loads((work / ".tempergraph/traceability/time.json").read_text(encoding="utf-8"))
    assert doc["entries"]["phase"] == 2.0 and doc["entries"]["code"] == 3.0 and doc["total_s"] == 5.0
    traceability.record_time(work, "outcome", 4.0)  # a collection command that ran 4 seconds and exited with code 2
    doc = json.loads((work / ".tempergraph/traceability/time.json").read_text(encoding="utf-8"))
    assert doc["total_s"] == 9.0
    traceability.record_time(work, "phase", 1.0, item="1.2")
    doc = json.loads((work / ".tempergraph/traceability/time.json").read_text(encoding="utf-8"))
    assert doc["entries"]["phase:1.2"] == 1.0 and doc["total_s"] == 10.0
