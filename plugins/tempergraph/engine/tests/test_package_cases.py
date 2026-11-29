"""One case for each test file of a workflow package's own tests (TST-B14 to TST-B17).

The fixture packages are built in a temporary folder; the engine's tests name no workflow (ADR
`the-engine-names-no-workflow`), so the real packages are found by their manifest only."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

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
    cmd, env = package_pytest_command(root, target, "--collect-only")  # the command a case uses, rootdir included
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


def cases_equal_the_whole_folder(root: Path) -> list[str]:
    """Run every case of the package and compare the node ids of its cases with the whole folder's."""
    whole = node_ids(root, root / "tests")
    rels = package_test_files(root)
    for rel in rels:
        assert_case_passed(rel, run_package_file(root, rel))
    parts = [nid for rel in rels for nid in node_ids(root, root / "tests" / rel)]
    assert whole and sorted(parts) == sorted(whole)
    return whole


def test_a_file_in_a_sub_folder_loads_the_conftest_above_it(tmp_path: Path) -> None:  # TST-AC24, AC 3
    root = make_package(tmp_path, {
        "conftest.py": "import pytest\n\n\n@pytest.fixture\ndef needed():\n    return 41\n",
        "test_top.py": PASSING,
        "sub/test_deep.py": "def test_deep(needed):\n    assert needed == 41\n"})
    assert package_test_files(root) == ["sub/test_deep.py", "test_top.py"]
    whole = cases_equal_the_whole_folder(root)
    assert any("sub/test_deep.py" in nid for nid in whole)


def test_a_sub_folder_pytest_skips_by_default_gets_no_case(tmp_path: Path) -> None:  # TST-AC31, TST-AC21, TST-AC24, AC 2, AC 3
    files = {f"{folder}/test_in_{folder.strip('.')}.py": PASSING
             for folder in (".hidden", "build", "dist", "node_modules", "venv", "unit")}
    root = make_package(tmp_path, {**files, "test_top.py": PASSING})
    assert package_test_files(root) == ["test_top.py", "unit/test_in_unit.py"]
    assert [c.id for c in package_cases([root])] == ["fixture-pkg/test_top.py", "fixture-pkg/unit/test_in_unit.py"]
    whole = cases_equal_the_whole_folder(root)
    assert len(whole) == 2 and not any(skipped in nid for nid in whole
                                       for skipped in ("hidden", "build", "dist", "node_modules", "venv"))


def test_a_package_with_no_tests_folder_gives_no_case_and_starts_no_process(tmp_path: Path,
                                                                            monkeypatch: pytest.MonkeyPatch) -> None:
    # TST-AC21, AC 2
    def refuse(*_a: object, **_k: object) -> None:
        raise AssertionError("a process was started")

    monkeypatch.setattr(subprocess, "run", refuse)
    root = tmp_path / "bare"
    (root / "workflow").mkdir(parents=True)
    assert package_test_files(root) == []


def test_the_package_own_norecursedirs_replaces_pytests_default(tmp_path: Path) -> None:  # TST-AC32, TST-AC24, AC 3
    root = make_package(tmp_path, {"skipme/test_skipped.py": PASSING, "build/test_built.py": PASSING,
                                   "other/test_other.py": PASSING})
    (root / "pytest.ini").write_text("[pytest]\nnorecursedirs = skipme\n", encoding="utf-8")
    assert package_test_files(root) == ["build/test_built.py", "other/test_other.py"]
    whole = cases_equal_the_whole_folder(root)
    assert not any("skipme" in nid for nid in whole) and any("build" in nid for nid in whole)


def test_a_norecursedirs_pattern_with_a_separator_skips_as_pytest_does(tmp_path: Path) -> None:
    # TST-AC32, TST-AC24, AC 3
    root = make_package(tmp_path, {
        "legacy/old/test_old.py": PASSING, "legacy/new/test_new.py": PASSING, "other/old/test_other_old.py": PASSING,
        "gen/a/test_gen_a.py": PASSING, "test_top.py": PASSING})
    (root / "pytest.ini").write_text("[pytest]\nnorecursedirs = legacy/old gen/*\n", encoding="utf-8")
    assert package_test_files(root) == ["legacy/new/test_new.py", "other/old/test_other_old.py", "test_top.py"]
    whole = cases_equal_the_whole_folder(root)
    assert len(whole) == 3 and not any("legacy/old" in nid or "gen/" in nid for nid in whole)


def test_the_case_command_names_the_package_as_rootdir() -> None:  # TST-AC24, AC 3
    cmd, _env = package_pytest_command(Path("/pkg"), Path("/pkg/tests/sub/test_a.py"), "--collect-only")
    assert cmd[cmd.index("--rootdir") + 1] == "/pkg" and cmd.index("--rootdir") < len(cmd) - 1
    assert cmd[-1] == "/pkg/tests/sub/test_a.py" and "--collect-only" in cmd


def test_the_cases_use_none_of_the_engines_pytest_options() -> None:  # TST-AC22, AC 1
    cmd, env = package_pytest_command(Path("/pkg"), Path("/pkg/tests/test_a.py"))
    assert cmd[-1] == "/pkg/tests/test_a.py" and cmd[cmd.index("-o") + 1] == "addopts="
    assert "-c" not in cmd
    paths = env["PYTHONPATH"].split(os.pathsep)
    assert str(ENGINE_ROOT / "src") in paths and str(Path("/pkg/workflow")) in paths
