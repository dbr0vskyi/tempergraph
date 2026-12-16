"""The package states the lowest engine it works with."""

from __future__ import annotations

from pathlib import Path

from tempergraph.package.manifest import read_manifest

PACKAGE = Path(__file__).resolve().parents[1]


def test_the_package_states_its_lowest_engine_ac3() -> None:  # AC 3, PEM-B1
    manifest = read_manifest(PACKAGE)
    assert not isinstance(manifest, list), manifest
    assert manifest.min_engine == "0.12.0"
