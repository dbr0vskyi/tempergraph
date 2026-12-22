"""This repository's `tempergraph.commands.json` declares what makes the base proof enforce here (RCM-B12 to RCM-B15).

The file lists the source folders the tests import from (`python_path`), the command that runs one test file of each
test folder (`test_file_commands`), the helper files laid over the base (`test_helpers`) and the exit codes that mean a
test ran and failed (`test_file_failures`). `declaration_problems` reads the file and the tracked folders and names
each folder or entry that the declaration leaves wrong; a test folder added without a command fails it.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

from tempergraph.run.commands import REPO_FILE

ROOT = Path(__file__).resolve().parents[4]

# Folders named `tests` that have no runner a command can declare, each with its reason.
EXEMPT = {
    "plugins/tempergraph-monitor/tests": "TypeScript tests; no runner is tracked or declared",
}

_CD = re.compile(r"^cd\s+(\S+)\s*&&\s*(.*)$")


def _words(text: str) -> str:
    return " ".join(text.split())


def _texts(doc: dict[str, Any], key: str) -> list[str]:
    got = doc.get(key)
    return [_words(c) for c in got if isinstance(c, str) and c.strip()] if isinstance(got, list) else []


def _split(entry: str) -> tuple[str, str]:
    """The folder a command runs in (empty: the root) and the command after its `cd`."""
    m = _CD.match(entry)
    return (m.group(1).strip("/"), m.group(2)) if m else ("", entry)


def _tracked(root: Path) -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def _folders(tracked: list[str]) -> set[str]:
    return {str(parent) for p in tracked for parent in PurePosixPath(p).parents if str(parent) != "."}


def _inside(folder: str, path: str) -> bool:
    return not folder or path == folder or path.startswith(folder + "/")


def _test_folders(tracked: list[str]) -> list[str]:
    """Tracked folders whose last name is `tests`, none of whose names is `evals` (the case fixtures)."""
    return sorted(f for f in _folders(tracked)
                  if PurePosixPath(f).name == "tests" and "evals" not in PurePosixPath(f).parts)


def _valid_entries(doc: dict[str, Any]) -> list[tuple[str, str]]:
    """The `test_file_commands` entries that start with a listed command: (the entry's text, its `cd` folder)."""
    listed = _texts(doc, "commands")
    out = []
    for entry in _texts(doc, "test_file_commands"):
        folder, rest = _split(entry)
        if any(rest == c or rest.startswith(c + " ") for c in listed):
            out.append((entry, folder))
    return out


def declaration_problems(root: Path, exempt: dict[str, str] | None = None) -> list[str]:
    """Each problem of the declaration of `root`, as a text that names the path or entry at fault."""
    exempt = EXEMPT if exempt is None else exempt
    doc = json.loads((root / REPO_FILE).read_text(encoding="utf-8"))
    tracked = _tracked(root)
    folders = _folders(tracked)
    problems: list[str] = []
    valid = _valid_entries(doc)
    for folder in _test_folders(tracked):
        if folder in exempt:
            continue
        if not any(_inside(cd, folder) for _, cd in valid):
            problems.append(f"{folder}: no test_file_commands entry covers this test folder")
    listed = _texts(doc, "commands")
    for entry in _texts(doc, "test_file_commands"):
        cd, rest = _split(entry)
        if not any(rest == c or rest.startswith(c + " ") for c in listed):
            problems.append(f"{entry}: starts with no command listed under commands")
        elif cd and cd not in folders:
            problems.append(f"{entry}: the folder {cd} holds no tracked file")
    for key in ("test_helpers", "python_path"):
        got = doc.get(key)
        for path in got if isinstance(got, list) else []:
            if not isinstance(path, str) or (path not in tracked and path not in folders):
                problems.append(f"{key}: {path} is neither a tracked file nor a folder that holds one")
    failures = doc.get("test_file_failures")
    declared = set(_texts(doc, "test_file_commands"))
    for key in failures if isinstance(failures, dict) else []:
        if _words(str(key)) not in declared:
            problems.append(f"test_file_failures: {key} is no test_file_commands entry")
    return problems


def _scratch(root: Path, doc: dict[str, Any], files: list[str]) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
    (root / REPO_FILE).write_text(json.dumps(doc), encoding="utf-8")
    for name in files:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    return root


_BASE_DOC = {
    "schema_version": 1,
    "commands": ["python -m pytest"],
    "python_path": ["a/src"],
    "test_file_commands": ["cd a && python -m pytest"],
    "test_helpers": ["a/pytest.ini"],
    "test_file_failures": {"cd a && python -m pytest": {"exit_codes": [1]}},
}
_BASE_FILES = ["a/src/m.py", "a/pytest.ini", "a/tests/test_a.py"]


def test_ac2_the_repositorys_own_declaration_has_no_problem() -> None:  # AC 2
    assert declaration_problems(ROOT) == []


def test_ac2_a_covered_scratch_tree_has_no_problem(tmp_path: Path) -> None:  # AC 2
    _scratch(tmp_path, _BASE_DOC, _BASE_FILES)
    assert declaration_problems(tmp_path) == []


def test_ac2_a_test_folder_that_no_entry_covers_is_a_problem(tmp_path: Path) -> None:  # AC 2
    _scratch(tmp_path, _BASE_DOC, [*_BASE_FILES, "b/tests/test_b.py"])
    problems = declaration_problems(tmp_path)
    assert len(problems) == 1 and "b/tests" in problems[0]


def test_ac2_a_listed_folder_and_a_case_fixture_folder_are_no_problem(tmp_path: Path) -> None:  # AC 2
    _scratch(tmp_path, _BASE_DOC, [*_BASE_FILES, "m/tests/t.ts", "a/evals/case/fixture/tests/test_x.py"])
    assert declaration_problems(tmp_path, {"m/tests": "no runner"}) == []
    assert any("m/tests" in p for p in declaration_problems(tmp_path, {}))


def test_ac2_a_declared_entry_that_names_nothing_of_the_tree_is_a_problem(tmp_path: Path) -> None:  # AC 2
    doc = {**_BASE_DOC, "python_path": ["a/src", "gone/src"], "test_helpers": ["a/pytest.ini", "gone/conftest.py"],
           "test_file_commands": ["cd a && python -m pytest", "cd gone && python -m pytest", "cd a && make test"],
           "test_file_failures": {"cd a && python -m pytest": {"exit_codes": [1]},
                                  "cd a && python -m pytest -x": {"exit_codes": [1]}}}
    _scratch(tmp_path, doc, _BASE_FILES)
    problems = declaration_problems(tmp_path)
    for named in ("gone/src", "gone/conftest.py", "cd gone && python -m pytest", "cd a && make test",
                  "cd a && python -m pytest -x"):
        assert any(named in p for p in problems), (named, problems)
    assert len(problems) == 5


def _own() -> dict[str, Any]:
    return json.loads((ROOT / REPO_FILE).read_text(encoding="utf-8"))


def test_ac1_the_source_folders_are_declared_and_tracked() -> None:  # AC 1
    paths = _own()["python_path"]
    assert "plugins/tempergraph/engine/src" in paths
    folders = _folders(_tracked(ROOT))
    assert all(p in folders for p in paths)


def test_ac1_each_test_file_has_a_command_that_ends_with_its_path() -> None:  # AC 1
    doc = _own()
    tracked = _tracked(ROOT)
    valid = _valid_entries(doc)
    checked = 0
    for folder in _test_folders(tracked):
        if folder in EXEMPT:
            continue
        for path in tracked:
            name = PurePosixPath(path).name
            if not _inside(folder, path) or path == folder or not (name.startswith("test_") and name.endswith(".py")):
                continue
            entry, cd = next((e, c) for e, c in valid if _inside(c, path))
            relative = path[len(cd) + 1:] if cd else path
            assert f"{entry} {relative}".split()[-1] == relative
            assert (ROOT / cd / relative).is_file()
            checked += 1
    assert checked > 50


def test_ac1_the_helpers_beside_each_runner_are_listed() -> None:  # AC 1
    doc = _own()
    tracked = _tracked(ROOT)
    helpers = doc["test_helpers"]
    for _, cd in _valid_entries(doc):
        for name in ("conftest.py", "pytest.ini"):
            path = f"{cd}/{name}" if cd else name
            if path in tracked:
                assert path in helpers, path
    assert "plugins/tempergraph/engine/conftest.py" in helpers


def test_ac1_each_command_names_the_exit_code_of_a_failed_test() -> None:  # AC 1
    doc = _own()
    failures = {_words(k): v for k, v in doc["test_file_failures"].items()}
    entries = _texts(doc, "test_file_commands")
    assert entries
    for entry in entries:
        codes = failures[entry]["exit_codes"]
        assert isinstance(codes, list) and 1 in codes
        assert all(isinstance(c, int) and not isinstance(c, bool) and c != 0 for c in codes)
        pattern = failures[entry].get("pattern")  # a collection error also ends with code 1: only a count of failed tests is a failed test
        assert isinstance(pattern, str) and re.search(pattern, "1 failed, 2 passed in 1s")
        assert not re.search(pattern, "4 errors in 2.26s")


def test_ac3_the_command_lists_stay_as_they_were() -> None:  # AC 3 (a guard: the base holds the same lists, plus the version check)
    doc = _own()
    assert doc["schema_version"] == 1
    assert doc["commands"] == ["pytest", "python -m pytest", "python3 -m pytest", "ruff check",
                               "ruff format --check", "mypy", "claude plugin test", "python .github/check-versions.py"]
    assert doc["long_commands"] == ["pytest", "python -m pytest", "python3 -m pytest"]
