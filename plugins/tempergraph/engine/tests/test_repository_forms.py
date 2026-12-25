"""The forms this repository keeps by hand stay true: every test file the short `run_first` commands of
`tempergraph.commands.json` name exists (AC 6), and a rules folder installed from a package equals the package's
own. The packages are found, never listed."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .conftest import REPO_ROOT, workflow_packages

_CD = re.compile(r"^cd\s+(\S+)\s*&&\s*")


def _run_first(root: Path) -> list[str]:
    doc = json.loads((root / "tempergraph.commands.json").read_text(encoding="utf-8"))
    return [str(c) for c in doc.get("run_first", [])]


def _named(command: str) -> list[tuple[str, str]]:
    """Each word of `command` that names a test file, as (path from the repository root, test name or empty)."""
    cd = _CD.match(command)
    folder = f"{cd.group(1).strip('/')}/" if cd else ""
    words = (command[cd.end():] if cd else command).split()
    named = [w.partition("::") for w in words]
    return [(folder + path, test) for path, _, test in named if path.endswith(".py")]


def _defined(text: str, test: str) -> bool:
    """Whether `text` defines the test named `test`: `test_y`, `test_y[param]` or `TestX::test_y` (its class too)."""
    *classes, name = test.split("::")
    name = name.split("[")[0]
    return (all(re.search(rf"^\s*class {re.escape(c)}\b", text, re.MULTILINE) for c in classes)
            and re.search(rf"^\s*(?:async\s+)?def {re.escape(name)}\(", text, re.MULTILINE) is not None)


def _gone(root: Path, commands: list[str]) -> list[str]:
    """The test files and `::test` names of `commands` that the tree under `root` does not hold."""
    gone = []
    for command in commands:
        for path, test in _named(command):
            file = root / path
            if not file.is_file():
                gone.append(path)
            elif test and not _defined(file.read_text(encoding="utf-8"), test):
                gone.append(f"{path}::{test}")
    return gone


def test_ac_6_every_test_the_short_commands_name_exists() -> None:  # AC 6
    commands = _run_first(REPO_ROOT)
    assert commands and all(_named(c) for c in commands)
    assert _gone(REPO_ROOT, commands) == []


def test_ac_6_a_test_that_is_gone_from_a_scratch_tree_is_reported(tmp_path: Path) -> None:  # AC 6
    (tmp_path / "sub" / "tests").mkdir(parents=True)
    (tmp_path / "sub" / "tests" / "test_a.py").write_text("def test_one() -> None:\n    pass\n", encoding="utf-8")
    command = ("cd sub && python -m pytest tests/test_a.py tests/test_a.py::test_one tests/test_a.py::test_two "
               "tests/test_b.py")
    assert _gone(tmp_path, [command]) == ["sub/tests/test_a.py::test_two", "sub/tests/test_b.py"]


def test_a_class_qualified_test_name_is_found_when_it_exists(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text(
        "class TestX:\n    def test_y(self) -> None:\n        pass\n", encoding="utf-8")
    command = ("python -m pytest tests/test_a.py::TestX::test_y tests/test_a.py::TestX::test_z "
               "tests/test_a.py::TestW::test_y")
    assert _gone(tmp_path, [command]) == ["tests/test_a.py::TestX::test_z", "tests/test_a.py::TestW::test_y"]


def _files(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_an_installed_rules_folder_equals_the_rules_of_its_package() -> None:
    for package in workflow_packages():
        name = str(json.loads((package / "tempergraph.json").read_text(encoding="utf-8"))["name"])
        installed = REPO_ROOT / ".claude" / "rules" / name
        if installed.is_dir():
            assert _files(installed) == _files(package / "rules"), name
