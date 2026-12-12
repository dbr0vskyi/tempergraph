"""Task q6b, RCM-B10, RCM-B11, TRM-B7, TRM-B8: a repository's declared collection commands run through the check
context and their output lines become collected tests, or the collection says why none could be read. Every test
builds its own scratch workspace, so the file passes alone."""

from __future__ import annotations

import importlib
import json
import time
from pathlib import Path

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts
from tempergraph.run.commands import REPOSITORY

ROOT = Path(__file__).resolve().parents[1]
load_package(ROOT)
traceability = importlib.import_module("tgwf_temperspec.traceability")
FILE = "tempergraph.commands.json"


def _put(work: Path, path: str, text: str = "") -> None:
    (work / path).parent.mkdir(parents=True, exist_ok=True)
    (work / path).write_text(text, encoding="utf-8")


def _declare(work: Path, commands: list[str], collect: list[str] | None) -> None:
    doc: dict[str, object] = {"schema_version": 1, "commands": commands}
    if collect is not None:
        doc["collect_commands"] = collect
    _put(work, FILE, json.dumps(doc))


def _lister(work: Path, path: str, lines: list[str], code: int = 0, sleep: float = 0.0) -> None:
    body = f"import sys, time\ntime.sleep({sleep!r})\n" + "".join(f"print({line!r})\n" for line in lines)
    _put(work, path, body + f"sys.exit({code})\n")


def _ctx(work: Path, preview: bool = False, expired: bool = False) -> CheckContext:
    left = -1 if expired else 60
    return CheckContext(unit="code", workdir=work, request={}, artifacts={}, values={}, git=GitFacts(),
                        allow=(REPOSITORY,), out_dir=work.parent / f"{work.name}.out", preview=preview,
                        deadline_at=time.monotonic() + left)


@pytest.fixture
def work(tmp_path: Path) -> Path:
    path = tmp_path / "scratch"
    path.mkdir()
    return path


def _pairs(got: object) -> list[tuple[str, str]]:
    return sorted((t.file, t.name) for t in got.tests)  # type: ignore[attr-defined]


def test_rcm_ac10_a_covered_collection_command_runs_and_an_uncovered_one_does_not(work: Path) -> None:
    """RCM-AC10 (RCM-B10): the listed command runs; an entry no listed command covers runs nothing."""
    _put(work, "tests/test_a.py", "def test_x():\n    pass\n")
    _lister(work, "list_tests.py", ["tests/test_a.py::test_x"])
    _lister(work, "other.py", ["tests/test_a.py::test_y"])
    _put(work, "other.py", "open('marker', 'w').write('ran')\nprint('tests/test_a.py::test_y')\n")
    _declare(work, ["python3 list_tests.py"], ["python3 list_tests.py", "python3 other.py"])
    got = traceability.read_collection(_ctx(work))
    assert not (work / "marker").exists()
    assert got.reason  # the uncovered entry is refused, so the collection cannot be read
    assert "other.py" in got.reason

    _declare(work, ["python3 list_tests.py"], ["python3 list_tests.py"])
    got = traceability.read_collection(_ctx(work))
    assert got.reason == ""
    assert _pairs(got) == [("tests/test_a.py", "test_x")]


def test_rcm_ac10_a_command_after_cd_runs_in_that_folder(work: Path) -> None:
    """RCM-AC10 (RCM-B10): `cd web && <command>` runs in `web`."""
    _put(work, "web/tests/test_a.py", "")
    _put(work, "web/list_tests.py", "import os\nprint('tests/test_a.py::test_x')\nopen('where', 'w').write(os.getcwd())\n")
    _declare(work, ["python3 list_tests.py"], ["cd web && python3 list_tests.py"])
    got = traceability.read_collection(_ctx(work))
    assert (work / "web" / "where").is_file()
    assert got.reason == ""


