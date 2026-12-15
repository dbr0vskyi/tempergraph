"""The packages of this repository state their lowest engine, and the specs of that rule stay within budget.
The packages are found by their manifest and never named (ADR `the-engine-names-no-workflow`)."""

from __future__ import annotations

from tempergraph.constants import ENGINE_VERSION
from tempergraph.package.changelog import semver
from tempergraph.package.manifest import read_manifest

from .conftest import REPO_ROOT, workflow_packages

SPECS = REPO_ROOT / "plugins" / "tempergraph" / "docs" / "specs"


def test_every_package_states_a_lowest_engine_the_engine_meets_ac3() -> None:
    """AC 3: each manifest read through the manifest reader states `min_engine`, at most the engine's version."""
    packages = workflow_packages()
    assert packages
    stated = set()
    for root in packages:
        manifest = read_manifest(root)
        assert not isinstance(manifest, list), (root.name, manifest)
        assert manifest.min_engine is not None, f"{root.name} states no min_engine"
        assert semver(manifest.min_engine) <= semver(ENGINE_VERSION), root.name
        stated.add(manifest.min_engine)
    # The values the plan fixes (0.12.0 and 0.12.1), checked without naming a package (EWB, issue #311).
    assert stated == {"0.12.0", "0.12.1"}, stated


def test_the_new_spec_and_the_pointer_stay_within_budget_ac4() -> None:
    """AC 4: the new spec and the spec with the pointer are within 400 lines and 30,720 bytes; the pointer stays."""
    for name in ("package-engine-minimum.spec.md", "workflow-package.spec.md"):
        data = (SPECS / name).read_bytes()
        assert len(data) <= 30_720, name
        assert len(data.decode().splitlines()) <= 400, name
    assert "package-engine-minimum.spec.md" in (SPECS / "workflow-package.spec.md").read_text()
