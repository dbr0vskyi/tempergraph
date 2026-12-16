"""The `tests_never_run` declaration of `tempergraph.commands.json` and how it is read (RCM-B18, RCM-AC18)."""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package

load_package(Path(__file__).resolve().parents[1])
trace = importlib.import_module("tgwf_temperspec.traceability")


def _read(tmp_path: Path, value: Any, *, present: bool = True) -> list[str]:
    doc: dict[str, Any] = {"schema_version": 1, "commands": ["pytest"]}
    if present:
        doc["tests_never_run"] = value
    (tmp_path / "tempergraph.commands.json").write_text(json.dumps(doc), encoding="utf-8")
    return trace.tests_never_run(tmp_path)


def test_rcm_ac18_the_entries_are_normalised_paths_below_the_root(tmp_path: Path) -> None:  # RCM-AC18
    got = _read(tmp_path, ["tests/live/", "./tests/slow", "tests/live", "/abs/path", "a/../../b", "..", ".", "./", 7,
                           None, "", "  ", "tests/*.py", "Tests/Live"])
    assert got == ["tests/live", "tests/slow", "tests/*.py", "Tests/Live"]


def test_rcm_ac18_an_absent_key_or_a_value_that_is_no_list_declares_nothing(tmp_path: Path) -> None:  # RCM-AC18
    assert _read(tmp_path, None, present=False) == []
    assert _read(tmp_path, "tests/live") == []
    assert _read(tmp_path, {"tests/live": 1}) == []
    assert trace.tests_never_run(tmp_path / "missing") == []


def test_rcm_ac18_a_test_is_never_run_when_it_equals_an_entry_or_lies_below_it() -> None:  # RCM-AC18
    paths = ["tests/live", "tests/one.py"]
    assert trace.is_never_run(paths, "tests/live/test_a.py")
    assert trace.is_never_run(paths, "tests/live/deep/test_a.py")
    assert trace.is_never_run(paths, "tests/one.py")
    assert not trace.is_never_run(paths, "tests/livestock/test_a.py")
    assert not trace.is_never_run(paths, "tests/test_a.py")
    assert not trace.is_never_run([], "tests/live/test_a.py")
