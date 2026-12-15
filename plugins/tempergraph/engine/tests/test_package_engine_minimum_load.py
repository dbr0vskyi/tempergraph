"""PEM-AC1, PEM-AC2, PEM-AC9: the `min_engine` field of a package's `tempergraph.json` and the refusal at load."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.package.loader import PackageNotLoaded, load_package
from tempergraph.package.manifest import read_manifests

from .fixtures.packages import DECLARATION, minimal_package, write


def _state(root: Path, **extra: Any) -> Path:
    doc = json.loads((root / "tempergraph.json").read_text(encoding="utf-8"))
    doc.pop("min_engine", None)
    doc.update(extra)
    write(root, "tempergraph.json", doc)
    return root


def test_pem_ac1_a_min_engine_of_three_whole_numbers_loads_and_none_is_stated_by_default(tmp_path: Path) -> None:
    # PEM-AC1, AC 4
    root = minimal_package(tmp_path)
    got = read_manifests(root)
    assert not isinstance(got, list) and got.engine.min_engine is None
    _state(root, min_engine="0.12.0")
    got = read_manifests(root)
    assert not isinstance(got, list) and got.engine.min_engine == "0.12.0"


@pytest.mark.parametrize("value", ["1.5", "v1.5.0", "1.5.0-rc1", ">=1.5.0", 1])
def test_pem_ac1_a_malformed_min_engine_is_refused_as_manifest(tmp_path: Path, value: Any) -> None:
    # PEM-AC1, AC 1
    root = _state(minimal_package(tmp_path), min_engine=value)
    got = read_manifests(root)
    assert isinstance(got, list)
    errors = [f for f in got if f.severity == "error"]
    assert errors and all(f.code == "manifest" for f in errors)
    assert any("min_engine" in f.message for f in errors)
    with pytest.raises(PackageNotLoaded) as caught:
        load_package(root)
    assert caught.value.reason == "manifest"


def test_pem_ac2_a_package_above_the_engine_is_refused_before_any_import(tmp_path: Path) -> None:
    # PEM-AC2, AC 1: compared as three numbers (1.10.0 is above 1.9.0); the entry module raises on import
    root = minimal_package(tmp_path, declaration=DECLARATION + "\nraise RuntimeError('imported')\n")
    _state(root, min_engine="1.10.0")
    with pytest.raises(PackageNotLoaded) as caught:
        load_package(root, engine_version="1.9.0")
    assert caught.value.reason == "engine_too_old"
    for text in ("1.10.0", "1.9.0", "tempergraph update"):
        assert text in caught.value.detail
    assert "tempergraph update" in caught.value.remedy


@pytest.mark.parametrize("stated", ["1.9.0", "1.8.12", None])
def test_pem_ac2_a_package_at_or_below_the_engine_or_stating_none_loads(tmp_path: Path, stated: str | None) -> None:
    # PEM-AC2, AC 4
    root = minimal_package(tmp_path)
    if stated:
        _state(root, min_engine=stated)
    assert load_package(root, engine_version="1.9.0").manifests.engine.min_engine == stated


def test_pem_ac9_a_field_no_spec_defines_still_loads_and_is_reported(tmp_path: Path) -> None:
    # PEM-AC9, AC 4: read beside a bad `workflow_api` so the findings stay in view
    base = {"schema_version": 1, "name": "demo", "entry": "demo:workflow", "workflow_api": 0}
    (tmp_path / ".claude-plugin").mkdir()
    (tmp_path / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "demo-tgraph", "version": "1"}))

    def codes(extra: dict[str, Any]) -> list[str]:
        (tmp_path / "tempergraph.json").write_text(json.dumps({**base, **extra}))
        got = read_manifests(tmp_path)
        assert isinstance(got, list)
        return [f.code for f in got]

    assert "manifest-field-unknown" not in codes({"min_engine": "0.12.0"})
    assert "manifest-field-unknown" in codes({"min_engine": "0.12.0", "min_engine_future": 1})

    root = _state(minimal_package(tmp_path / "pkg"), min_engine_future="1.0.0")
    assert load_package(root).manifests.engine.min_engine is None
