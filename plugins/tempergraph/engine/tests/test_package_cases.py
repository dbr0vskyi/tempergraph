"""One case for each test file of a workflow package's own tests (TST-B14 to TST-B17).

The fixture packages are built in a temporary folder; the engine's tests name no workflow (ADR
`the-engine-names-no-workflow`), so the real packages are found by their manifest only."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

from .conftest import (
    ENGINE_ROOT,
    is_nested,
    nested_pytest,
    package_pytest_command,
    package_test_files,
    workflow_packages,
)
from .test_workflow_packages import assert_case_passed, package_cases, run_package_file

CASE_TEST = "tests/test_workflow_packages.py::test_package_own_tests_pass"


def make_package(base: Path, files: dict[str, str], name: str = "fixture-pkg") -> Path:
    """A package with a manifest, one module in `workflow/` and the given files in `tests/`."""
    root = base / name
    (root / "workflow").mkdir(parents=True)
    (root / "workflow" / "helper_mod.py").write_text("VALUE = 7\n", encoding="utf-8")
    (root / "tempergraph.json").write_text(json.dumps({"name": "fixture"}), encoding="utf-8")
    for rel, text in files.items():
        path = root / "tests" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


PASSING = "def test_ok():\n    assert True\n"
FAILING = "def test_bad():\n    assert 1 == 2, 'this file is the broken one'\n"


def test_a_package_gives_one_case_for_each_test_file(tmp_path: Path) -> None:  # TST-AC21, AC 2
    root = make_package(tmp_path, {"test_a.py": PASSING, "test_b.py": PASSING, "sub/test_c.py": PASSING,
                                   "helpers.py": "X = 1\n", "conftest.py": ""})
    assert package_test_files(root) == ["sub/test_c.py", "test_a.py", "test_b.py"]
    assert [c.id for c in package_cases([root])] == ["fixture-pkg/sub/test_c.py", "fixture-pkg/test_a.py",
                                                     "fixture-pkg/test_b.py"]
    (root / "tests" / "test_d_test.py").write_text(PASSING, encoding="utf-8")
    (root / "tests" / "extra_test.py").write_text(PASSING, encoding="utf-8")
    again = [c.id for c in package_cases([root])]  # no edit of any engine test: found from the folder
    assert len(again) == 5 and "fixture-pkg/extra_test.py" in again and "fixture-pkg/test_d_test.py" in again
    assert package_test_files(root.parent / "no-such-package") == []


def test_the_suite_names_a_case_for_each_test_file_of_each_package() -> None:  # TST-AC21, AC 1
    if is_nested():
        return
    run = nested_pytest("-o", "addopts=", "--collect-only", "-q", CASE_TEST)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    got = sorted(m.group(1) for m in re.finditer(r"test_package_own_tests_pass\[(.+)\]", run.stdout))
    want = sorted(f"{root.name}/{rel}" for root in workflow_packages() for rel in package_test_files(root))
    assert got == want and got


def test_a_case_runs_its_one_file_with_the_engine_and_the_workflow_folder(tmp_path: Path) -> None:
    # TST-AC22, AC 1 (the case command), AC 2
    root = make_package(tmp_path, {
        "test_one.py": ("import pytest\nfrom tempergraph.store.layout import STATE_DIR\nimport helper_mod\n\n\n"
                        "@pytest.mark.a_marker_the_engine_never_registered\n"
                        "def test_imports():\n    assert STATE_DIR and helper_mod.VALUE == 7\n\n\n"
                        "def test_second_of_one():\n    assert True\n"),
        "test_two.py": FAILING, "test_three.py": FAILING})
    got = run_package_file(root, "test_one.py")
    assert got.returncode == 0, got.stdout[-2000:]
    assert "2 passed" in got.stdout and "test_two" not in got.stdout and "test_three" not in got.stdout
    assert_case_passed("test_one.py", got)


def test_a_failing_file_fails_its_case_alone(tmp_path: Path) -> None:  # TST-AC23, AC 4
    root = make_package(tmp_path, {"test_a.py": PASSING, "test_b.py": FAILING, "test_c.py": PASSING})
    outcomes: dict[str, str | None] = {}
    for rel in package_test_files(root):
        try:
            assert_case_passed(rel, run_package_file(root, rel))
            outcomes[rel] = None
        except AssertionError as err:
            outcomes[rel] = str(err)
    assert outcomes["test_a.py"] is None and outcomes["test_c.py"] is None
    message = outcomes["test_b.py"]
    assert message is not None and "this file is the broken one" in message and "test_b.py" in message


def test_a_file_that_collects_no_test_fails_its_case(tmp_path: Path) -> None:  # TST-AC23, AC 4
    root = make_package(tmp_path, {"test_empty.py": "VALUE = 1\n"})
    try:
        assert_case_passed("test_empty.py", run_package_file(root, "test_empty.py"))
    except AssertionError:
        return
    raise AssertionError("a file that collects nothing must fail its case")


def test_the_conftest_and_helpers_of_the_folder_load_in_every_case(tmp_path: Path) -> None:  # TST-AC24, AC 3
    root = make_package(tmp_path, {
        "conftest.py": "import pytest\n\n\n@pytest.fixture\ndef needed():\n    return 41\n",
        "test_needs.py": "def test_uses_it(needed):\n    assert needed == 41\n",
        "test_helper.py": "from helpers import answer\n\n\ndef test_uses_helper():\n    assert answer() == 42\n",
        "helpers.py": "def answer():\n    return 42\n"})
    for rel in package_test_files(root):
        assert_case_passed(rel, run_package_file(root, rel))


def node_ids(root: Path, target: Path) -> list[str]:
    cmd, env = package_pytest_command(root, target, "--collect-only", "--rootdir", str(root))
    got = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                         check=False, timeout=300)
    assert got.returncode == 0, got.stdout[-2000:] + got.stderr[-1000:]
    return [ln.strip() for ln in got.stdout.splitlines() if "::" in ln]


def test_the_cases_of_each_package_hold_the_tests_of_its_whole_folder() -> None:  # TST-AC24, AC 3
    if is_nested():
        return
    packages = [p for p in workflow_packages() if package_test_files(p)]
    assert packages
    for root in packages:
        whole = node_ids(root, root / "tests")
        parts = [nid for rel in package_test_files(root) for nid in node_ids(root, root / "tests" / rel)]
        assert whole and sorted(parts) == sorted(whole), root.name


def test_the_cases_use_none_of_the_engines_pytest_options() -> None:  # TST-AC22, AC 1
    cmd, env = package_pytest_command(Path("/pkg"), Path("/pkg/tests/test_a.py"))
    assert cmd[-1] == "/pkg/tests/test_a.py" and cmd[cmd.index("-o") + 1] == "addopts="
    assert "-c" not in cmd
    paths = env["PYTHONPATH"].split(os.pathsep)
    assert str(ENGINE_ROOT / "src") in paths and str(Path("/pkg/workflow")) in paths
