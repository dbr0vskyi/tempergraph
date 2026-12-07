"""Every workflow package that sits in this repository, found by its `tempergraph.json` and never by name: each
loads, passes its generated tests, covers its outcome, is in the marketplace and passes its own tests. What one
workflow does on its own paths is tested in that package's `tests/`, not here (ADR `the-engine-names-no-workflow`)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import NamedTuple

import pytest

from tempergraph.package import selftest
from tempergraph.package.loader import load_package
from tempergraph.run.outcome_trust import coverage

from .conftest import REPO_ROOT, package_pytest_command, package_test_files, workflow_packages

PACKAGES = workflow_packages()
IDS = [p.name for p in PACKAGES]


def test_the_repository_holds_workflow_packages() -> None:
    assert PACKAGES, "no plugins/*/tempergraph.json found: the suite would check nothing"


@pytest.mark.parametrize("root", PACKAGES, ids=IDS)
def test_package_loads_and_passes_its_generated_tests(root: Path, tmp_path: Path) -> None:
    spec = load_package(root).spec
    declared = json.loads((root / "tempergraph.json").read_text())["name"]
    assert spec.name == declared and spec.outcome is not None
    record = json.loads((root / "authoring.json").read_text())
    decided = {d.get("subject") for d in record.get("decisions") or []}  # an accepted gap is a decision (AUT-B22)
    assert all(c.covered or c.criterion in decided for c in coverage(spec.outcome, spec)), "SCF rung 5"
    for test in selftest.NAMES:
        work = tmp_path / test
        work.mkdir()
        assert selftest.run(test, root, work) == [], test


@pytest.mark.parametrize("root", PACKAGES, ids=IDS)
def test_package_is_in_the_marketplace(root: Path) -> None:
    name = json.loads((root / "tempergraph.json").read_text())["name"]
    market = json.loads((REPO_ROOT / ".claude-plugin" / "marketplace.json").read_text())
    entry = next(p for p in market["plugins"] if p["name"] == f"{name}-tgraph")  # ADR `a-workflow-plugin-name-is-the-workflow-name-plus-tgraph`
    manifest = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
    assert entry["source"] == f"./plugins/{name}-tgraph" and manifest["name"] == f"{name}-tgraph"
    assert "tempergraph" in manifest["dependencies"]


class PackageCase(NamedTuple):
    root: Path
    rel: str

    @property
    def id(self) -> str:
        return f"{self.root.name}/{self.rel}"


def package_cases(roots: list[Path] | None = None) -> list[PackageCase]:
    """One case for each test file of each package's `tests` folder, found from the folder now (TST-B14)."""
    return [PackageCase(root, rel) for root in (PACKAGES if roots is None else roots)
            for rel in package_test_files(root)]


def run_package_file(root: Path, rel: str) -> subprocess.CompletedProcess[str]:
    """The one test file `rel` of the package at `root`, in a process of its own (TST-B15)."""
    cmd, env = package_pytest_command(root, root / "tests" / rel)
    return subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          check=False)


def assert_case_passed(rel: str, got: subprocess.CompletedProcess[str]) -> None:
    """A non-zero exit fails the case (a file that collects nothing exits 5), with the file's output (TST-B16)."""
    assert got.returncode == 0, f"{rel} exited {got.returncode}:\n{(got.stdout + got.stderr)[-2000:]}"


CASES = package_cases()


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_package_own_tests_pass(case: PackageCase) -> None:
    # DUR-AC10: serves the regenerated diagrams of rows 4.9 to 4.11; each package's own self-test runs on the engine src.
    # TST-B14 to TST-B17: one case for each test file, each in a process of its own.
    assert_case_passed(case.rel, run_package_file(case.root, case.rel))
