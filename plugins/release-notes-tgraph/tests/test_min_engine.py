"""The package states the lowest engine it works with."""

from __future__ import annotations

import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]

# Read the manifest with the engine source of this repository, not an older copy installed in the environment.
_ENGINE_SRC = PACKAGE.parent / "tempergraph" / "engine" / "src"
if (_ENGINE_SRC / "tempergraph").is_dir() and sys.path[:1] != [str(_ENGINE_SRC)]:
    sys.path.insert(0, str(_ENGINE_SRC))


def test_the_package_states_its_lowest_engine_ac3() -> None:  # AC 3, PEM-B1
    from tempergraph.package.manifest import read_manifest

    manifest = read_manifest(PACKAGE)
    assert not isinstance(manifest, list), manifest
    assert manifest.min_engine == "0.12.1"