def test_rcm_ac11_lines_of_the_form_path_name_are_the_collected_tests(work: Path) -> None:
    """RCM-AC11 (RCM-B11): a summary line is no test; a class part and a bracketed tail are dropped."""
    _put(work, "tests/test_a.py", "")
    _lister(work, "list_tests.py", ["tests/test_a.py::test_x", "2 tests collected"])
    _declare(work, ["python3 list_tests.py"], ["python3 list_tests.py"])
    assert _pairs(traceability.read_collection(_ctx(work))) == [("tests/test_a.py", "test_x")]

    _lister(work, "list_tests.py", ["tests/test_a.py::TestSession::test_x[1]"])
    assert _pairs(traceability.read_collection(_ctx(work))) == [("tests/test_a.py", "test_x")]


def test_rcm_ac11_a_line_after_cd_names_the_file_below_the_folder(work: Path) -> None:
    """RCM-AC11 (RCM-B11): the path is relative to the folder the command ran in."""
    _put(work, "web/tests/test_a.py", "")
    _lister(work, "web/list_tests.py", ["tests/test_a.py::test_x"])
    _declare(work, ["python3 list_tests.py"], ["cd web && python3 list_tests.py"])
    assert _pairs(traceability.read_collection(_ctx(work))) == [("web/tests/test_a.py", "test_x")]


def test_rcm_ac11_an_absolute_path_or_a_path_naming_no_file_is_no_test(work: Path) -> None:
    """RCM-AC11 (RCM-B11): only a file of the repository holds a collected test; two commands give one row."""
    _put(work, "tests/test_a.py", "")
    _lister(work, "list_tests.py", ["/etc/hosts::test_x", "tests/missing.py::test_x", "tests/test_a.py::test_ok"])
    _lister(work, "again.py", ["tests/test_a.py::test_ok"])
    _declare(work, ["python3 list_tests.py", "python3 again.py"], ["python3 list_tests.py", "python3 again.py"])
    got = traceability.read_collection(_ctx(work))
    assert _pairs(got) == [("tests/test_a.py", "test_ok")]


def test_trm_ac7_a_collection_that_cannot_be_read_says_why(work: Path) -> None:
    """TRM-AC7 (TRM-B7), AC 4: no `collect_commands`, an exit code 2, no `path::name` line, a refused command and a command
    left to the gate each give no tests, a reason and the seconds the commands ran."""
    _put(work, "tests/test_a.py", "")
    _declare(work, ["python3 list_tests.py"], None)
    got = traceability.read_collection(_ctx(work))
    assert got.tests == [] and "no collection command" in got.reason

    _put(work, FILE, "{not json")
    assert "no collection command" in traceability.read_collection(_ctx(work)).reason

    _lister(work, "list_tests.py", ["tests/test_a.py::test_x"], code=2, sleep=0.2)
    _declare(work, ["python3 list_tests.py"], ["python3 list_tests.py"])
    got = traceability.read_collection(_ctx(work))
    assert got.tests == [] and "exited with code 2" in got.reason
    assert got.seconds >= 0.2

    _lister(work, "list_tests.py", ["nothing collected"])
    got = traceability.read_collection(_ctx(work))
    assert got.tests == [] and "no line" in got.reason

    _declare(work, ["python3 list_tests.py"], ["python3 never.py"])
    got = traceability.read_collection(_ctx(work))
    assert got.tests == [] and got.reason and got.seconds == 0

    _declare(work, ["python3 list_tests.py"], ["python3 list_tests.py"])
    got = traceability.read_collection(_ctx(work, preview=True, expired=True))
    assert got.tests == [] and "gate" in got.reason


def test_trm_ac8_the_quick_lane_runs_no_collection_command(work: Path) -> None:
    """TRM-AC8 (TRM-B8): a quick-lane run runs no command, gives no tests and says the run is on the quick lane."""
    _put(work, "tests/test_a.py", "")
    _put(work, "list_tests.py", "open('marker', 'w').write('ran')\nprint('tests/test_a.py::test_x')\n")
    _declare(work, ["python3 list_tests.py"], ["python3 list_tests.py"])
    got = traceability.read_collection(_ctx(work), quick=True)
    assert not (work / "marker").exists()
    assert got.tests == [] and "quick lane" in got.reason and got.seconds == 0
