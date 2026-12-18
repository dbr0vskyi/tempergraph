"""A package that states a lowest engine above the running one is refused by the verbs (PEM-B3 to PEM-B5)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.cli.main import CHECK_EXIT, main
from tempergraph.constants import ENGINE_VERSION
from tempergraph.executors.registry import default_registry
from tempergraph.package import registry as reg
from tempergraph.store.layout import home_path, state_root_path

from .conftest import hash_tree
from .fixtures.packages import minimal_package, write

ABOVE = "99.0.0"


def caps() -> dict[str, Any]:
    r = default_registry()
    return {n: r.get(n).capabilities() for n in r.available()}


def cli(cwd: Path, *argv: str) -> tuple[int, Any, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), registry=default_registry(), cwd=cwd, out=out, err=err)
    text = out.getvalue()
    return code, json.loads(text) if text.startswith("{") else text, err.getvalue()


def stating(parent: Path, minimum: str | None, name: str = "release-notes") -> Path:
    root = minimal_package(parent, name)
    if minimum is not None:
        doc = json.loads((root / "tempergraph.json").read_text(encoding="utf-8"))
        write(root, "tempergraph.json", {**doc, "min_engine": minimum})
    return root


def registered(root: Path) -> None:
    reg.write_entries([{"name": "release-notes", "kind": "local", "path": str(root), "state": "ok",
                        "engine_pin": None, "installed_into": [], "registered_at": "2026-11-01T00:00:00Z"}])


def test_register_refuses_a_package_above_the_engine_and_writes_nothing(repo: Path, tmp_path: Path) -> None:
    """PEM-AC3: exit 2, the finding names both versions and the update command, no entry is written."""
    above = stating(tmp_path / "above", ABOVE)
    before = hash_tree(home_path()) if home_path().exists() else {}
    code, doc, err = cli(repo, "workflows", "register", str(above))
    assert code == 2, err
    assert doc["refused"] == "not-valid"
    [finding] = [f for f in doc["findings"] if f["code"] == "engine_too_old"]
    assert ABOVE in finding["message"] and ENGINE_VERSION in finding["message"]
    assert "tempergraph update" in finding["message"]
    assert (hash_tree(home_path()) if home_path().exists() else {}) == before
    assert reg.read_entries() == []
    for ok in (ENGINE_VERSION, None):
        code, _, err = cli(repo, "workflows", "register", str(stating(tmp_path / f"ok-{ok}", ok)))
        assert code == 0, err
        reg.write_entries([])


def test_reconcile_and_reinstall_record_the_refusal_and_keep_the_entry(tmp_path: Path,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    """PEM-AC4: `not_loaded` with reason `engine_too_old`; the stated version at the engine's records `ok`."""
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    plugin_dir = tmp_path / "claude" / "plugins" / "cache" / "acme" / "release-notes"
    plugin_dir.mkdir(parents=True)
    stating(tmp_path / "v1", ABOVE).rename(plugin_dir / "0.1.0")
    done = reg.reconcile(caps())
    [e] = reg.read_entries()
    assert (e["state"], e["reason"]) == ("not_loaded", "engine_too_old") and not done[0].ok
    assert any(f.code == "engine_too_old" for f in done[0].findings)
    again = reg.reinstall(["release-notes"], caps()) if e.get("name") else []
    [e] = reg.read_entries()
    assert (e["state"], e["reason"]) == ("not_loaded", "engine_too_old")
    assert [f.code for f in again[0].findings] == ["engine_too_old"]
    write(plugin_dir / "0.1.0", "tempergraph.json", {
        **json.loads((plugin_dir / "0.1.0" / "tempergraph.json").read_text(encoding="utf-8")),
        "min_engine": ENGINE_VERSION})
    reg.reconcile(caps())
    [e] = reg.read_entries()
    assert e["state"] == "ok"


def test_reinstall_through_the_cli_exits_2_and_keeps_the_entry(repo: Path, tmp_path: Path) -> None:
    """PEM-AC4"""
    registered(stating(tmp_path / "above", ABOVE))
    code, doc, _ = cli(repo, "workflows", "reinstall", "release-notes")
    assert code == 2
    assert doc["workflows"][0]["entry"]["reason"] == "engine_too_old"
    [e] = reg.read_entries()
    assert e["name"] == "release-notes" and e["state"] == "not_loaded"


def test_run_and_run_check_refuse_before_any_session_and_the_equal_package_passes(repo: Path, tmp_path: Path) -> None:
    """PEM-AC5, AC 5, AC 6, AC 7:`broken` with the reason and a message; nothing is created; other refusals keep their keys."""
    registered(stating(tmp_path / "above", ABOVE))
    state = state_root_path(repo)
    before = hash_tree(state) if state.exists() else {}
    code, doc, err = cli(repo, "run", "release-notes", "--check", "v1.2")
    assert code == int(CHECK_EXIT["broken"])
    assert doc["status"] == "broken" and doc["reason"] == "engine_too_old"
    assert ABOVE in doc["message"] and ENGINE_VERSION in doc["message"] and "tempergraph update" in doc["message"]
    code, out, err = cli(repo, "run", "release-notes", "v1.2")
    assert code == int(CHECK_EXIT["broken"]) and out == ""
    assert ABOVE in err and ENGINE_VERSION in err and "tempergraph update" in err
    assert err.startswith("release-notes:") and err.index("release-notes") < err.index(ABOVE)
    assert (hash_tree(state) if state.exists() else {}) == before

    registered(stating(tmp_path / "equal", ENGINE_VERSION, "release-notes"))
    code, doc, err = cli(repo, "run", "release-notes", "--check", "v1.2")
    assert doc.get("status") != "broken", (doc, err)

    bad = stating(tmp_path / "bad", None)
    write(bad, "tempergraph.json", "{not json")
    registered(bad)
    code, doc, _ = cli(repo, "run", "release-notes", "--check", "v1.2")
    assert doc["status"] == "broken" and "message" not in doc
    assert set(doc) == {"schema_version", "status", "workflow", "reason"}
