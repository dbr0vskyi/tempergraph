"""The packages of this repository state their lowest engine; the specs of the rule keep their budgets."""

from __future__ import annotations

from tempergraph.constants import ENGINE_VERSION
from tempergraph.contracts import PackageManifest
from tempergraph.package.manifest import read_manifest

from .conftest import DOCS, workflow_packages

SPECS = DOCS / "specs"


def _triple(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def test_ac3_every_package_states_a_lowest_engine_the_engine_meets() -> None:
    """AC 3: each manifest found reads through the manifest reader and states a version at most the engine's."""
    packages = workflow_packages()
    assert packages
    stated: set[str] = set()
    for root in packages:
        manifest = read_manifest(root)
        assert isinstance(manifest, PackageManifest), (root.name, manifest)
        assert manifest.min_engine is not None, root.name
        assert _triple(manifest.min_engine) <= _triple(ENGINE_VERSION), root.name
        stated.add(manifest.min_engine)
    # AC 7 (task v1b): the set of minimum engines the manifests state is exactly {"0.12.1"}.
    assert stated == {"0.12.1"}


def test_ac4_the_rule_spec_and_the_pointer_stay_within_budget() -> None:
    """AC 4: the rule lives in a spec of its own and workflow-package.spec.md holds only a pointer, within budget."""
    for name in ("package-engine-minimum.spec.md", "workflow-package.spec.md"):
        path = SPECS / name
        assert len(path.read_text(encoding="utf-8").splitlines()) <= 400, name
        assert path.stat().st_size <= 30720, name
    assert "package-engine-minimum.spec.md" in (SPECS / "workflow-package.spec.md").read_text(encoding="utf-8")
