"""`workflows list` and `update --check` show a package whose lowest engine is above the running one (PEM-B6 to PEM-B8)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.cli.main import main
from tempergraph.constants import ENGINE_VERSION
from tempergraph.executors.registry import default_registry
from tempergraph.install import update as upd
from tempergraph.package import registry as reg

from .conftest import ENGINE_ROOT, hash_tree
from .fixtures.packages import minimal_package, write
from .test_update import UpdateBuilder, caps, installed, run_update, staged  # noqa: F401  (`installed` is a fixture)

ABOVE = "99.0.0"
PIN = {"engine": "0.1.0-abc123", "reason": "invalid", "since": "2026-11-01T00:00:00Z"}


def cli(cwd: Path, *argv: str) -> tuple[int, Any]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), registry=default_registry(), cwd=cwd, out=out, err=err)
    text = out.getvalue()
    return code, json.loads(text) if text.startswith("{") else text


def stating(parent: Path, minimum: str | None, name: str) -> Path:
    root = minimal_package(parent, name)
    doc = json.loads((root / "tempergraph.json").read_text(encoding="utf-8"))
    if minimum is not None:
        doc["min_engine"] = minimum
    write(root, "tempergraph.json", doc)
    return root


def entry(name: str, root: Path, state: str = "ok", **more: Any) -> dict[str, Any]:
    return {"name": name, "kind": "local", "path": str(root), "state": state, "engine_pin": None,
            "installed_into": [], "registered_at": "2026-11-01T00:00:00Z", **more}


def register_three(tmp_path: Path, above: str = ABOVE) -> None:
    reg.write_entries([
        entry("above-pkg", stating(tmp_path / "a", above, "above-pkg")),
        entry("equal-pkg", stating(tmp_path / "b", ENGINE_VERSION, "equal-pkg")),
        entry("none-pkg", stating(tmp_path / "c", None, "none-pkg"))])


def test_list_marks_only_the_package_above_the_engine_whatever_its_state(tmp_path: Path) -> None:
    """PEM-AC6, AC 2"""
    register_three(tmp_path)
    code, doc = cli(tmp_path, "workflows", "list", "--json")
    assert code == 0
    rows = {r["name"]: r for r in doc["workflows"]}
    assert {n: r["engine_too_old"] for n, r in rows.items()} == {"above-pkg": True, "equal-pkg": False,
                                                                 "none-pkg": False}
    assert {n: r["min_engine"] for n, r in rows.items()} == {"above-pkg": ABOVE, "equal-pkg": ENGINE_VERSION,
                                                             "none-pkg": None}
    assert rows["above-pkg"]["state"] == "ok"  # the recorded state is left as it was
    code, text = cli(tmp_path, "workflows", "list")
    [line] = [ln for ln in text.splitlines() if ln.startswith("above-pkg")]
    assert ABOVE in line and ENGINE_VERSION in line
    assert all(ABOVE not in ln for ln in text.splitlines() if not ln.startswith("above-pkg"))


def test_list_row_of_a_missing_path_states_nothing(tmp_path: Path) -> None:
    """PEM-AC6"""
    reg.write_entries([entry("gone", tmp_path / "nowhere", state="missing")])
    _, doc = cli(tmp_path, "workflows", "list", "--json")
    assert doc["workflows"][0]["min_engine"] is None and doc["workflows"][0]["engine_too_old"] is False


@pytest.mark.parametrize(("target", "says"), [("99.0.0", "gives"), ("99.1.0", "gives"), ("98.0.0", "does_not_give")])
def test_check_says_whether_the_update_gives_the_engine_and_stays_read_only(
        installed: Path, tmp_path: Path, target: str, says: str) -> None:  # noqa: F811
    """PEM-AC7, AC 2"""
    register_three(tmp_path)
    before = hash_tree(installed)
    code, lines = run_update("--check", engine=staged(tmp_path, target), builder=UpdateBuilder(target))
    assert code == 0
    by_name = {ln["name"]: ln for ln in lines if ln["kind"] == "workflow"}
    assert set(by_name) == {"above-pkg"}  # printed only for a package above the engine
    line = by_name["above-pkg"]
    assert line["min_engine"] == ABOVE and line["engine_update"] == says
    assert ABOVE in line["says"] and (says == "gives") == ("does not" not in line["says"])
    assert set(line) == set(upd_keys())
    assert lines[-1]["kind"] == "summary"
    assert hash_tree(installed) == before
    out = io.StringIO()
    upd.update(["--check"], out=out, engine=staged(tmp_path, target))
    assert any(ln.startswith("workflow: ") and ABOVE in ln for ln in out.getvalue().splitlines())
    assert hash_tree(installed) == before


def upd_keys() -> set[str]:
    return {"kind", "says", "name", "version", "source", "state", "dependencies", "engine_pin", "findings", "remedy",
            "min_engine", "engine_update"}


def test_check_of_an_up_to_date_engine_or_no_source_does_not_give(
        installed: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    """PEM-AC7"""
    register_three(tmp_path)
    _, lines = run_update("--check", engine=ENGINE_ROOT)
    [line] = [ln for ln in lines if ln["kind"] == "workflow"]
    assert line["engine_update"] == "does_not_give" and line["min_engine"] == ABOVE
    monkeypatch.setattr(upd, "find_source", lambda: None)
    _, lines = run_update("--check", engine=None)
    [line] = [ln for ln in lines if ln["kind"] == "workflow"]
    assert line["engine_update"] == "does_not_give"


def test_check_prints_no_workflow_line_when_no_package_is_above_the_engine(
        installed: Path, tmp_path: Path) -> None:  # noqa: F811
    """PEM-AC7: a registry whose packages state nothing or the engine's own version gives no `workflow` line."""
    reg.write_entries([entry("equal-pkg", stating(tmp_path / "b", ENGINE_VERSION, "equal-pkg")),
                       entry("none-pkg", stating(tmp_path / "c", None, "none-pkg"))])
    _, lines = run_update("--check", engine=staged(tmp_path, "99.0.0"), builder=UpdateBuilder("99.0.0"))
    assert not [ln for ln in lines if ln["kind"] == "workflow"]


def test_a_pin_survives_a_reconcile_and_is_shown_by_list_and_check(
        installed: Path, tmp_path: Path) -> None:  # noqa: F811
    """PEM-AC8, AC 2"""
    plugin_dir = tmp_path / "claude-config" / "plugins" / "cache" / "acme" / "release-notes"
    plugin_dir.mkdir(parents=True)
    stating(tmp_path / "v", ABOVE, "release-notes").rename(plugin_dir / "0.1.0")
    reg.write_entries([{"name": "release-notes", "kind": "plugin", "plugin": "release-notes@acme",
                        "path": str(plugin_dir / "0.1.0"), "state": "pinned", "engine_pin": PIN, "installed_into": [],
                        "registered_at": "2026-11-01T00:00:00Z"}])
    reg.reconcile(caps())
    [e] = reg.read_entries()
    assert e["engine_pin"] == PIN
    _, doc = cli(tmp_path, "workflows", "list", "--json")
    [row] = doc["workflows"]
    assert row["engine_pin"] == PIN and row["engine_too_old"] is True
    _, lines = run_update("--check", engine=staged(tmp_path, "9.0.0"), builder=UpdateBuilder("9.0.0"))
    [line] = [ln for ln in lines if ln["kind"] == "workflow"]
    assert line["engine_pin"] == PIN and line["min_engine"] == ABOVE
