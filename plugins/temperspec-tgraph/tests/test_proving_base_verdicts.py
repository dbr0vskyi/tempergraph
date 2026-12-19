"""Fixture runs of the code gate whose proving test files are run for real at the base: a file that passes without
the change fails `ts-code-without`, one that fails there draws no finding, and a guard row is exempt and listed
(PTB-B4 to PTB-B6). The file builds its own repository, so it passes alone."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
base_files = importlib.import_module("test_proving_base_files")
build, gate, without = base_files.build, base_files.gate, base_files.without

DECLARED = {"python_path": ["src"]}
BASE = {"src/util.py": "VALUE = 1\n"}
PASSING = "def test_it():  # {ids}\n    assert True\n"


def _run(tmp_path: Path, tests: dict[str, str], rows: list[tuple[str, str, str, str, str]], proof: list[tuple[str, str, str]],
         extra_base: dict[str, str] | None = None, declared: dict[str, Any] | None = None) -> Any:
    root, base = build(tmp_path, base={**BASE, **(extra_base or {})}, head={"src/added.py": "X = 1\n", **tests},
                       rows=[*rows, ("9.9", "code", "src/added.py", "", "")], proof=proof, declared=declared or DECLARED)
    res, _ = gate(root, base)
    return res


def test_ptb_ac4_a_new_test_that_asserts_nothing_about_the_change_fails_the_check(tmp_path: Path) -> None:
    # PTB-AC4, AC 1
    f = "tests/test_noop.py"
    res = _run(tmp_path, {f: PASSING.format(ids="AC 1")}, [("1.1", "test", f, "AC 1", "")],
               [("AC 1", f, f"pytest {f}")])
    (bad,) = [x for x in without(res) if x.status == "fail"]
    assert f in bad.message and "AC 1" in bad.message and "passes without the change" in bad.message
    assert res.result == "FAIL"


def test_ptb_ac4_a_new_test_that_imports_a_module_the_change_adds_draws_no_finding(tmp_path: Path) -> None:
    # PTB-AC4, AC 1: the real run ends at an import error, so the file is not verified and fails nothing
    f = "tests/test_new.py"
    text = "import added\n\n\ndef test_new():  # AC 1\n    assert added.X == 1\n"
    res = _run(tmp_path, {f: text}, [("1.1", "test", f, "AC 1", "")], [("AC 1", f, f"pytest {f}")])
    assert [x for x in without(res) if x.status == "fail"] == [], res.evidence
    line = next(ln for ln in res.evidence.splitlines() if f in ln and "at the base" in ln)
    assert "not verified" in line and "ended at an import error" in line, line


def test_ptb_ac4_an_untouched_unmarked_proving_file_that_passes_at_the_base_fails(tmp_path: Path) -> None:
    # PTB-AC4, AC 1
    f = "tests/test_old.py"
    # a marked row whose file the run did not change fails `ts-code-changed` first and no base run starts (VCG-B6), so
    # the file is touched by a comment alone: its test is the base's test and passes there
    res = _run(tmp_path, {f: PASSING.format(ids="AC 2") + "# touched\n"}, [("1.1", "test", f, "AC 2", "")],
               [("AC 2", f, f"pytest {f}")], extra_base={f: PASSING.format(ids="AC 2")})
    (bad,) = [x for x in without(res) if x.status == "fail"]
    assert f in bad.message and "AC 2" in bad.message and "passes without the change" in bad.message


def test_ptb_ac5_a_guard_row_is_exempt_and_listed_and_an_unmarked_row_of_the_same_file_is_not(tmp_path: Path) -> None:
    # PTB-AC5, AC 2
    f = "tests/test_g.py"
    rows = [("1.1", "test", f, "AC 2", "session refresh"), ("1.2", "test", f, "AC 1", "")]
    res = _run(tmp_path, {f: PASSING.format(ids="AC 1 AC 2")}, rows,
               [("AC 1", f, f"pytest {f}"), ("AC 2", f, f"pytest {f}")])
    bad = [x for x in without(res) if x.status == "fail"]
    assert len(bad) == 1 and "AC 1" in bad[0].message and "AC 2" not in bad[0].message
    exempt = [ln for ln in res.evidence.splitlines() if "session refresh" in ln]
    assert len(exempt) == 1 and f in exempt[0] and "AC 2" in exempt[0]


def test_ptb_ac5_a_guard_row_alone_draws_no_finding_and_a_plan_without_one_lists_no_exemption(tmp_path: Path) -> None:
    # PTB-AC5, AC 2
    f = "tests/test_g.py"
    guard = _run(tmp_path / "a", {f: PASSING.format(ids="AC 2")}, [("1.1", "test", f, "AC 2", "session refresh")],
                 [("AC 2", f, f"pytest {f}")])
    assert [x for x in without(guard) if x.status in ("fail", "maybe")] == []
    plain = _run(tmp_path / "b", {f: PASSING.format(ids="AC 2")}, [("1.1", "test", f, "AC 2", "")],
                 [("AC 2", f, f"pytest {f}")])
    assert "xemption" not in plain.evidence and "guard" not in plain.evidence.lower()
