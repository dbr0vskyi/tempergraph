"""Task n6c, RCM-B12 to RCM-B15, PTB-B2, PTB-B3, PTB-B9: this repository's own `tempergraph.commands.json`, read through
the package's own readers, gives the base proof what it needs for every test file of the tree. The file builds
nothing: it lists the repository's tracked files with git and reads the real declaration."""

from __future__ import annotations

import importlib
import re
import subprocess
from pathlib import Path

import pytest
from tempergraph.package.loader import load_package

PACKAGE = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[3]
load_package(PACKAGE)
trace = importlib.import_module("tgwf_temperspec.traceability")


def _tracked() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return sorted(p for p in out.decode().split("\0") if p and (ROOT / p).exists())


TRACKED = _tracked()


def _test_files() -> list[str]:
    """Every tracked `test_*.py` in a folder named `tests` that is not under a case-fixture folder (`evals`)."""
    found = []
    for path in TRACKED:
        parts = path.split("/")
        if parts[-1].startswith("test_") and parts[-1].endswith(".py") and "tests" in parts[:-1] \
                and "evals" not in parts:
            found.append(path)
    return found


TEST_FILES = _test_files()


def _is_tracked_folder(folder: str) -> bool:
    return any(p.startswith(folder.strip("/") + "/") for p in TRACKED)


def test_more_than_fifty_test_files_are_resolved() -> None:
    assert len(TEST_FILES) > 50


@pytest.mark.parametrize("file", TEST_FILES)
def test_n6c_ac1_a_changed_test_file_gets_a_one_file_command(file: str) -> None:
    """AC 1: the command's last word is the file written from the folder the command runs in."""
    got = trace.test_file_command(ROOT, file)
    assert got is not None, file
    assert got.folder and _is_tracked_folder(got.folder) and file.startswith(got.folder + "/")
    last = got.command.split()[-1]
    assert last == file[len(got.folder) + 1:]
    assert (ROOT / got.folder / last).is_file()


@pytest.mark.parametrize("file", TEST_FILES)
def test_n6c_ac1_a_failed_test_file_run_is_told_by_exit_code_one(file: str) -> None:
    """AC 1: the runner's exit codes that mean a test ran and failed hold 1."""
    got = trace.test_file_failures(ROOT, file)
    assert got is not None, file
    assert 1 in got.exit_codes


@pytest.mark.parametrize("file", TEST_FILES)
def test_ac_6_a_failed_test_of_every_test_file_is_named_and_can_be_run_by_name(file: str) -> None:  # AC 6
    """The `names` pattern reads a failed test and a file that does not load, and `run_named` runs a name."""
    command = trace.test_file_command(ROOT, file).command  # type: ignore[union-attr]
    pattern = trace.names_pattern(ROOT, command)
    assert pattern is not None, file
    output = "FAILED tests/test_x.py::test_a[1-b c] - assert 1 == 2\nERROR tests/test_y.py\n1 failed, 1 error\n"
    assert [m.group(1) for m in pattern.finditer(output)] == ["tests/test_x.py::test_a[1-b c]", "tests/test_y.py"]
    built = trace.run_named(ROOT, command, ["tests/test_x.py::test_a"])
    assert built is not None and built.endswith(" tests/test_x.py::test_a"), file


def test_ac_6_one_short_command_of_the_engine_folder_runs_first() -> None:  # AC 6
    assert [c.folder for c in trace.run_first(ROOT)] == ["plugins/tempergraph/engine"]


def test_n6c_ac1_the_source_folders_are_listed_and_tracked() -> None:
    """AC 1: the engine's source folder is listed and every listed folder holds tracked files."""
    got = trace.python_path(ROOT)
    assert got is not None
    assert "plugins/tempergraph/engine/src" in got
    for folder in got:
        assert _is_tracked_folder(folder), folder


def test_n6c_ac1_the_helpers_are_listed_and_laid_over_the_base() -> None:
    """AC 1: the engine's conftest and the package's pytest.ini are helpers; a src file of the engine is not."""
    helpers = trace.test_helpers(ROOT)
    for helper in ("plugins/tempergraph/engine/conftest.py", "plugins/temperspec-tgraph/pytest.ini"):
        assert helper in helpers
        assert helper in TRACKED
        assert trace.is_helper(helpers, helper)
    src = next(p for p in TRACKED if p.startswith("plugins/tempergraph/engine/src/") and p.endswith(".py"))
    assert not trace.is_helper(helpers, src)


def test_n6c_ac1_a_conftest_or_pytest_ini_beside_a_runner_is_a_helper() -> None:
    """AC 1: each tracked `conftest.py` or `pytest.ini` that sits directly in the folder of a declared command."""
    helpers = trace.test_helpers(ROOT)
    folders = {trace.test_file_command(ROOT, f).folder for f in TEST_FILES}  # type: ignore[union-attr]
    assert folders
    for folder in folders:
        for name in ("conftest.py", "pytest.ini"):
            path = f"{folder}/{name}"
            if path in TRACKED:
                assert trace.is_helper(helpers, path), path


@pytest.mark.parametrize("file", TEST_FILES)
def test_n6c_ac1_a_collection_error_is_not_read_as_a_failed_test(file: str) -> None:
    """AC 1: an exit code 1 with `N errors` only (a collection or setup error: the runner under the engine's
    parallel workers ends so) is no test that ran and failed; a run that states a failed test is."""
    got = trace.test_file_failures(ROOT, file)
    assert got is not None and got.pattern is not None, file
    assert re.search(got.pattern, "1 failed, 5 passed in 3.9s")
    assert re.search(got.pattern, "============ 12 failed in 7.1s ============")
    assert not re.search(got.pattern, "ERROR tests/test_x.py - NameError: name 'x' is not defined\n4 errors in 2.26s")
    assert not re.search(got.pattern, "5 passed in 3.9s")
    assert not re.search(got.pattern, "0 failed, 5 passed in 3.9s")
