"""The plan check and the expand check exempt and list a test at a path the repository declares never run
(VFL-B8, VFL-AC8, VFL-AC9). The file builds its own scratch repositories on the helpers of `test_file_spec_index.py`."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
idx = importlib.import_module("test_file_spec_index")

LISTED = "Pinned by a test this run does not run:"
SESSION_TEST = idx.BASE_FILES["tests/test_session.py"]
FORM_TEST = idx.BASE_FILES["tests/test_spec_form.py"]
FILE_TEST = idx.BASE_FILES["tests/test_defaults.py"]
ROWS: list[Any] = [idx.TEST_ROW, ("1.2", "code", "src/tool/plain.py", "", "R1"),
                   ("1.3", "code", "config/defaults.toml", "", "R1")]


def _commands(never: Any, *, present: bool = True) -> dict[str, str]:
    doc: dict[str, Any] = {"schema_version": 1, "commands": ["pytest", "ruff check"]}
    if present:
        doc["tests_never_run"] = never
    return {"tempergraph.commands.json": json.dumps(doc) + "\n"}


def _moved(folder: str) -> dict[str, str]:
    return {f"{folder}/test_session_live.py": SESSION_TEST, f"{folder}/test_form_live.py": FORM_TEST,
            f"{folder}/test_defaults_live.py": FILE_TEST}


def _run(tmp_path: Path, name: str, extra: dict[str, str], unit: str, commands: list[str] | None = None,
         rows: list[Any] | None = None) -> Any:
    root = tmp_path / name
    plan = idx._plan(rows or ROWS, commands or ["pytest tests/test_session.py"])
    base = idx._repo(root, plan, changed=idx.EDIT_A, extra=extra)
    return idx._check(root, unit, base)


def test_vfl_ac8_a_declared_test_is_not_asked_and_is_listed(tmp_path: Path) -> None:  # VFL-AC8, AC 4
    extra = {**_commands(["tests/live"]), **_moved("tests/live")}
    for unit, criterion in (("plan", "ts-plan-pins"), ("expand", "ts-exp-pins")):
        res = _run(tmp_path, unit, extra, unit)
        asked = [f.message for f in idx._by(res, criterion) if "live" in f.message]
        assert not asked, asked
        lines = [ln for ln in res.evidence.splitlines() if ln.startswith(LISTED)]
        text = "\n".join(lines)
        assert "tests/live/test_session_live.py" in text and "carries an id of" in text and A_SPEC in text
        assert "tests/live/test_form_live.py" in text and "tests the form of" in text
        assert "tests/live/test_defaults_live.py" in text and "names `config/defaults.toml`" in text


A_SPEC = idx.A


def test_vfl_ac8_a_declared_test_the_plan_names_is_listed_and_a_run_one_is_not(tmp_path: Path) -> None:  # VFL-AC8
    extra = {**_commands(["tests/live"]), **_moved("tests/live")}
    rows = [*ROWS, ("1.4", "test", "tests/live/test_defaults_live.py", "AC 1", "R1")]
    res = _run(tmp_path, "named", extra, "plan", rows=rows)
    assert "tests/live/test_defaults_live.py" in res.evidence and LISTED in res.evidence
    res = _run(tmp_path, "run", extra, "plan", commands=["pytest tests"])
    assert LISTED not in res.evidence  # a verification command runs the folder, so nothing is left out


def test_vfl_ac9_the_same_test_at_an_undeclared_path_is_still_asked(tmp_path: Path) -> None:  # VFL-AC9, AC 4
    extra = {**_commands(["tests/other"]), **_moved("tests/live")}
    for unit, criterion in (("plan", "ts-plan-pins"), ("expand", "ts-exp-pins")):
        res = _run(tmp_path, unit, extra, unit)
        asked = " ".join(f.message for f in idx._by(res, criterion))
        assert "tests/live/test_session_live.py" in asked and "tests/live/test_form_live.py" in asked
        assert LISTED not in res.evidence


def test_vfl_ac9_a_declared_path_with_no_such_test_lists_nothing(tmp_path: Path) -> None:  # VFL-AC9
    res = _run(tmp_path, "empty", _commands(["tests/live"]), "plan", commands=["pytest tests"])
    assert LISTED not in res.evidence and idx._by(res, "ts-plan-pins", "pass")


def test_vfl_ac9_a_declaration_that_is_no_list_of_paths_reads_as_none(tmp_path: Path) -> None:  # VFL-AC9
    for n, bad in enumerate(["tests/live", {"tests/live": 1}, ["/abs/tests/live"], ["../tests/live"], ["tests/../live"]]):
        extra = {**_commands(bad), **_moved("tests/live")}
        res = _run(tmp_path, f"bad{n}", extra, "plan")
        asked = " ".join(f.message for f in idx._by(res, "ts-plan-pins"))
        assert "tests/live/test_session_live.py" in asked, (bad, asked)
        assert LISTED not in res.evidence


def test_vfl_ac9_more_than_ten_listings_give_ten_lines_and_a_count(tmp_path: Path) -> None:  # VFL-AC9
    many = {f"tests/live/test_n{n:02d}.py": SESSION_TEST for n in range(14)}
    res = _run(tmp_path, "many", {**_commands(["tests/live"]), **many}, "plan")
    lines = res.evidence.splitlines()
    assert len([ln for ln in lines if ln.startswith(LISTED)]) == 10
    assert "... and 4 more pinned by tests this run does not run" in lines
