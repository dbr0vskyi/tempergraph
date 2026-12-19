"""This repository declares its live-test folder under `tests_never_run` (RCM-B18, PNT-B1); AC 5 of task p7."""

from __future__ import annotations

import importlib
from pathlib import Path

from tempergraph.package.loader import load_package

PACKAGE = Path(__file__).resolve().parents[1]
load_package(PACKAGE)
trace = importlib.import_module("tgwf_temperspec.traceability")
REPO = PACKAGE.parents[1]
LIVE = "plugins/tempergraph/engine/tests/live"


def test_ac5_the_repository_declares_its_live_test_folder() -> None:  # AC 5
    assert LIVE in trace.tests_never_run(REPO)
    folder = REPO / LIVE
    tests = sorted(folder.glob("test_*.py"))
    assert tests
    for test in tests:
        text = test.read_text(encoding="utf-8")
        assert "pytest.mark.live" in text or "TEMPERGRAPH_LIVE" in text, test.name


def test_ac5_no_file_of_the_package_names_the_folder() -> None:  # AC 5
    for part in ("workflow", "judges", "prompts", "rules"):
        for path in (PACKAGE / part).rglob("*"):
            if path.is_file() and path.suffix in {".py", ".md", ".json", ".txt", ".toml"}:
                assert LIVE not in path.read_text(encoding="utf-8", errors="replace"), path
