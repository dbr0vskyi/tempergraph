"""The package states the lowest engine it works with (PEM-B1)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "tempergraph" / "engine" / "src"))  # an older installed copy has no field

from tempergraph.contracts import PackageManifest  # noqa: E402
from tempergraph.package.manifest import read_manifest  # noqa: E402


def test_ac3_the_package_states_its_lowest_engine() -> None:
    """AC 3, PEM-B1: the release its stamp names; no engine call shows an older one."""
    manifest = read_manifest(ROOT)
    assert isinstance(manifest, PackageManifest), manifest
    assert manifest.min_engine == "0.12.1"
