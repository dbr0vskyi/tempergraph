"""A package declares the loop's issue cap as `improvement.issue_cap`, the lowest layer (ICAP-B16, ICAP-AC16, PKG-B13)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph import detach
from tempergraph.executors.standins import standin
from tempergraph.package.manifest import read_manifests
from tempergraph.run import runner
from tempergraph.settings import ConfigFiles, config_paths, options_snapshot, resolve, rows_json
from tempergraph.store.layout import home_path

from .fixtures.workflows import two_step
from .test_loop_child import tickets
from .test_run import registry

KEY = "run.loop_issue_cap"


def declared(tmp_path: Path, doc: Any = ...) -> Any:
    """A spec whose package root holds a `tempergraph.json` with this document (none written for `...`)."""
    root = tmp_path / "pkg"
    root.mkdir(exist_ok=True)
    if doc is not ...:
        (root / "tempergraph.json").write_text(doc if isinstance(doc, str) else json.dumps(doc))
    return dataclasses.replace(two_step(), package_root=root)


def cap_of(spec: Any, *, flags: dict[str, Any] | None = None, profiles: tuple[str, ...] = (),
           files: ConfigFiles | None = None) -> Any:
    opts, _ = options_snapshot(spec, flags or {}, profiles, files or ConfigFiles())
    return resolve(spec, opts)


def test_icap_ac16_a_declared_cap_is_the_package_layer_in_config_show(tmp_path: Path) -> None:  # ICAP-AC16, AC 2
    res = cap_of(declared(tmp_path, {"improvement": {"issue_cap": 2}}))
    assert res.values[KEY] == 2
    row = next(r for r in rows_json(res) if r["key"] == KEY)
    assert (row["value"], row["layer"], row["ref"]) == (2, "package", "improvement.issue_cap")


def test_icap_ac16_every_operator_layer_wins_over_the_package(tmp_path: Path) -> None:  # ICAP-AC16, AC 2
    spec = dataclasses.replace(declared(tmp_path, {"improvement": {"issue_cap": 2}}), profiles={"p": {KEY: 4}})
    cases: list[tuple[int, str, dict[str, Any]]] = [
        (5, "flag", {"flags": {KEY: 5}}),
        (4, "profile", {"profiles": ("p",)}),
        (6, "user:overrides", {"files": ConfigFiles(user={"schema_version": 1, "overrides": [
            {"workflow": "*", "set": {KEY: 6}}]})}),
        (7, "user:defaults", {"files": ConfigFiles(user={"schema_version": 1, "defaults": {KEY: 7}})}),
    ]
    for value, layer, kw in cases:
        res = cap_of(spec, **kw)
        row = next(r for r in rows_json(res) if r["key"] == KEY)
        assert res.values[KEY] == value and row["layer"] == layer, layer
        assert {"layer": "package", "ref": "improvement.issue_cap"} in row["shadowed"], layer


def test_icap_ac16_a_value_that_is_not_a_whole_number_from_0_to_50_declares_nothing(tmp_path: Path) -> None:
    # ICAP-AC16, AC 2
    assert cap_of(declared(tmp_path, {"improvement": {"issue_cap": 0}})).values[KEY] == 0
    for bad in (51, -1, True, "2", 1.5, None):
        res = cap_of(declared(tmp_path, {"improvement": {"issue_cap": bad}}))
        assert res.values[KEY] is None and not any(r["key"] == KEY for r in rows_json(res)), bad
    for doc in ({}, {"improvement": 3}, "{not json"):
        res = cap_of(declared(tmp_path, doc))
        assert res.values[KEY] is None, doc
    assert cap_of(declared(tmp_path)).values[KEY] is None  # no file
    assert cap_of(two_step()).values[KEY] is None  # no package


def ticket_cap(repo: Path, monkeypatch: pytest.MonkeyPatch, spec: Any, task: str, *,
               settings: Any = ...) -> Any:
    """The `issue_cap` of the ticket `hand_to_loop` writes for this spec; `settings` is the project settings file."""
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.setattr(detach, "start", lambda *a, **k: True)
    root = repo / ".tempergraph"
    path = config_paths(root, home_path())[0]
    assert path is not None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    if settings is not ...:
        path.write_text(settings if isinstance(settings, str) else json.dumps(settings))
    for old in tickets():
        old.unlink()
    opts, _ = options_snapshot(spec, {}, (), ConfigFiles())
    summary = {"lenses": {"friction": True}, "fault_fingerprints": ["abc"], "outcome_fingerprints": [],
               "fingerprints": ["abc"]}
    runner.hand_to_loop(root, spec, task, f"demo/{task}", summary, None, registry(standin("claude")), {}, options=opts)
    (t,) = tickets()
    return json.loads(t.read_text())["issue_cap"]


def test_icap_ac2_the_ticket_holds_the_package_cap_below_the_settings_files(  # ICAP-AC2, ICAP-AC16, AC 2
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = declared(tmp_path, {"improvement": {"issue_cap": 2}})
    assert ticket_cap(repo, monkeypatch, spec, "P-1") == 2
    assert ticket_cap(repo, monkeypatch, spec, "P-2", settings={"schema_version": 1, "defaults": {KEY: 5}}) == 5
    assert ticket_cap(repo, monkeypatch, spec, "P-3", settings="{not json") == 2
    assert ticket_cap(repo, monkeypatch, declared(tmp_path, {}), "P-4") is None
    assert ticket_cap(repo, monkeypatch, declared(tmp_path, {"improvement": {"issue_cap": 0}}), "P-5") == 0


def test_icap_ac16_improvement_is_a_known_manifest_field(tmp_path: Path) -> None:  # ICAP-AC16, PKG-B13, AC 2
    (tmp_path / ".claude-plugin").mkdir()
    (tmp_path / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "demo-tgraph", "version": "1"}))
    base = {"schema_version": 1, "name": "demo", "entry": "m:f", "workflow_api": 0}

    def codes(extra: dict[str, Any]) -> list[str]:
        (tmp_path / "tempergraph.json").write_text(json.dumps({**base, **extra}))
        got = read_manifests(tmp_path)
        assert isinstance(got, list)  # the bad `workflow_api` keeps the findings in view
        return [f.code for f in got]

    assert "manifest-field-unknown" not in codes({"improvement": {"issue_cap": 2}})
    assert "manifest-field-unknown" in codes({"improvement": {"issue_cap": 2}, "other": 1})


def test_icap_ac20_a_declared_cap_that_is_not_a_whole_number_from_0_to_50_is_reported(tmp_path: Path) -> None:
    # ICAP-AC20, ICAP-B16, AC 2: the value declares nothing, and the loader says so as a warning
    (tmp_path / ".claude-plugin").mkdir()
    (tmp_path / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "demo-tgraph", "version": "1"}))
    base = {"schema_version": 1, "name": "demo", "entry": "m:f", "workflow_api": 0}

    def found(extra: dict[str, Any]) -> list[Any]:
        (tmp_path / "tempergraph.json").write_text(json.dumps({**base, **extra}))
        got = read_manifests(tmp_path)
        assert isinstance(got, list)
        return [f for f in got if f.code == "manifest-field-invalid"]

    for ok in (0, 2, 50):
        assert found({"improvement": {"issue_cap": ok}}) == [], ok
    assert found({}) == []  # no declaration is not an invalid one
    assert found({"improvement": {}}) == []
    for bad in (51, 100, -1, True, "2", 1.5, None):
        (f,) = found({"improvement": {"issue_cap": bad}})
        assert f.severity == "warning" and "improvement.issue_cap" in f.message and "no cap" in f.message, bad
    (f,) = found({"improvement": 3})
    assert f.severity == "warning" and "improvement" in f.message


def test_icap_ac20_validation_of_a_loadable_package_lists_the_invalid_cap(tmp_path: Path) -> None:
    # ICAP-AC20, ICAP-B20, AC 2: a package that loads cleanly still has the warning in its validation findings
    from tempergraph.package.loader import load_package, package_findings

    from .fixtures.packages import minimal_package

    root = minimal_package(tmp_path, "demo-pkg")
    manifest = json.loads((root / "tempergraph.json").read_text())

    def codes(improvement: Any) -> list[str]:
        (root / "tempergraph.json").write_text(json.dumps({**manifest, "improvement": improvement}))
        return [f.code for f in package_findings(load_package(root).spec)]

    assert "manifest-field-invalid" not in codes({"issue_cap": 2})
    assert "manifest-field-invalid" in codes({"issue_cap": 100})
